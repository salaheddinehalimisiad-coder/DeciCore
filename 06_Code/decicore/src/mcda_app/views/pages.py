"""Core workflow and results screens: Problem, Alternatives, Criteria, Matrix, Results."""

from __future__ import annotations

from typing import Any

import numpy as np
from PySide6.QtCore import QDate, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QKeyEvent, QKeySequence, QPainter, QPen
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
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
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QRadioButton,
    QSplitter,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme
from mcda_app.charts import RadarChart
from mcda_app.controllers.project import ProjectController
from mcda_app.icons import icon
from mcda_app.views.common import (
    CollapsibleSection,
    Page,
    SummaryStrip,
    page_header,
    paint_rank,
    section_title,
    status_badge,
    style_badge,
)
from mcda_app.views.models import AlternativesModel, CriteriaModel, MatrixModel
from mcda_core.formatting import fr_number, parse_number
from mcda_core.methods import MethodRegistry, MethodResult
from mcda_core.methods.ahp import priorities
from mcda_core.model import Criterion, Direction, Problem, ProblemKind
from mcda_core.normalization import min_max
from mcda_core.validation import Level, ValidationReport


def _table(model: object, view_cls: type[QTableView] = QTableView) -> QTableView:
    view = view_cls()
    view.setModel(model)  # type: ignore[arg-type]
    view.setAlternatingRowColors(True)
    view.verticalHeader().setDefaultSectionSize(30)
    view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    view.setEditTriggers(
        QAbstractItemView.EditTrigger.DoubleClicked
        | QAbstractItemView.EditTrigger.EditKeyPressed
        | QAbstractItemView.EditTrigger.AnyKeyPressed
    )
    return view


def _confirm(parent: QWidget, text: str) -> bool:
    answer = QMessageBox.question(parent, "DeciCore", text)
    return answer == QMessageBox.StandardButton.Yes


# ---------------------------------------------------------------- 02 · Problème
class ProblemPage(Page):
    def __init__(self, controller: ProjectController) -> None:  # noqa: PLR0915
        super().__init__()
        self.controller = controller
        self.status_pill = status_badge("Brouillon", "neutral")
        self.layout_.addWidget(
            page_header(
                "Définition du problème",
                "Paramètres généraux et cadre décisionnel du projet.",
                self.status_pill,
            )
        )

        form = QFormLayout()
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)
        self.name = QLineEdit()
        self.name.setPlaceholderText("Nom du projet d'aide à la décision")
        self.decision_maker = QLineEdit()
        self.decision_maker.setPlaceholderText("Nom du décideur ou de l'équipe")
        self.date = QDateEdit()
        self.date.setCalendarPopup(True)
        self.date.setDisplayFormat("dd/MM/yyyy")
        self.description = QPlainTextEdit()
        self.description.setFixedHeight(74)
        self.description.setPlaceholderText("Objectif décisionnel, périmètre ou source (optionnel)")

        kinds_row = QHBoxLayout()
        kinds_row.setSpacing(18)
        self.kind_buttons: dict[ProblemKind, QRadioButton] = {}
        for kind, label, detail in (
            (
                ProblemKind.MULTICRITERIA,
                "Multicritère",
                "Classer des alternatives selon plusieurs critères pondérés "
                "(SAW, TOPSIS, AHP, ELECTRE II, PROMETHEE II).",
            ),
            (
                ProblemKind.UNCERTAINTY,
                "Incertitude",
                "Matrice des gains sans probabilités (Wald, Maximax, Laplace, Hurwicz, Savage).",
            ),
            (
                ProblemKind.RISK,
                "Risque (arbre)",
                "Probabilités connues : espérance mathématique et arbre de décision.",
            ),
        ):
            button = QRadioButton(label)
            button.setToolTip(detail)
            self.kind_buttons[kind] = button
            kinds_row.addWidget(button)
        kinds_row.addStretch(1)

        form.addRow("Nom du projet *", self.name)
        form.addRow("Cadre décisionnel *", kinds_row)
        form.addRow("Décideur", self.decision_maker)
        form.addRow("Date", self.date)
        form.addRow("Objectif / notes", self.description)

        wrapper = QWidget()
        wrapper.setLayout(form)
        wrapper.setMaximumWidth(860)
        self.layout_.addWidget(wrapper)

        self.layout_.addWidget(section_title("État du projet"))
        self.strip = SummaryStrip()
        self.layout_.addWidget(self.strip)

        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        self.summary.setObjectName("sub")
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
        controller.results_changed.connect(lambda _r: self._summary())
        controller.params_changed.connect(self._summary)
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
        c, p = self.controller, self.controller.problem
        filled = sum(p.filled_count(row) for row in range(len(p.alternatives)))
        total = len(p.alternatives) * len(p.criteria)
        missing = c.report.by_code("V-03")
        errors = sum(1 for i in c.report.issues if i.level == Level.BLOCKING)

        if len(p.alternatives) < 2 and len(p.criteria) < 2:
            style_badge(self.status_pill, "Brouillon", "neutral")
        elif errors > 0:
            style_badge(self.status_pill, f"Données invalides ({errors})", "error")
        elif c.results:
            style_badge(self.status_pill, "Analyse terminée", "ok")
        else:
            style_badge(self.status_pill, "Prêt pour l'analyse", "info")

        weighting = "AHP" if c.ahp_pairwise is not None else "Directe"
        if c.ahp_pairwise is not None:
            cr = priorities(c.ahp_pairwise, c.ahp_method)[3]
            w_detail = f"AHP (CR {fr_number(cr, 3)})"
        else:
            w_detail = f"{weighting} (Σ {fr_number(p.weights.sum(), 2)})"

        last_val = (
            f"{c.last_run:%d/%m/%Y %H:%M} ({len(c.results)})"
            if c.results and c.last_run
            else "Non exécutée"
        )
        self.strip.set_metrics(
            [
                ("Alternatives", str(len(p.alternatives)), theme.TEXT),
                ("Critères", str(len(p.criteria)), theme.TEXT),
                (
                    "Matrice",
                    f"{filled} / {total}",
                    theme.ERROR if missing else theme.OK,
                ),
                ("Pondération", w_detail, theme.TEXT),
                ("Dernier calcul", last_val, theme.MUTED),
            ]
        )
        if missing:
            self.summary.setText(
                f"Valeurs manquantes : {'; '.join(i.message for i in missing[:3])}"
            )
        else:
            self.summary.setText("")


# ---------------------------------------------------------------- 03 · Alternatives
class AlternativesPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        add = QPushButton(icon("plus", "#ffffff"), "Ajouter")
        add.setObjectName("primary")
        dup = QPushButton(icon("copy"), "Dupliquer")
        remove = QPushButton(icon("trash"), "Supprimer")
        self.layout_.addWidget(
            page_header(
                "Alternatives",
                "Options évaluées. Double-cliquez sur une cellule pour renommer ou décrire.",
                remove,
                dup,
                add,
            )
        )
        self.view = _table(AlternativesModel(controller))
        self.view.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.view.setColumnWidth(1, 220)
        self.layout_.addWidget(self.view)
        add.clicked.connect(controller.new_alternative)
        dup.clicked.connect(self._duplicate)
        remove.clicked.connect(self._remove)

    def _duplicate(self) -> None:
        rows = sorted({i.row() for i in self.view.selectionModel().selectedRows()})
        if not rows:
            return
        src = self.controller.problem.alternatives[rows[0]]
        new_id = self.controller.new_alternative()
        if new_id is None:
            return
        self.controller.rename_alternative(
            new_id, name=f"{src.name} (copie)", description=src.description
        )
        for c in self.controller.problem.criteria:
            val = self.controller.problem.get_value(src.id, c.id)
            if not np.isnan(val):
                self.controller.set_value(new_id, c.id, float(val))

    def _remove(self) -> None:
        rows = {i.row() for i in self.view.selectionModel().selectedRows()}
        if not rows:
            return
        codes = [self.controller.problem.alternatives[r].id for r in sorted(rows)]
        if _confirm(self, f"Supprimer {len(codes)} alternative(s) et leurs valeurs ?"):
            for code in codes:
                self.controller.remove_alternative(code)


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
                "Critères d'évaluation, sens de préférence, unités et poids.",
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
        form.setContentsMargins(0, 8, 0, 0)
        self.direction = QComboBox()
        self.direction.addItems(["↑ Maximiser (bénéfice)", "↓ Minimiser (coût)"])
        self.scale = QLineEdit()
        self.scale.setPlaceholderText("Ex. Faible=2; Moyen=3; Bon=4 (laisser vide si quantitatif)")
        self.weight_sum = QLabel()
        form.addRow(section_title("Critère sélectionné"))
        form.addRow("Sens de préférence", self.direction)
        form.addRow("Échelle qualitative", self.scale)
        form.addRow("Somme des poids", self.weight_sum)
        splitter.addWidget(editor)
        splitter.setSizes([380, 140])
        self.layout_.addWidget(splitter)

        add.clicked.connect(controller.new_criterion)
        remove.clicked.connect(self._remove)
        normalize.clicked.connect(controller.normalize_weights)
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
    Level.INFO: ("info", theme.INFO),
}


class MatrixTableView(QTableView):
    """QTableView with clipboard copy/paste, Delete-to-clear, and context menu."""

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._context_menu)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        if event.matches(QKeySequence.StandardKey.Copy):
            self.copy_selection()
            return
        if event.matches(QKeySequence.StandardKey.Paste):
            self.paste_at_cursor()
            return
        if (
            event.key() in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace)
            and self.state() != QAbstractItemView.State.EditingState
        ):
            self.clear_selection()
            return
        super().keyPressEvent(event)

    def copy_selection(self) -> None:
        indexes = self.selectedIndexes()
        if not indexes:
            return
        rows = sorted({i.row() for i in indexes})
        cols = sorted({i.column() for i in indexes})
        model = self.model()
        lines = []
        for r in rows:
            vals = []
            for c in cols:
                idx = model.index(r, c)
                vals.append(str(model.data(idx, Qt.ItemDataRole.EditRole) or ""))
            lines.append("\t".join(vals))
        QApplication.clipboard().setText("\n".join(lines))

    def paste_at_cursor(self) -> None:
        text = QApplication.clipboard().text()
        if not text:
            return
        start = self.currentIndex()
        if not start.isValid():
            return
        model = self.model()
        for dr, line in enumerate(text.splitlines()):
            r = start.row() + dr
            if r >= model.rowCount():
                break
            for dc, cell_text in enumerate(line.split("\t")):
                c = start.column() + dc
                if c >= model.columnCount():
                    break
                model.setData(model.index(r, c), cell_text, Qt.ItemDataRole.EditRole)

    def clear_selection(self) -> None:
        model = self.model()
        for idx in self.selectedIndexes():
            model.setData(idx, "", Qt.ItemDataRole.EditRole)

    def _context_menu(self, pos: Any) -> None:
        menu = QMenu(self)
        menu.addAction("Copier (Ctrl+C)", self.copy_selection)
        menu.addAction("Coller (Ctrl+V)", self.paste_at_cursor)
        menu.addAction("Effacer la sélection (Suppr)", self.clear_selection)
        menu.exec(self.viewport().mapToGlobal(pos))


class MatrixPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        validate_btn = QPushButton(icon("check"), "Vérifier")
        validate_btn.clicked.connect(controller.validate)
        self.layout_.addWidget(
            page_header(
                "Matrice de décision",
                "Saisie directe, copier-coller (Ctrl+C / Ctrl+V) et validation en temps réel.",
                validate_btn,
            )
        )
        self.strip = SummaryStrip()
        self.layout_.addWidget(self.strip)

        splitter = QSplitter(Qt.Orientation.Vertical)
        self.model = MatrixModel(controller)
        self.view = MatrixTableView(controller)
        self.view.setModel(self.model)
        self.view.setAlternatingRowColors(True)
        self.view.verticalHeader().setDefaultSectionSize(32)
        self.view.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectItems)
        self.view.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
            | QAbstractItemView.EditTrigger.AnyKeyPressed
        )
        self.view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.view.horizontalHeader().setMinimumHeight(48)
        splitter.addWidget(self.view)

        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 8, 0, 0)
        lay.setSpacing(6)
        self.count = QLabel()
        lay.addWidget(self.count)
        self.problems = QListWidget()
        self.problems.setObjectName("problems")
        lay.addWidget(self.problems)
        splitter.addWidget(box)
        splitter.setSizes([460, 150])
        self.layout_.addWidget(splitter, 1)

        controller.validation_changed.connect(self.show_report)
        controller.problem_changed.connect(lambda: self.show_report(controller.report))
        self.problems.itemClicked.connect(self._goto)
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

        p = self.controller.problem
        filled = sum(p.filled_count(r) for r in range(len(p.alternatives)))
        total = len(p.alternatives) * len(p.criteria)
        self.strip.set_metrics(
            [
                (
                    "Erreurs",
                    str(counts[Level.BLOCKING]),
                    theme.ERROR if counts[Level.BLOCKING] else theme.OK,
                ),
                (
                    "Avertissements",
                    str(counts[Level.WARNING]),
                    theme.WARNING if counts[Level.WARNING] else theme.MUTED,
                ),
                (
                    "Cellules valides",
                    f"{filled} / {total}",
                    theme.OK if filled == total and total > 0 else theme.TEXT,
                ),
            ]
        )
        self.count.setText(
            f"<b>Journal de validation</b> &nbsp; <span style='color:{theme.MUTED}'>"
            f"{counts[Level.BLOCKING]} erreur(s) · {counts[Level.WARNING]} avertissement(s) · "
            f"{counts[Level.INFO]} info(s) — cliquez sur une ligne pour atteindre la cellule</span>"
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
    """Barres horizontales des scores d'une méthode (dessin Qt natif)."""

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
        painter.setFont(QFont(theme.UI_FONT_FALLBACK, 9))
        if not self.items:
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Lancez les méthodes (F5).")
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
            color = theme.PRIMARY if i == 0 else theme.PERVENCHE if value >= 0 else theme.COPPER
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
        run = QPushButton(icon("play", "#ffffff"), "Lancer l'analyse")
        run.setObjectName("primary")
        run.setToolTip("Calcule les méthodes cochées (F5)")
        self.layout_.addWidget(
            page_header("Résultats", "Synthèse décisionnelle, classements et graphiques.", run)
        )

        # Method selection strip
        row = QHBoxLayout()
        row.setSpacing(12)
        for name in MethodRegistry.names():
            box = QCheckBox(name)
            box.setChecked(True)
            self.checks[name] = box
            row.addWidget(box)
        row.addStretch(1)
        self.layout_.addLayout(row)

        # Compact decision summary strip
        self.summary_strip = SummaryStrip()
        self.layout_.addWidget(self.summary_strip)
        self.run_info = QLabel()
        self.run_info.setObjectName("sub")
        self.layout_.addWidget(self.run_info)

        # Primary analytical view: Ranking Table + Visualizations
        top = QSplitter(Qt.Orientation.Horizontal)
        top.setChildrenCollapsible(False)
        self.ranks = QTableWidget()
        self.ranks.verticalHeader().setVisible(False)
        self.ranks.setAlternatingRowColors(True)
        self.ranks.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.ranks.setAccessibleName("Rangs par méthode")
        self.ranks.setMinimumWidth(340)
        top.addWidget(self.ranks)
        charts = self._build_charts()
        top.addWidget(charts)
        top.setStretchFactor(0, 3)
        top.setStretchFactor(1, 2)
        self.layout_.addWidget(top, 3)

        # Collapsible calculation details (hidden by default)
        self._build_steps()

        run.clicked.connect(self.run)
        self.chart_method.currentIndexChanged.connect(self._show_chart)
        controller.results_changed.connect(self.show_results)
        self.step_choice.currentIndexChanged.connect(self._show_step)
        self.show_results([])

    def _build_steps(self) -> None:
        details = QWidget()
        lay = QVBoxLayout(details)
        lay.setContentsMargins(0, 4, 0, 0)
        lay.setSpacing(8)
        steps_row = QHBoxLayout()
        steps_row.addWidget(section_title("Matrice / vecteur intermédiaire"))
        self.step_choice = QComboBox()
        steps_row.addWidget(self.step_choice, 1)
        lay.addLayout(steps_row)
        self.steps = QTableWidget()
        self.steps.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.steps.setMinimumHeight(170)
        steps_header = self.steps.horizontalHeader()
        steps_header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        steps_header.setStretchLastSection(True)
        lay.addWidget(self.steps)
        lay.addWidget(section_title("Journal d'exécution"))
        self.console = QPlainTextEdit()
        self.console.setReadOnly(True)
        self.console.setObjectName("console")
        self.console.setMaximumHeight(120)
        self.console.setAccessibleName("Journal du dernier calcul")
        lay.addWidget(self.console)
        self.details_section = CollapsibleSection("Détails de calcul", details, expanded=False)
        self.layout_.addWidget(self.details_section)

    def _build_charts(self) -> QTabWidget:
        charts = QTabWidget()
        charts.setMinimumWidth(320)
        scores = QWidget()
        scores_layout = QVBoxLayout(scores)
        scores_layout.setContentsMargins(8, 8, 8, 8)
        chooser = QHBoxLayout()
        chooser.addWidget(QLabel("Méthode"))
        self.chart_method = QComboBox()
        self.chart_method.setAccessibleName("Méthode affichée dans le graphique des scores")
        chooser.addWidget(self.chart_method, 1)
        scores_layout.addLayout(chooser)
        self.chart = BarChart()
        scores_layout.addWidget(self.chart, 1)
        charts.addTab(scores, "Scores")
        self.radar = RadarChart()
        charts.addTab(self.radar, "Profils (radar)")
        return charts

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
        headers = ["Alternative", *(r.method for r in results)]
        if results:
            headers.append("Rang moyen")
        self.ranks.clear()
        self.ranks.setColumnCount(len(headers))
        self.ranks.setHorizontalHeaderLabels(
            [h.replace(" ", "\n", 1) if len(h) > 8 else h for h in headers]  # noqa: PLR2004
        )
        header = self.ranks.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        header.setMinimumSectionSize(56)
        mean_rank = (
            {a.id: float(np.mean([r.rank_of(a.id) for r in results])) for a in p.alternatives}
            if results
            else {}
        )
        ordered = sorted(p.alternatives, key=lambda a: mean_rank[a.id]) if results else []
        self.ranks.setRowCount(len(ordered))
        for i, alt in enumerate(ordered):
            name_item = QTableWidgetItem(alt.name)
            if i == 0:
                font = name_item.font()
                font.setBold(True)
                name_item.setFont(font)
            self.ranks.setItem(i, 0, name_item)
            for j, result in enumerate(results, 1):
                rank = result.rank_of(alt.id)
                item = QTableWidgetItem(str(rank))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                paint_rank(item, rank)
                self.ranks.setItem(i, j, item)
            mean_item = QTableWidgetItem(fr_number(mean_rank[alt.id], 2))
            mean_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.ranks.setItem(i, len(headers) - 1, mean_item)

        self._update_summary_strip(results, ordered)
        self.chart_method.blockSignals(True)
        current = self.chart_method.currentText()
        self.chart_method.clear()
        self.chart_method.addItems([r.method for r in results])
        if current in [r.method for r in results]:
            self.chart_method.setCurrentText(current)
        self.chart_method.blockSignals(False)
        self._show_chart()
        self._show_radar(results)
        self._show_run_info(results)
        self.step_choice.blockSignals(True)
        self.step_choice.clear()
        for result in results:
            for key in result.steps:
                self.step_choice.addItem(f"{result.method} · {key}", (result, key))
        self.step_choice.blockSignals(False)
        self._show_step()

    def _update_summary_strip(self, results: list[MethodResult], ordered: list[Any]) -> None:
        c = self.controller
        if not results or not ordered:
            self.summary_strip.set_metrics(
                [
                    ("Meilleure alternative", "—", theme.MUTED),
                    ("Méthodes exécutées", "0", theme.MUTED),
                    ("Accord (Kendall W)", "—", theme.MUTED),
                    ("Validité", "En attente de calcul", theme.MUTED),
                ]
            )
            return
        best = ordered[0].name
        cons = c.consensus
        kendall_txt = "—"
        if cons is not None and len(cons.methods) >= 2:
            off = ~np.eye(len(cons.methods), dtype=bool)
            kendall_txt = f"τ = {fr_number(float(cons.agreement[off].mean()), 2)}"
        validity = "Valide" if not c.report.is_blocking else "Invalide"
        val_color = theme.OK if not c.report.is_blocking else theme.ERROR
        self.summary_strip.set_metrics(
            [
                ("Meilleure alternative", best, theme.PRIMARY),
                ("Méthodes exécutées", str(len(results)), theme.TEXT),
                ("Accord moyen", kendall_txt, theme.TEXT),
                ("Données", validity, val_color),
            ]
        )

    def _show_chart(self) -> None:
        results = self.controller.results
        names = {a.id: a.name for a in self.controller.problem.alternatives}
        chosen = next((r for r in results if r.method == self.chart_method.currentText()), None)
        self.chart.show_result(chosen, names)

    def _show_run_info(self, results: list[MethodResult]) -> None:
        c = self.controller
        if not results or c.last_run is None:
            self.run_info.setText(
                "Aucun résultat actif : cochez les méthodes puis « Lancer l'analyse » (F5)."
            )
            self.console.setPlainText("")
            return
        weights = "poids AHP" if c.ahp_pairwise is not None else "poids saisis"
        self.run_info.setText(
            f"Calcul du {c.last_run:%d/%m/%Y à %H:%M} · {len(results)} méthode(s) · {weights} · "
            f"normalisation {c.normalization}"
        )
        colors = {"ok": theme.OK, "error": theme.ERROR, "info": theme.WARNING}
        lines = [
            f"<span style='color:{colors.get(level, theme.TEXT)}'>[{stamp}] {text}</span>"
            for stamp, level, text in c.run_log
        ]
        self.console.clear()
        self.console.appendHtml("<br>".join(line.replace(" ", "&nbsp;") for line in lines))

    def _show_radar(self, results: list[MethodResult]) -> None:
        p = self.controller.problem
        matrix = p.matrix
        if not results or np.isnan(matrix).any():
            self.radar.show_profiles([], [], None, [])
            return
        mean = [np.mean([r.rank_of(a) for r in results]) for a in p.alternative_ids]
        order = [int(i) for i in np.argsort(mean, kind="stable")]
        self.radar.show_profiles(
            [c.name for c in p.criteria],
            [a.name for a in p.alternatives],
            min_max(matrix, p.directions),
            order,
        )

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
