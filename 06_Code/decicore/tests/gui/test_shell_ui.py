"""Cadre de l'interface : Accueil, navigation par étapes avec états, panneau d'information,
accessibilité au clavier et libellés externalisés (français / arabe de droite à gauche)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
QtCore = pytest.importorskip("PySide6.QtCore")

from mcda_app import accessibility, i18n  # noqa: E402
from mcda_app.controllers.project import ProjectController, StepState  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.home_page import HomePage, featured  # noqa: E402
from mcda_app.views.pages import ProblemPage, ResultsPage  # noqa: E402
from mcda_core.model import ProblemKind  # noqa: E402


@pytest.fixture
def window(monkeypatch, tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "warning", lambda *a, **k: None)
    monkeypatch.setattr(box, "question", lambda *a, **k: box.StandardButton.Yes)
    w = MainWindow(ProjectController(tmp_path / "base.db"))
    yield w
    w.set_language("fr")
    w.controller.dirty = False
    w.close()
    app.processEvents()


def _state(window, key):
    return window.controller.step_state(key)


def test_starts_on_home_with_featured_samples(window):
    assert window.tabs.currentIndex() == 0
    assert window.tabs.tabBar().isHidden()  # plus d'onglets tronqués
    assert [d.key for d in featured()] == ["supplier", "laptops", "project"]
    home = window.pages[HomePage]
    home.sample_requested.emit("laptop")
    assert window.controller.problem.alternatives
    assert window.tabs.currentWidget().widget() is window.pages[ProblemPage]


def test_home_new_problem_by_kind(window):
    window.pages[HomePage].new_requested.emit(ProblemKind.UNCERTAINTY)
    assert window.controller.problem.kind == ProblemKind.UNCERTAINTY


def test_step_states_follow_the_data(window):
    c = window.controller
    assert _state(window, "alternatives") == StepState.TODO
    c.load_sample("supplier")  # D × Délai est vide dans ce jeu
    assert _state(window, "matrix") == StepState.ERROR
    assert _state(window, "alternatives") == StepState.VALID
    assert _state(window, "results") == StepState.TODO
    item = window.explorer.items["matrix"]
    assert "erreur" in item.toolTip(0)
    assert item.text(1) == "5×6"
    c.set_value("D", "C3", 13)
    assert _state(window, "matrix") in {StepState.VALID, StepState.WARNING}
    window.run_methods()
    assert _state(window, "results") == StepState.VALID
    assert _state(window, "comparison") == StepState.VALID
    assert "premier" in window.pages[ResultsPage].console.toPlainText()


def test_explorer_and_shortcuts_navigate(window):
    window.explorer.page_requested.emit("report")
    assert window.keys[window.tabs.currentIndex()] == "report"
    window.show_key("matrix")
    assert window.explorer.currentItem().text(0) == "Matrice"


def test_inspector_summarises_the_run(window):
    c = window.controller
    c.load_sample("supplier")
    c.set_value("D", "C3", 13)
    window.run_methods()
    text = window.inspector.ranking.text()
    assert all(a.name in text for a in c.problem.alternatives)
    assert "Spearman" in window.inspector.agreement.text()
    window.inspector_action.setChecked(True)
    assert not window.inspector.isHidden()
    window.inspector_action.setChecked(False)
    assert window.inspector.isHidden()


def test_saved_problems_listed(window):
    c = window.controller
    c.load_sample("supplier")
    c.save()
    [summary] = c.repository.summaries()
    assert (summary.alternatives, summary.criteria) == (5, 6)
    assert window.saved_problems.count() == 1
    window.saved_problems.open_requested.emit(summary.id)
    assert c.problem.id == summary.id


def test_buttons_have_mnemonics_and_names(window):
    buttons = [b for b in window.findChildren(QtWidgets.QPushButton) if b.text()]
    assert buttons
    assert sum("&" in b.text() for b in buttons) / len(buttons) > 0.8  # noqa: PLR2004
    assert all(b.accessibleName() for b in buttons)
    assert accessibility.add_mnemonic("Ajouter", set()) == "A&jouter"  # « a » : menu Aide
    assert accessibility.add_mnemonic("&Déjà", set()) == "&Déjà"
    assert accessibility.plain("&Ouvrir") == "Ouvrir"


def test_switch_to_arabic_right_to_left_and_back(window):
    window.set_language("ar")
    app = QtWidgets.QApplication.instance()
    assert app.layoutDirection() == QtCore.Qt.LayoutDirection.RightToLeft
    menus = [a.text() for a in window.menuBar().actions()]
    assert "ملف" in menus
    assert window.explorer.items["matrix"].text(0) == "المصفوفة"
    assert i18n.tr("Ouvrir (Ctrl+O)") == "فتح (Ctrl+O)"
    window.set_language("fr")
    assert app.layoutDirection() == QtCore.Qt.LayoutDirection.LeftToRight
    assert window.menuBar().actions()[0].text() == "&Fichier"
    assert window.explorer.items["matrix"].text(0) == "Matrice"


def test_unknown_language_falls_back_to_french(window):
    window.set_language("xx")
    assert i18n.current() == "fr"
    with pytest.raises(ValueError, match="inconnue"):
        i18n.set_language("xx")
    assert i18n.tr("Texte absent du catalogue", "ar") == "Texte absent du catalogue"
