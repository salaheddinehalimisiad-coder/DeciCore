"""Écrans du sprint 4 : Incertitude et risque, Arbre de décision, Rapport."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
)

from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_app.export import EMP_LOGO, export_pdf
from mcda_app.views.common import Page, cell, page_header, section_title
from mcda_core.formatting import fr_number, parse_number
from mcda_core.io.excel import export_workbook
from mcda_core.model import ProblemKind
from mcda_core.recommendation.report import ReportData, build_report_html, footer_text
from mcda_core.risk import Node, NodeKind, evaluate, optimal_policy, validate
from mcda_core.risk.diagram import tree_svg
from mcda_core.uncertainty import UncertaintyReport

KIND_LABEL = {NodeKind.DECISION: "■ Décision", NodeKind.CHANCE: "● Hasard",
              NodeKind.TERMINAL: "▲ Terminal"}  # fmt: skip


# ---------------------------------------------------------------- 10 · Incertitude et risque
class UncertaintyPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        run = QPushButton("Calculer")
        run.setObjectName("primary")
        self.layout_.addWidget(
            page_header(
                "Incertitude et risque",
                "Lignes = actions, colonnes = états de la nature (onglet Critères). Pour un "
                "problème « dans le risque », le poids de chaque colonne est sa probabilité.",
                run,
            )
        )
        row = QHBoxLayout()
        self.alpha = QDoubleSpinBox()
        self.alpha.setRange(0.0, 1.0)
        self.alpha.setSingleStep(0.1)
        self.alpha.setValue(controller.alpha)
        self.kind = QComboBox()
        self.kind.addItem("La matrice contient des gains", True)
        self.kind.addItem("La matrice contient des coûts", False)
        row.addWidget(QLabel("Optimisme α (Hurwicz)"))
        row.addWidget(self.alpha)
        row.addSpacing(18)
        row.addWidget(self.kind)
        row.addStretch(1)
        self.layout_.addLayout(row)
        self.mode = QLabel()
        self.mode.setObjectName("sub")
        self.layout_.addWidget(self.mode)
        self.table = QTableWidget()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.layout_.addWidget(self.table, 2)
        self.layout_.addWidget(section_title("Matrice des regrets (Savage)"))
        self.regrets = QTableWidget()
        self.regrets.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.layout_.addWidget(self.regrets, 1)
        self.extra = QLabel()
        self.extra.setTextFormat(Qt.TextFormat.RichText)
        self.layout_.addWidget(self.extra)

        run.clicked.connect(self.run)
        controller.uncertainty_changed.connect(self.show_report)
        controller.params_changed.connect(self._sync_settings)
        controller.problem_changed.connect(self._mode)
        self._mode()

    def _mode(self) -> None:
        risk = self.controller.problem.kind == ProblemKind.RISK
        self.mode.setText(
            "Problème dans le risque : l'espérance mathématique est calculée avec les poids "
            "comme probabilités."
            if risk
            else "Problème dans l'incertitude : pas de probabilités (choisissez « Décision "
            "dans le risque » dans l'onglet Problème pour l'espérance)."
        )

    def _sync_settings(self) -> None:
        """Affiche α et gains/coûts du problème ouvert (rouvert ou nouveau)."""
        self.alpha.setValue(self.controller.alpha)
        self.kind.setCurrentIndex(0 if self.controller.gains else 1)

    def run(self) -> None:
        try:
            self.controller.run_uncertainty(self.alpha.value(), bool(self.kind.currentData()))
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))

    def show_report(self, report: UncertaintyReport | None) -> None:
        self.table.clear()
        self.regrets.clear()
        if report is None:
            self.table.setRowCount(0)
            self.regrets.setRowCount(0)
            self.extra.setText("")
            return
        names = {a.id: a.name for a in self.controller.problem.alternatives}
        alts = [names[a] for a in report.alternative_ids]
        self.table.setColumnCount(2 + len(alts))
        self.table.setHorizontalHeaderLabels(["Critère", "Choix", *alts])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setRowCount(len(report.outcomes))
        right = Qt.AlignmentFlag.AlignRight
        for row, outcome in enumerate(report.outcomes):
            self.table.setItem(row, 0, cell(outcome.name, Qt.AlignmentFlag.AlignLeft))
            choice = cell(", ".join(names[b] for b in outcome.best), Qt.AlignmentFlag.AlignLeft)
            choice.setFont(QFont(theme.UI_FONT, 9, QFont.Weight.DemiBold))
            self.table.setItem(row, 1, choice)
            for k, value in enumerate(outcome.values):
                item = cell(fr_number(value), right)
                if outcome.ranks[k] == 1:
                    item.setBackground(QColor("#dfe4f4"))
                self.table.setItem(row, 2 + k, item)
        states = [c.name for c in self.controller.problem.criteria]
        self.regrets.setRowCount(len(alts))
        self.regrets.setColumnCount(len(states))
        self.regrets.setVerticalHeaderLabels(alts)
        self.regrets.setHorizontalHeaderLabels(states)
        self.regrets.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        for i in range(len(alts)):
            for j in range(len(states)):
                value = float(report.regrets[i, j])
                self.regrets.setItem(i, j, cell(fr_number(value), right))
        parts = []
        if report.evpi is not None:
            parts.append(
                "Valeur espérée de l'information parfaite : "
                f"<b>{fr_number(report.evpi)}</b> (prix maximal d'une information "
                "certaine sur l'état de la nature)."
            )
        if report.standard_deviation is not None:
            risk = ", ".join(
                f"{a} {fr_number(s, 2)}"
                for a, s in zip(alts, report.standard_deviation, strict=True)
            )
            parts.append(f"Écart type (risque de chaque action) : {risk}.")
        self.extra.setText("<br>".join(parts))


# ---------------------------------------------------------------- 11 · Arbre de décision
COLUMNS = ["Nœud", "Type", "Branche", "Probabilité", "Coût", "Gain final", "Valeur"]


class TreePage(Page):
    """Éditeur d'arbre : double-cliquez une cellule pour la modifier, puis « Évaluer »."""

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        evaluate_button = QPushButton("Évaluer")
        evaluate_button.setObjectName("primary")
        new = QPushButton("Nouvel arbre")
        load = QPushButton("Importer…")
        save = QPushButton("Exporter…")
        self.layout_.addWidget(
            page_header(
                "Arbre de décision",
                "■ décision : on choisit la meilleure branche · ● hasard : espérance des "
                "branches (probabilités de somme 1) · ▲ terminal : gain. Le coût d'une branche "
                "est retranché.",
                new,
                load,
                save,
                evaluate_button,
            )
        )
        tools = QHBoxLayout()
        for kind in NodeKind:
            button = QPushButton(f"Ajouter {KIND_LABEL[kind].split(' ')[1].lower()}")
            button.clicked.connect(lambda _=False, k=kind: self.add_child(k))
            tools.addWidget(button)
        remove = QPushButton("Supprimer le nœud")
        remove.clicked.connect(self.remove)
        tools.addWidget(remove)
        tools.addStretch(1)
        self.layout_.addLayout(tools)
        self.tree = QTreeWidget()
        self.tree.setColumnCount(len(COLUMNS))
        self.tree.setHeaderLabels(COLUMNS)
        self.tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tree.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.tree)
        self.diagram = QSvgWidget()
        self.diagram_box = QScrollArea()
        self.diagram_box.setWidget(self.diagram)
        self.diagram_box.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.diagram_box.setStyleSheet("background: #ffffff")
        splitter.addWidget(self.diagram_box)
        splitter.setSizes([300, 360])
        self.layout_.addWidget(splitter, 1)
        self.policy = QLabel()
        self.policy.setTextFormat(Qt.TextFormat.RichText)
        self.policy.setWordWrap(True)
        self.layout_.addWidget(self.policy)

        evaluate_button.clicked.connect(self.evaluate)
        new.clicked.connect(self.new_tree)
        load.clicked.connect(self.import_json)
        save.clicked.connect(self.export_json)
        controller.tree_changed.connect(self.load)
        self.load()

    # ---------- modèle <-> widget
    def load(self) -> None:
        self.tree.clear()
        if self.controller.tree is not None:
            self._add_item(None, self.controller.tree, "", None, 0.0)
            self.tree.expandAll()
        self._show_policy()

    def _add_item(
        self, parent: QTreeWidgetItem | None, node: Node, label: str, prob: float | None,
        cost: float,
    ) -> QTreeWidgetItem:  # fmt: skip
        item = QTreeWidgetItem(self.tree if parent is None else parent)
        item.setData(1, Qt.ItemDataRole.UserRole, node.kind.value)
        item.setText(0, node.name)
        item.setText(1, KIND_LABEL[node.kind])
        item.setText(2, label)
        item.setText(3, "" if prob is None else fr_number(prob))
        item.setText(4, fr_number(cost) if cost else "")
        item.setText(5, fr_number(node.payoff) if node.kind == NodeKind.TERMINAL else "")
        item.setText(6, "" if node.value is None else fr_number(node.value))
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsEditable)
        for k, branch in enumerate(node.branches):
            child = self._add_item(item, branch.child, branch.label, branch.probability,
                                   branch.cost)  # fmt: skip
            if node.kind == NodeKind.DECISION and node.chosen == k and node.value is not None:
                for col in range(len(COLUMNS)):
                    child.setBackground(col, QColor("#e6f2ea"))
        return item

    def to_node(self) -> Node:
        if self.tree.topLevelItemCount() == 0:
            raise ValueError("L'arbre est vide")
        root = self.tree.topLevelItem(0)
        assert root is not None  # compté juste au-dessus
        return self._node(root)

    def _node(self, item: QTreeWidgetItem) -> Node:
        kind = NodeKind(item.data(1, Qt.ItemDataRole.UserRole))
        payoff = parse_number(item.text(5)) if kind == NodeKind.TERMINAL else 0.0
        node = Node(item.text(0).strip() or "?", kind, payoff or 0.0)
        for k in range(item.childCount()):
            child = item.child(k)
            assert child is not None  # k < childCount()
            probability = parse_number(child.text(3)) if kind == NodeKind.CHANCE else None
            node.add(child.text(2).strip() or f"branche {k + 1}", self._node(child), probability,
                     parse_number(child.text(4)) or 0.0)  # fmt: skip
        return node

    # ---------- actions
    def add_child(self, kind: NodeKind) -> None:
        current = self.tree.currentItem()
        try:
            node = self.to_node() if self.tree.topLevelItemCount() else None
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        if node is None:
            self.controller.set_tree(Node("Décision", kind))
            return
        if current is None:
            QMessageBox.information(self, "DeciCore", "Sélectionnez le nœud parent.")
            return
        if NodeKind(current.data(1, Qt.ItemDataRole.UserRole)) == NodeKind.TERMINAL:
            QMessageBox.information(self, "DeciCore", "Un nœud terminal n'a pas de branche.")
            return
        new = QTreeWidgetItem(current)
        new.setData(1, Qt.ItemDataRole.UserRole, kind.value)
        new.setText(0, {NodeKind.DECISION: "Décision", NodeKind.CHANCE: "Événement",
                        NodeKind.TERMINAL: "Résultat"}[kind])  # fmt: skip
        new.setText(1, KIND_LABEL[kind])
        new.setText(2, "nouvelle branche")
        if NodeKind(current.data(1, Qt.ItemDataRole.UserRole)) == NodeKind.CHANCE:
            new.setText(3, "0")
        if kind == NodeKind.TERMINAL:
            new.setText(5, "0")
        new.setFlags(new.flags() | Qt.ItemFlag.ItemIsEditable)
        current.setExpanded(True)
        self.tree.setCurrentItem(new)
        self.controller.dirty = True

    def remove(self) -> None:
        current = self.tree.currentItem()
        if current is None:
            return
        parent = current.parent()
        if parent is None:
            self.controller.set_tree(None)
        else:
            parent.removeChild(current)
            self.controller.dirty = True

    def new_tree(self) -> None:
        root = Node("Décision", NodeKind.DECISION)
        root.add("Option 1", Node("Résultat 1", NodeKind.TERMINAL, 0))
        root.add("Option 2", Node("Résultat 2", NodeKind.TERMINAL, 0))
        self.controller.set_tree(root)

    def evaluate(self) -> None:
        try:
            node = self.to_node()
            errors = validate(node)
            if errors:
                raise ValueError("\n".join(errors))
            evaluate(node)
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", f"Arbre non évaluable :\n{error}")
            return
        self.controller.set_tree(node)

    def _show_policy(self) -> None:
        node = self.controller.tree
        if node is None:
            self.diagram.load(QByteArray(b"<svg xmlns='http://www.w3.org/2000/svg'/>"))
            self.diagram.setFixedSize(1, 1)
        else:
            svg = tree_svg(node)
            self.diagram.load(QByteArray(svg.encode("utf-8")))
            self.diagram.setFixedSize(self.diagram.renderer().defaultSize())
        if node is None or node.value is None:
            self.policy.setText(
                "Aucun arbre évalué." if node is None else "Arbre à compléter puis évaluer."
            )
            return
        steps = " ; ".join(optimal_policy(node))
        self.policy.setText(
            f"Valeur de l'arbre : <b>{fr_number(node.value)}</b> · Stratégie "
            f"optimale : {steps} <span style='color:{theme.MUTED}'>(branches retenues en vert)"
            "</span>"
        )

    def import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Importer un arbre", "", "Arbre (*.json)")
        if path:
            try:
                self.controller.set_tree(Node.from_dict(json.loads(Path(path).read_text("utf-8"))))
            except (OSError, ValueError, KeyError) as error:
                QMessageBox.warning(self, "DeciCore", f"Fichier illisible : {error}")

    def export_json(self) -> None:
        try:
            node = self.to_node()
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter l'arbre", "arbre.json",
                                              "Arbre (*.json)")  # fmt: skip
        if path:
            Path(path).write_text(json.dumps(node.to_dict(), ensure_ascii=False, indent=2),
                                  "utf-8")  # fmt: skip


# ---------------------------------------------------------------- 12 · Rapport
class ReportPage(Page):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self._data: ReportData | None = None
        generate = QPushButton("Générer l'aperçu")
        generate.setObjectName("primary")
        pdf = QPushButton("Exporter en PDF…")
        excel = QPushButton("Exporter en Excel…")
        json_button = QPushButton("Exporter en JSON…")
        self.layout_.addWidget(
            page_header(
                "Rapport",
                "Aperçu du rapport d'aide à la décision : recommandation, réserves, données, "
                "résultats, agrégation, incertitude et arbre (selon ce qui a été calculé).",
                json_button,
                excel,
                pdf,
                generate,
            )
        )
        self.letterhead = QCheckBox("En-tête de l'École militaire polytechnique")
        self.letterhead.setChecked(True)
        self.layout_.addWidget(self.letterhead)
        self.preview = QTextBrowser()
        self.preview.setOpenLinks(False)
        self.layout_.addWidget(self.preview, 1)
        generate.clicked.connect(self.generate)
        pdf.clicked.connect(self.save_pdf)
        excel.clicked.connect(self.save_excel)
        json_button.clicked.connect(self.save_json)
        self.letterhead.toggled.connect(lambda _on: self._data and self.generate())
        controller.problem_changed.connect(self._invalidate)
        controller.results_changed.connect(lambda _r: self._invalidate())

    def _invalidate(self) -> None:
        self._data = None
        self.preview.setHtml(
            f"<p style='color:{theme.MUTED}'>Cliquez sur « Générer l'aperçu ».</p>"
        )

    def generate(self) -> bool:
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            self._data = self.controller.report_data(EMP_LOGO, self.letterhead.isChecked())
            self.preview.setHtml(build_report_html(self._data))
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return False
        finally:
            QApplication.restoreOverrideCursor()
        return True

    def _name(self, suffix: str) -> str:
        safe = "".join(ch if ch.isalnum() else "_" for ch in self.controller.problem.name)
        return f"Rapport_{safe.strip('_')}.{suffix}"

    def save_pdf(self, path: str = "") -> Path | None:
        if self._data is None and not self.generate():
            return None
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Exporter en PDF", self._name("pdf"),
                                                  "PDF (*.pdf)")  # fmt: skip
        if not path:
            return None
        assert self._data is not None
        html = build_report_html(self._data, footer=False)
        target = export_pdf(html, path, self.controller.problem.name, footer_text(self._data))
        self.controller.saved.emit(f"Rapport PDF enregistré : {target.name}")
        return target

    def save_excel(self, path: str = "") -> Path | None:
        if self._data is None and not self.generate():
            return None
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Exporter en Excel", self._name("xlsx"),
                                                  "Classeur Excel (*.xlsx)")  # fmt: skip
        if not path:
            return None
        assert self._data is not None
        target = export_workbook(path, self._data)
        self.controller.saved.emit(f"Classeur Excel enregistré : {target.name}")
        return target

    def save_json(self, path: str = "") -> Path | None:
        """Résultats traçables (méthodes, paramètres, poids, date, agrégation) en JSON."""
        if not path:
            path, _ = QFileDialog.getSaveFileName(self, "Exporter en JSON", self._name("json"),
                                                  "JSON (*.json)")  # fmt: skip
        if not path:
            return None
        try:
            target = self.controller.export_results_json(path)
        except ValueError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return None
        self.controller.saved.emit(f"Résultats JSON enregistrés : {target.name}")
        return target
