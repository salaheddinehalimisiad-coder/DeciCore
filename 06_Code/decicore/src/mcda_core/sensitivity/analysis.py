"""Analyse de sensibilité et de robustesse vis-à-vis des poids (S3-3, S3-4).

- ``weight_sweep`` : on fait varier le poids d'un critère de 0 à 1 (ou de ±10 % à ±50 % autour de
  sa valeur, paramètre ``span``), les autres poids gardant leurs proportions (redistribution
  proportionnelle), et on suit le rang de chaque alternative. L'intervalle de stabilité est la
  plage de poids, contenant la valeur actuelle, sur laquelle le gagnant actuel reste premier.
- ``monte_carlo`` : tirages aléatoires de poids (loi de Dirichlet), centrés sur les poids actuels
  ou uniformes sur le simplexe ; on mesure l'acceptabilité de chaque rang (idée de SMAA), la
  fréquence de victoire de chaque alternative et l'indice de stabilité (part des tirages où le
  gagnant obtenu avec les poids saisis reste premier).
- ``critical_weights`` : pour chaque critère, le poids le plus proche de la valeur actuelle qui
  fait perdre la première place au gagnant (poids critique).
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


def sweep_values(current: float, points: int, span: float | None = None) -> FloatArray:
    """Poids testés : [0, 1] entier, ou [w(1 − span), w(1 + span)] borné à [0, 1]."""
    if span is None:
        low, high = 0.0, 1.0
    else:
        if not 0.0 < span <= 1.0:
            raise ValueError("La variation relative doit être comprise entre 0 et 100 %")
        low, high = max(0.0, current * (1 - span)), min(1.0, current * (1 + span))
        if high - low < 1e-12:  # poids nul : on explore quand même un petit voisinage
            low, high = max(0.0, current - span / 10), min(1.0, current + span / 10)
    return np.unique(np.append(np.linspace(low, high, points), current))


def weight_sweep(
    method: MCDAMethod,
    data: DecisionInputs,
    criterion_index: int,
    *,
    points: int = 41,
    span: float | None = None,
) -> SweepResult:
    """Rangs des alternatives quand le poids du critère varie (EF-19).

    ``span`` = 0,1 à 0,5 limite l'exploration à ±10 % … ±50 % du poids actuel ; None explore
    tout l'intervalle [0, 1]."""
    if points < 2:
        raise ValueError("Il faut au moins 2 points")
    weights, alternative_ids = data.weights, list(data.alternative_ids)
    current = float(weights[criterion_index])
    values = sweep_values(current, points, span)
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
    reference_winner: str | None = None  # premier avec les poids saisis

    @property
    def first_rank_share(self) -> FloatArray:
        """Fréquence de victoire de chaque alternative."""
        return np.asarray(self.acceptability[:, 0])

    @property
    def stability_index(self) -> float | None:
        """Part des tirages où le gagnant des poids saisis reste premier (1 = très stable)."""
        if self.reference_winner is None:
            return None
        return float(self.first_rank_share[self.alternative_ids.index(self.reference_winner)])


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
        ranks = np.asarray(data.solve(method, w / w.sum()).ranks)
        counts[np.arange(m), ranks - 1] += 1
        total += ranks
    reference = data.solve(method)
    leaders = [a for a, r in zip(reference.alternative_ids, reference.ranks, strict=True) if r == 1]
    return RobustnessResult(
        tuple(data.alternative_ids),
        samples,
        counts / samples,
        total / samples,
        leaders[0] if len(leaders) == 1 else None,
    )


@dataclass(frozen=True)
class CriticalWeight:
    """Poids d'un critère à partir duquel le gagnant actuel perd la première place."""

    criterion_index: int
    current: float
    critical: float | None  # None : le gagnant reste premier sur tout [0, 1]

    @property
    def margin(self) -> float | None:
        """Écart absolu entre le poids actuel et le poids critique."""
        return None if self.critical is None else abs(self.critical - self.current)


def critical_weights(
    method: MCDAMethod, data: DecisionInputs, *, points: int = 101
) -> list[CriticalWeight]:
    """Poids critique de chaque critère (EF-20), du plus fragile au plus sûr."""
    out = []
    for j in range(len(data.weights)):
        sweep = weight_sweep(method, data, j, points=points)
        low, high = sweep.stability
        edges = [e for e in (low, high) if 0.0 < e < 1.0 and e != sweep.current_weight]
        critical = min(edges, key=lambda e: abs(e - sweep.current_weight)) if edges else None
        out.append(CriticalWeight(j, sweep.current_weight, critical))
    return sorted(out, key=lambda c: (c.margin is None, c.margin or 0.0))
