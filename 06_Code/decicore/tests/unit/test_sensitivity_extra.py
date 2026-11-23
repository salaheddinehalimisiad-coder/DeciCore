"""Variation relative ±x %, indice de stabilité et poids critiques (EF-19, EF-20)."""

import numpy as np
import pytest

from mcda_core.methods import SAW
from mcda_core.sensitivity import (
    DecisionInputs,
    critical_weights,
    monte_carlo,
    sweep_values,
    weight_sweep,
)


def test_sweep_values_relative_span():
    values = sweep_values(0.4, 5, span=0.5)
    assert values.min() == pytest.approx(0.2)
    assert values.max() == pytest.approx(0.6)
    assert 0.4 in values
    assert sweep_values(0.9, 3, span=0.5).max() == pytest.approx(1.0)  # borné à 1
    zero = sweep_values(0.0, 3, span=0.1)
    assert zero.max() > 0  # un poids nul explore un petit voisinage
    with pytest.raises(ValueError, match="entre 0 et 100"):
        sweep_values(0.4, 3, span=0.0)


def test_relative_sweep_on_supplier(supplier_problem):
    data = DecisionInputs.from_problem(supplier_problem)
    full = weight_sweep(SAW(), data, 0)
    local = weight_sweep(SAW(), data, 0, points=11, span=0.1)
    assert local.values.min() >= full.current_weight * 0.9 - 1e-12
    assert local.values.max() <= full.current_weight * 1.1 + 1e-12
    assert local.winner == full.winner


def test_stability_index_and_reference_winner(supplier_problem):
    data = DecisionInputs.from_problem(supplier_problem)
    result = monte_carlo(SAW(), data, samples=200)
    winner = data.solve(SAW()).order[0]
    assert result.reference_winner == winner
    expected = result.first_rank_share[list(data.alternative_ids).index(winner)]
    assert result.stability_index == pytest.approx(expected)
    assert result.acceptability.sum(axis=1) == pytest.approx(np.ones(5))


def test_stability_index_none_on_tie():
    data = DecisionInputs(np.array([[1.0, 2.0], [2.0, 1.0]]), np.array([0.5, 0.5]),
                          ["MAX", "MAX"], ["a", "b"])  # fmt: skip
    assert monte_carlo(SAW(), data, samples=10).stability_index is None


def test_critical_weights_sorted_by_margin(supplier_problem):
    data = DecisionInputs.from_problem(supplier_problem)
    critical = critical_weights(SAW(), data, points=51)
    assert len(critical) == len(supplier_problem.criteria)
    margins = [c.margin for c in critical if c.margin is not None]
    assert margins == sorted(margins)
    first = critical[0]
    assert first.critical is not None
    assert first.margin == pytest.approx(abs(first.critical - first.current))


def test_critical_weight_absent_when_winner_dominates():
    # a domine b sur tous les critères : aucun poids ne la fait perdre
    data = DecisionInputs(np.array([[5.0, 5.0], [1.0, 1.0]]), np.array([0.5, 0.5]),
                          ["MAX", "MAX"], ["a", "b"])  # fmt: skip
    assert all(c.critical is None and c.margin is None for c in critical_weights(SAW(), data))
