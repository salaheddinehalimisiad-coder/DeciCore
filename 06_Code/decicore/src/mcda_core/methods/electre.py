"""ELECTRE II (Roy et Bertier, 1973) : surclassements fort et faible, double distillation (S2-2).

Paramètres (valeurs par défaut de la littérature) :
- seuils de concordance ``c_minus`` < ``c_zero`` < ``c_plus`` (0,65 ; 0,75 ; 0,85) ;
- seuils de discordance ``d_loose`` > ``d_strict`` (0,50 ; 0,25), écarts rapportés à l'étendue
  de chaque critère, donc entre 0 et 1.

Surclassement fort a S^F b : C(a,b) ≥ C(b,a) et
  [C(a,b) ≥ c+ et D(a,b) ≤ d_loose] ou [C(a,b) ≥ c0 et D(a,b) ≤ d_strict].
Surclassement faible a S^f b : C(a,b) ≥ C(b,a), C(a,b) ≥ c- et D(a,b) ≤ d_loose.
Le rang final est la moyenne des rangs des préordres descendant et ascendant.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from mcda_core.methods.base import MCDAMethod, MethodRegistry
from mcda_core.model import Direction, FloatArray

BoolArray = np.ndarray[Any, np.dtype[np.bool_]]
DEFAULTS = {"c_minus": 0.65, "c_zero": 0.75, "c_plus": 0.85, "d_loose": 0.50, "d_strict": 0.25}


def concordance_discordance(
    matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
) -> tuple[FloatArray, FloatArray]:
    signs = np.array([1.0 if d == Direction.MAX else -1.0 for d in directions])
    g = matrix * signs
    spread = g.max(axis=0) - g.min(axis=0)
    spread = np.where(spread == 0, 1.0, spread)
    diff = g[:, None, :] - g[None, :, :]  # diff[a, b, j] = g_j(a) − g_j(b)
    concordance = ((diff >= 0) * weights).sum(axis=2)
    discordance = np.clip((-diff / spread).max(axis=2), 0.0, None)
    np.fill_diagonal(concordance, 0.0)
    np.fill_diagonal(discordance, 0.0)
    return concordance, discordance


def distill(strong: BoolArray, weak: BoolArray, descending: bool) -> list[int]:
    """Classe de chaque alternative (1 = première extraite)."""
    if not descending:  # la distillation ascendante travaille sur les relations inversées
        strong, weak = strong.T, weak.T
    remaining = list(range(strong.shape[0]))
    classes = [0] * strong.shape[0]
    level = 0
    while remaining:
        level += 1
        sub = np.ix_(remaining, remaining)
        candidates = [r for r, col in zip(remaining, strong[sub].T, strict=True) if not col.any()]
        candidates = candidates or remaining  # circuit : on garde tout l'ensemble
        sub_c = np.ix_(candidates, candidates)
        chosen = [c for c, col in zip(candidates, weak[sub_c].T, strict=True) if not col.any()]
        chosen = chosen or candidates
        for c in chosen:
            classes[c] = level
        remaining = [r for r in remaining if r not in chosen]
    if not descending:  # la première classe extraite est la pire
        classes = [level + 1 - c for c in classes]
    return classes


def outranking_relations(
    concordance: FloatArray, discordance: FloatArray, params: dict[str, float]
) -> tuple[BoolArray, BoolArray]:
    """Surclassements fort et faible à partir des indices C(a,b) et D(a,b) et des seuils."""
    c, d, p = concordance, discordance, params
    dominant = c >= c.T
    np.fill_diagonal(dominant, False)
    strong = dominant & (
        ((c >= p["c_plus"]) & (d <= p["d_loose"])) | ((c >= p["c_zero"]) & (d <= p["d_strict"]))
    )
    weak = dominant & (c >= p["c_minus"]) & (d <= p["d_loose"])
    return strong, weak


def preorders(strong: BoolArray, weak: BoolArray) -> tuple[FloatArray, FloatArray, FloatArray]:
    """Préordres descendant (V′) et ascendant (V″), et leur moyenne (rang final)."""
    down = np.array(distill(strong, weak, descending=True), dtype=float)
    up = np.array(distill(strong, weak, descending=False), dtype=float)
    return down, up, (down + up) / 2


@MethodRegistry.register
class ELECTRE2(MCDAMethod):
    name = "ELECTRE II"

    def validate_params(self) -> None:
        for key, value in DEFAULTS.items():
            self.params.setdefault(key, value)
        p = self.params
        if not 0 < p["c_minus"] < p["c_zero"] < p["c_plus"] <= 1:
            raise ValueError("Seuils de concordance : il faut 0 < c- < c0 < c+ ≤ 1")
        if not 0 <= p["d_strict"] < p["d_loose"] <= 1:
            raise ValueError("Seuils de discordance : il faut 0 ≤ d strict < d large ≤ 1")

    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        c, d = concordance_discordance(matrix, weights, directions)
        strong, weak = outranking_relations(c, d, self.params)
        down, up, mean_rank = preorders(strong, weak)
        steps = {
            "concordance C(a,b)": c,
            "discordance D(a,b)": d,
            "surclassement fort (a,b)": strong.astype(float),
            "surclassement faible (a,b)": weak.astype(float),
            "préordre descendant": down,
            "préordre ascendant": up,
            "rang moyen": mean_rank,
        }
        return -mean_rank, steps
