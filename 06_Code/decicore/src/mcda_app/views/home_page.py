"""Dashboard / Overview screen: recent projects, quick actions, and reference datasets."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import mcda_core
from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_app.icons import icon
from mcda_app.views.common import Page, cell, section_title
from mcda_core.io.catalog import CATALOG, Category, Dataset
from mcda_core.model import ProblemKind

RESOURCES = Path(__file__).resolve().parent.parent / "resources"
KIND_LABELS = {
    ProblemKind.MULTICRITERIA.value: "Multicritère",
    ProblemKind.UNCERTAINTY.value: "Incertitude",
    ProblemKind.RISK.value: "Risque",
}

FEATURED = ("supplier", "laptops", "project")


def featured() -> list[Dataset]:
    """Les jeux A, B, C du cahier des charges (fournisseur, portable, projet)."""
    by_key = {d.key: d for d in CATALOG}
    chosen = [by_key[k] for k in FEATURED if k in by_key]
    return chosen or [d for d in CATALOG if d.category == Category.TEACHING][:3]


class HomePage(Page):
    """Workspace overview: compact identity, quick actions, and saved projects table."""

    new_requested = Signal(object)  # ProblemKind
    open_requested = Signal(str)  # identifiant d'un problème enregistré
    browse_requested = Signal()
    import_requested = Signal()
    sample_requested = Signal(str)  # clé d'un jeu du catalogue

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(self._header())
        self._quick_actions()
        self._recent_projects()
        self._reference_datasets()
        self.layout_.addStretch(1)
        controller.saved.connect(lambda _m: self.refresh())
        self.refresh()

    def _header(self) -> QWidget:
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 8)
        row.setSpacing(12)

        logo = QLabel()
        pixmap = QPixmap(str(RESOURCES / "logo_decicore.png"))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(40, Qt.TransformationMode.SmoothTransformation))
        logo.setAccessibleName("Logo DeciCore")
        row.addWidget(logo)

        texts = QVBoxLayout()
        texts.setSpacing(1)
        name = QLabel("DeciCore")
        name.setObjectName("brand")
        sub = QLabel(f"Espace de travail · v{mcda_core.__version__}")
        sub.setObjectName("sub")
        texts.addWidget(name)
        texts.addWidget(sub)
        row.addLayout(texts)
        row.addStretch(1)

        open_btn = QPushButton(icon("open"), "&Ouvrir…")
        open_btn.clicked.connect(self.browse_requested.emit)
        new_btn = QPushButton(icon("new", "#ffffff"), "&Nouveau projet")
        new_btn.setObjectName("primary")
        new_btn.clicked.connect(lambda: self.new_requested.emit(ProblemKind.MULTICRITERIA))
        row.addWidget(open_btn)
        row.addWidget(new_btn)
        return box

    def _quick_actions(self) -> None:
        self.layout_.addWidget(section_title("Actions rapides"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(8)
        actions = (
            ("Analyse &multicritère", "new", ProblemKind.MULTICRITERIA, True),
            ("Décision dans l'&incertitude", "table", ProblemKind.UNCERTAINTY, False),
            ("Décision dans le &risque", "tree", ProblemKind.RISK, False),
        )
        for col, (label, ico, kind, primary) in enumerate(actions):
            btn = QPushButton(icon(ico, "#ffffff" if primary else theme.TEXT), label)
            btn.setObjectName("homePrimary" if primary else "homeAction")
            btn.clicked.connect(lambda _c=False, k=kind: self.new_requested.emit(k))
            grid.addWidget(btn, 0, col)
        imp = QPushButton(icon("upload"), "I&mporter (Excel, CSV, JSON)…")
        imp.setObjectName("homeAction")
        imp.clicked.connect(self.import_requested.emit)
        grid.addWidget(imp, 0, 3)
        self.layout_.addLayout(grid)

    def _recent_projects(self) -> None:
        self.layout_.addWidget(section_title("Projets enregistrés"))
        self.recent_table = QTableWidget()
        self.recent_table.setColumnCount(5)
        self.recent_table.setHorizontalHeaderLabels(
            ["Projet", "Type", "Dimensions", "Date", "Calculs"]
        )
        self.recent_table.verticalHeader().setVisible(False)
        self.recent_table.verticalHeader().setDefaultSectionSize(32)
        self.recent_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.recent_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.recent_table.setAlternatingRowColors(True)
        self.recent_table.setAccessibleName("Projets enregistrés récemment")
        header = self.recent_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 5):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)
        self.recent_table.setMaximumHeight(240)
        self.recent_table.itemActivated.connect(self._open_row)
        self.recent_table.itemDoubleClicked.connect(self._open_row)
        self.layout_.addWidget(self.recent_table)

        self.empty_label = QLabel(
            "Aucun projet enregistré dans cette base. "
            "Créez un projet ou chargez un jeu de référence."
        )
        self.empty_label.setObjectName("sub")
        self.layout_.addWidget(self.empty_label)

    def _reference_datasets(self) -> None:
        self.layout_.addWidget(section_title("Jeux de référence intégrés"))
        row = QHBoxLayout()
        row.setSpacing(10)
        for dataset in featured():
            problem = dataset.problem()
            btn = QPushButton(
                f"{dataset.title}\n{len(problem.alternatives)} alt. × "
                f"{len(problem.criteria)} crit."
            )
            btn.setObjectName("sampleCard")
            btn.setToolTip(f"Source : {dataset.source}")
            btn.clicked.connect(lambda _c=False, k=dataset.key: self.sample_requested.emit(k))
            row.addWidget(btn, 1)
        self.layout_.addLayout(row)

    def refresh(self) -> None:
        summaries = self.controller.repository.summaries()
        has_rows = bool(summaries)
        self.recent_table.setVisible(has_rows)
        self.empty_label.setVisible(not has_rows)
        self.recent_table.setRowCount(0)
        if not has_rows:
            return
        rows = summaries[:10]
        self.recent_table.setRowCount(len(rows))
        for i, s in enumerate(rows):
            name_item = cell(s.name, Qt.AlignmentFlag.AlignLeft)
            name_item.setIcon(icon("folder"))
            name_item.setData(Qt.ItemDataRole.UserRole, s.id)
            name_item.setToolTip("Double-cliquez ou appuyez sur Entrée pour ouvrir.")
            self.recent_table.setItem(i, 0, name_item)
            self.recent_table.setItem(
                i, 1, cell(KIND_LABELS.get(s.kind, s.kind), Qt.AlignmentFlag.AlignLeft)
            )
            self.recent_table.setItem(i, 2, cell(f"{s.alternatives} × {s.criteria}"))
            self.recent_table.setItem(i, 3, cell(f"{s.created_at:%d/%m/%Y}"))
            self.recent_table.setItem(i, 4, cell(str(s.runs)))

    def _open_row(self, item: QTableWidgetItem) -> None:
        row = item.row()
        first = self.recent_table.item(row, 0)
        if first is None:
            return
        problem_id = first.data(Qt.ItemDataRole.UserRole)
        if problem_id:
            self.open_requested.emit(str(problem_id))


__all__ = ["HomePage", "featured"]
