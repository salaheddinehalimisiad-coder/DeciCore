"""Écrans du sprint 3 pilotés hors écran (les boîtes modales sont neutralisées)."""

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.analysis_pages import (  # noqa: E402
    ComparisonPage,
    ParametersPage,
    SensitivityPage,
    WeightingPage,
    parse_saaty,
    saaty_text,
)
from mcda_app.workers import wait_for_tasks  # noqa: E402


@pytest.fixture
def window(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    warnings = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    c = ProjectController(":memory:")
    c.load_sample()
    c.set_value("D", "C3", 13)
    w = MainWindow(c)
    w.warnings = warnings
    yield w
    c.dirty = False
    w.close()
    app.processEvents()


@pytest.mark.parametrize(
    ("text", "value"), [("3", 3), ("1/3", 1 / 3), ("0,5", 0.5), ("1/1,5", 2 / 3)]
)
def test_parse_saaty(text, value):
    assert parse_saaty(text) == pytest.approx(value)
    assert parse_saaty(saaty_text(value)) == pytest.approx(value, rel=1e-2)


@pytest.mark.parametrize("text", ["12", "0", "a", "1/2/3"])
def test_parse_saaty_rejects(text):
    with pytest.raises((ValueError, ZeroDivisionError)):
        parse_saaty(text)


def test_comparison_after_run(window):
    window.run_methods()
    page = window.pages[ComparisonPage]
    assert window.controller.consensus.order[:2] == ["C", "E"]
    assert "Fournisseur C" in page.verdict.text()
    assert page.table.rowCount() == 5


def test_weighting_edit_reciprocal_and_apply(window):
    page = window.pages[WeightingPage]
    page.table.item(0, 1).setText("3")
    assert page.table.item(1, 0).text() == "1/3"
    page._apply()
    assert window.controller.ahp_pairwise is not None
    assert window.controller.problem.weights.sum() == pytest.approx(1)
    assert window.controller.problem.weights[0] > window.controller.problem.weights[1]
    # une saisie manuelle de poids désactive la matrice AHP
    window.controller.update_criterion("C1", weight=0.25)
    assert window.controller.ahp_pairwise is None


def test_inconsistent_matrix_warns(window):
    page = window.pages[WeightingPage]
    page.table.item(0, 1).setText("9")
    page.table.item(1, 2).setText("9")
    page.table.item(0, 2).setText("1/9")
    page._apply()
    assert any("CR" in w for w in window.warnings)


def test_electre_thresholds_are_checked(window):
    page = window.pages[ParametersPage]
    page.spins["c_minus"].setValue(0.95)
    page._electre("c_minus")
    assert "concordance" in page.electre_error.text().lower()
    assert window.controller.electre_params["c_minus"] == 0.65


def test_promethee_params_reach_the_method(window):
    window.controller.update_criterion("C1", preference_type=3, p=500.0)
    params = window.controller.method_params()["PROMETHEE II"]
    assert params["functions"][0] == 3
    assert params["p"][0] == 500.0
    window.run_methods()
    assert "PROMETHEE II" in window.controller.consensus.methods


def test_sensitivity_page(window):
    page = window.pages[SensitivityPage]
    page.method.setCurrentText("PROMETHEE II")
    page.criterion.setCurrentIndex(0)
    page._sweep()
    assert "reste premier" in page.sweep_text.text()
    page.samples.setValue(100)
    page._monte_carlo()
    assert wait_for_tasks()  # calcul dans un thread de travail (ENF-06)
    assert "Indice de stabilité" in page.robustness_text.text()
    assert page.run_button.isEnabled()
    shares = [page.acceptability.item(3, r).text() for r in range(5)]
    assert page.acceptability.rowCount() == 5
    assert any("%" in s for s in shares)


def test_sensitivity_blocked_when_data_missing(window):
    window.controller.set_value("D", "C3", None)
    window.pages[SensitivityPage]._sweep()
    assert window.warnings
    assert np.isnan(window.controller.problem.get_value("D", "C3"))
