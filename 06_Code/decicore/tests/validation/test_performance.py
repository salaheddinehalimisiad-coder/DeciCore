"""Exigence ENF-04 : < 1 s pour 50 × 20 et toutes les méthodes ; < 10 s pour 10 000 tirages."""

import time

import numpy as np
import pytest

from mcda_core.methods import MethodRegistry
from mcda_core.sensitivity import DecisionInputs, monte_carlo

RNG = np.random.default_rng(7)


def _large() -> DecisionInputs:
    matrix = RNG.uniform(1, 100, size=(50, 20))
    weights = RNG.dirichlet(np.ones(20))
    directions = ["MAX" if j % 3 else "MIN" for j in range(20)]
    return DecisionInputs(matrix, weights, directions, [f"A{i}" for i in range(50)])


def test_all_methods_on_50x20_under_one_second():
    data = _large()
    start = time.perf_counter()
    for name in MethodRegistry.names():
        data.solve(MethodRegistry.get(name))
    assert time.perf_counter() - start < 1.0


@pytest.mark.parametrize("method", ["SAW", "TOPSIS"])
def test_ten_thousand_monte_carlo_draws_under_ten_seconds(supplier_problem, method):
    data = DecisionInputs.from_problem(supplier_problem)
    start = time.perf_counter()
    result = monte_carlo(MethodRegistry.get(method), data, samples=10_000)
    assert time.perf_counter() - start < 10.0
    assert result.samples == 10_000  # noqa: PLR2004
