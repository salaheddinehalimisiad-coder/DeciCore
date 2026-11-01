"""Normalisation de la matrice de décision (S1-7).

Toutes les fonctions renvoient une matrice où « plus grand = meilleur » pour chaque critère,
quel que soit son sens d'origine.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np

from mcda_core.model import Direction, FloatArray

Normalizer = Callable[[FloatArray, Sequence[Direction]], FloatArray]


def _is_max(directions: Sequence[Direction]) -> np.ndarray:
    return np.array([d == Direction.MAX for d in directions])


def min_max(matrix: FloatArray, directions: Sequence[Direction]) -> FloatArray:
    """(x − min) / (max − min) pour MAX, (max − x) / (max − min) pour MIN. Critère constant → 1."""
    low, high = matrix.min(axis=0), matrix.max(axis=0)
    span = high - low
    safe = np.where(span == 0, 1.0, span)
    benefit = (matrix - low) / safe
    cost = (high - matrix) / safe
    result = np.where(_is_max(directions), benefit, cost)
    return np.where(span == 0, 1.0, result)


def vector(matrix: FloatArray, directions: Sequence[Direction]) -> FloatArray:
    """x / ‖colonne‖ ; pour MIN, 1 − x / ‖colonne‖ (utilisé hors TOPSIS)."""
    norms = np.sqrt((matrix**2).sum(axis=0))
    scaled = matrix / np.where(norms == 0, 1.0, norms)
    return np.where(_is_max(directions), scaled, 1.0 - scaled)


def linear_sum(matrix: FloatArray, directions: Sequence[Direction]) -> FloatArray:
    """x / Σx pour MAX, (1/x) / Σ(1/x) pour MIN. Exige des valeurs strictement positives (V-09)."""
    if np.any(matrix <= 0):
        raise ValueError("La normalisation par la somme exige des valeurs strictement positives")
    benefit = matrix / matrix.sum(axis=0)
    inverse = 1.0 / matrix
    cost = inverse / inverse.sum(axis=0)
    return np.where(_is_max(directions), benefit, cost)


def linear_max(matrix: FloatArray, directions: Sequence[Direction]) -> FloatArray:
    """x / max pour MAX, min / x pour MIN. Exige des valeurs strictement positives (V-09)."""
    if np.any(matrix <= 0):
        raise ValueError("La normalisation par le maximum exige des valeurs strictement positives")
    benefit = matrix / matrix.max(axis=0)
    cost = matrix.min(axis=0) / matrix
    return np.where(_is_max(directions), benefit, cost)


NORMALIZERS: dict[str, Normalizer] = {
    "min-max": min_max,
    "vectorielle": vector,
    "somme": linear_sum,
    "max": linear_max,
}
