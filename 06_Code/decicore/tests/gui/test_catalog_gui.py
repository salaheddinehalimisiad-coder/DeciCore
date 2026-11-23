"""Chaque jeu du catalogue se charge dans la fenêtre et se calcule de bout en bout."""

import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.analysis_pages import ParametersPage, WeightingPage  # noqa: E402
from mcda_app.views.risk_pages import TreePage, UncertaintyPage  # noqa: E402
from mcda_core.io.catalog import CATALOG  # noqa: E402
from mcda_core.model import ProblemKind  # noqa: E402


@pytest.fixture(scope="module")
def window():
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    box = QtWidgets.QMessageBox
    saved = box.warning, box.information, box.question
    messages: list[str] = []
    box.warning = staticmethod(lambda *a, **k: messages.append(str(a[2])))
    box.information = staticmethod(lambda *a, **k: messages.append(str(a[2])))
    box.question = staticmethod(lambda *a, **k: box.StandardButton.Yes)
    w = MainWindow(ProjectController(":memory:"))
    w.messages = messages
    yield w
    box.warning, box.information, box.question = saved
    w.controller.dirty = False
    w.close()
    app.processEvents()


def test_examples_menu_is_grouped_by_category(window):
    menu = next(a.menu() for a in window.menuBar().actions() if a.text() == "&Fichier")
    examples = next(a.menu() for a in menu.actions() if a.text().replace("&", "") == "Exemples")
    groups = {a.text(): [x.text() for x in a.menu().actions()] for a in examples.actions()}
    assert set(groups) == {"Jeux publiés", "Offres réelles", "Exemples pédagogiques"}
    assert sum(len(v) for v in groups.values()) == len(CATALOG)


@pytest.mark.parametrize("dataset", CATALOG, ids=[d.key for d in CATALOG])
def test_dataset_loads_and_runs(window, dataset):
    c = window.controller
    window.messages.clear()
    c.load_sample(dataset.key)
    assert not c.dirty
    assert c.dataset is dataset
    if dataset.key == "supplier":
        c.set_value("D", "C3", 13)
    if dataset.kind == ProblemKind.RISK:
        window.pages[UncertaintyPage].run()
        assert c.uncertainty is not None and c.uncertainty.evpi is not None
    else:
        window.run_methods()
        has_zero = bool((dataset.problem().matrix <= 0).any())
        assert len(c.results) == (4 if has_zero else 5)
        if has_zero:  # AHP en mode rapports refuse les valeurs nulles, avec une raison claire
            assert list(c.method_errors) == ["AHP"]
            assert "valeur nulle" in window.messages.pop()
    assert window.messages == []
    if dataset.tree is not None:
        assert c.tree is not None and c.tree.value is not None
        assert "Valeur de l'arbre" in window.pages[TreePage].policy.text()


def test_car_dataset_installs_ahp_settings(window):
    c = window.controller
    c.load_sample("car")
    assert c.ahp_method == "moyenne des colonnes"
    assert window.pages[ParametersPage].ahp_method.currentText() == "moyenne des colonnes"
    shown = window.pages[WeightingPage].matrix()
    assert np.allclose(shown, c.ahp_pairwise, rtol=1e-2)
    window.run_methods()
    ahp = next(r for r in c.results if r.method == "AHP")
    assert ahp.order == ["MIATA", "CIVIC", "SATURN", "ESCORT"]
    # Civic : 0,30 publié avec des poids arrondis à 0,3/0,6/0,1 ; 0,29 avec 0,32/0,56/0,12
    assert ahp.scores[0] == pytest.approx(0.29, abs=0.005)
    # modifier une valeur de Style abandonne la matrice de comparaison de cette colonne
    c.set_value("CIVIC", "STYLE", 0.2)
    assert c.ahp_alternatives[0] is None and c.ahp_alternatives[1] is not None


def test_changing_ahp_method_reapplies_weights(window):
    c = window.controller
    c.load_sample("car")
    before = c.problem.weights.copy()
    window.pages[ParametersPage].ahp_method.setCurrentText("vecteur propre")
    assert c.ahp_method == "vecteur propre"
    assert not np.allclose(before, c.problem.weights, atol=1e-6)
    assert c.problem.weights.sum() == pytest.approx(1)


def test_goferbroke_tree_in_window(window):
    window.controller.load_sample("goferbroke")
    assert window.controller.tree.value == pytest.approx(123)
    assert "Faire l'étude" in window.pages[TreePage].policy.text()
