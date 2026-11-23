"""Import Excel depuis l'application : succès, erreurs lisibles, modèle à remplir."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_core.io.catalog import BY_KEY  # noqa: E402
from mcda_core.io.excel import export_workbook  # noqa: E402
from mcda_core.io.excel_import import ExcelImportError, read_workbook  # noqa: E402
from mcda_core.recommendation.report import ReportData  # noqa: E402


@pytest.fixture
def window(tmp_path, monkeypatch):
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    box = QtWidgets.QMessageBox
    messages: list[str] = []
    monkeypatch.setattr(box, "warning", lambda *a, **k: messages.append(str(a[2])))
    monkeypatch.setattr(box, "question", lambda *a, **k: box.StandardButton.Yes)
    w = MainWindow(ProjectController(tmp_path / "base.db"))
    w.messages = messages
    yield w
    w.controller.dirty = False
    w.close()


def _choose(monkeypatch, path, save=False):
    name = "getSaveFileName" if save else "getOpenFileName"
    monkeypatch.setattr(QtWidgets.QFileDialog, name, lambda *a, **k: (str(path), ""))


def test_import_opens_the_problem_unsaved(window, tmp_path, monkeypatch):
    original = BY_KEY["laptop"].problem()
    _choose(monkeypatch, export_workbook(tmp_path / "pc.xlsx", ReportData(original)))
    window.import_excel()
    problem = window.controller.problem
    assert problem.name == original.name and len(problem.alternatives) == len(original.alternatives)
    assert window.controller.dirty and window.windowTitle().startswith(f"{problem.name} *")
    assert not window.controller.undo_stack.canUndo()
    assert "importé" in window.statusBar().currentMessage()


def test_import_errors_are_listed_and_current_problem_kept(window, tmp_path, monkeypatch):
    window.controller.load_sample("supplier")
    before = window.controller.problem.name
    bad = tmp_path / "faux.xlsx"
    bad.write_text("ceci n'est pas un classeur")
    _choose(monkeypatch, bad)
    window.import_excel()
    assert window.controller.problem.name == before
    assert window.messages and "classeur Excel" in window.messages[-1]


def test_cancelled_dialog_does_nothing(window, monkeypatch):
    window.controller.load_sample("supplier")
    _choose(monkeypatch, "")
    window.import_excel()
    assert window.controller.problem.name.startswith("Sélection")


def test_template_is_written_where_chosen(window, tmp_path, monkeypatch):
    target = tmp_path / "modele.xlsx"
    _choose(monkeypatch, target, save=True)
    window.save_template()
    assert target.exists() and read_workbook(target).alternatives


def test_menu_entries_exist(window):
    file_menu = next(a.menu() for a in window.menuBar().actions() if a.text() == "&Fichier")
    texts = [a.text().replace("&", "") for a in file_menu.actions()]
    assert "Importer (Excel, CSV, JSON)…" in texts
    assert "Exporter le problème en JSON…" in texts and "Dupliquer le problème" in texts
    templates = next(a.menu() for a in file_menu.actions() if a.text() == "Modèles à remplir")
    assert [a.text().replace("&", "") for a in templates.actions()] == [
        "Modèle Excel…",
        "Modèle CSV…",
    ]


def test_controller_import_raises_without_touching_state(tmp_path):
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    controller = ProjectController(":memory:")
    controller.load_sample("supplier")
    bad = tmp_path / "x.xlsx"
    bad.write_text("x")
    with pytest.raises(ExcelImportError):
        controller.import_excel(bad)
    assert controller.problem.name.startswith("Sélection")
    controller.close()
