"""Défauts trouvés pendant la revue de code : chaque test échouait sur l'ancienne version."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
QtCore = pytest.importorskip("PySide6.QtCore")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.models import AlternativesModel, CriteriaModel, MatrixModel  # noqa: E402
from mcda_app.views.pages import CriteriaPage  # noqa: E402
from mcda_core.model import ProblemKind  # noqa: E402

EDIT = QtCore.Qt.ItemDataRole.EditRole


@pytest.fixture
def controller():
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    c = ProjectController(":memory:")
    c.load_sample()
    c.set_value("D", "C3", 13)
    errors: list[str] = []
    c.error.connect(errors.append)
    c.errors = errors
    yield c
    c.close()


def test_metadata_edit_keeps_results(controller):
    controller.run_methods(["SAW"])
    controller.update_metadata(name="Achat 2027", decision_maker="Service achats")
    assert controller.results and controller.dirty
    assert controller.problem.name == "Achat 2027"
    with pytest.raises(ValueError):
        controller.update_metadata(kind=ProblemKind.RISK)  # passe par set_kind


def test_kind_change_clears_results(controller):
    controller.run_methods(["SAW"])
    controller.set_kind(ProblemKind.UNCERTAINTY)
    assert controller.results == []


def test_edit_clears_displayed_results(controller):
    seen = []
    controller.results_changed.connect(seen.append)
    controller.run_methods(["SAW"])
    controller.set_value("A", "C1", 4100)
    assert seen[-1] == []  # la vue est prévenue, elle n'affiche plus l'ancien classement


def test_new_alternative_and_criterion_never_clash(controller):
    controller.add_alternative("Z", "Alternative F")  # nom que le bouton aurait proposé
    for _ in range(3):
        controller.new_alternative()
        controller.new_criterion()
    names = [a.name.casefold() for a in controller.problem.alternatives]
    criteria = [c.name.casefold() for c in controller.problem.criteria]
    assert len(set(names)) == len(names) and len(set(criteria)) == len(criteria)


def test_table_rename_to_duplicate_is_refused(controller):
    model = AlternativesModel(controller)
    taken = controller.problem.alternatives[1].name
    assert not model.setData(model.index(0, 1), taken, EDIT)
    assert controller.problem.alternatives[0].name != taken
    assert controller.errors and "déjà utilisé" in controller.errors[-1]
    assert model.setData(model.index(0, 1), "Fournisseur renommé", EDIT)


def test_criteria_model_reads_french_numbers(controller):
    model = CriteriaModel(controller)
    assert model.setData(model.index(0, 5), "0,35", EDIT)
    assert controller.problem.criteria[0].weight == pytest.approx(0.35)
    assert not model.setData(model.index(0, 5), "beaucoup", EDIT)
    assert "n'est pas un nombre" in controller.errors[-1]


def test_matrix_accepts_thousands_separators(controller):
    model = MatrixModel(controller)
    assert model.setData(model.index(0, 0), "4 250", EDIT)  # copié depuis Excel
    assert controller.problem.value_at(0, 0) == 4250
    assert model.data(model.index(0, 0), EDIT) == "4 250"


def test_criteria_page_reacts_once_per_selection(controller, monkeypatch):
    page = CriteriaPage(controller)
    calls = []
    monkeypatch.setattr(page, "_load_selected", lambda: calls.append(1))
    for _ in range(3):  # trois ajouts : avant, chacun ajoutait un branchement de plus
        controller.new_criterion()
    calls.clear()
    page.view.selectionModel().currentRowChanged.emit(
        page.view.model().index(1, 0), page.view.model().index(0, 0)
    )
    assert len(calls) == 1


def test_window_shows_refused_input_and_closes_database(controller, monkeypatch):
    window = MainWindow(controller)
    controller.error.emit("Nom déjà utilisé : X")
    assert "déjà utilisé" in window.statusBar().currentMessage()
    closed = []
    monkeypatch.setattr(controller, "close", lambda: closed.append(True))
    controller.dirty = False
    window.close()
    assert closed == [True]


def test_window_fits_small_screens(controller):
    """Écran de portable agrandi à 150 % : la zone utile descend vers 1280 × 670.
    Les pages défilent, la fenêtre ne doit jamais exiger plus que cela."""
    window = MainWindow(controller)
    minimum = window.minimumSizeHint()
    assert minimum.width() <= 1024 and minimum.height() <= 600
    last = list(window.pages)[-1]
    window.show_page(last)
    assert window.tabs.currentIndex() == len(window.pages) - 1
    controller.dirty = False
    window.close()
