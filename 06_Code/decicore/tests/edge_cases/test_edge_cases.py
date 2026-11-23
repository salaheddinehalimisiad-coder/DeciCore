"""Jeu F du cahier des charges : cas limites (2 × 1, 2 × 2, 50 × 20, critère constant, ex aequo,
alternative dominée, valeurs nulles ou négatives, poids nuls)."""

import numpy as np
import pytest

from mcda_core.aggregation import consensus
from mcda_core.methods import MethodRegistry
from mcda_core.model import Alternative, Criterion, Direction, Problem
from mcda_core.validation import Level, Validator

METHODS = MethodRegistry.names()


def build(rows, directions=None, weights=None) -> Problem:
    rows = np.asarray(rows, dtype=float)
    m, n = rows.shape
    directions = directions or [Direction.MAX] * n
    weights = weights if weights is not None else [1 / n] * n
    p = Problem(name="Cas limite")
    for i in range(m):
        p.add_alternative(Alternative(f"A{i + 1}", f"Alternative {i + 1}"))
    for j in range(n):
        p.add_criterion(Criterion(f"C{j + 1}", f"Critère {j + 1}", directions[j], weights[j]))
    for i in range(m):
        for j in range(n):
            p.set_value(f"A{i + 1}", f"C{j + 1}", float(rows[i, j]))
    return p


def run_all(p: Problem):
    return [MethodRegistry.get(name).solve(p.matrix, p.weights, p.directions, p.alternative_ids)
            for name in METHODS]  # fmt: skip


def codes(p: Problem, normalization: str = "min-max") -> dict[str, Level]:
    return {i.code: i.level for i in Validator(normalization).validate(p).issues}


def test_two_by_one_is_blocked_for_mcda():
    found = codes(build([[1.0], [2.0]], weights=[1.0]))
    assert found.get("V-01") == Level.BLOCKING  # 2 critères exigés pour la MCDA


def test_two_by_two_runs_every_method():
    p = build([[3.0, 1.0], [1.0, 3.0]], weights=[0.6, 0.4])
    assert not Validator().validate(p).is_blocking
    results = run_all(p)
    assert all(r.order[0] == "A1" for r in results if r.method != "ELECTRE II")


def test_fifty_by_twenty_runs_every_method():
    rng = np.random.default_rng(1)
    p = build(rng.uniform(1, 100, (50, 20)))
    results = run_all(p)
    assert all(len(r.ranks) == 50 for r in results)  # noqa: PLR2004
    assert len(consensus(results).order) == 50  # noqa: PLR2004


def test_constant_criterion_is_a_warning_and_methods_still_run():
    p = build([[5.0, 1.0], [5.0, 2.0], [5.0, 3.0]])
    assert codes(p)["V-08"] == Level.WARNING
    assert all(r.order[0] == "A3" for r in run_all(p) if r.method != "ELECTRE II")


def test_identical_alternatives_share_their_rank():
    p = build([[4.0, 4.0], [4.0, 4.0], [1.0, 1.0]])
    for result in run_all(p):
        assert result.ranks[0] == result.ranks[1]
        assert result.ranks[2] > result.ranks[0]


def test_dominated_alternative_is_reported_as_information():
    p = build([[5.0, 5.0], [1.0, 1.0], [3.0, 4.0]])
    assert codes(p)["V-13"] == Level.INFO
    assert all(r.order[-1] == "A2" for r in run_all(p))


@pytest.mark.parametrize("scheme", ["somme", "max"])
def test_zero_or_negative_values_block_ratio_normalisations(scheme):
    p = build([[0.0, 2.0], [-1.0, 3.0], [2.0, 1.0]])
    assert codes(p, scheme)["V-09"] == Level.BLOCKING
    assert "V-09" not in codes(p, "min-max")  # min-max accepte les valeurs ≤ 0
    for name in METHODS:
        method = MethodRegistry.get(name)
        if name == "AHP":  # rapports de performances : refus explicite, pas de résultat faux
            with pytest.raises(ValueError, match="nulle ou négative"):
                method.solve(p.matrix, p.weights, p.directions, p.alternative_ids)
        else:
            assert method.solve(p.matrix, p.weights, p.directions, p.alternative_ids).ranks


def test_zero_weight_criterion_is_ignored():
    p = build([[1.0, 9.0], [2.0, 1.0]], weights=[1.0, 0.0])
    assert not Validator().validate(p).is_blocking
    saw = MethodRegistry.get("SAW").solve(p.matrix, p.weights, p.directions, p.alternative_ids)
    assert saw.order[0] == "A2"  # seul le critère 1 compte


def test_all_zero_weights_and_negative_weight_are_reported():
    assert "V-06" in codes(build([[1.0, 2.0], [2.0, 1.0]], weights=[0.0, 0.0]))
    assert codes(build([[1.0, 2.0], [2.0, 1.0]], weights=[1.2, -0.2]))["V-05"] == Level.BLOCKING


def test_missing_value_is_located():
    p = build([[1.0, 2.0], [2.0, 1.0]])
    p.set_value("A2", "C1", None)
    issue = Validator().validate(p).by_code("V-03")[0]
    assert (issue.alternative_id, issue.criterion_id) == ("A2", "C1")
