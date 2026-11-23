"""Tests de l'interface hors écran (QT_QPA_PLATFORM=offscreen)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QtWidgets.QApplication.instance() or QtWidgets.QApplication([])


@pytest.fixture
def controller(app):
    c = ProjectController(":memory:")
    c.load_sample()
    yield c
    c.close()


def test_run_is_blocked_until_gap_is_filled(controller):
    with pytest.raises(ValueError):
        controller.run_methods(["SAW"])
    controller.set_value("D", "C3", 13)
    results = controller.run_methods(["SAW", "TOPSIS"])
    assert results[0].order == ["C", "E", "A", "B", "D"]
    assert results[1].order == ["E", "C", "A", "B", "D"]


def test_any_change_clears_results(controller):
    controller.set_value("D", "C3", 13)
    controller.run_methods(["SAW"])
    controller.set_value("A", "C1", 4100)
    assert controller.results == []


def test_save_and_reopen(controller):
    controller.set_value("D", "C3", 13)
    controller.save()
    [(pid, _name)] = controller.repository.list_problems()
    controller.new_problem()
    controller.open_problem(pid)
    assert controller.problem.get_value("D", "C3") == 13
    assert not controller.dirty


def test_main_window_builds_and_tracks_status(controller):
    window = MainWindow(controller)
    assert window.tabs.count() == 13  # Accueil + 12 écrans
    assert "1 erreur" in window.counts.text()
    controller.set_value("D", "C3", 13)
    assert "0 erreur" in window.counts.text()
    window.tabs.setCurrentIndex(7)
    assert window.explorer.currentItem().text(0) == "Résultats"
    window.controller.dirty = False
    window.close()
