"""Spearman, vote du premier rang et niveau de consensus (§ 6.5)."""

import numpy as np
import pytest

from mcda_core.aggregation import agreement_matrix, consensus, first_rank_votes, spearman_rho
from mcda_core.methods import MethodResult

RANKS = np.array([[1, 2, 1], [2, 1, 2], [3, 3, 4], [4, 4, 3]], dtype=float)


def _result(method, ranks):
    return MethodResult(method, ("a", "b", "c", "d"), -np.asarray(ranks, float), tuple(ranks))


def test_spearman_reference_values():
    assert spearman_rho(np.array([1, 2, 3]), np.array([1, 2, 3])) == pytest.approx(1.0)
    assert spearman_rho(np.array([1, 2, 3]), np.array([3, 2, 1])) == pytest.approx(-1.0)
    # 1 − 6 Σd² / (n(n² − 1)) avec Σd² = 2, n = 4 : 1 − 12/60
    assert spearman_rho(np.array([1, 2, 3, 4]), np.array([1, 2, 4, 3])) == pytest.approx(0.8)


def test_spearman_with_ties_matches_scipy_convention():
    # rangs moyens : y = (1.5, 1.5, 3) → corrélation de Pearson
    x, y = np.array([1, 2, 3]), np.array([1, 1, 3])
    assert spearman_rho(x, y) == pytest.approx(np.corrcoef([1, 2, 3], [1.5, 1.5, 3])[0, 1])
    assert spearman_rho(np.array([1, 1]), np.array([1, 1])) == 1.0  # variance nulle


def test_agreement_matrix_measures():
    spearman = agreement_matrix(RANKS, "spearman")
    assert spearman.shape == (3, 3)
    assert spearman[0, 1] == pytest.approx(spearman_rho(RANKS[:, 0], RANKS[:, 1]))
    with pytest.raises(ValueError, match="inconnue"):
        agreement_matrix(RANKS, "pearson")


def test_first_rank_votes_and_consensus_level():
    assert list(first_rank_votes(RANKS)) == [2, 1, 0, 0]
    c = consensus([_result(f"M{k}", RANKS[:, k].astype(int)) for k in range(3)])
    assert c.consensus_level == pytest.approx(2 / 3)
    assert c.plurality_order[:2] == ["a", "b"]
    assert np.allclose(np.diag(c.spearman), 1)


def test_consensus_level_is_zero_without_single_winner():
    results = [_result("X", [1, 2, 3, 4]), _result("Y", [2, 1, 3, 4])]
    c = consensus(results)
    assert len(c.winners) == 2  # noqa: PLR2004
    assert c.consensus_level == 0.0
