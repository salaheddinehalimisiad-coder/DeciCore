"""Écrans du sprint 3 : Pondération AHP, Paramètres, Comparaison et Sensibilité."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme
from mcda_app.charts import RankHeatmap
from mcda_app.controllers.project import ProjectController
from mcda_app.views.common import (
    Page,
    cell,
    item_at,
    page_header,
    paint_rank,
    read_only_table,
    section_title,
)
from mcda_app.workers import run_in_background
from mcda_core.formatting import fr_number
from mcda_core.methods import MethodRegistry
from mcda_core.methods.ahp import CR_LIMIT, PRIORITY_METHODS, check_pairwise, priorities
from mcda_core.methods.electre import DEFAULTS as ELECTRE_DEFAULTS
from mcda_core.methods.promethee import FUNCTION_NAMES
from mcda_core.normalization import NORMALIZERS
from mcda_core.sensitivity import CriticalWeight, RobustnessResult, SweepResult, monte_carlo


def parse_saaty(text: str) -> float:
    """Accepte « 3 », « 1/3 », « 0,5 ». Échelle de Saaty : valeurs entre 1/9 et 9."""
    parts = text.strip().replace(",", ".").split("/")
    if len(parts) > 2:
        raise ValueError("Format attendu : 3, 1/3 ou 0,5")
    value = float(parts[0]) / (float(parts[1]) if len(parts) == 2 else 1.0)
    if not 1 / 9 - 1e-9 <= value <= 9 + 1e-9:
        raise ValueError("Échelle de Saaty : entre 1/9 et 9")
    return value


def saaty_text(value: float) -> str:
    if value >= 1:
        return fr_number(value, 2)
    return f"1/{fr_number(1 / value, 2)}"


# ---------------------------------------------------------------- 06 · Pondération
class WeightingPage(Page):
    """Comparaisons par paires des critères (Saaty) avec contrôle de cohérence en direct."""

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self._loading = False
        apply = QPushButton("Appliquer les poids AHP")
        apply.setObjectName("primary")
        from_weights = QPushButton("Partir des poids actuels")
        manual = QPushButton("Revenir aux poids saisis")
        entropy = QPushButton("Poids par entropie")
        entropy.setToolTip(
            "Poids objectifs de Shannon : plus un critère disperse les alternatives, plus il pèse."
        )
        self.layout_.addWidget(
            page_header(
                "Pondération",
                "Comparez les critères deux à deux sur l'échelle de Saaty (1 = égal, 9 = extrême, "
                "1/3 = l'inverse). Saisissez au-dessus de la diagonale, la réciproque se remplit. "
                "Ou calculez des poids objectifs par l'entropie de la matrice de décision.",
                manual,
                entropy,
                from_weights,
                apply,
            )
        )
        self.table = QTableWidget()
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.layout_.addWidget(self.table, 3)
        self.layout_.addWidget(section_title("Résultat"))
        self.summary = QLabel()
        self.summary.setTextFormat(Qt.TextFormat.RichText)
        self.layout_.addWidget(self.summary, 1)
        self.status = QLabel()
        self.layout_.addWidget(self.status)

        self.table.itemChanged.connect(self._edited)
        apply.clicked.connect(self._apply)
        from_weights.clicked.connect(self._from_weights)
        manual.clicked.connect(self._manual)
        entropy.clicked.connect(self.apply_entropy)
        controller.structure_changed.connect(self.load)
        controller.params_changed.connect(self._status)
        controller.params_changed.connect(self._sync)
        self.load()

    def _sync(self) -> None:
        """Recharge la matrice quand elle vient d'ailleurs (jeu d'exemple, autre méthode)."""
        current = self.controller.ahp_pairwise
        try:
            shown = self.matrix()
        except (ValueError, ZeroDivisionError):
            shown = None
        if current is not None and (shown is None or shown.shape != current.shape
                                    or not np.allclose(shown, current, rtol=1e-2)):  # fmt: skip
            self.load()
        else:
            self._evaluate()

    def load(self) -> None:
        criteria = self.controller.problem.criteria
        n = len(criteria)
        matrix = (
            self.controller.ahp_pairwise
            if self.controller.ahp_pairwise is not None
            else np.ones((n, n))
        )
        self._fill(matrix)

    def _fill(self, matrix: np.ndarray) -> None:
        criteria = self.controller.problem.criteria
        names = [c.name for c in criteria]
        self._loading = True
        self.table.clear()
        self.table.setRowCount(len(names))
        self.table.setColumnCount(len(names))
        self.table.setHorizontalHeaderLabels(names)
        self.table.setVerticalHeaderLabels(names)
        for i in range(len(names)):
            for j in range(len(names)):
                item = QTableWidgetItem(saaty_text(float(matrix[i, j])))
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if j <= i:
                    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                    item.setBackground(QColor(theme.PANEL))
                    item.setForeground(QColor(theme.MUTED))
                self.table.setItem(i, j, item)
        self._loading = False
        self._evaluate()
        self._status()

    def matrix(self) -> np.ndarray:
        n = self.table.rowCount()
        out = np.ones((n, n))
        for i in range(n):
            for j in range(i + 1, n):
                out[i, j] = parse_saaty(item_at(self.table, i, j).text())
                out[j, i] = 1 / out[i, j]
        return out

    def _edited(self, item: QTableWidgetItem) -> None:
        if self._loading:
            return
        i, j = item.row(), item.column()
        self._loading = True
        try:
            value = parse_saaty(item.text())
            item.setText(saaty_text(value))
            item.setBackground(QColor("#ffffff"))
            item.setToolTip("")
            item_at(self.table, j, i).setText(saaty_text(1 / value))
        except (ValueError, ZeroDivisionError) as error:
            item.setBackground(QColor("#fdecea"))
            item.setToolTip(str(error))
        self._loading = False
        self._evaluate()

    def _evaluate(self) -> None:
        n = self.table.rowCount()
        if n < 2:
            self.summary.setText("Il faut au moins deux critères.")
            return
        try:
            weights, lam, ci, cr = priorities(self.matrix(), self.controller.ahp_method)
        except (ValueError, ZeroDivisionError):
            self.summary.setText(f"<span style='color:{theme.ERROR}'>Valeur invalide.</span>")
            return
        ok = cr <= CR_LIMIT
        verdict = "cohérent" if ok else "incohérent : revoyez les jugements"
        rows = "".join(
            f"<tr><td>{c.name}</td><td align='right'><b>{fr_number(w)}</b></td>"
            f"<td><span style='background:{theme.MARINE}'>{'&nbsp;' * int(w * 60)}</span></td></tr>"
            for c, w in zip(self.controller.problem.criteria, weights, strict=True)
        )
        color = theme.OK if ok else theme.ERROR
        self.summary.setText(
            f"<table cellpadding='3'>{rows}</table><p>λmax = {fr_number(lam)} · "
            f"CI = {fr_number(ci)} · <b style='color:{color}'>CR = "
            f"{fr_number(cr * 100, 2)} % ({verdict}, seuil 10 %)</b></p>"
        )

    def _apply(self) -> None:
        try:
            matrix = self.matrix()
            check_pairwise(matrix)
            _lam, cr = self.controller.set_ahp_pairwise(matrix) or (0.0, 0.0)
        except (ValueError, ZeroDivisionError) as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        if cr > CR_LIMIT:
            QMessageBox.warning(
                self,
                "DeciCore",
                f"Poids appliqués, mais CR = {fr_number(cr * 100, 1)} % > 10 % : "
                "les jugements sont incohérents (règle de Saaty).",
            )

    def _from_weights(self) -> None:
        w = np.maximum(self.controller.problem.weights, 1e-6)
        self._fill(np.clip(w[:, None] / w[None, :], 1 / 9, 9))

    def apply_entropy(self) -> None:
        """Remplace les poids par ceux de l'entropie et affiche les étapes du calcul."""
        try:
            result = self.controller.apply_entropy_weights()
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", f"Entropie impossible : {error}")
            return
        rows = "".join(
            f"<tr><td>{c.name}</td><td align='right'>{fr_number(e, 4)}</td>"
            f"<td align='right'>{fr_number(d, 4)}</td><td align='right'><b>{fr_number(w, 4)}</b>"
            "</td></tr>"
            for c, e, d, w in zip(self.controller.problem.criteria, result.entropy,
                                  result.diversity, result.weights, strict=True)
        )  # fmt: skip
        self.summary.setText(
            "<b>Poids par entropie appliqués.</b> e<sub>j</sub> : entropie ; "
            "d<sub>j</sub> = 1 − e<sub>j</sub> : diversité ; w<sub>j</sub> = d<sub>j</sub> / Σd."
            "<table cellspacing='0' cellpadding='3'><tr><th align='left'>Critère</th>"
            f"<th>e<sub>j</sub></th><th>d<sub>j</sub></th><th>Poids</th></tr>{rows}</table>"
        )

    def _manual(self) -> None:
        self.controller.set_ahp_pairwise(None)

    def _status(self) -> None:
        used = self.controller.ahp_pairwise is not None
        self.status.setText(
            "Poids en vigueur : issus de cette matrice AHP."
            if used
            else "Poids en vigueur : saisis dans l'onglet Critères."
        )


# ---------------------------------------------------------------- Paramètres des méthodes
class ParametersPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(
            page_header(
                "Paramètres des méthodes",
                "Réglages propres à chaque méthode. Toute modification invalide les résultats.",
            )
        )
        grid = QHBoxLayout()
        grid.addLayout(self._build_saw_electre(), 1)
        grid.addLayout(self._build_promethee(), 2)
        self.layout_.addLayout(grid)
        self.normalization.currentTextChanged.connect(self._normalization)
        self.ahp_method.currentTextChanged.connect(self._ahp_method)
        controller.structure_changed.connect(self.load)
        controller.params_changed.connect(self._sync_combos)
        self.load()

    def _sync_combos(self) -> None:
        for combo, value in ((self.normalization, self.controller.normalization),
                             (self.ahp_method, self.controller.ahp_method)):  # fmt: skip
            if combo.currentText() != value:
                combo.blockSignals(True)
                combo.setCurrentText(value)
                combo.blockSignals(False)
        for key, spin in self.spins.items():
            if abs(spin.value() - self.controller.electre_params[key]) > 1e-9:
                spin.setValue(self.controller.electre_params[key])

    def _ahp_method(self, method: str) -> None:
        try:
            self.controller.set_ahp_method(method)
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))

    def _build_saw_electre(self) -> QVBoxLayout:
        c = self.controller
        left = QVBoxLayout()
        left.addWidget(section_title("SAW"))
        form = QFormLayout()
        self.normalization = QComboBox()
        self.normalization.addItems(list(NORMALIZERS))
        form.addRow("Normalisation", self.normalization)
        left.addLayout(form)
        left.addWidget(section_title("AHP"))
        aform = QFormLayout()
        self.ahp_method = QComboBox()
        for method, text in PRIORITY_METHODS.items():
            self.ahp_method.addItem(method, method)
            self.ahp_method.setItemData(self.ahp_method.count() - 1, text,
                                       Qt.ItemDataRole.ToolTipRole)  # fmt: skip
        aform.addRow("Calcul des priorités", self.ahp_method)
        left.addLayout(aform)
        left.addWidget(section_title("ELECTRE II"))
        eform = QFormLayout()
        self.spins: dict[str, QDoubleSpinBox] = {}
        labels = {
            "c_minus": "Concordance c⁻ (faible)",
            "c_zero": "Concordance c⁰",
            "c_plus": "Concordance c⁺ (forte)",
            "d_loose": "Discordance large",
            "d_strict": "Discordance stricte",
        }
        for key, label in labels.items():
            spin = QDoubleSpinBox()
            spin.setRange(0.0, 1.0)
            spin.setSingleStep(0.05)
            spin.setDecimals(2)
            spin.setValue(c.electre_params[key])
            spin.editingFinished.connect(lambda k=key: self._electre(k))
            self.spins[key] = spin
            eform.addRow(label, spin)
        left.addLayout(eform)
        reset = QPushButton("Valeurs par défaut")
        reset.clicked.connect(self._electre_defaults)
        left.addWidget(reset, alignment=Qt.AlignmentFlag.AlignLeft)
        self.electre_error = QLabel()
        self.electre_error.setStyleSheet(f"color: {theme.ERROR}")
        left.addWidget(self.electre_error)
        left.addStretch(1)
        return left

    def _build_promethee(self) -> QVBoxLayout:
        right = QVBoxLayout()
        right.addWidget(section_title("PROMETHEE II · fonction de préférence par critère"))
        self.promethee = QTableWidget()
        self.promethee.setColumnCount(5)
        self.promethee.setHorizontalHeaderLabels(["Critère", "Fonction", "q", "p", "s"])
        self.promethee.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.promethee.setColumnWidth(1, 200)
        for col in (2, 3, 4):
            self.promethee.setColumnWidth(col, 110)
        self.promethee.verticalHeader().setVisible(False)
        self.promethee.verticalHeader().setDefaultSectionSize(34)
        right.addWidget(self.promethee)
        hint = QLabel(
            "q : seuil d'indifférence, p : seuil de préférence stricte, s : écart gaussien ; "
            "dans l'unité du critère."
        )
        hint.setObjectName("sub")
        hint.setWordWrap(True)
        right.addWidget(hint)
        return right

    def load(self) -> None:
        self._sync_combos()
        criteria = self.controller.problem.criteria
        self.promethee.setRowCount(len(criteria))
        for row, criterion in enumerate(criteria):
            self.promethee.setItem(row, 0, cell(criterion.name, Qt.AlignmentFlag.AlignLeft))
            combo = QComboBox()
            for kind, name in FUNCTION_NAMES.items():
                combo.addItem(f"{kind} · {name}", kind)
            combo.setCurrentIndex(criterion.preference_type - 1)
            combo.currentIndexChanged.connect(
                lambda i, code=criterion.id: self.controller.update_criterion(
                    code, preference_type=i + 1
                )
            )
            self.promethee.setCellWidget(row, 1, combo)
            for col, key in ((2, "q"), (3, "p"), (4, "s")):
                spin = QDoubleSpinBox()
                spin.setRange(0.0, 1e9)
                spin.setDecimals(3)
                spin.setValue(getattr(criterion, key))
                spin.editingFinished.connect(
                    lambda code=criterion.id, k=key, sp=spin: self.controller.update_criterion(
                        code, **{k: sp.value()}
                    )
                )
                self.promethee.setCellWidget(row, col, spin)

    def _normalization(self, scheme: str) -> None:
        self.controller.set_normalization(scheme)

    def _electre(self, key: str) -> None:
        try:
            self.controller.set_electre_params(**{key: self.spins[key].value()})
            self.electre_error.setText("")
        except ValueError as error:
            self.electre_error.setText(str(error))
            self.spins[key].setValue(self.controller.electre_params[key])

    def _electre_defaults(self) -> None:
        self.controller.set_electre_params(**ELECTRE_DEFAULTS)
        for key, spin in self.spins.items():
            spin.setValue(ELECTRE_DEFAULTS[key])
        self.electre_error.setText("")


# ---------------------------------------------------------------- 08 · Comparaison
class ComparisonPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(
            page_header(
                "Comparaison des méthodes",
                "Agrégation des classements : rang moyen, puis Borda, puis Copeland (vote "
                "majoritaire) pour départager ; « 1ers rangs » : vote du premier rang. τ de "
                "Kendall et ρ de Spearman : accord entre deux méthodes (1 = identiques).",
            )
        )
        self.verdict = QLabel("Lancez au moins deux méthodes dans l'onglet Résultats.")
        self.verdict.setTextFormat(Qt.TextFormat.RichText)
        self.verdict.setWordWrap(True)
        self.verdict.setObjectName("verdict")
        self.layout_.addWidget(self.verdict)
        self.table = read_only_table()
        self.table.verticalHeader().setVisible(False)
        self.table.setAccessibleName("Classement agrégé et rangs par méthode")
        self.layout_.addWidget(self.table, 2)
        self.views = QTabWidget()
        self.heatmap = RankHeatmap()
        self.views.addTab(self.heatmap, "Carte de chaleur des rangs")
        self.agreement = read_only_table()
        self.spearman = read_only_table()
        self.views.addTab(self.agreement, "Accord : τ de Kendall")
        self.views.addTab(self.spearman, "Accord : ρ de Spearman")
        for table in (self.agreement, self.spearman):
            table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
            table.horizontalHeader().setMinimumSectionSize(90)
        self.layout_.addWidget(self.views, 2)
        controller.results_changed.connect(lambda _r: self.refresh())
        self.refresh()

    def refresh(self) -> None:
        cons = self.controller.consensus
        self.table.clear()
        self.agreement.clear()
        self.spearman.clear()
        if cons is None:
            self.table.setRowCount(0)
            self.agreement.setRowCount(0)
            self.spearman.setRowCount(0)
            self.heatmap.show_ranks([], [], None)
            self.verdict.setText("Lancez au moins deux méthodes dans l'onglet Résultats.")
            return
        names = {a.id: a.name for a in self.controller.problem.alternatives}
        headers = ["Rang", "Alternative", *cons.methods, "Rang moyen", "Borda", "Copeland",
                   "1ers rangs"]  # fmt: skip
        self.table.setColumnCount(len(headers))
        self.table.setHorizontalHeaderLabels(headers)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setStretchLastSection(True)
        self.table.setRowCount(len(cons.alternative_ids))
        right = Qt.AlignmentFlag.AlignRight
        for row, alt in enumerate(cons.order):
            a = cons.alternative_ids.index(alt)
            final = cell(str(cons.final_ranks[a]))
            paint_rank(final, cons.final_ranks[a])
            self.table.setItem(row, 0, final)
            self.table.setItem(row, 1, cell(names[alt], Qt.AlignmentFlag.AlignLeft))
            for k in range(len(cons.methods)):
                rank = int(cons.ranks[a, k])
                item = cell(str(rank))
                paint_rank(item, rank)
                self.table.setItem(row, 2 + k, item)
            base = 2 + len(cons.methods)
            self.table.setItem(row, base, cell(fr_number(cons.mean_rank[a], 2), right))
            self.table.setItem(row, base + 1, cell(fr_number(cons.borda[a]), right))
            self.table.setItem(row, base + 2, cell(fr_number(cons.copeland[a]), right))
            self.table.setItem(row, base + 3, cell(fr_number(cons.first_votes[a]), right))

        rows = [cons.alternative_ids.index(a) for a in cons.order]
        self.heatmap.show_ranks([names[a] for a in cons.order], list(cons.methods),
                                cons.ranks[rows])  # fmt: skip
        for table, values in ((self.agreement, cons.agreement), (self.spearman, cons.spearman)):
            self._fill_agreement(table, list(cons.methods), values)
        self.verdict.setText(self._verdict(names))

    @staticmethod
    def _fill_agreement(table: QTableWidget, methods: list[str], values: np.ndarray) -> None:
        k = len(methods)
        table.setRowCount(k)
        table.setColumnCount(k)
        table.setHorizontalHeaderLabels(methods)
        table.setVerticalHeaderLabels(methods)
        for i in range(k):
            for j in range(k):
                value = float(values[i, j])
                item = cell(fr_number(value, 2))
                shade = int(255 - max(value, 0) * 120)
                item.setBackground(QColor(shade, shade, 255) if value >= 0 else QColor("#fbe3d6"))
                table.setItem(i, j, item)

    def _verdict(self, names: dict[str, str]) -> str:
        cons = self.controller.consensus
        assert cons is not None
        winners = [names[w] for w in cons.winners]
        firsts = {
            m: [names[a] for a, r in zip(cons.alternative_ids, cons.ranks[:, k], strict=True)
                if r == 1]
            for k, m in enumerate(cons.methods)
        }  # fmt: skip
        detail = " · ".join(f"{m} : {', '.join(v)}" for m, v in firsts.items())
        if cons.unanimous:
            head = f"<b>{winners[0]}</b> est premier pour toutes les méthodes."
        elif len(winners) == 1:
            agree = sum(1 for v in firsts.values() if winners[0] in v)
            head = (
                f"Recommandation : <b>{winners[0]}</b> (premier selon l'agrégation, en tête pour "
                f"{agree} méthode(s) sur {len(cons.methods)} : niveau de consensus "
                f"{fr_number(cons.consensus_level * 100, 0)} %)."
            )
        else:
            head = f"Ex aequo après agrégation : <b>{' et '.join(winners)}</b>."
        return f"{head}<br><span style='color:{theme.MUTED}'>{detail}</span>"


# ---------------------------------------------------------------- 09 · Sensibilité
class RankChart(QWidget):
    """Rang de chaque alternative en fonction du poids d'un critère."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(260)
        self.sweep: SweepResult | None = None
        self.names: list[str] = []
        self.criterion = ""

    def show_sweep(self, sweep: SweepResult | None, names: list[str], criterion: str) -> None:
        self.sweep, self.names, self.criterion = sweep, names, criterion
        self.update()

    def paintEvent(self, _event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont(theme.UI_FONT, 9))
        s = self.sweep
        if s is None:
            painter.setPen(QColor(theme.MUTED))
            message = "Choisissez une méthode et un critère, puis « Balayer le poids »."
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, message)
            return
        m = int(s.ranks.shape[1])
        left, top, right, bottom = 44.0, 14.0, 170.0, 40.0
        w, h = self.width() - left - right, self.height() - top - bottom

        def x(v: float) -> float:
            return left + v * w

        def y(rank: float) -> float:
            return top + (rank - 1) / max(m - 1, 1) * h

        low, high = s.stability
        painter.fillRect(QRectF(x(low), top, x(high) - x(low), h), QColor("#e6f2ea"))
        painter.setPen(QPen(QColor("#e4e4de")))
        for r in range(1, m + 1):
            painter.drawLine(QPointF(left, y(r)), QPointF(left + w, y(r)))
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(QRectF(0, y(r) - 8, left - 8, 16), Qt.AlignmentFlag.AlignRight, str(r))
            painter.setPen(QPen(QColor("#e4e4de")))
        for tick in np.linspace(0, 1, 6):
            painter.setPen(QColor(theme.MUTED))
            label = QRectF(x(tick) - 20, top + h + 6, 40, 16)
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, fr_number(tick, 1))
        painter.drawText(
            QRectF(left, top + h + 22, w, 16),
            Qt.AlignmentFlag.AlignCenter,
            f"Poids de « {self.criterion} »",
        )
        for a in range(m):
            color = QColor(theme.CHART_SERIES[a % len(theme.CHART_SERIES)])
            painter.setPen(QPen(color, 2.4 if self.names[a] == s.winner else 1.6))
            points = QPolygonF([QPointF(x(v), y(r)) for v, r in zip(s.values, s.ranks[:, a],
                                                                       strict=True)])  # fmt: skip
            painter.drawPolyline(points)
            painter.fillRect(QRectF(left + w + 18, top + a * 20 + 4, 12, 3), color)
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(QPointF(left + w + 36, top + a * 20 + 10), self.names[a])
        painter.setPen(QPen(QColor(theme.COPPER), 1.5, Qt.PenStyle.DashLine))
        painter.drawLine(QPointF(x(s.current_weight), top), QPointF(x(s.current_weight), top + h))


class SensitivityPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(
            page_header(
                "Sensibilité et robustesse",
                "Faites varier le poids d'un critère (les autres gardent leurs proportions), "
                "ou tirez des poids au hasard pour mesurer la stabilité du classement.",
            )
        )
        controls = QGridLayout()
        self.method = QComboBox()
        self.criterion = QComboBox()
        self.span = QComboBox()
        self.span.addItem("Toute la plage (0 à 1)", None)
        for pct in (10, 20, 30, 40, 50):
            self.span.addItem(f"± {pct} % du poids actuel", pct / 100)
        sweep = QPushButton("Balayer le poids")
        sweep.setObjectName("primary")
        controls.addWidget(QLabel("Méthode"), 0, 0)
        controls.addWidget(self.method, 0, 1)
        controls.addWidget(QLabel("Critère"), 0, 2)
        controls.addWidget(self.criterion, 0, 3)
        controls.addWidget(QLabel("Variation"), 0, 4)
        controls.addWidget(self.span, 0, 5)
        controls.addWidget(sweep, 0, 6)
        controls.setColumnStretch(1, 1)
        controls.setColumnStretch(3, 1)
        self.layout_.addLayout(controls)
        self.chart = RankChart()
        self.layout_.addWidget(self.chart, 3)
        self.sweep_text = QLabel()
        self.sweep_text.setTextFormat(Qt.TextFormat.RichText)
        self.layout_.addWidget(self.sweep_text)
        self._build_robustness()

        sweep.clicked.connect(self._sweep)
        self.run_button.clicked.connect(self._monte_carlo)
        controller.structure_changed.connect(self.load)
        controller.problem_changed.connect(self._clear)
        self.load()

    def _build_robustness(self) -> None:
        """Bloc Monte-Carlo : nombre de tirages, loi des poids, synthèse et acceptabilités."""
        self.layout_.addWidget(section_title("Robustesse : tirages aléatoires de poids"))
        mc = QHBoxLayout()
        self.samples = QSpinBox()
        self.samples.setRange(50, 20000)
        self.samples.setSingleStep(250)
        self.samples.setValue(1000)
        self.mode = QComboBox()
        self.mode.addItem("Autour des poids saisis (Dirichlet, c = 50)", 50.0)
        self.mode.addItem("Plus dispersés (Dirichlet, c = 10)", 10.0)
        self.mode.addItem("Uniformes sur tous les poids possibles", None)
        self.run_button = QPushButton("Lancer les tirages")
        mc.addWidget(QLabel("Tirages"))
        mc.addWidget(self.samples)
        mc.addWidget(self.mode, 1)
        mc.addWidget(self.run_button)
        self.layout_.addLayout(mc)
        self.robustness_text = QLabel()
        self.robustness_text.setTextFormat(Qt.TextFormat.RichText)
        self.robustness_text.setWordWrap(True)
        self.layout_.addWidget(self.robustness_text)
        self.acceptability = read_only_table()
        self.layout_.addWidget(self.acceptability, 2)

    def load(self) -> None:
        current = self.method.currentText()
        self.method.clear()
        self.method.addItems(MethodRegistry.names())
        if current:
            self.method.setCurrentText(current)
        self.criterion.clear()
        self.criterion.addItems([c.name for c in self.controller.problem.criteria])
        self._clear()

    def _clear(self) -> None:
        self.chart.show_sweep(None, [], "")
        self.sweep_text.setText("")
        self.robustness_text.setText("")
        self.acceptability.setRowCount(0)
        self.acceptability.setColumnCount(0)

    def _busy(self, on: bool) -> None:
        if on:
            QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        else:
            QApplication.restoreOverrideCursor()

    def _sweep(self) -> None:
        j = self.criterion.currentIndex()
        if j < 0:
            return
        self._busy(True)
        try:
            result = self.controller.sweep(self.method.currentText(), j, self.span.currentData())
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        finally:
            self._busy(False)
        p = self.controller.problem
        names = [a.name for a in p.alternatives]
        winner = names[p.alternative_ids.index(result.winner)]
        result = SweepResult(
            result.criterion_index, result.values, result.ranks, result.current_weight,
            winner, result.stability,
        )  # fmt: skip
        criterion = p.criteria[j].name
        self.chart.show_sweep(result, names, criterion)
        low, high = result.stability
        self.sweep_text.setText(
            f"<b>{winner}</b> reste premier tant que le poids de « {criterion} » est entre "
            f"<b>{fr_number(low, 3)}</b> et <b>{fr_number(high, 3)}</b> "
            f"(actuel : {fr_number(result.current_weight, 3)}). "
            f"<span style='color:{theme.MUTED}'>Zone verte : stabilité ; pointillé : poids actuel."
            "</span>"
        )

    def _monte_carlo(self) -> None:
        """Tirages dans un thread de travail : l'interface reste utilisable (ENF-06)."""
        name = self.method.currentText()
        try:
            method, data = self.controller.prepare(name)
            critical = self.controller.critical_weights(name)
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        samples, concentration = self.samples.value(), self.mode.currentData()
        self.run_button.setEnabled(False)
        self.robustness_text.setText(f"Calcul de {samples} tirages en cours…")
        self._busy(True)

        def done(result: RobustnessResult) -> None:
            self._busy(False)
            self.run_button.setEnabled(True)
            self._show_robustness(result, critical)

        def failed(error: Exception) -> None:
            self._busy(False)
            self.run_button.setEnabled(True)
            self.robustness_text.setText("")
            QMessageBox.warning(self, "DeciCore", str(error))

        run_in_background(
            lambda: monte_carlo(method, data, samples=samples, concentration=concentration),
            done,
            failed,
        )

    def _show_robustness(self, result: RobustnessResult, critical: list[CriticalWeight]) -> None:
        p = self.controller.problem
        if len(p.alternatives) != len(result.alternative_ids):
            return  # le problème a changé pendant le calcul
        names = {a.id: a.name for a in p.alternatives}
        parts = []
        if result.reference_winner is not None and result.stability_index is not None:
            parts.append(
                f"Indice de stabilité : <b>{names.get(result.reference_winner, '?')}</b> reste "
                f"premier dans <b>{fr_number(result.stability_index * 100, 1)} %</b> des "
                f"{result.samples} tirages."
            )
        fragile = next((c for c in critical if c.critical is not None), None)
        if fragile is not None:
            parts.append(
                f"Poids critique : « {p.criteria[fragile.criterion_index].name} » à "
                f"<b>{fr_number(fragile.critical, 3)}</b> (actuel "
                f"{fr_number(fragile.current, 3)}) fait changer le premier rang."
            )
        elif critical:
            parts.append("Aucun poids d'un seul critère ne fait changer le premier rang.")
        self.robustness_text.setText("<br>".join(parts))
        m = len(p.alternatives)
        headers = [f"Rang {r}" for r in range(1, m + 1)] + ["Rang moyen"]
        self.acceptability.setRowCount(m)
        self.acceptability.setColumnCount(len(headers))
        self.acceptability.setHorizontalHeaderLabels(headers)
        self.acceptability.setVerticalHeaderLabels([a.name for a in p.alternatives])
        self.acceptability.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for a in range(m):
            for r in range(m):
                share = float(result.acceptability[a, r])
                item = cell(f"{fr_number(share * 100, 1)} %" if share else "·")
                if share:
                    tone = int(255 - share * 190)
                    item.setBackground(QColor(tone, tone + int(share * 20), 255))
                    if share > 0.55:
                        item.setForeground(QColor("#ffffff"))
                self.acceptability.setItem(a, r, item)
            self.acceptability.setItem(a, m, cell(fr_number(result.mean_rank[a], 2)))
