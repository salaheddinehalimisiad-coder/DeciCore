import numpy as np
import pytest

from mcda_core.methods import AHP
from mcda_core.methods.ahp import check_pairwise, priorities
from mcda_core.model import Direction

# Exemple classique de Saaty (3 critères) : w ≈ (0,637 ; 0,258 ; 0,105), λmax ≈ 3,0385, CR ≈ 0,033.
SAATY = np.array([[1, 3, 5], [1 / 3, 1, 3], [1 / 5, 1 / 3, 1]])


def test_saaty_reference_values():
    w, lam, ci, cr = priorities(SAATY)
    assert w == pytest.approx([0.637, 0.258, 0.105], abs=1e-3)
    assert lam == pytest.approx(3.0385, abs=1e-4)
    assert ci == pytest.approx(0.0193, abs=1e-4)
    assert cr == pytest.approx(0.0332, abs=1e-4)


def test_consistent_matrix_has_zero_cr():
    v = np.array([4.0, 2.0, 1.0])
    _w, lam, _ci, cr = priorities(v[:, None] / v[None, :])
    assert lam == pytest.approx(3.0)
    assert cr == pytest.approx(0.0, abs=1e-12)


def test_inconsistent_matrix_is_flagged():
    bad = np.array([[1, 9, 1 / 9], [1 / 9, 1, 9], [9, 1 / 9, 1]])
    result = AHP(criteria_pairwise=bad).solve(
        np.ones((2, 3)) + np.eye(2, 3), np.full(3, 1 / 3), [Direction.MAX] * 3, ["a", "b"]
    )
    assert result.steps["CR des critères"] > 0.10
    assert AHP.inconsistent(result.steps)


@pytest.mark.parametrize(
    "matrix",
    [np.array([[1, 2], [3, 1]]), np.array([[1, -2], [-0.5, 1]]), np.ones((2, 3))],
)
def test_invalid_pairwise_matrices_are_rejected(matrix):
    with pytest.raises(ValueError):
        check_pairwise(matrix)


def test_ratio_mode_equals_sum_normalisation():
    x = np.array([[10.0, 4.0], [20.0, 2.0], [30.0, 1.0]])
    w = np.array([0.6, 0.4])
    result = AHP().solve(x, w, [Direction.MAX, Direction.MIN], ["a", "b", "c"])
    inv = 1 / x[:, 1]
    expected = 0.6 * x[:, 0] / x[:, 0].sum() + 0.4 * inv / inv.sum()
    assert result.scores == pytest.approx(expected)


def test_criteria_pairwise_replaces_input_weights():
    x = np.array([[3.0, 2.0, 1.0], [1.0, 2.0, 3.0]])
    dirs = [Direction.MAX] * 3
    result = AHP(criteria_pairwise=SAATY).solve(x, np.full(3, 1 / 3), dirs, ["a", "b"])
    assert result.steps["poids des critères"] == pytest.approx([0.637, 0.258, 0.105], abs=1e-3)
    assert result.order == ["a", "b"]


def test_ratio_mode_needs_positive_values():
    with pytest.raises(ValueError):
        AHP().solve(np.array([[0.0], [1.0]]), np.array([1.0]), [Direction.MAX], ["a", "b"])
