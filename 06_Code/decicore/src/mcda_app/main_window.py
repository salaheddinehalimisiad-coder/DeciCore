"""Fenêtre principale (maquettes 01 à 12).

Disposition : barre d'activité et explorateur des étapes à gauche (icône d'état de chaque étape,
§ 11 du cahier des charges), écran courant au centre, panneau d'information à droite, barre
d'outils en haut et barre d'état en bas. Les écrans sont empilés dans un QTabWidget dont la barre
d'onglets est masquée : la navigation passe par l'explorateur, le menu Affichage et Ctrl+0…9.
"""

from __future__ import annotations

import platform
from pathlib import Path

import numpy as np
from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QScrollArea,
    QSplitter,
    QTabWidget,
    QToolBar,
    QToolButton,
    QWidget,
)

import mcda_core
from mcda_app import accessibility, i18n
from mcda_app.controllers.project import IMPORT_FORMATS, ProjectController
from mcda_app.icons import icon
from mcda_app.views.analysis_pages import (
    ComparisonPage,
    ParametersPage,
    SensitivityPage,
    WeightingPage,
)
from mcda_app.views.common import Page
from mcda_app.views.home_page import HomePage
from mcda_app.views.pages import (
    AlternativesPage,
    CriteriaPage,
    MatrixPage,
    ProblemPage,
    ResultsPage,
)
from mcda_app.views.risk_pages import ReportPage, TreePage, UncertaintyPage
from mcda_app.views.shell import Inspector, RunHistory, SavedProblems, SidePanel, StepNavigator
from mcda_core.io.catalog import by_category
from mcda_core.io.csv_import import write_csv_template
from mcda_core.io.excel_import import ExcelImportError, write_template
from mcda_core.io.json_io import DataImportError
from mcda_core.model import ProblemKind
from mcda_core.validation import Level

# clé d'étape (navigation), type d'écran, titre
SCREENS: tuple[tuple[str, type[Page], str], ...] = (
    ("home", HomePage, "Accueil"),
    ("problem", ProblemPage, "Problème"),
    ("alternatives", AlternativesPage, "Alternatives"),
    ("criteria", CriteriaPage, "Critères"),
    ("weighting", WeightingPage, "Pondération"),
    ("matrix", MatrixPage, "Matrice"),
    ("parameters", ParametersPage, "Paramètres"),
    ("results", ResultsPage, "Résultats"),
    ("comparison", ComparisonPage, "Comparaison"),
    ("sensitivity", SensitivityPage, "Sensibilité"),
    ("uncertainty", UncertaintyPage, "Incertitude"),
    ("tree", TreePage, "Arbre"),
    ("report", ReportPage, "Rapport"),
)
NARROW_SCREEN = 1280  # en dessous, le panneau d'information démarre masqué


class MainWindow(QMainWindow):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.settings = QSettings(
            QSettings.Format.IniFormat, QSettings.Scope.UserScope, "EMP", "DeciCore"
        )
        self.fit_to_screen()

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.tabBar().hide()  # navigation : explorateur, menu Affichage, Ctrl+0…9
        self.pages: dict[type[Page], Page] = {}
        self.keys: list[str] = []
        for key, page_type, title in SCREENS:
            page = page_type(controller)  # type: ignore[call-arg]
            self.pages[page_type] = page
            self.keys.append(key)
            self.tabs.addTab(_scrollable(page), title)
        self._connect_home()

        self.explorer = StepNavigator(controller)
        self.explorer.page_requested.connect(self.show_key)
        self.saved_problems = SavedProblems(controller)
        self.saved_problems.open_requested.connect(self.open_problem)
        self.history = RunHistory(controller)
        self.side = SidePanel([
            ("Explorateur", "folder", self.explorer),
            ("Problèmes enregistrés", "db", self.saved_problems),
            ("Historique des calculs", "history", self.history),
        ])  # fmt: skip
        self.inspector = Inspector(controller)
        self.tabs.currentChanged.connect(self._tab_changed)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.side)
        splitter.addWidget(self.tabs)
        splitter.addWidget(self.inspector)
        splitter.setStretchFactor(1, 1)
        splitter.setCollapsible(1, False)
        splitter.setSizes([230, 1200, 260])
        self.setCentralWidget(splitter)

        self._build_actions()
        self._build_status_bar()

        controller.problem_changed.connect(self._refresh)
        controller.validation_changed.connect(lambda _r: self._refresh())
        controller.params_changed.connect(self._refresh)
        controller.saved.connect(lambda msg: self.statusBar().showMessage(msg, 4000))
        controller.error.connect(self._show_error)
        controller.validate()
        self._refresh()
        # Inspector is an optional contextual drawer, hidden by default
        self.inspector_action.setChecked(False)
        self.inspector.setVisible(False)
        accessibility.apply(self)
        self.set_language(str(self.settings.value("language", "fr")))
        self.show_key("home")

    # ---------- disposition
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

    def _connect_home(self) -> None:
        home = self.pages[HomePage]
        assert isinstance(home, HomePage)
        home.new_requested.connect(self._new_kind)
        home.open_requested.connect(self.open_problem)
        home.browse_requested.connect(self._open)
        home.import_requested.connect(self.import_excel)
        home.sample_requested.connect(self._sample)

    def _build_status_bar(self) -> None:
        bar = self.statusBar()
        base = self.controller.repository.engine.url.database or ":memory:"
        self.database = QLabel(f"⛁ {Path(base).name if base != ':memory:' else 'en mémoire'}")
        self.database.setToolTip(f"Base de données : {base}")
        self.state = QLabel()
        self.counts = QLabel()
        self.settings_label = QLabel()
        versions = f"Python {platform.python_version()} · NumPy {np.__version__}"
        self.language_label = QLabel()
        bar.addWidget(self.database)
        bar.addWidget(self.state, 1)
        bar.addPermanentWidget(self.counts)
        bar.addPermanentWidget(self.settings_label)
        bar.addPermanentWidget(QLabel(versions))
        bar.addPermanentWidget(self.language_label)

    # ---------- actions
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

    def _action(
        self, text: str, slot: object, shortcut: str = "", icon_name: str = "", tip: str = ""
    ) -> QAction:
        a = QAction(text, self)
        if icon_name:
            a.setIcon(icon(icon_name))
        if shortcut:
            a.setShortcut(QKeySequence(shortcut))
        a.setToolTip(tip or text.replace("&", "").rstrip("…") + (f" ({shortcut})" if shortcut
                                                                   else ""))  # fmt: skip
        a.triggered.connect(slot)
        return a

    def _build_actions(self) -> None:
        action = self._action
        new = action("&Nouveau", self._new, "Ctrl+N", "new")
        open_ = action("&Ouvrir…", self._open, "Ctrl+O", "open")
        save = action("&Enregistrer", self._save, "Ctrl+S", "save")
        quit_ = action("&Quitter", self.close, "Ctrl+Q")
        import_ = action("&Importer (Excel, CSV, JSON)…", self.import_excel, "Ctrl+I", "upload")
        validate = action("&Vérifier les données", self._validate, "F7", "check")
        run = action("&Lancer les méthodes", self.run_methods, "F5", "play")
        run.setIcon(icon("play", "#ffffff"))
        self._build_history_actions()
        report = self.pages[ReportPage]
        assert isinstance(report, ReportPage)
        pdf = action("Exporter le rapport &PDF…", lambda _c=False: report.save_pdf(), "Ctrl+P",
                     "download")  # fmt: skip
        excel = action("Exporter en E&xcel…", lambda _c=False: report.save_excel(), "Ctrl+E")
        json_ = action("Exporter les résultats en &JSON…", lambda _c=False: report.save_json())

        file_menu = self.menuBar().addMenu("&Fichier")
        for a in (new, open_, save):
            file_menu.addAction(a)
        file_menu.addAction(action("&Dupliquer le problème", self.duplicate, "Ctrl+D"))
        samples = file_menu.addMenu(icon("sample"), "E&xemples")
        samples.setToolTipsVisible(True)
        for category, datasets in by_category().items():
            submenu = samples.addMenu(category.value)
            submenu.setToolTipsVisible(True)
            for dataset in datasets:
                entry = action(dataset.title, lambda _=False, k=dataset.key: self._sample(k))
                entry.setToolTip(f"Source : {dataset.source}")
                submenu.addAction(entry)
        file_menu.addSeparator()
        file_menu.addAction(import_)
        file_menu.addAction(action("Exporter le problème en JSON…", self.export_problem_json))
        templates = file_menu.addMenu("Modèles à remplir")
        templates.addAction(action("Modèle Excel…", self.save_template))
        templates.addAction(action("Modèle CSV…", self.save_csv_template))
        file_menu.addSeparator()
        for a in (pdf, excel, json_):
            file_menu.addAction(a)
        file_menu.addSeparator()
        file_menu.addAction(quit_)

        edit_menu = self.menuBar().addMenu("É&dition")
        edit_menu.addAction(self.undo_action)
        edit_menu.addAction(self.redo_action)
        analysis = self.menuBar().addMenu("A&nalyse")
        analysis.addAction(validate)
        analysis.addAction(run)
        self._build_view_menu()
        help_menu = self.menuBar().addMenu("&Aide")
        help_menu.addAction(action("Raccourcis clavier", self._shortcuts, "F1"))
        help_menu.addAction(action("À propos de DeciCore", self._about))

        export_menu = QMenu(self)
        for a in (pdf, excel, json_):
            export_menu.addAction(a)
        self._build_toolbar([new, open_, save], [import_, validate, run], export_menu)

    def _build_view_menu(self) -> None:
        view = self.menuBar().addMenu("A&ffichage")
        steps = view.addMenu("Aller à l'étape")
        for number, (key, _type, title) in enumerate(SCREENS):
            shortcut = f"Ctrl+{number}" if number <= 9 else ""  # noqa: PLR2004
            steps.addAction(self._action(title, lambda _c=False, k=key: self.show_key(k),
                                         shortcut))  # fmt: skip
        view.addSeparator()
        self.sidebar_action = QAction(icon("folder"), "Barre &latérale", self)
        self.sidebar_action.setShortcut(QKeySequence("Ctrl+B"))
        self.sidebar_action.setToolTip("Réduire ou déplier la barre latérale (Ctrl+B)")
        self.sidebar_action.setCheckable(True)
        self.sidebar_action.setChecked(True)
        self.sidebar_action.toggled.connect(lambda on: self.side.set_collapsed(not on))
        view.addAction(self.sidebar_action)
        self.inspector_action = QAction(icon("panel"), "Panneau d'&information", self)
        self.inspector_action.setShortcut(QKeySequence("F9"))
        self.inspector_action.setToolTip("Inspecteur contextuel (F9)")
        self.inspector_action.setCheckable(True)
        self.inspector_action.setChecked(False)
        self.inspector_action.toggled.connect(self._toggle_inspector)
        view.addAction(self.inspector_action)
        view.addAction(self._action("&Plein écran", self.toggle_full_screen, "F11"))
        view.addSeparator()
        languages = view.addMenu("&Langue")
        self.language_group = QActionGroup(self)
        for code, label in i18n.LANGUAGES.items():
            entry = self._action(label, lambda _c=False, c=code: self.set_language(c))
            entry.setCheckable(True)
            entry.setData(code)
            self.language_group.addAction(entry)
            languages.addAction(entry)

    def _build_toolbar(self, files: list[QAction], work: list[QAction], export_menu: QMenu) -> None:
        """Fichiers (icônes) | annuler, rétablir | importer, vérifier, lancer (bouton principal)
        | exporter (menu PDF, Excel, JSON)."""
        bar = QToolBar("Outils")
        bar.setObjectName("mainToolbar")
        bar.setMovable(False)
        bar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        for a in files:
            bar.addAction(a)
        bar.addSeparator()
        bar.addAction(self.undo_button)
        bar.addAction(self.redo_button)
        bar.addSeparator()
        for a in work:
            bar.addAction(a)
            button = bar.widgetForAction(a)
            if isinstance(button, QToolButton):
                button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        primary = bar.widgetForAction(work[-1])
        if primary is not None:
            primary.setObjectName("primary")
        bar.addSeparator()
        export = QToolButton()
        export.setText("Exporter")
        export.setIcon(icon("download"))
        export.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        export.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        export.setMenu(export_menu)
        export.setToolTip("Exporter le rapport (PDF), les résultats (Excel, JSON)")
        export.setAccessibleName("Exporter")
        bar.addWidget(export)
        spacer = QWidget()
        spacer.setSizePolicy(
            spacer.sizePolicy().horizontalPolicy().Expanding,
            spacer.sizePolicy().verticalPolicy(),
        )
        bar.addWidget(spacer)
        bar.addAction(self.inspector_action)
        self.addToolBar(bar)

    # ---------- commandes
    def _new(self) -> None:
        self._new_kind(ProblemKind.MULTICRITERIA)

    def _new_kind(self, kind: ProblemKind) -> None:
        if self._discard_ok():
            self.controller.new_problem(kind)
            self.show_page(ProblemPage)

    def _sample(self, name: str) -> None:
        if self._discard_ok():
            self.controller.load_sample(name)
            self.show_page(ProblemPage)

    def open_problem(self, problem_id: str) -> None:
        if self._discard_ok():
            self.controller.open_problem(problem_id)
            self.show_page(ProblemPage)

    def import_excel(self) -> None:
        """Fichier → Importer : Excel, CSV ou JSON ; toutes les erreurs du fichier en une fois."""
        if not self._discard_ok():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Importer un problème", "", IMPORT_FORMATS)
        if not path:
            return
        try:
            self.controller.import_file(path)
        except (ExcelImportError, DataImportError, ValueError) as error:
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

    def save_csv_template(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Modèle CSV", "modele_decicore.csv",
                                              "CSV (*.csv)")  # fmt: skip
        if path:
            write_csv_template(path)
            self.statusBar().showMessage(f"Modèle enregistré : {path}", 6000)

    def export_problem_json(self) -> None:
        safe = "".join(ch if ch.isalnum() else "_" for ch in self.controller.problem.name)
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le problème", f"{safe}.json",
                                              "JSON (*.json)")  # fmt: skip
        if path:
            target = self.controller.export_problem_json(path)
            self.statusBar().showMessage(f"Problème exporté : {target.name}", 6000)

    def duplicate(self) -> None:
        """Fichier → Dupliquer : copie à enregistrer sous un nouvel identifiant (EF-01)."""
        if self._discard_ok():
            self.controller.duplicate_problem()
            self.statusBar().showMessage("Copie créée : pensez à l'enregistrer.", 6000)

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
            self.show_page(ProblemPage)

    def _save(self) -> None:
        self.controller.save()

    def _validate(self) -> None:
        self.controller.validate()
        self.show_page(MatrixPage)

    def run_methods(self) -> None:
        """F5 : affiche l'écran Résultats et lance les méthodes cochées."""
        page = self.pages[ResultsPage]
        assert isinstance(page, ResultsPage)
        self.show_page(ResultsPage)
        self.statusBar().showMessage("Calcul des méthodes en cours…")
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            page.run()
        finally:
            QApplication.restoreOverrideCursor()
        if self.controller.results:
            self.statusBar().showMessage(
                f"{len(self.controller.results)} méthode(s) calculée(s).", 5000
            )

    def show_page(self, page_type: type) -> None:
        """Affiche l'écran d'une page (les pages sont dans des zones défilantes)."""
        self.tabs.setCurrentIndex(list(self.pages).index(page_type))

    def show_key(self, key: str) -> None:
        if key in self.keys:
            self.tabs.setCurrentIndex(self.keys.index(key))

    def _toggle_inspector(self, visible: bool) -> None:
        self.inspector.setVisible(visible)

    def set_language(self, code: str) -> None:
        """Français ou arabe (de droite à gauche) : libellés externalisés (ENF-07)."""
        if code not in i18n.LANGUAGES:
            code = "fr"
        i18n.set_language(code)
        self.settings.setValue("language", code)
        for entry in self.language_group.actions():
            entry.setChecked(entry.data() == code)
        self._translate()

    def _translate(self) -> None:
        i18n.apply(self)
        self.inspector.refresh()
        self.language_label.setText(i18n.current().upper())

    def _shortcuts(self) -> None:
        rows = "".join(f"<tr><td><b>{k}</b></td><td>&nbsp;&nbsp;{t}</td></tr>"
                       for k, t in Inspector.SHORTCUTS)  # fmt: skip
        QMessageBox.information(self, "Raccourcis clavier", f"<table>{rows}</table>")

    def _about(self) -> None:
        QMessageBox.about(
            self,
            "DeciCore",
            f"<b>DeciCore {mcda_core.__version__}</b><br>"
            "Logiciel d'aide à la décision multicritère.<br>"
            "EMP · Génie informatique · Option SIAD · 2026-2027<br>"
            "HALIMI Mohamed Salah Eddine · MEHALAIN Souha Djihane · KHEDROUCH Djassim",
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
    def _tab_changed(self, index: int) -> None:
        if 0 <= index < len(self.keys):
            self.explorer.select(self.keys[index])
            if i18n.current() != "fr":
                QTimer.singleShot(0, self._translate)  # textes recalculés par l'écran

    def _refresh(self) -> None:
        c, p = self.controller, self.controller.problem
        star = " *" if c.dirty else ""
        self.setWindowTitle(f"{p.name}{star} — DeciCore {mcda_core.__version__}")
        report = c.report
        errors = sum(1 for i in report.issues if i.level == Level.BLOCKING)
        warnings = sum(1 for i in report.issues if i.level == Level.WARNING)
        self.state.setText("Prêt" if errors == 0 else f"{errors} erreur(s) bloquante(s)")
        self.counts.setText(
            f"{len(p.alternatives)} alternatives × {len(p.criteria)} critères · "
            f"✖ {errors} erreur(s) · ⚠ {warnings} avertissement(s)"
        )
        self.settings_label.setText(f"Normalisation : {c.normalization}")
        if i18n.current() != "fr":
            QTimer.singleShot(0, self._translate)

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
