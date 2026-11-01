"""Écrans 02 à 05 et 07 du sprint 1 : Problème, Alternatives, Critères, Matrice, Résultats."""

from __future__ import annotations

from typing import Any

import numpy as np
from PySide6.QtCore import QDate, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_app.icons import icon
from mcda_app.views.common import Page, page_header, paint_rank, section_title
from mcda_app.views.models import AlternativesModel, CriteriaModel, MatrixModel
from mcda_core.formatting import fr_number, parse_number
from mcda_core.methods import MethodRegistry, MethodResult
from mcda_core.model import Criterion, Direction, Problem, ProblemKind
from mcda_core.validation import Level, ValidationReport


def _table(model: object) -> QTableView:
    view = QTableView()
    view.setModel(model)  # type: ignore[arg-type]
    view.verticalHeader().setDefaultSectionSize(30)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setEditTriggers(
        QAbstractItemView.EditTrigger.DoubleClicked
        | QAbstractItemView.EditTrigger.EditKeyPressed
        | QAbstractItemView.EditTrigger.AnyKeyPressed
    )
    return view


# ---------------------------------------------------------------- 02 · Problème
class ProblemPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(
            page_header(
                "Problème", "Description générale. Ces champs apparaissent en tête du rapport."
            )
        )
        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(10)
        self.name = QLineEdit()
        self.description = QPlainTextEdit()
        self.description.setFixedHeight(150)  # description + provenance du jeu
        self.date = QDateEdit()
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("dd/MM/yyyy")
        self.decision_maker = QLineEdit()
        form.addRow("Nom", self.name)
        form.addRow("Description", self.description)
        form.addRow("Date", self.date)
        form.addRow("Décideur", self.decision_maker)
        kinds = QVBoxLayout()
        self.kind_buttons: dict[ProblemKind, QRadioButton] = {}
        for kind, label in (
            (
                ProblemKind.MULTICRITERIA,
                "Multicritère : SAW, TOPSIS, AHP, ELECTRE II, PROMETHEE II",
            ),
            (
                ProblemKind.UNCERTAINTY,
                "Décision dans l'incertitude : Wald, Maximax, Laplace, Hurwicz, Savage",
            ),
            (ProblemKind.RISK, "Décision dans le risque : espérance, arbre de décision"),
        ):
            button = QRadioButton(label)
            self.kind_buttons[kind] = button
            kinds.addWidget(button)
        form.addRow("Type", kinds)
        wrapper = QWidget()
        wrapper.setLayout(form)
        wrapper.setMaximumWidth(820)
        self.layout_.addWidget(wrapper)
        self.layout_.addWidget(section_title("Contenu du problème"))
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        self.layout_.addWidget(self.summary)
        self.layout_.addStretch(1)

        self.name.editingFinished.connect(
            lambda: controller.update_metadata(name=self.name.text().strip())
        )
        self.decision_maker.editingFinished.connect(
            lambda: controller.update_metadata(decision_maker=self.decision_maker.text().strip())
        )
        self.description.textChanged.connect(self._description_changed)
        self.date.dateChanged.connect(lambda d: controller.update_metadata(created_at=d.toPython()))
        for kind, button in self.kind_buttons.items():
            button.toggled.connect(lambda on, k=kind: self._kind_toggled(on, k))
        controller.structure_changed.connect(self.load)
        controller.problem_changed.connect(self._summary)
        self.load()

    def _description_changed(self) -> None:
        text = self.description.toPlainText()
        if text != self.controller.problem.description:
            self.controller.update_metadata(description=text)

    def _kind_toggled(self, checked: bool, kind: ProblemKind) -> None:
        if checked:
            self.controller.set_kind(kind)

    def load(self) -> None:
        p = self.controller.problem
        for widget in (self.name, self.description, self.date, self.decision_maker):
            widget.blockSignals(True)
        self.name.setText(p.name)
        self.description.setPlainText(p.description)
        self.date.setDate(QDate(p.created_at.year, p.created_at.month, p.created_at.day))
        self.decision_maker.setText(p.decision_maker)
        for widget in (self.name, self.description, self.date, self.decision_maker):
            widget.blockSignals(False)
        self.kind_buttons[p.kind].setChecked(True)
        self._summary()

    def _summary(self) -> None:
        p = self.controller.problem
        filled = sum(p.filled_count(row) for row in range(len(p.alternatives)))
        total = len(p.alternatives) * len(p.criteria)
        n_max = sum(1 for criterion in p.criteria if criterion.direction == Direction.MAX)
        missing = [i.message for i in self.controller.report.by_code("V-03")]
        color = theme.ERROR if missing else theme.MUTED
        self.summary.setText(
            f"<table cellpadding='4'>"
            f"<tr><td>Alternatives</td><td><b>{len(p.alternatives)}</b></td></tr>"
            f"<tr><td>Critères</td><td><b>{len(p.criteria)}</b> "
            f"<span style='color:{theme.MUTED}'>({n_max} à maximiser, "
            f"{len(p.criteria) - n_max} à minimiser)</span></td></tr>"
            f"<tr><td>Valeurs renseignées</td><td><b>{filled} / {total}</b> "
            f"<span style='color:{color}'>{'; '.join(missing[:2])}</span></td></tr></table>"
        )


# ---------------------------------------------------------------- 03 · Alternatives
class AlternativesPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        add = QPushButton(icon("plus", "#ffffff"), "Ajouter")
        add.setObjectName("primary")
        remove = QPushButton(icon("trash"), "Supprimer")
        self.layout_.addWidget(
            page_header(
                "Alternatives",
                "Les options comparées. Double-cliquez sur un nom ou une description "
                "pour le modifier.",
                remove,
                add,
            )
        )
        self.view = _table(AlternativesModel(controller))
        self.view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.view.setColumnWidth(1, 220)
        self.layout_.addWidget(self.view)
        add.clicked.connect(controller.new_alternative)
        remove.clicked.connect(self._remove)

    def _remove(self) -> None:
        rows = {i.row() for i in self.view.selectionModel().selectedRows()}
        if not rows:
            return
        codes = [self.controller.problem.alternatives[r].id for r in sorted(rows)]
        if _confirm(self, f"Supprimer {len(codes)} alternative(s) et leurs valeurs ?"):
            for code in codes:
                self.controller.remove_alternative(code)


def _confirm(parent: QWidget, text: str) -> bool:
    answer = QMessageBox.question(parent, "DeciCore", text)
    return answer == QMessageBox.StandardButton.Yes


# ---------------------------------------------------------------- 04 · Critères
class CriteriaPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        add = QPushButton(icon("plus", "#ffffff"), "Ajouter")
        add.setObjectName("primary")
        remove = QPushButton(icon("trash"), "Supprimer")
        normalize = QPushButton("Normaliser les poids")
        self.layout_.addWidget(
            page_header(
                "Critères",
                "Points de vue d'évaluation. Le sens et le type se règlent sous le tableau.",
                normalize,
                remove,
                add,
            )
        )
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.view = _table(CriteriaModel(controller))
        self.view.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        splitter.addWidget(self.view)
        editor = QWidget()
        form = QFormLayout(editor)
        self.direction = QComboBox()
        self.direction.addItems(["↑ Maximiser", "↓ Minimiser"])
        self.scale = QLineEdit()
        self.scale.setPlaceholderText("Ex. Faible=2; Moyen=3; Bon=4 (vide = quantitatif)")
        self.weight_sum = QLabel()
        form.addRow(section_title("Critère sélectionné"))
        form.addRow("Sens", self.direction)
        form.addRow("Échelle qualitative", self.scale)
        form.addRow("Somme des poids", self.weight_sum)
        splitter.addWidget(editor)
        self.layout_.addWidget(splitter)

        add.clicked.connect(controller.new_criterion)
        remove.clicked.connect(self._remove)
        normalize.clicked.connect(controller.normalize_weights)
        # le modèle est réinitialisé, jamais remplacé : la sélection garde ce branchement unique
        self.view.selectionModel().currentRowChanged.connect(lambda *_: self._load_selected())
        controller.structure_changed.connect(self._load_selected)
        self.direction.activated.connect(self._apply_direction)
        self.scale.editingFinished.connect(self._apply_scale)
        controller.problem_changed.connect(self._weights)
        self._weights()

    def _selected(self) -> Criterion | None:
        index = self.view.currentIndex()
        if not index.isValid() or index.row() >= len(self.controller.problem.criteria):
            return None
        return self.controller.problem.criteria[index.row()]

    def _load_selected(self) -> None:
        criterion = self._selected()
        if criterion is None:
            return
        self.direction.setCurrentIndex(0 if criterion.direction == Direction.MAX else 1)
        self.scale.setText(
            "; ".join(f"{k}={fr_number(v)}" for k, v in (criterion.scale or {}).items())
        )

    def _apply_direction(self, index: int) -> None:
        criterion = self._selected()
        if criterion:
            direction = Direction.MAX if index == 0 else Direction.MIN
            self.controller.update_criterion(criterion.id, direction=direction)

    def _apply_scale(self) -> None:
        criterion = self._selected()
        if criterion is None:
            return
        text = self.scale.text().strip()
        try:
            scale: dict[str, float] | None = None
            if text:
                scale = {}
                for part in text.split(";"):
                    label, value = part.split("=")
                    number = parse_number(value)
                    if number is None:
                        raise ValueError(label)
                    scale[label.strip()] = number
            self.controller.update_criterion(criterion.id, scale=scale)
        except ValueError:
            QMessageBox.warning(self, "DeciCore", "Format attendu : Libellé=valeur; Libellé=valeur")

    def _weights(self) -> None:
        total = (
            float(self.controller.problem.weights.sum())
            if self.controller.problem.criteria
            else 0.0
        )
        ok = abs(total - 1) < 1e-6
        color = theme.OK if ok else theme.ERROR
        self.weight_sum.setText(f"<b style='color:{color}'>{fr_number(total)}</b>")

    def _remove(self) -> None:
        criterion = self._selected()
        if criterion and _confirm(self, f"Supprimer le critère {criterion.name} et sa colonne ?"):
            self.controller.remove_criterion(criterion.id)


# ---------------------------------------------------------------- 05 · Matrice
ISSUE_ICONS = {
    Level.BLOCKING: ("err", theme.ERROR),
    Level.WARNING: ("warn", theme.WARNING),
    Level.INFO: ("info", "#1f4e9e"),
}


class MatrixPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(
            page_header(
                "Matrice de décision",
                "Saisissez les performances (nombre ou libellé de l'échelle). "
                "Double-cliquez sur un problème pour aller à la cellule.",
            )
        )
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.model = MatrixModel(controller)
        self.view = _table(self.model)
        self.view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.view.horizontalHeader().setMinimumHeight(46)
        splitter.addWidget(self.view)
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 8, 0, 0)
        self.count = QLabel()
        lay.addWidget(self.count)
        self.problems = QListWidget()
        self.problems.setObjectName("problems")
        lay.addWidget(self.problems)
        splitter.addWidget(box)
        splitter.setSizes([420, 180])
        self.layout_.addWidget(splitter)
        controller.validation_changed.connect(self.show_report)
        self.problems.itemDoubleClicked.connect(self._goto)
        self.show_report(controller.report)

    def show_report(self, report: ValidationReport) -> None:
        self.problems.clear()
        counts = {level: 0 for level in Level}
        for issue in report.issues:
            counts[issue.level] += 1
            name, color = ISSUE_ICONS[issue.level]
            item = QListWidgetItem(icon(name, color), f"{issue.code}   {issue.message}")
            item.setData(Qt.ItemDataRole.UserRole, (issue.alternative_id, issue.criterion_id))
            self.problems.addItem(item)
        self.count.setText(
            f"<b>Problèmes</b> &nbsp; <span style='color:{theme.MUTED}'>"
            f"{counts[Level.BLOCKING]} erreur(s) · {counts[Level.WARNING]} avertissement(s) · "
            f"{counts[Level.INFO]} information(s)</span>"
        )

    def _goto(self, item: QListWidgetItem) -> None:
        alt, crit = item.data(Qt.ItemDataRole.UserRole)
        p = self.controller.problem
        if alt is None:
            return
        row = p.alternative_ids.index(alt)
        column = [c.id for c in p.criteria].index(crit) if crit else 0
        index = self.model.index(row, column)
        self.view.setCurrentIndex(index)
        self.view.setFocus()


# ---------------------------------------------------------------- 07 · Résultats
class BarChart(QWidget):
    """Barres horizontales des scores d'une méthode (dessin Qt, sans dépendance web)."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(220)
        self.items: list[tuple[str, float]] = []
        self.title = ""

    def show_result(self, result: MethodResult | None, names: dict[str, str]) -> None:
        if result is None:
            self.items, self.title = [], ""
        else:
            pairs = zip(result.alternative_ids, result.scores, strict=True)
            self.items = sorted(((names[a], float(s)) for a, s in pairs), key=lambda x: -x[1])
            self.title = f"{result.method} · score"
        self.update()

    def paintEvent(self, _event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont(theme.UI_FONT, 9))
        if not self.items:
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Lancez les méthodes.")
            return
        left, top, row_h = 130.0, 26.0, min(34.0, (self.height() - 36) / len(self.items))
        width = self.width() - left - 70
        values = [v for _, v in self.items]
        low, high = min([0.0, *values]), max([0.0, *values])
        span = (high - low) or 1.0
        zero = left + (-low) / span * width
        painter.setPen(QColor(theme.TEXT))
        painter.drawText(QRectF(0, 0, self.width(), 20), Qt.AlignmentFlag.AlignLeft, self.title)
        if low < 0:
            painter.setPen(QPen(QColor(theme.BORDER)))
            painter.drawLine(int(zero), int(top), int(zero), int(top + row_h * len(self.items)))
        for i, (name, value) in enumerate(self.items):
            y = top + i * row_h
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(QRectF(0, y, left - 8, row_h * 0.7), Qt.AlignmentFlag.AlignRight, name)
            painter.setPen(Qt.PenStyle.NoPen)
            color = theme.MARINE if i == 0 else theme.PERVENCHE if value >= 0 else theme.COPPER
            painter.setBrush(QBrush(QColor(color)))
            x_value = left + (value - low) / span * width
            painter.drawRect(QRectF(min(zero, x_value), y + 2, abs(x_value - zero), row_h * 0.55))
            painter.setPen(QPen(QColor(theme.TEXT)))
            label = QRectF(max(zero, x_value) + 6, y, 70, row_h * 0.7)
            painter.drawText(label, Qt.AlignmentFlag.AlignLeft, fr_number(value))


def step_table(raw: object, key: str, problem: Problem) -> tuple[list[str], list[str], Any]:
    """Étiquettes des lignes et colonnes d'une étape selon sa forme."""
    values = np.atleast_2d(np.asarray(raw, dtype=float))
    alternatives = [a.name for a in problem.alternatives]
    criteria = [c.name for c in problem.criteria]
    if values.size == 1:
        return ["Valeur"], [key], values
    if "(a,b)" in key:
        return alternatives, alternatives, values
    if values.shape[0] == 1 and values.shape[1] == len(alternatives):
        return alternatives, [key], values.T
    if values.shape[0] == 1:
        return ["Valeur"], criteria[: values.shape[1]], values
    return alternatives, criteria, values


class ResultsPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.checks: dict[str, QCheckBox] = {}
        run = QPushButton(icon("play", "#ffffff"), "Lancer les méthodes")
        run.setObjectName("primary")
        self.layout_.addWidget(
            page_header("Résultats", "Rangs par méthode (1 = meilleur) et étapes de calcul.", run)
        )
        row = QHBoxLayout()
        for name in MethodRegistry.names():
            box = QCheckBox(name)
            box.setChecked(True)
            self.checks[name] = box
            row.addWidget(box)
        row.addStretch(1)
        self.layout_.addLayout(row)

        top = QSplitter(Qt.Orientation.Horizontal)
        self.ranks = QTableWidget()
        self.ranks.verticalHeader().setVisible(False)
        self.ranks.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        top.addWidget(self.ranks)
        self.chart = BarChart()
        top.addWidget(self.chart)
        top.setSizes([560, 520])
        self.layout_.addWidget(top, 2)

        steps_row = QHBoxLayout()
        steps_row.addWidget(section_title("Étapes de calcul"))
        self.step_choice = QComboBox()
        steps_row.addWidget(self.step_choice, 1)
        self.layout_.addLayout(steps_row)
        self.steps = QTableWidget()
        self.steps.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.steps.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.layout_.addWidget(self.steps, 2)

        run.clicked.connect(self.run)
        controller.results_changed.connect(self.show_results)
        self.step_choice.currentIndexChanged.connect(self._show_step)
        self.show_results([])

    def run(self) -> None:
        names = [n for n, box in self.checks.items() if box.isChecked()]
        if not names:
            return
        try:
            self.controller.run_methods(names)
        except ValueError as error:
            hint = "Voir l'onglet Matrice, panneau Problèmes."
            QMessageBox.warning(self, "DeciCore", f"{error}\n{hint}")
            return
        if self.controller.method_errors:
            lines = "\n".join(f"• {m} : {e}" for m, e in self.controller.method_errors.items())
            QMessageBox.warning(
                self,
                "DeciCore",
                f"Méthode(s) non calculée(s), les autres sont affichées :\n{lines}",
            )

    def show_results(self, results: list[MethodResult]) -> None:
        p = self.controller.problem
        names = {a.id: a.name for a in p.alternatives}
        headers = ["Alternative", *(r.method for r in results)]
        if results:
            headers.append("Rang moyen")
        self.ranks.clear()
        self.ranks.setColumnCount(len(headers))
        self.ranks.setHorizontalHeaderLabels(headers)
        header = self.ranks.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        mean_rank = {
            a.id: float(np.mean([r.rank_of(a.id) for r in results])) for a in p.alternatives
        } if results else {}  # fmt: skip
        ordered = sorted(p.alternatives, key=lambda a: mean_rank[a.id]) if results else []
        self.ranks.setRowCount(len(ordered))
        for i, alt in enumerate(ordered):
            self.ranks.setItem(i, 0, QTableWidgetItem(alt.name))
            for j, result in enumerate(results, 1):
                rank = result.rank_of(alt.id)
                item = QTableWidgetItem(str(rank))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                paint_rank(item, rank)
                self.ranks.setItem(i, j, item)
            mean_item = QTableWidgetItem(fr_number(mean_rank[alt.id], 2))
            mean_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.ranks.setItem(i, len(headers) - 1, mean_item)
        self.chart.show_result(results[-1] if results else None, names)
        self.step_choice.blockSignals(True)
        self.step_choice.clear()
        for result in results:
            for key in result.steps:
                self.step_choice.addItem(f"{result.method} · {key}", (result, key))
        self.step_choice.blockSignals(False)
        self._show_step()

    def _show_step(self) -> None:
        data = self.step_choice.currentData()
        self.steps.clear()
        if not data:
            self.steps.setRowCount(0)
            self.steps.setColumnCount(0)
            return
        result, key = data
        rows, cols, values = step_table(result.steps[key], key, self.controller.problem)
        self.steps.setRowCount(len(rows))
        self.steps.setColumnCount(len(cols))
        self.steps.setVerticalHeaderLabels(rows)
        self.steps.setHorizontalHeaderLabels(cols)
        for i in range(len(rows)):
            for j in range(len(cols)):
                item = QTableWidgetItem(fr_number(values[i, j]))
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.steps.setItem(i, j, item)


__all__ = [
    "AlternativesPage",
    "CriteriaPage",
    "MatrixPage",
    "ProblemPage",
    "ResultsPage",
]
