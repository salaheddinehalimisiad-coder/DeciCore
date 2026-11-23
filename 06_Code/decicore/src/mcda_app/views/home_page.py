"""Écran d'accueil (maquette 01) : démarrer, jeux de tests intégrés, récents, méthodes."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

import mcda_core
from mcda_app.controllers.project import ProjectController
from mcda_app.icons import icon
from mcda_app.views.common import Page
from mcda_core.io.catalog import CATALOG, Category, Dataset
from mcda_core.model import ProblemKind

RESOURCES = Path(__file__).resolve().parent.parent / "resources"
KIND_LABELS = {
    ProblemKind.MULTICRITERIA.value: "Multicritère",
    ProblemKind.UNCERTAINTY.value: "Incertitude",
    ProblemKind.RISK.value: "Risque",
}
METHODS = (
    ("Multicritère", "SAW · TOPSIS · AHP · ELECTRE II · PROMETHEE II"),
    ("Incertitude", "Wald · Maximax · Laplace · Hurwicz · Savage"),
    ("Risque", "Espérance mathématique · Arbre de décision"),
    ("Pondération", "Saisie directe · AHP (CR) · Entropie de Shannon"),
    ("Agrégation", "Rang moyen · Borda · Copeland · Vote du premier rang"),
    ("Robustesse", "Sensibilité ±10 à ±50 % · Monte-Carlo · Poids critiques"),
)


FEATURED = ("supplier", "laptops", "project")  # jeux A, B, C du cahier des charges


def featured() -> list[Dataset]:
    """Les jeux A, B, C du cahier des charges (fournisseur, portable, projet)."""
    by_key = {d.key: d for d in CATALOG}
    chosen = [by_key[k] for k in FEATURED if k in by_key]
    return chosen or [d for d in CATALOG if d.category == Category.TEACHING][:3]


class HomePage(Page):
    """Point d'entrée : chaque bouton émet une demande traitée par la fenêtre principale."""

    new_requested = Signal(object)  # ProblemKind
    open_requested = Signal(str)  # identifiant d'un problème enregistré
    browse_requested = Signal()
    import_requested = Signal()
    sample_requested = Signal(str)  # clé d'un jeu du catalogue

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.layout_.addWidget(self._brand())
        columns = QHBoxLayout()
        columns.setSpacing(28)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.setSpacing(8)
        right.setSpacing(8)
        self._start(left)
        self._samples(left)
        left.addStretch(1)
        self._recents(right)
        self._methods(right)
        right.addStretch(1)
        columns.addLayout(left, 1)
        columns.addLayout(right, 1)
        self.layout_.addLayout(columns, 1)
        controller.saved.connect(lambda _m: self.refresh())
        self.refresh()

    # ---------- construction
    def _brand(self) -> QWidget:
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 6)
        logo = QLabel()
        pixmap = QPixmap(str(RESOURCES / "logo_decicore.png"))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(64, Qt.TransformationMode.SmoothTransformation))
        logo.setAccessibleName("Logo DeciCore")
        row.addWidget(logo)
        texts = QVBoxLayout()
        name = QLabel("DeciCore")
        name.setObjectName("brand")
        sub = QLabel(f"Aide à la décision multicritère · version {mcda_core.__version__}")
        sub.setObjectName("sub")
        texts.addWidget(name)
        texts.addWidget(sub)
        row.addLayout(texts)
        row.addStretch(1)
        return box

    @staticmethod
    def _title(text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("h2")
        return label

    def _start(self, layout: QVBoxLayout) -> None:
        layout.addWidget(self._title("Démarrer"))
        entries = (
            ("Nouveau problème &multicritère", "new", ProblemKind.MULTICRITERIA, True),
            ("Nouveau problème dans l'&incertitude", "table", ProblemKind.UNCERTAINTY, False),
            ("Nouveau problème dans le &risque (arbre)", "tree", ProblemKind.RISK, False),
        )
        for text, icon_name, kind, primary in entries:
            button = QPushButton(icon(icon_name, "#ffffff" if primary else "#2b303b"), text)
            button.setObjectName("homePrimary" if primary else "homeAction")
            button.clicked.connect(lambda _c=False, k=kind: self.new_requested.emit(k))
            layout.addWidget(button)
        browse = QPushButton(icon("open"), "&Ouvrir un problème enregistré…")
        browse.setObjectName("homeAction")
        browse.clicked.connect(self.browse_requested.emit)
        layout.addWidget(browse)
        imported = QPushButton(icon("upload"), "I&mporter depuis Excel, CSV ou JSON…")
        imported.setObjectName("homeAction")
        imported.clicked.connect(self.import_requested.emit)
        layout.addWidget(imported)

    def _samples(self, layout: QVBoxLayout) -> None:
        layout.addSpacing(10)
        layout.addWidget(self._title("Jeux de tests intégrés"))
        for dataset in featured():
            problem = dataset.problem()
            button = QPushButton(
                f"{dataset.title}\n{len(problem.alternatives)} alternatives × "
                f"{len(problem.criteria)} critères · {dataset.category.value.lower()}"
            )
            button.setObjectName("sampleCard")
            button.setToolTip(f"Source : {dataset.source}")
            button.clicked.connect(lambda _c=False, k=dataset.key: self.sample_requested.emit(k))
            layout.addWidget(button)
        more = QLabel("Tous les jeux (publiés, offres réelles) : menu Fichier → Exemples.")
        more.setObjectName("sub")
        layout.addWidget(more)

    def _recents(self, layout: QVBoxLayout) -> None:
        layout.addWidget(self._title("Récents"))
        self.recent = QListWidget()
        self.recent.setObjectName("problems")
        self.recent.setAccessibleName("Problèmes enregistrés récemment")
        self.recent.setMaximumHeight(220)
        self.recent.itemActivated.connect(self._open_item)
        layout.addWidget(self.recent)

    def _methods(self, layout: QVBoxLayout) -> None:
        layout.addSpacing(10)
        layout.addWidget(self._title("Méthodes disponibles"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(6)
        for row, (family, methods) in enumerate(METHODS):
            name = QLabel(family)
            name.setStyleSheet("font-weight: 600")
            detail = QLabel(methods)
            detail.setWordWrap(True)
            grid.addWidget(name, row, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(detail, row, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

    # ---------- données
    def refresh(self) -> None:
        self.recent.clear()
        summaries = self.controller.repository.summaries()
        if not summaries:
            item = QListWidgetItem("Aucun problème enregistré pour l'instant.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.recent.addItem(item)
            return
        for s in summaries[:8]:
            item = QListWidgetItem(
                icon("folder"),
                f"{s.name}\n{KIND_LABELS.get(s.kind, s.kind)} · {s.alternatives} × {s.criteria}"
                f" · {s.created_at:%d/%m/%Y} · {s.runs} calcul(s)",
            )
            item.setData(Qt.ItemDataRole.UserRole, s.id)
            item.setToolTip("Double-cliquez ou appuyez sur Entrée pour ouvrir.")
            self.recent.addItem(item)

    def _open_item(self, item: QListWidgetItem) -> None:
        problem_id = item.data(Qt.ItemDataRole.UserRole)
        if problem_id:
            self.open_requested.emit(str(problem_id))


__all__ = ["HomePage", "featured"]
