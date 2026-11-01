"""Annuler / rétablir (S4-8) : chaque modification de données ou de réglage est réversible."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_core.model import ProblemKind  # noqa: E402


@pytest.fixture
def controller(tmp_path):
    QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    c = ProjectController(tmp_path / "base.db")
    c.load_sample("supplier")
    yield c
    c.close()


def test_sample_starts_with_empty_history(controller):
    assert not controller.undo_stack.canUndo()


def test_value_edit_is_undone_and_redone(controller):
    controller.set_value("D", "C3", 13)
    assert controller.problem.get_value("D", "C3") == 13
    assert controller.undo_stack.undoText().startswith("modification de")
    controller.undo_stack.undo()
    assert controller.problem.filled_count(3) == len(controller.problem.criteria) - 1
    controller.undo_stack.redo()
    assert controller.problem.get_value("D", "C3") == 13


def test_structure_changes_are_reversible(controller):
    names = [a.name for a in controller.problem.alternatives]
    controller.remove_alternative("B")
    controller.new_criterion()
    controller.undo_stack.undo()
    controller.undo_stack.undo()
    assert [a.name for a in controller.problem.alternatives] == names
    assert len(controller.problem.criteria) == 6


def test_compound_action_is_a_single_step(controller):
    controller.new_alternative()  # appelle add_alternative en interne
    assert controller.undo_stack.count() == 1


def test_settings_are_reversible(controller):
    controller.set_normalization("vectorielle")
    controller.set_electre_params(c_plus=0.9)
    controller.undo_stack.undo()
    assert controller.electre_params["c_plus"] == 0.85
    controller.undo_stack.undo()
    assert controller.normalization == "min-max"


def test_typing_in_one_field_is_merged(controller):
    for text in ("A", "Ac", "Ach", "Achat"):
        controller.update_metadata(description=text)
    controller.update_metadata(name="Achat 2027")
    assert controller.undo_stack.count() == 2  # description fusionnée, puis le nom
    controller.undo_stack.undo()
    controller.undo_stack.undo()
    assert controller.problem.description != "Achat"


def test_no_step_when_nothing_changes(controller):
    controller.update_metadata(name=controller.problem.name)
    controller.set_kind(controller.problem.kind)
    assert controller.rename_alternative("A", name=controller.problem.alternatives[1].name) is False
    assert controller.undo_stack.count() == 0


def test_refused_edit_leaves_no_step(controller):
    with pytest.raises(ValueError):
        controller.set_normalization("inconnue")
    assert controller.undo_stack.count() == 0


def test_undo_clears_stale_results(controller):
    controller.set_value("D", "C3", 13)
    controller.run_methods(["SAW"])
    controller.set_kind(ProblemKind.UNCERTAINTY)
    controller.undo_stack.undo()
    assert controller.results == []  # les résultats ne correspondent plus à rien


def test_back_to_saved_state_is_clean(controller):
    controller.set_value("D", "C3", 13)
    controller.save()
    controller.set_value("D", "C3", 14)
    assert controller.dirty
    controller.undo_stack.undo()
    assert not controller.dirty
    controller.undo_stack.undo()
    assert controller.dirty


def test_opening_another_problem_clears_history(controller):
    controller.set_value("D", "C3", 13)
    controller.new_problem()
    assert not controller.undo_stack.canUndo()


def test_window_has_undo_actions(controller):
    window = MainWindow(controller)
    controller.set_value("D", "C3", 13)
    undo = window.undo_action
    assert undo.isEnabled() and undo.shortcut().toString() == "Ctrl+Z"
    assert "Annuler" in undo.text()
    assert window.undo_button.text() == "Annuler"  # court dans la barre d'outils
    assert "Fournisseur D" in window.undo_button.toolTip()
    window.undo_button.trigger()
    assert not window.undo_action.isEnabled() and not window.undo_button.isEnabled()
    assert window.redo_action.isEnabled() and window.redo_button.isEnabled()
    controller.dirty = False
    window.close()
