"""Regression tests for the DeciCore professional UI/UX rebuild."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")
QtCore = pytest.importorskip("PySide6.QtCore")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.pages import MatrixPage, ResultsPage  # noqa: E402
from mcda_core.model import ProblemKind  # noqa: E402


@pytest.fixture
def window(monkeypatch, tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    box = QtWidgets.QMessageBox
    monkeypatch.setattr(box, "warning", lambda *a, **k: None)
    monkeypatch.setattr(box, "question", lambda *a, **k: box.StandardButton.Yes)
    w = MainWindow(ProjectController(tmp_path / "rebuild.db"))
    yield w
    w.controller.dirty = False
    w.close()
    app.processEvents()


def test_inspector_hidden_by_default_and_sidebar_collapsible(window):
    assert window.inspector.isHidden()
    assert not window.inspector_action.isChecked()
    assert not window.side.is_collapsed()
    window.sidebar_action.setChecked(False)
    assert window.side.is_collapsed()
    window.sidebar_action.setChecked(True)
    assert not window.side.is_collapsed()


def test_contextual_navigation_adapts_to_problem_kind(window):
    c = window.controller
    c.new_problem(ProblemKind.MULTICRITERIA)
    assert not window.explorer.items["matrix"].isHidden()
    assert window.explorer.items["uncertainty"].isHidden()
    assert window.explorer.items["tree"].isHidden()

    c.new_problem(ProblemKind.UNCERTAINTY)
    assert not window.explorer.items["uncertainty"].isHidden()
    assert window.explorer.items["weighting"].isHidden()

    c.new_problem(ProblemKind.RISK)
    assert not window.explorer.items["tree"].isHidden()
    assert window.explorer.items["matrix"].isHidden()


def test_matrix_missing_value_indicator_and_results_details_collapsed(window):
    c = window.controller
    c.load_sample("supplier")  # D x C3 is missing
    matrix_page = window.pages[MatrixPage]
    row_d = c.problem.alternative_ids.index("D")
    col_c3 = [crit.id for crit in c.problem.criteria].index("C3")
    idx = matrix_page.model.index(row_d, col_c3)
    assert matrix_page.model.data(idx, QtCore.Qt.ItemDataRole.DisplayRole) == "—"
    assert matrix_page.model.data(idx, QtCore.Qt.ItemDataRole.EditRole) == ""

    results_page = window.pages[ResultsPage]
    assert not results_page.details_section.toggle.isChecked()
