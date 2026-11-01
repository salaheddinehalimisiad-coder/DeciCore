"""Décision dans l'incertitude et dans le risque sur une matrice des gains (S4-1, S4-2).

Lignes = actions (alternatives), colonnes = états de la nature. Par défaut les valeurs sont des
gains (plus grand = mieux). Pour des coûts, passer ``gains=False`` : la matrice est négée, ce qui
rend toutes les règles valables, puis les valeurs affichées sont remises en coûts.

Chaque fonction renvoie un score par action, plus grand = meilleur (le regret de Savage est
renvoyé négé ; ``regret_matrix`` donne les regrets eux-mêmes).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mcda_core.methods.base import rank_from_scores
from mcda_core.model import FloatArray


def _payoffs(matrix: FloatArray, gains: bool = True) -> FloatArray:
    m = np.asarray(matrix, dtype=float)
    if m.ndim != 2 or m.shape[0] < 2 or m.shape[1] < 1:
        raise ValueError("Il faut une matrice d'au moins 2 actions et 1 état")
    if np.isnan(m).any():
        raise ValueError("La matrice des gains contient des valeurs manquantes")
    return m if gains else -m


def wald(matrix: FloatArray, gains: bool = True) -> FloatArray:
    """Maximin (pessimiste) : le pire résultat de chaque action."""
    return np.asarray(_payoffs(matrix, gains).min(axis=1))


def maximax(matrix: FloatArray, gains: bool = True) -> FloatArray:
    """Optimiste : le meilleur résultat de chaque action."""
    return np.asarray(_payoffs(matrix, gains).max(axis=1))


def laplace(matrix: FloatArray, gains: bool = True) -> FloatArray:
    """États équiprobables : moyenne des résultats."""
    return np.asarray(_payoffs(matrix, gains).mean(axis=1))


def hurwicz(matrix: FloatArray, alpha: float, gains: bool = True) -> FloatArray:
    """α · meilleur + (1 − α) · pire, α = coefficient d'optimisme dans [0, 1]."""
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("Le coefficient d'optimisme α doit être entre 0 et 1")
    m = _payoffs(matrix, gains)
    return np.asarray(alpha * m.max(axis=1) + (1 - alpha) * m.min(axis=1))


def regret_matrix(matrix: FloatArray, gains: bool = True) -> FloatArray:
    """Regret r_ij = meilleur résultat de l'état j − résultat de l'action i dans l'état j."""
    m = _payoffs(matrix, gains)
    return np.asarray(m.max(axis=0) - m)


def savage(matrix: FloatArray, gains: bool = True) -> FloatArray:
    """Minimax regret : score = − regret maximal (plus grand = meilleur)."""
    return np.asarray(-regret_matrix(matrix, gains).max(axis=1))


def expected_value(matrix: FloatArray, probabilities: FloatArray, gains: bool = True) -> FloatArray:
    """Espérance mathématique Σ_j p_j · x_ij."""
    p = np.asarray(probabilities, dtype=float)
    m = _payoffs(matrix, gains)
    if p.shape != (m.shape[1],):
        raise ValueError("Il faut une probabilité par état de la nature")
    if np.any(p < 0) or abs(p.sum() - 1.0) > 1e-6:
        raise ValueError("Les probabilités doivent être positives et de somme 1")
    return np.asarray(m @ p)


def standard_deviation(matrix: FloatArray, probabilities: FloatArray) -> FloatArray:
    """Écart type des résultats sous les probabilités : mesure du risque de chaque action."""
    m = np.asarray(matrix, dtype=float)
    mean = expected_value(m, probabilities)
    return np.asarray(np.sqrt(((m - mean[:, None]) ** 2) @ np.asarray(probabilities)))


def expected_value_of_perfect_information(matrix: FloatArray, probabilities: FloatArray) -> float:
    """VEIP = E[meilleur gain par état] − meilleure espérance (gains)."""
    m = _payoffs(matrix)
    p = np.asarray(probabilities, dtype=float)
    return float(m.max(axis=0) @ p - np.max(expected_value(m, p)))


@dataclass(frozen=True)
class CriterionOutcome:
    name: str
    values: FloatArray  # valeur du critère par action, dans l'unité de la matrice
    ranks: tuple[int, ...]
    best: tuple[str, ...]  # action(s) recommandée(s)


@dataclass(frozen=True)
class UncertaintyReport:
    alternative_ids: tuple[str, ...]
    gains: bool
    alpha: float
    outcomes: tuple[CriterionOutcome, ...]
    regrets: FloatArray
    standard_deviation: FloatArray | None = None
    evpi: float | None = None

    def outcome(self, name: str) -> CriterionOutcome:
        return next(o for o in self.outcomes if o.name == name)


def analyse(
    matrix: FloatArray,
    alternative_ids: list[str] | tuple[str, ...],
    *,
    alpha: float = 0.5,
    gains: bool = True,
    probabilities: FloatArray | None = None,
) -> UncertaintyReport:
    """Applique les cinq critères d'incertitude et, si des probabilités sont fournies, le risque."""
    ids = tuple(alternative_ids)
    sign = 1.0 if gains else -1.0
    scores = {
        "Wald (maximin)": wald(matrix, gains),
        "Maximax": maximax(matrix, gains),
        "Laplace": laplace(matrix, gains),
        f"Hurwicz (α = {alpha:g})".replace(".", ","): hurwicz(matrix, alpha, gains),
        "Savage (minimax regret)": savage(matrix, gains),
    }
    std = evpi = None
    if probabilities is not None:
        scores["Espérance mathématique"] = expected_value(matrix, probabilities, gains)
        std = standard_deviation(matrix, probabilities)
        if gains:
            evpi = expected_value_of_perfect_information(matrix, probabilities)
    outcomes = []
    for name, score in scores.items():
        ranks = tuple(rank_from_scores(score))
        shown = -score if name.startswith("Savage") else sign * score
        best = tuple(a for a, r in zip(ids, ranks, strict=True) if r == 1)
        outcomes.append(CriterionOutcome(name, shown, ranks, best))
    return UncertaintyReport(
        ids, gains, alpha, tuple(outcomes), regret_matrix(matrix, gains), std, evpi
    )
