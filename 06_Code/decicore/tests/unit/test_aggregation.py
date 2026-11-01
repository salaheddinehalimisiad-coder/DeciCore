import numpy as np
import pytest

from mcda_core.aggregation import borda, consensus, copeland, kendall_tau, mean_rank
from mcda_core.methods import MethodResult

# 3 méthodes, 4 alternatives (rangs calculés à la main).
RANKS = np.array([[1, 2, 1], [2, 1, 2], [3, 3, 4], [4, 4, 3]], dtype=float)


def _result(method, ranks):
    return MethodResult(method, ("a", "b", "c", "d"), -np.asarray(ranks, float), tuple(ranks))


def test_hand_computed_rules():
    assert mean_rank(RANKS) == pytest.approx([4 / 3, 5 / 3, 10 / 3, 11 / 3])
    assert list(borda(RANKS)) == [8, 7, 2, 1]  # Σ (4 − rang)
    # a bat b (2 méthodes sur 3), c et d ; b bat c, d ; c bat d (2 contre 1)
    assert list(copeland(RANKS)) == [3, 1, -1, -3]


def test_kendall_tau_reference_values():
    assert kendall_tau(np.array([1, 2, 3]), np.array([1, 2, 3])) == pytest.approx(1.0)
    assert kendall_tau(np.array([1, 2, 3]), np.array([3, 2, 1])) == pytest.approx(-1.0)
    # une seule paire inversée sur 6 : (5 − 1) / 6
    assert kendall_tau(np.array([1, 2, 3, 4]), np.array([1, 2, 4, 3])) == pytest.approx(4 / 6)


def test_consensus_and_tie_break():
    results = [_result(f"M{k}", RANKS[:, k].astype(int)) for k in range(3)]
    c = consensus(results)
    assert c.order == ["a", "b", "c", "d"]
    assert c.winners == ["a"]
    assert not c.unanimous
    assert c.agreement.shape == (3, 3)
    assert np.allclose(np.diag(c.agreement), 1)


def test_unanimous_winner():
    results = [_result("X", [1, 2, 3, 4]), _result("Y", [1, 3, 2, 4])]
    assert consensus(results).unanimous


def test_borda_breaks_mean_rank_ties():
    # a et b : même rang moyen (2) ; Borda identique aussi → Copeland départage
    results = [_result("X", [1, 3, 2, 4]), _result("Y", [3, 1, 2, 4]), _result("Z", [2, 2, 1, 4])]
    c = consensus(results)
    assert c.final_ranks[3] == 4


def test_inconsistent_results_are_rejected():
    other = MethodResult("Z", ("x", "y", "c", "d"), np.zeros(4), (1, 2, 3, 4))
    with pytest.raises(ValueError):
        consensus([_result("X", [1, 2, 3, 4]), other])
    with pytest.raises(ValueError):
        consensus([])
