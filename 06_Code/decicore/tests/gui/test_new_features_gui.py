"""Fonctions ajoutées pour couvrir le cahier des charges : entropie, import CSV/JSON, export JSON,
duplication, graphiques radar et carte de chaleur, sensibilité ±x %."""

import json
import os

import numpy as np
import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.charts import RadarChart, RankHeatmap, rank_color  # noqa: E402
from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.analysis_pages import (  # noqa: E402
    ComparisonPage,
    SensitivityPage,
    WeightingPage,
)
from mcda_app.views.pages import ResultsPage  # noqa: E402
from mcda_app.views.risk_pages import ReportPage  # noqa: E402
from mcda_app.workers import busy, run_in_background, wait_for_tasks  # noqa: E402
from mcda_core.io.csv_import import write_csv_template  # noqa: E402


@pytest.fixture
def window(monkeypatch, tmp_path):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    box = QtWidgets.QMessageBox
    messages: list[str] = []
    monkeypatch.setattr(box, "warning", lambda *a, **k: messages.append(str(a[2])))
    monkeypatch.setattr(box, "question", lambda *a, **k: box.StandardButton.Yes)
    c = ProjectController(tmp_path / "base.db")
    c.load_sample("supplier")
    c.set_value("D", "C3", 13)  # le jeu laisse cette cellule vide pour illustrer V-03
    w = MainWindow(c)
    w.messages = messages
    yield w
    c.dirty = False
    w.close()
    app.processEvents()


def _choose(monkeypatch, path, save=False):
    name = "getSaveFileName" if save else "getOpenFileName"
    monkeypatch.setattr(QtWidgets.QFileDialog, name, lambda *a, **k: (str(path), ""))


def _grab(widget, size=(700, 420)):
    widget.resize(*size)
    return widget.grab()  # exécute paintEvent hors écran


def test_entropy_button_sets_weights_and_can_be_undone(window):
    c = window.controller
    before = c.problem.weights.copy()
    window.pages[WeightingPage].apply_entropy()
    assert c.problem.weights.sum() == pytest.approx(1.0)
    assert not np.allclose(c.problem.weights, before)
    assert "entropie" in window.pages[WeightingPage].summary.text()
    c.undo_stack.undo()
    np.testing.assert_allclose(c.problem.weights, before)


def test_entropy_refused_with_missing_value(window):
    c = window.controller
    c.set_value(c.problem.alternative_ids[0], c.problem.criteria[0].id, None)
    window.pages[WeightingPage].apply_entropy()
    assert window.messages and "manquantes" in window.messages[-1]


def test_import_csv_and_json_through_menu(window, tmp_path, monkeypatch):
    _choose(monkeypatch, write_csv_template(tmp_path / "achat.csv"))
    window.import_excel()
    assert window.controller.problem.name == "achat"
    assert window.controller.dirty

    path = tmp_path / "copie.json"
    _choose(monkeypatch, path, save=True)
    window.export_problem_json()
    assert json.loads(path.read_text(encoding="utf-8"))["problem"]["name"] == "achat"

    window.controller.load_sample("laptop")
    _choose(monkeypatch, path)
    window.import_excel()
    assert window.controller.problem.name == "achat"


def test_import_reports_bad_files(window, tmp_path, monkeypatch):
    bad = tmp_path / "faux.json"
    bad.write_text("[]", encoding="utf-8")
    _choose(monkeypatch, bad)
    window.import_excel()
    assert window.messages and "objet JSON" in window.messages[-1]
    other = tmp_path / "data.txt"
    other.write_text("x", encoding="utf-8")
    _choose(monkeypatch, other)
    window.import_excel()
    assert "non pris en charge" in window.messages[-1]


def test_duplicate_problem(window):
    c = window.controller
    original_id, name = c.problem.id, c.problem.name
    window.duplicate()
    assert c.problem.id != original_id
    assert c.problem.name == f"{name} (copie)"
    assert c.dirty


def test_results_json_and_charts_after_run(window, tmp_path, monkeypatch):
    window.run_methods()
    results = window.pages[ResultsPage]
    assert results.radar.series  # profils tracés, mieux classée en premier
    _grab(results.radar)
    comparison = window.pages[ComparisonPage]
    assert comparison.heatmap.rows
    assert comparison.spearman.rowCount() == len(window.controller.consensus.methods)
    assert "consensus" in comparison.verdict.text()
    _grab(comparison.heatmap)
    target = window.pages[ReportPage].save_json(str(tmp_path / "r.json"))
    doc = json.loads(target.read_text(encoding="utf-8"))
    assert doc["aggregation"]["order"] == window.controller.consensus.order


def test_relative_sweep_from_page(window):
    page = window.pages[SensitivityPage]
    page.criterion.setCurrentIndex(0)
    page.span.setCurrentIndex(page.span.count() - 1)  # ± 50 %
    page._sweep()
    assert page.chart.sweep is not None
    current = page.chart.sweep.current_weight
    assert page.chart.sweep.values.max() <= current * 1.5 + 1e-9


def test_monte_carlo_error_is_reported(window):
    window.controller.set_value("A", "C1", None)
    window.pages[SensitivityPage]._monte_carlo()
    assert window.messages and "bloquantes" in window.messages[-1]


def test_worker_reports_errors_and_results():
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    got: list[object] = []
    run_in_background(lambda: 6 * 7, got.append, got.append)
    run_in_background(lambda: 1 / 0, got.append, got.append)
    assert wait_for_tasks()
    assert 42 in got  # noqa: PLR2004
    assert any(isinstance(x, ZeroDivisionError) for x in got)
    assert not busy()


def test_charts_empty_states():
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    radar, heatmap = RadarChart(), RankHeatmap()
    radar.show_profiles(["a", "b"], ["x"], np.ones((1, 2)), [0])  # moins de 3 axes
    heatmap.show_ranks([], [], None)
    _grab(radar)
    _grab(heatmap)
    assert rank_color(1, 1).name() == rank_color(1, 5).name()
