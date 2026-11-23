"""Détermination des poids des critères (§ 6.4 du cahier des charges, EF-08 à EF-10).

Trois sources de poids, toutes renvoyant un vecteur positif de somme 1 :

- ``direct_weights`` : poids saisis par le décideur, vérifiés puis ramenés à Σ = 1 ;
- ``ahp_weights`` : comparaisons par paires de Saaty (vecteur propre, moyenne des colonnes ou
  moyenne géométrique), avec le ratio de cohérence CR ;
- ``entropy_weights`` : méthode objective de l'entropie de Shannon, qui donne plus de poids aux
  critères dont les performances sont les plus dispersées (donc les plus discriminantes).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from mcda_core.methods.ahp import CR_LIMIT, check_pairwise, priorities
from mcda_core.model import FloatArray

WEIGHT_TOLERANCE = 1e-6


def direct_weights(weights: FloatArray) -> FloatArray:
    """Vérifie des poids saisis (≥ 0, somme > 0) et les ramène à une somme de 1."""
    w = np.asarray(weights, dtype=np.float64)
    if w.ndim != 1 or w.size == 0:
        raise ValueError("Il faut au moins un poids")
    if np.isnan(w).any():
        raise ValueError("Un poids n'est pas renseigné")
    negative = np.flatnonzero(w < 0)
    if negative.size:
        raise ValueError(f"Le poids du critère n° {int(negative[0]) + 1} est négatif")
    total = float(w.sum())
    if total <= 0:
        raise ValueError("La somme des poids est nulle : impossible de les normaliser")
    return np.asarray(w / total)


def weights_sum_to_one(weights: FloatArray, tolerance: float = WEIGHT_TOLERANCE) -> bool:
    """Vrai si la somme des poids vaut 1 à ``tolerance`` près (règle V-06)."""
    return abs(float(np.sum(weights)) - 1.0) <= tolerance


@dataclass(frozen=True)
class AHPWeights:
    """Poids issus d'une matrice de Saaty et indicateurs de cohérence."""

    weights: FloatArray
    lambda_max: float
    ci: float
    cr: float

    @property
    def consistent(self) -> bool:
        """CR < 0,10 : comparaisons jugées cohérentes (V-10)."""
        return self.cr < CR_LIMIT


def ahp_weights(matrix: FloatArray, method: str = "vecteur propre") -> AHPWeights:
    """Poids des critères à partir d'une matrice de comparaisons par paires réciproque."""
    check_pairwise(matrix)
    weights, lam, ci, cr = priorities(matrix, method)
    return AHPWeights(np.asarray(weights, dtype=np.float64), lam, ci, cr)


@dataclass(frozen=True)
class EntropyWeights:
    """Étapes de la méthode de l'entropie, consultables par l'utilisateur (transparence)."""

    proportions: FloatArray  # p_ij = x_ij / Σ_i x_ij
    entropy: FloatArray  # e_j ∈ [0, 1]
    diversity: FloatArray  # d_j = 1 − e_j
    weights: FloatArray  # w_j = d_j / Σ d_j


def entropy_weights(matrix: FloatArray) -> EntropyWeights:
    """Poids objectifs par l'entropie de Shannon (Zeleny, 1982 ; Hwang et Yoon, 1981).

    p_ij = x_ij / Σ_i x_ij ; e_j = −(1 / ln m) Σ_i p_ij ln p_ij ; d_j = 1 − e_j ;
    w_j = d_j / Σ_j d_j. Le sens max/min n'intervient pas : l'entropie ne mesure que la
    dispersion. Un critère constant a e_j = 1, donc un poids nul. Si tous les critères sont
    constants, les poids sont égaux.
    """
    x = np.asarray(matrix, dtype=np.float64)
    if x.ndim != 2 or x.shape[0] < 2 or x.shape[1] < 1:
        raise ValueError("L'entropie exige au moins 2 alternatives et 1 critère")
    if np.isnan(x).any():
        raise ValueError("La matrice contient des valeurs manquantes")
    if np.any(x < 0):
        raise ValueError(
            "L'entropie exige des performances positives ou nulles "
            "(une valeur négative n'a pas de proportion)"
        )
    totals = x.sum(axis=0)
    if np.any(totals == 0):
        j = int(np.flatnonzero(totals == 0)[0])
        raise ValueError(f"Le critère n° {j + 1} n'a que des valeurs nulles")
    p = x / totals
    with np.errstate(divide="ignore", invalid="ignore"):
        logs = np.where(p > 0, np.log(p), 0.0)
    entropy = np.clip(-(p * logs).sum(axis=0) / np.log(x.shape[0]), 0.0, 1.0)
    diversity = 1.0 - entropy
    total = float(diversity.sum())
    weights = np.full(x.shape[1], 1.0 / x.shape[1]) if total <= 1e-12 else diversity / total
    return EntropyWeights(p, entropy, diversity, np.asarray(weights, dtype=np.float64))
