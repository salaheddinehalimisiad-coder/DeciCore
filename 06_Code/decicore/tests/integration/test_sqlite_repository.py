import sqlite3

import numpy as np
import pytest

from mcda_core.io import SqliteRepository
from mcda_core.io.settings import ProblemSettings
from mcda_core.methods import SAW, TOPSIS
from mcda_core.model import Criterion, Direction, Problem


@pytest.fixture
def repo():
    repository = SqliteRepository(":memory:")
    yield repository
    repository.close()  # sinon ResourceWarning : connexion SQLite non fermée


def test_save_and_reload_is_identical(supplier_problem: Problem, tmp_path) -> None:  # type: ignore[no-untyped-def]
    supplier_problem.add_criterion(
        Criterion("C7", "Note", Direction.MAX, 0.0, scale={"Bon": 4, "Moyen": 3})
    )
    supplier_problem.set_value("A", "C7", "Bon")
    writer = SqliteRepository(tmp_path / "test.db")
    writer.save(supplier_problem)
    writer.close()

    reader = SqliteRepository(tmp_path / "test.db")
    loaded = reader.load(supplier_problem.id)
    reader.close()
    assert loaded.name == supplier_problem.name
    assert loaded.alternative_ids == supplier_problem.alternative_ids
    assert loaded.criterion("C7").scale == {"Bon": 4, "Moyen": 3}
    np.testing.assert_array_equal(np.isnan(loaded.matrix), np.isnan(supplier_problem.matrix))
    np.testing.assert_allclose(np.nan_to_num(loaded.matrix), np.nan_to_num(supplier_problem.matrix))


def test_resave_replaces_and_delete_cascades(repo, supplier_problem: Problem) -> None:
    repo.save(supplier_problem)
    supplier_problem.remove_alternative("D")
    repo.save(supplier_problem)
    assert repo.load(supplier_problem.id).alternative_ids == ["A", "B", "C", "E"]
    repo.delete(supplier_problem.id)
    assert repo.list_problems() == []


def test_run_history_is_traced(repo, supplier_problem: Problem) -> None:
    repo.save(supplier_problem)
    p = supplier_problem
    result = TOPSIS().solve(p.matrix, p.weights, p.directions, p.alternative_ids)
    run_id = repo.save_run(p, result)
    assert repo.runs(p.id)[0][:2] == (run_id, "TOPSIS")


def test_resave_keeps_run_history(repo, supplier_problem):
    p = supplier_problem
    repo.save(p)
    result = SAW().solve(p.matrix, p.weights, p.directions, p.alternative_ids)
    repo.save_run(p, result)
    p.name = "Nom modifié"
    repo.save(p)  # avant la revue, ce second enregistrement effaçait l'historique
    assert len(repo.runs(p.id)) == 1
    assert repo.load(p.id).name == "Nom modifié"
    assert repo.exists(p.id) and not repo.exists("inconnu")


def test_settings_are_saved_and_reloaded(repo, supplier_problem):
    n = len(supplier_problem.criteria)
    settings = ProblemSettings(normalization="vectorielle", ahp_criteria=np.ones((n, n)), alpha=0.8)
    repo.save(supplier_problem, settings)
    loaded = repo.load_settings(supplier_problem.id)
    assert (loaded.normalization, loaded.alpha) == ("vectorielle", 0.8)
    np.testing.assert_allclose(loaded.ahp_criteria, np.ones((n, n)))


def test_settings_default_when_never_saved(repo, supplier_problem):
    repo.save(supplier_problem)  # ancienne façon d'enregistrer : sans réglages
    assert repo.load_settings(supplier_problem.id) == ProblemSettings()


def test_saving_without_settings_keeps_previous_ones(repo, supplier_problem):
    repo.save(supplier_problem, ProblemSettings(alpha=0.9))
    repo.save(supplier_problem)
    assert repo.load_settings(supplier_problem.id).alpha == 0.9


def test_settings_are_deleted_with_the_problem(repo, supplier_problem):
    repo.save(supplier_problem, ProblemSettings(alpha=0.9))
    repo.delete(supplier_problem.id)
    with pytest.raises(KeyError):
        repo.load_settings(supplier_problem.id)


def test_existing_database_gets_the_new_table(tmp_path, supplier_problem):
    """Une base créée avant cette version (sans table de réglages) reste utilisable."""
    path = tmp_path / "ancienne.db"
    old = SqliteRepository(path)
    old.save(supplier_problem)
    old.close()
    with sqlite3.connect(path) as connection:
        connection.execute("DROP TABLE problem_settings")
    connection.close()
    repository = SqliteRepository(path)
    repository.save(supplier_problem, ProblemSettings(alpha=0.4))
    assert repository.load_settings(supplier_problem.id).alpha == 0.4
    repository.close()
