"""Propriétés attendues de toute méthode du registre (tests métamorphiques)."""

import numpy as np
import pytest

from mcda_core.methods import MethodRegistry
from mcda_core.methods.promethee import preference
from mcda_core.model import Direction

RNG = np.random.default_rng(7)
ALL = MethodRegistry.names()


def _problem(m: int = 5, n: int = 4):
    x = RNG.uniform(1, 100, (m, n))
    w = RNG.random(n)
    return x, w / w.sum(), [Direction.MAX] * n, [f"A{i}" for i in range(m)]


def test_registry_order():
    assert ALL[:5] == ["SAW", "TOPSIS", "AHP", "ELECTRE II", "PROMETHEE II"]


@pytest.mark.parametrize("name", ALL)
def test_dominant_alternative_is_ranked_first(name):
    x, w, dirs, ids = _problem()
    x[2] = x.max(axis=0) * 1.5  # A2 strictement meilleure partout
    assert MethodRegistry.get(name).solve(x, w, dirs, ids).order[0] == "A2"


@pytest.mark.parametrize("name", ALL)
def test_reversing_direction_and_sign_keeps_ranking(name):
    x, w, dirs, ids = _problem()
    ref = MethodRegistry.get(name).solve(x, w, dirs, ids).ranks
    flipped = x.copy()
    flipped[:, 0] = 200 - flipped[:, 0]  # transformation décroissante, reste > 0
    dirs2 = [Direction.MIN, *dirs[1:]]
    if name in ("SAW", "TOPSIS", "AHP"):  # sensibles à l'échelle : seul l'ordre du dominant
        pytest.skip("méthode dépendante de l'échelle")
    assert MethodRegistry.get(name).solve(flipped, w, dirs2, ids).ranks == ref


@pytest.mark.parametrize("name", ALL)
def test_permuting_alternatives_permutes_ranks(name):
    x, w, dirs, ids = _problem()
    ref = dict(zip(ids, MethodRegistry.get(name).solve(x, w, dirs, ids).ranks, strict=True))
    perm = RNG.permutation(len(ids))
    out = MethodRegistry.get(name).solve(x[perm], w, dirs, [ids[i] for i in perm])
    assert dict(zip(out.alternative_ids, out.ranks, strict=True)) == ref


def test_preference_functions_bounds_and_monotony():
    d = np.linspace(-20, 40, 241)
    for kind in range(1, 7):
        pref = preference(d, kind, q=5, p=15, s=8)
        assert np.all((pref >= 0) & (pref <= 1))
        assert np.all(np.diff(pref) >= -1e-12)
        assert np.all(pref[d <= 0] == 0)


def test_promethee_net_flows_sum_to_zero():
    x, w, dirs, ids = _problem(6, 3)
    phi = MethodRegistry.get("PROMETHEE II").solve(x, w, dirs, ids).scores
    assert phi.sum() == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize(
    "bad",
    [
        {"functions": [9, 1, 1]},
        {"q": [5, 0, 0], "p": [1, 0, 0], "functions": [5, 1, 1]},
        {"functions": [1, 1]},
    ],
)
def test_promethee_invalid_params(bad):
    x, w, dirs, ids = _problem(4, 3)
    with pytest.raises(ValueError):
        MethodRegistry.get("PROMETHEE II", **bad).solve(x, w, dirs, ids)
