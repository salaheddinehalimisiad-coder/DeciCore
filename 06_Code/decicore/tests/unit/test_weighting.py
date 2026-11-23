"""Pondération : saisie directe, AHP et entropie de Shannon (EF-08 à EF-10)."""

import math

import numpy as np
import pytest

from mcda_core.weighting import ahp_weights, direct_weights, entropy_weights, weights_sum_to_one


def test_direct_weights_are_normalised():
    assert direct_weights(np.array([2.0, 1.0, 1.0])) == pytest.approx([0.5, 0.25, 0.25])
    assert weights_sum_to_one(np.array([0.5, 0.5]))
    assert not weights_sum_to_one(np.array([0.5, 0.6]))


@pytest.mark.parametrize(
    ("weights", "message"),
    [([0.5, -0.1], "négatif"), ([0.0, 0.0], "nulle"), ([], "au moins"), ([np.nan, 1], "renseigné")],
)
def test_direct_weights_errors(weights, message):
    with pytest.raises(ValueError, match=message):
        direct_weights(np.array(weights, dtype=float))


def test_ahp_weights_consistent_matrix():
    matrix = np.array([[1, 3, 5], [1 / 3, 1, 5 / 3], [1 / 5, 3 / 5, 1]])
    result = ahp_weights(matrix)
    assert result.weights == pytest.approx([15 / 23, 5 / 23, 3 / 23])
    assert result.cr == pytest.approx(0.0, abs=1e-9)
    assert result.consistent


def test_ahp_weights_rejects_non_reciprocal_matrix():
    with pytest.raises(ValueError, match="réciproque"):
        ahp_weights(np.array([[1, 3], [3, 1]]))


def test_entropy_hand_computed():
    # colonne 1 constante → e = 1, poids nul ; colonne 2 : p = (1/3, 2/3)
    result = entropy_weights(np.array([[1.0, 2.0], [1.0, 4.0]]))
    e2 = -(1 / 3 * math.log(1 / 3) + 2 / 3 * math.log(2 / 3)) / math.log(2)
    assert result.entropy == pytest.approx([1.0, e2])
    assert result.weights == pytest.approx([0.0, 1.0])
    assert result.proportions[:, 1] == pytest.approx([1 / 3, 2 / 3])


def test_entropy_all_constant_gives_equal_weights():
    assert entropy_weights(np.ones((3, 4))).weights == pytest.approx([0.25] * 4)


def test_entropy_handles_zero_values():
    result = entropy_weights(np.array([[0.0, 1.0], [5.0, 1.0], [5.0, 2.0]]))
    assert result.weights.sum() == pytest.approx(1.0)
    assert np.all(result.weights >= 0)


@pytest.mark.parametrize(
    ("matrix", "message"),
    [
        ([[1.0, -2.0], [1.0, 3.0]], "positives"),
        ([[0.0, 1.0], [0.0, 2.0]], "valeurs nulles"),
        ([[1.0, np.nan], [1.0, 2.0]], "manquantes"),
        ([[1.0, 2.0]], "au moins 2"),
    ],
)
def test_entropy_errors(matrix, message):
    with pytest.raises(ValueError, match=message):
        entropy_weights(np.array(matrix))


def test_entropy_matches_pymcdm(supplier_problem):
    weights = pytest.importorskip("pymcdm.weights")
    ours = entropy_weights(supplier_problem.matrix).weights
    assert ours == pytest.approx(weights.entropy_weights(supplier_problem.matrix), abs=1e-9)
