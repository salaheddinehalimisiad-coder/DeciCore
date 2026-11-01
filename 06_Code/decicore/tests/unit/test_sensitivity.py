import numpy as np
import pytest

from mcda_core.methods import SAW, MethodRegistry
from mcda_core.model import Direction
from mcda_core.sensitivity import (
    DecisionInputs,
    monte_carlo,
    reweight,
    sample_weights,
    weight_sweep,
)

# a est bonne sur g1, b sur g2 : le gagnant SAW bascule quand w1 = 0,5.
X = np.array([[10.0, 0.0], [0.0, 10.0], [4.0, 4.0]])
DIRS = [Direction.MAX, Direction.MAX]
IDS = ["a", "b", "c"]


def _data(weights, x=X):
    return DecisionInputs(x, np.array(weights), DIRS, IDS)


def test_reweight_keeps_proportions():
    w = reweight(np.array([0.5, 0.3, 0.2]), 0, 0.2)
    assert w == pytest.approx([0.2, 0.48, 0.32])
    assert w.sum() == pytest.approx(1)
    with pytest.raises(ValueError):
        reweight(np.array([0.5, 0.5]), 0, 1.5)


def test_sweep_finds_switch_point():
    s = weight_sweep(SAW(), _data([0.7, 0.3]), 0, points=101)
    assert s.winner == "a"
    # a gagne strictement pour w1 > 0,5 (à 0,5 il y a ex aequo, rang 1 partagé)
    assert s.stability[0] == pytest.approx(0.5)
    assert s.stability[1] == pytest.approx(1.0)
    assert s.ranks.shape == (len(s.values), 3)


def test_monte_carlo_shares():
    r = monte_carlo(SAW(), _data([0.5, 0.5]), samples=400, concentration=None)
    assert r.acceptability.sum(axis=1) == pytest.approx(np.ones(3))
    assert r.first_rank_share[0] == pytest.approx(0.5, abs=0.08)  # symétrie a / b
    assert r.first_rank_share[2] == 0  # c n'est jamais première (4 < max(10 w1, 10 w2))


def test_monte_carlo_is_reproducible():
    args = (SAW(), _data([0.6, 0.4]))
    assert np.array_equal(
        monte_carlo(*args, seed=1).acceptability, monte_carlo(*args, seed=1).acceptability
    )


def test_high_concentration_stays_near_weights():
    w = sample_weights(np.array([0.7, 0.3]), 2000, 5000, np.random.default_rng(0))
    assert w.mean(axis=0) == pytest.approx([0.7, 0.3], abs=0.01)
    with pytest.raises(ValueError):
        sample_weights(np.array([0.5, 0.5]), 5, -1, np.random.default_rng(0))


@pytest.mark.parametrize("name", MethodRegistry.names())
def test_every_method_supports_analysis(name):
    s = weight_sweep(MethodRegistry.get(name), _data([0.6, 0.4], X + 1), 1, points=11)
    r = monte_carlo(MethodRegistry.get(name), _data([0.6, 0.4], X + 1), samples=30)
    assert s.values[0] == 0 and s.values[-1] == 1
    assert r.mean_rank.shape == (3,)
