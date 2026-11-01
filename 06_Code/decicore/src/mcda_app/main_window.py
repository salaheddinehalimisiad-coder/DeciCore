"""Fenêtre principale : menus, barre d'outils, explorateur, onglets d'écrans et barre d'état."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QToolBar,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)

import mcda_core
from mcda_app.controllers.project import ProjectController
from mcda_app.icons import icon
from mcda_app.views.analysis_pages import (
    ComparisonPage,
    ParametersPage,
    SensitivityPage,
    WeightingPage,
)
from mcda_app.views.pages import (
    AlternativesPage,
    CriteriaPage,
    MatrixPage,
    ProblemPage,
    ResultsPage,
)
from mcda_app.views.risk_pages import ReportPage, TreePage, UncertaintyPage
from mcda_core.io.catalog import by_category
from mcda_core.io.excel_import import ExcelImportError, write_template
from mcda_core.validation import Level


class MainWindow(QMainWindow):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.fit_to_screen()

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        pages = [
            ("Problème", "doc", ProblemPage(controller)),
            ("Alternatives", "list", AlternativesPage(controller)),
            ("Critères", "list", CriteriaPage(controller)),
            ("Pondération", "list", WeightingPage(controller)),
            ("Matrice", "table", MatrixPage(controller)),
            ("Paramètres", "doc", ParametersPage(controller)),
            ("Résultats", "run", ResultsPage(controller)),
            ("Comparaison", "table", ComparisonPage(controller)),
            ("Sensibilité", "run", SensitivityPage(controller)),
            ("Incertitude", "table", UncertaintyPage(controller)),
            ("Arbre", "list", TreePage(controller)),
            ("Rapport", "doc", ReportPage(controller)),
        ]
        self.pages = {type(page): page for _t, _i, page in pages}
        self.explorer = QTreeWidget()
        self.explorer.setHeaderHidden(True)
        self.explorer.setMaximumWidth(260)
        self.root = QTreeWidgetItem(self.explorer)
        self.root.setIcon(0, icon("folder"))
        for title, icon_name, page in pages:
            self.tabs.addTab(_scrollable(page), icon(icon_name), title)
            QTreeWidgetItem(self.root, [title]).setIcon(0, icon(icon_name))
        self.root.setExpanded(True)
        self.explorer.itemClicked.connect(self._explorer_clicked)
        self.tabs.currentChanged.connect(self._tab_changed)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.explorer)
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([230, 1200])
        self.setCentralWidget(splitter)

        self._build_actions()
        self.state = QLabel()
        self.counts = QLabel()
        self.statusBar().addWidget(self.state, 1)
        self.statusBar().addPermanentWidget(self.counts)

        controller.problem_changed.connect(self._refresh)
        controller.validation_changed.connect(lambda _r: self._refresh())
        controller.saved.connect(lambda msg: self.statusBar().showMessage(msg, 4000))
        controller.error.connect(self._show_error)
        controller.validate()
        self._refresh()

    def fit_to_screen(self) -> None:
        """Lit la zone utile de l'écran (hors barre des tâches) et s'y ajuste : à la
        restauration, la fenêtre garde 85 % de l'écran, centrée."""
        screen = self.screen() or QApplication.primaryScreen()
        area = screen.availableGeometry()
        width, height = int(area.width() * 0.85), int(area.height() * 0.85)
        self.setGeometry(
            area.x() + (area.width() - width) // 2,
            area.y() + (area.height() - height) // 2,
            width,
            height,
        )

    def toggle_full_screen(self) -> None:
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()

    # ---------- actions
    def _build_toolbar(self, *groups: list[QAction]) -> None:
        bar = QToolBar("Outils")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        for k, group in enumerate(groups):
            if k:
                bar.addSeparator()
            for item in group:
                bar.addAction(item)
        self.addToolBar(bar)

    def _build_history_actions(self) -> None:
        """Annuler / Rétablir : leur texte suit la dernière modification (« Annuler ajout de… »)."""
        stack = self.controller.undo_stack
        self.undo_action = stack.createUndoAction(self, "Annuler")
        self.undo_action.setShortcut(QKeySequence.StandardKey.Undo)
        self.undo_action.setIcon(icon("undo"))
        self.redo_action = stack.createRedoAction(self, "Rétablir")
        self.redo_action.setShortcuts([QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")])
        self.redo_action.setIcon(icon("redo"))
        # barre d'outils : libellé court, le détail (« Annuler suppression de B ») en infobulle
        self.undo_button = QAction(icon("undo"), "Annuler", self)
        self.redo_button = QAction(icon("redo"), "Rétablir", self)
        for button, can, slot in (
            (self.undo_button, stack.canUndoChanged, stack.undo),
            (self.redo_button, stack.canRedoChanged, stack.redo),
        ):
            button.setEnabled(False)
            button.triggered.connect(slot)
            can.connect(button.setEnabled)
        # méthodes (pas de lambda) : Qt les débranche quand la fenêtre est détruite
        stack.undoTextChanged.connect(self._undo_tip)
        stack.redoTextChanged.connect(self._redo_tip)

    def _undo_tip(self, detail: str) -> None:
        self.undo_button.setToolTip(f"Annuler {detail}".strip())

    def _redo_tip(self, detail: str) -> None:
        self.redo_button.setToolTip(f"Rétablir {detail}".strip())

    # ---------- actions
    def _build_actions(self) -> None:
        def action(text: str, slot: object, shortcut: str = "", icon_name: str = "") -> QAction:
            a = QAction(text, self)
            if icon_name:
                a.setIcon(icon(icon_name))
            if shortcut:
                a.setShortcut(QKeySequence(shortcut))
            a.triggered.connect(slot)
            return a

        new = action("Nouveau", self._new, "Ctrl+N", "new")
        open_ = action("Ouvrir…", self._open, "Ctrl+O", "open")
        save = action("Enregistrer", self._save, "Ctrl+S", "save")
        quit_ = action("Quitter", self.close, "Ctrl+Q")
        validate = action("Vérifier les données", self._validate, "F7", "check")
        run = action("Lancer les méthodes", self.run_methods, "F5", "play")
        self._build_history_actions()

        file_menu = self.menuBar().addMenu("&Fichier")
        for a in (new, open_, save):
            file_menu.addAction(a)
        samples = file_menu.addMenu(icon("sample"), "Exemples")
        samples.setToolTipsVisible(True)
        for category, datasets in by_category().items():
            submenu = samples.addMenu(category.value)
            submenu.setToolTipsVisible(True)
            for dataset in datasets:
                entry = action(dataset.title, lambda _=False, k=dataset.key: self._sample(k))
                entry.setToolTip(f"Source : {dataset.source}")
                submenu.addAction(entry)
        file_menu.addSeparator()
        file_menu.addAction(action("Importer depuis Excel…", self.import_excel, "Ctrl+I", "open"))
        file_menu.addAction(action("Enregistrer un modèle Excel…", self.save_template))
        file_menu.addSeparator()
        report = self.pages[ReportPage]
        assert isinstance(report, ReportPage)
        file_menu.addAction(
            action("Exporter le rapport PDF…", lambda _checked=False: report.save_pdf(), "Ctrl+P")
        )
        file_menu.addAction(
            action("Exporter en Excel…", lambda _checked=False: report.save_excel(), "Ctrl+E")
        )
        file_menu.addSeparator()
        file_menu.addAction(quit_)
        edit_menu = self.menuBar().addMenu("&Édition")
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        analysis = self.menuBar().addMenu("&Analyse")
        analysis.addAction(validate)
        analysis.addAction(run)
        view = self.menuBar().addMenu("A&ffichage")
        view.addAction(action("Plein écran", self.toggle_full_screen, "F11"))
        help_menu = self.menuBar().addMenu("&Aide")
        help_menu.addAction(action("À propos de DeciCore", self._about))

        self._build_toolbar([new, open_, save], [self.undo_button, self.redo_button],
                            [validate, run])  # fmt: skip

    def _new(self) -> None:
        if self._discard_ok():
            self.controller.new_problem()

    def _sample(self, name: str) -> None:
        if self._discard_ok():
            self.controller.load_sample(name)

    def import_excel(self) -> None:
        """Fichier → Importer depuis Excel : toutes les erreurs du classeur en une fois."""
        if not self._discard_ok():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Importer un problème", "",
                                              "Classeur Excel (*.xlsx)")  # fmt: skip
        if not path:
            return
        try:
            self.controller.import_excel(path)
        except ExcelImportError as error:
            QMessageBox.warning(self, "DeciCore", str(error))
            return
        p = self.controller.problem
        self.statusBar().showMessage(
            f"« {p.name} » importé : {len(p.alternatives)} alternatives, "
            f"{len(p.criteria)} critères. Pensez à l'enregistrer.", 8000
        )  # fmt: skip
        self.show_page(MatrixPage)  # les valeurs manquantes y sont surlignées

    def save_template(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Modèle Excel", "modele_decicore.xlsx",
                                              "Classeur Excel (*.xlsx)")  # fmt: skip
        if path:
            write_template(path)
            self.statusBar().showMessage(f"Modèle enregistré : {path}", 6000)

    def _open(self) -> None:
        if not self._discard_ok():
            return
        problems = self.controller.repository.list_problems()
        if not problems:
            QMessageBox.information(self, "DeciCore", "Aucun problème enregistré.")
            return
        labels = [f"{name}  ({pid[:8]})" for pid, name in problems]
        choice, ok = QInputDialog.getItem(self, "Ouvrir", "Problème :", labels, 0, False)
        if ok:
            self.controller.open_problem(problems[labels.index(choice)][0])

    def _save(self) -> None:
        self.controller.save()

    def _validate(self) -> None:
        self.controller.validate()
        self.show_page(MatrixPage)

    def run_methods(self) -> None:
        """F5 : affiche l'onglet Résultats et lance les méthodes cochées."""
        page = self.pages[ResultsPage]
        assert isinstance(page, ResultsPage)
        self.show_page(ResultsPage)
        page.run()

    def show_page(self, page_type: type) -> None:
        """Affiche l'onglet d'une page (les pages sont dans des zones défilantes)."""
        self.tabs.setCurrentIndex(list(self.pages).index(page_type))

    def _about(self) -> None:
        QMessageBox.about(
            self,
            "DeciCore",
            f"<b>DeciCore {mcda_core.__version__}</b><br>Aide à la décision multicritère.<br>"
            "EMP · Génie informatique · TP MOAD 2025-2026",
        )

    def _discard_ok(self) -> bool:
        if not self.controller.dirty:
            return True
        answer = QMessageBox.question(
            self,
            "DeciCore",
            "Le problème a des modifications non enregistrées. Les abandonner ?",
        )
        return answer == QMessageBox.StandardButton.Yes

    # ---------- synchronisation
    def _explorer_clicked(self, item: QTreeWidgetItem) -> None:
        if item.parent() is self.root:
            self.tabs.setCurrentIndex(self.root.indexOfChild(item))

    def _tab_changed(self, index: int) -> None:
        item = self.root.child(index)
        if item is not None:
            self.explorer.setCurrentItem(item)

    def _refresh(self) -> None:
        p = self.controller.problem
        star = " *" if self.controller.dirty else ""
        self.setWindowTitle(f"{p.name}{star} — DeciCore {mcda_core.__version__}")
        self.root.setText(0, p.name)
        report = self.controller.report
        errors = sum(1 for i in report.issues if i.level == Level.BLOCKING)
        warnings = sum(1 for i in report.issues if i.level == Level.WARNING)
        self.state.setText("Prêt" if errors == 0 else f"{errors} erreur(s) bloquante(s)")
        self.counts.setText(
            f"{len(p.alternatives)} alternatives · {len(p.criteria)} critères · "
            f"{errors} erreur(s) · {warnings} avertissement(s)   "
        )

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self._discard_ok():
            self.controller.close()  # libère le fichier SQLite
            event.accept()
        else:
            event.ignore()

    def _show_error(self, message: str) -> None:
        """Saisie refusée (nom en double, nombre illisible) : signalée sans fenêtre bloquante."""
        self.statusBar().showMessage(f"⚠ {message}", 8000)


def _scrollable(page: QWidget) -> QScrollArea:
    """Sur un petit écran (ou un affichage Windows agrandi à 125-150 %), la page défile au lieu
    d'imposer à la fenêtre une taille minimale plus grande que l'écran, qui l'empêcherait de
    s'ajuster en plein écran."""
    area = QScrollArea()
    area.setWidget(page)
    area.setWidgetResizable(True)
    area.setFrameShape(QScrollArea.Shape.NoFrame)
    return area
