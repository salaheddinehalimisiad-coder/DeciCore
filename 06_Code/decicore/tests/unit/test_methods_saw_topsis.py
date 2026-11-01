import numpy as np
import pytest

from mcda_core.methods import SAW, TOPSIS, MethodRegistry, rank_from_scores
from mcda_core.model import Direction, Problem

MAX, MIN = Direction.MAX, Direction.MIN


def solve(method_name: str, p: Problem, **params: object):  # type: ignore[no-untyped-def]
    return MethodRegistry.get(method_name, **params).solve(
        p.matrix, p.weights, p.directions, p.alternative_ids
    )


def test_registry_lists_methods() -> None:
    assert {"SAW", "TOPSIS"} <= set(MethodRegistry.names())


def test_rank_ties_share_rank() -> None:
    assert rank_from_scores(np.array([0.5, 0.9, 0.5, 0.1])) == [2, 1, 2, 4]


def test_saw_hand_computed() -> None:
    # Min-max : A = [1, 0] , B = [0, 1] ; poids 0,7 / 0,3 → A = 0,7 ; B = 0,3.
    m = np.array([[10.0, 5.0], [0.0, 1.0]])
    r = SAW().solve(m, np.array([0.7, 0.3]), [MAX, MIN], ["A", "B"])
    assert r.scores == pytest.approx([0.7, 0.3])
    assert r.order == ["A", "B"]


def test_topsis_hand_computed_two_by_two() -> None:
    # Alternative dominante → C = 1, dominée → C = 0.
    m = np.array([[4.0, 3.0], [2.0, 1.0]])
    r = TOPSIS().solve(m, np.array([0.5, 0.5]), [MAX, MAX], ["A", "B"])
    assert r.scores == pytest.approx([1.0, 0.0])


def test_topsis_steps_are_exposed(supplier_problem: Problem) -> None:
    r = solve("TOPSIS", supplier_problem)
    for key in ("normalisée", "pondérée", "idéal positif A+", "distance D+", "proximité Ci"):
        assert key in r.steps


def test_supplier_problem_ranking(supplier_problem: Problem) -> None:
    saw = solve("SAW", supplier_problem)
    topsis = solve("TOPSIS", supplier_problem)
    assert saw.order[-1] == "D" and topsis.order[-1] == "D"
    assert topsis.order[0] == "E"


def test_invalid_inputs_are_refused(supplier_problem: Problem) -> None:
    m = supplier_problem.matrix
    with pytest.raises(ValueError):
        TOPSIS().solve(m, np.array([0.5] * 6), supplier_problem.directions, list("ABCDE"))
    m[0, 0] = np.nan
    with pytest.raises(ValueError):
        TOPSIS().solve(m, supplier_problem.weights, supplier_problem.directions, list("ABCDE"))
    with pytest.raises(ValueError):
        SAW(normalization="inconnue")
