"""Validation croisée avec la bibliothèque indépendante pymcdm (ADR-09)."""

import numpy as np
import pytest

from mcda_core.methods import PROMETHEE2, SAW, TOPSIS
from mcda_core.model import Direction, Problem

pymcdm = pytest.importorskip("pymcdm")
from pymcdm import normalizations as pn  # noqa: E402
from pymcdm.methods import PROMETHEE_II as PyPROMETHEE  # noqa: E402, N811
from pymcdm.methods import TOPSIS as PyTOPSIS  # noqa: E402, N811
from pymcdm.methods import WSM as PyWSM  # noqa: E402, N811

RNG = np.random.default_rng(2026)


def _types(directions: list[Direction]) -> np.ndarray:
    return np.array([1 if d == Direction.MAX else -1 for d in directions])


def test_topsis_matches_pymcdm(supplier_problem: Problem) -> None:
    p = supplier_problem
    ours = TOPSIS().solve(p.matrix, p.weights, p.directions, p.alternative_ids).scores
    ref = PyTOPSIS(normalization_function=pn.vector_normalization)(
        p.matrix, p.weights, _types(p.directions)
    )
    assert ours == pytest.approx(ref, abs=1e-9)


def test_saw_minmax_matches_pymcdm(supplier_problem: Problem) -> None:
    p = supplier_problem
    ours = SAW().solve(p.matrix, p.weights, p.directions, p.alternative_ids).scores
    ref = PyWSM(normalization_function=pn.minmax_normalization)(
        p.matrix, p.weights, _types(p.directions)
    )
    assert ours == pytest.approx(ref, abs=1e-9)


@pytest.mark.parametrize("seed", range(20))
def test_topsis_random_problems(seed: int) -> None:
    rng = np.random.default_rng(seed)
    n_alt, n_crit = rng.integers(2, 12), rng.integers(2, 9)
    m = rng.uniform(1, 100, size=(n_alt, n_crit))
    w = rng.dirichlet(np.ones(n_crit))
    directions = [Direction.MAX if x else Direction.MIN for x in rng.integers(0, 2, n_crit)]
    ours = TOPSIS().solve(m, w, directions, [str(i) for i in range(n_alt)]).scores
    ref = PyTOPSIS(normalization_function=pn.vector_normalization)(m, w, _types(directions))
    assert ours == pytest.approx(ref, abs=1e-9)


PYMCDM_FUNCTIONS = {1: "usual", 2: "ushape", 3: "vshape", 4: "level", 5: "vshape_2"}


@pytest.mark.parametrize("kind", sorted(PYMCDM_FUNCTIONS))
@pytest.mark.parametrize("seed", range(10))
def test_promethee2_matches_pymcdm(kind: int, seed: int) -> None:
    rng = np.random.default_rng(seed)
    m, n = int(rng.integers(3, 9)), int(rng.integers(2, 7))
    x = rng.uniform(1, 100, (m, n)).round(1)
    w = rng.random(n)
    w /= w.sum()
    dirs = list(rng.choice([Direction.MAX, Direction.MIN], n))
    q = rng.uniform(0, 10, n)
    p = q + rng.uniform(0, 30, n)
    ref = PyPROMETHEE(
        PYMCDM_FUNCTIONS[kind],
        p=p if kind in (3, 4, 5) else None,
        q=q if kind in (2, 4, 5) else None,
    )(x, w, _types(dirs))
    ours = PROMETHEE2(functions=[kind] * n, q=list(q), p=list(p)).solve(
        x, w, dirs, [str(i) for i in range(m)]
    )
    assert ours.scores == pytest.approx(ref, abs=1e-9)
