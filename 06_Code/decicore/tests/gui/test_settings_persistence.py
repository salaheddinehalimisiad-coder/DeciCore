"""Réglages des méthodes conservés à l'enregistrement et remis à zéro entre deux problèmes."""

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.risk_pages import UncertaintyPage  # noqa: E402
from mcda_core.io.settings import ProblemSettings  # noqa: E402
from mcda_core.methods.electre import DEFAULTS as ELECTRE_DEFAULTS  # noqa: E402

ALL = ["SAW", "TOPSIS", "AHP", "ELECTRE II", "PROMETHEE II"]


@pytest.fixture
def controller(tmp_path):
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    c = ProjectController(tmp_path / "base.db")
    yield c
    c.close()


def _reopen(controller, tmp_path):
    """Enregistre, ferme la base, puis rouvre le problème dans un nouveau contrôleur."""
    controller.save()
    problem_id = controller.problem.id
    controller.close()
    other = ProjectController(tmp_path / "base.db")
    other.open_problem(problem_id)
    return other


def test_reopened_problem_gives_the_same_results(controller, tmp_path):
    controller.load_sample("car")  # AHP avec matrices de comparaison et méthode des colonnes
    controller.set_normalization("vectorielle")
    controller.set_electre_params(c_plus=0.9)
    before = [r.order for r in controller.run_methods(ALL)]
    reopened = _reopen(controller, tmp_path)
    try:
        assert reopened.normalization == "vectorielle"
        assert reopened.electre_params["c_plus"] == 0.9
        assert reopened.ahp_method == controller.ahp_method == "moyenne des colonnes"
        np.testing.assert_allclose(reopened.ahp_pairwise, controller.ahp_pairwise)
        assert reopened.ahp_alternatives is not None
        assert reopened.dataset is not None and reopened.dataset.key == "car"
        assert [r.order for r in reopened.run_methods(ALL)] == before
        assert not reopened.dirty
    finally:
        reopened.close()


def test_tree_and_uncertainty_settings_are_kept(controller, tmp_path):
    controller.load_sample("goferbroke")
    controller.run_uncertainty(0.7, False)
    value = controller.tree.value
    reopened = _reopen(controller, tmp_path)
    try:
        assert (reopened.alpha, reopened.gains) == (0.7, False)
        assert reopened.tree is not None and reopened.tree.value == pytest.approx(value)
    finally:
        reopened.close()


def test_settings_do_not_leak_into_the_next_problem(controller):
    controller.load_sample("supplier")
    controller.set_normalization("vectorielle")
    controller.set_electre_params(c_plus=0.9)
    controller.alpha, controller.gains = 0.9, False
    controller.new_problem()
    assert controller.normalization == "min-max"
    assert controller.electre_params == ELECTRE_DEFAULTS
    assert (controller.alpha, controller.gains) == (0.5, True)
    assert controller.tree is None and controller.dataset is None


def test_inconsistent_ahp_matrix_is_dropped_on_open(controller, tmp_path):
    controller.load_sample("supplier")
    controller.save()
    n = len(controller.problem.criteria)
    broken = ProblemSettings(ahp_criteria=np.ones((n + 1, n + 1)))
    controller.repository.save(controller.problem, broken)
    errors = []
    controller.error.connect(errors.append)
    controller.open_problem(controller.problem.id)
    assert controller.ahp_pairwise is None
    assert errors and "AHP" in errors[-1]


def test_uncertainty_page_shows_reopened_settings(controller):
    window = MainWindow(controller)
    page = window.pages[UncertaintyPage]
    controller.load_sample("launch")
    controller.run_uncertainty(0.8, False)
    controller.save()
    controller.new_problem()
    assert page.alpha.value() == pytest.approx(0.5)
    controller.open_problem(controller.repository.list_problems()[0][0])
    assert page.alpha.value() == pytest.approx(0.8)
    assert page.kind.currentData() is False
    controller.dirty = False
    window.close()


def test_unknown_normalization_is_refused(controller):
    controller.load_sample("supplier")
    with pytest.raises(ValueError, match="Normalisation inconnue"):
        controller.set_normalization("vecteur")
    assert controller.normalization == "min-max"


def test_unknown_saved_normalization_falls_back(controller):
    controller.load_sample("supplier")
    controller.save()
    controller.repository.save(controller.problem, ProblemSettings(normalization="vecteur"))
    errors = []
    controller.error.connect(errors.append)
    controller.open_problem(controller.problem.id)
    assert controller.normalization == "min-max"
    assert "normalisation inconnue" in errors[-1]
