import numpy as np
import pytest

from mcda_core.model import Direction
from mcda_core.normalization import linear_max, linear_sum, min_max, vector

MAX, MIN = Direction.MAX, Direction.MIN
M = np.array([[1.0, 10.0], [3.0, 20.0], [5.0, 30.0]])


def test_min_max_benefit_and_cost() -> None:
    result = min_max(M, [MAX, MIN])
    assert result[:, 0].tolist() == [0.0, 0.5, 1.0]
    assert result[:, 1].tolist() == [1.0, 0.5, 0.0]


def test_min_max_constant_column_gives_one() -> None:
    result = min_max(np.array([[2.0], [2.0]]), [MAX])
    assert result.tolist() == [[1.0], [1.0]]


def test_vector_norm_is_one_for_benefit() -> None:
    result = vector(M, [MAX, MAX])
    assert np.sqrt((result**2).sum(axis=0)) == pytest.approx([1.0, 1.0])


def test_sum_normalization_columns_sum_to_one() -> None:
    result = linear_sum(M, [MAX, MIN])
    assert result.sum(axis=0) == pytest.approx([1.0, 1.0])
    assert result[0, 1] > result[2, 1]  # coût le plus faible = meilleur


def test_max_normalization() -> None:
    result = linear_max(M, [MAX, MIN])
    assert result[2, 0] == 1.0
    assert result[0, 1] == 1.0


@pytest.mark.parametrize("fn", [linear_sum, linear_max])
def test_ratio_normalizations_refuse_non_positive(fn) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(ValueError):
        fn(np.array([[0.0], [1.0]]), [MAX])
