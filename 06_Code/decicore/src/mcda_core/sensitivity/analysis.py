"""Analyse de sensibilité et de robustesse vis-à-vis des poids (S3-3, S3-4).

- ``weight_sweep`` : on fait varier le poids d'un critère de 0 à 1, les autres poids gardant
  leurs proportions, et on suit le rang de chaque alternative. L'intervalle de stabilité est la
  plage de poids, contenant la valeur actuelle, sur laquelle le gagnant actuel reste premier.
- ``monte_carlo`` : tirages aléatoires de poids (loi de Dirichlet), centrés sur les poids actuels
  ou uniformes sur le simplexe ; on mesure l'acceptabilité de chaque rang (idée de SMAA).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from mcda_core.methods.base import MCDAMethod, MethodResult
from mcda_core.model import Direction, FloatArray, Problem


@dataclass(frozen=True)
class DecisionInputs:
    """Ce dont une méthode a besoin : matrice, poids, sens et identifiants."""

    matrix: FloatArray
    weights: FloatArray
    directions: Sequence[Direction]
    alternative_ids: Sequence[str]

    @classmethod
    def from_problem(cls, problem: Problem) -> DecisionInputs:
        return cls(problem.matrix, problem.weights, problem.directions, problem.alternative_ids)

    def solve(self, method: MCDAMethod, weights: FloatArray | None = None) -> MethodResult:
        w = self.weights if weights is None else weights
        return method.solve(self.matrix, w, self.directions, self.alternative_ids)


def reweight(weights: FloatArray, j: int, value: float) -> FloatArray:
    """Fixe w_j = value et répartit 1 − value entre les autres en gardant leurs proportions."""
    if not 0.0 <= value <= 1.0:
        raise ValueError("Le poids doit être entre 0 et 1")
    out = np.asarray(weights, dtype=float).copy()
    others = np.arange(len(out)) != j
    rest = out[others].sum()
    if others.any():
        out[others] = (out[others] / rest if rest > 0 else 1.0 / others.sum()) * (1.0 - value)
    out[j] = value if others.any() else 1.0
    return out


@dataclass(frozen=True)
class SweepResult:
    criterion_index: int
    values: FloatArray  # poids testés (p,)
    ranks: FloatArray  # p × m
    current_weight: float
    winner: str  # gagnant avec les poids actuels
    stability: tuple[float, float]  # plage [bas, haut] où le gagnant reste premier


def weight_sweep(
    method: MCDAMethod, data: DecisionInputs, criterion_index: int, *, points: int = 41
) -> SweepResult:
    if points < 2:
        raise ValueError("Il faut au moins 2 points")
    weights, alternative_ids = data.weights, list(data.alternative_ids)
    current = float(weights[criterion_index])
    values = np.unique(np.append(np.linspace(0.0, 1.0, points), current))
    ranks = np.array(
        [data.solve(method, reweight(weights, criterion_index, v)).ranks for v in values],
        dtype=float,
    )
    winner = data.solve(method).order[0]
    w = alternative_ids.index(winner)
    first = ranks[:, w] == 1
    i = int(np.searchsorted(values, current))
    low = high = i
    while low > 0 and first[low - 1]:
        low -= 1
    while high < len(values) - 1 and first[high + 1]:
        high += 1
    stability = (float(values[low]), float(values[high])) if first[i] else (current, current)
    return SweepResult(criterion_index, values, ranks, current, winner, stability)


@dataclass(frozen=True)
class RobustnessResult:
    alternative_ids: tuple[str, ...]
    samples: int
    acceptability: FloatArray  # m × m : part des tirages où l'alternative a le rang r (colonne)
    mean_rank: FloatArray

    @property
    def first_rank_share(self) -> FloatArray:
        return np.asarray(self.acceptability[:, 0])


def sample_weights(
    weights: FloatArray, samples: int, concentration: float | None, rng: np.random.Generator
) -> FloatArray:
    """Dirichlet(α = c · w) autour des poids actuels, ou Dirichlet(1, …, 1) si ``concentration``
    vaut None. Plus c est grand, plus les tirages restent proches des poids saisis."""
    n = len(weights)
    if concentration is None:
        alpha = np.ones(n)
    else:
        if concentration <= 0:
            raise ValueError("La concentration doit être strictement positive")
        alpha = np.maximum(np.asarray(weights, dtype=float) * concentration, 1e-3)
    return rng.dirichlet(alpha, size=samples)


def monte_carlo(
    method: MCDAMethod,
    data: DecisionInputs,
    *,
    samples: int = 500,
    concentration: float | None = 50.0,
    seed: int = 2026,
) -> RobustnessResult:
    if samples < 1:
        raise ValueError("Il faut au moins un tirage")
    rng = np.random.default_rng(seed)
    m = len(data.alternative_ids)
    counts = np.zeros((m, m))
    total = np.zeros(m)
    for w in sample_weights(data.weights, samples, concentration, rng):
        ranks = data.solve(method, w / w.sum()).ranks
        for a, r in enumerate(ranks):
            counts[a, r - 1] += 1
            total[a] += r
    return RobustnessResult(tuple(data.alternative_ids), samples, counts / samples, total / samples)
