"""PROMETHEE II (Brans et Vincke, 1985) : flux nets de surclassement (S2-3)."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from mcda_core.methods.base import MCDAMethod, MethodRegistry
from mcda_core.model import Direction, FloatArray

# Les six fonctions de préférence généralisées de Brans, numérotées 1 à 6.
FUNCTION_NAMES = {
    1: "usuelle",
    2: "en U (q)",
    3: "en V (p)",
    4: "à paliers (q, p)",
    5: "linéaire (q, p)",
    6: "gaussienne (s)",
}


def preference(d: FloatArray, kind: int, q: float, p: float, s: float) -> FloatArray:  # noqa: PLR0911
    """Degré de préférence P(d) ∈ [0, 1] pour un écart d (déjà orienté : d > 0 = mieux)."""
    if kind == 1:
        return (d > 0).astype(float)
    if kind == 2:
        return (d > q).astype(float)
    if kind == 3:
        return np.clip(d / p, 0.0, 1.0) if p > 0 else (d > 0).astype(float)
    if kind == 4:
        return np.where(d > p, 1.0, np.where(d > q, 0.5, 0.0))
    if kind == 5:
        if p <= q:
            return (d > q).astype(float)
        return np.where(d > p, 1.0, np.where(d > q, (d - q) / (p - q), 0.0))
    if kind == 6:
        if s <= 0:
            return (d > 0).astype(float)
        return np.where(d > 0, 1.0 - np.exp(-(d**2) / (2 * s**2)), 0.0)
    raise ValueError(f"Fonction de préférence inconnue : {kind}")


@MethodRegistry.register
class PROMETHEE2(MCDAMethod):
    """Paramètres par critère : ``functions`` (1-6), ``q``, ``p``, ``s``
    (listes, dans les unités du critère).

    Sans paramètre, chaque critère utilise la fonction usuelle (type 1).
    """

    name = "PROMETHEE II"

    def _criterion_params(self, n: int) -> tuple[list[int], list[float], list[float], list[float]]:
        functions = list(self.params.get("functions") or [1] * n)
        q = list(self.params.get("q") or [0.0] * n)
        p = list(self.params.get("p") or [0.0] * n)
        s = list(self.params.get("s") or [0.0] * n)
        if not len(functions) == len(q) == len(p) == len(s) == n:
            raise ValueError("Il faut une fonction de préférence et des seuils par critère")
        for j in range(n):
            if functions[j] not in FUNCTION_NAMES:
                raise ValueError(f"Fonction de préférence inconnue : {functions[j]}")
            if min(q[j], p[j], s[j]) < 0 or (functions[j] in (4, 5) and q[j] > p[j]):
                raise ValueError("Seuils invalides : il faut 0 ≤ q ≤ p et s ≥ 0")
        return functions, q, p, s

    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        n_alt, n_crit = matrix.shape
        functions, q, p, s = self._criterion_params(n_crit)
        signs = np.array([1.0 if d == Direction.MAX else -1.0 for d in directions])
        oriented = matrix * signs
        # pi[a, b] = Σ_j w_j · P_j(g_j(a) − g_j(b))
        pi = np.zeros((n_alt, n_alt))
        for j in range(n_crit):
            diff = oriented[:, j][:, None] - oriented[:, j][None, :]
            pi += weights[j] * preference(diff, functions[j], q[j], p[j], s[j])
        np.fill_diagonal(pi, 0.0)
        phi_plus = pi.sum(axis=1) / (n_alt - 1)
        phi_minus = pi.sum(axis=0) / (n_alt - 1)
        phi = phi_plus - phi_minus
        steps = {
            "indices de préférence π(a,b)": pi,
            "flux sortant Φ+": phi_plus,
            "flux entrant Φ-": phi_minus,
            "flux net Φ": phi,
        }
        return phi, steps
