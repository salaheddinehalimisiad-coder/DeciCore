"""SAW / WSM et TOPSIS (S1-8)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from mcda_core.methods.base import MCDAMethod, MethodRegistry
from mcda_core.model import Direction, FloatArray
from mcda_core.normalization import NORMALIZERS


@MethodRegistry.register
class SAW(MCDAMethod):
    """Somme pondérée des performances normalisées."""

    name = "SAW"

    def validate_params(self) -> None:
        scheme = self.params.setdefault("normalization", "min-max")
        if scheme not in NORMALIZERS:
            raise ValueError(f"Normalisation inconnue : {scheme}")

    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        normalized = NORMALIZERS[self.params["normalization"]](matrix, directions)
        weighted = normalized * weights
        scores = weighted.sum(axis=1)
        return scores, {"normalisée": normalized, "pondérée": weighted}


@MethodRegistry.register
class TOPSIS(MCDAMethod):
    """Proximité relative à la solution idéale (Hwang et Yoon, 1981), normalisation vectorielle."""

    name = "TOPSIS"

    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        norms = np.sqrt((matrix**2).sum(axis=0))
        normalized = matrix / np.where(norms == 0, 1.0, norms)
        weighted = normalized * weights
        is_max = np.array([d == Direction.MAX for d in directions])
        ideal = np.where(is_max, weighted.max(axis=0), weighted.min(axis=0))
        anti_ideal = np.where(is_max, weighted.min(axis=0), weighted.max(axis=0))
        d_plus = np.sqrt(((weighted - ideal) ** 2).sum(axis=1))
        d_minus = np.sqrt(((weighted - anti_ideal) ** 2).sum(axis=1))
        total = d_plus + d_minus
        closeness = np.where(total == 0, 0.5, d_minus / np.where(total == 0, 1.0, total))
        steps = {
            "normalisée": normalized,
            "pondérée": weighted,
            "idéal positif A+": ideal,
            "idéal négatif A-": anti_ideal,
            "distance D+": d_plus,
            "distance D-": d_minus,
            "proximité Ci": closeness,
        }
        return closeness, steps
