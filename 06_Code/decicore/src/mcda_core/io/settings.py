"""Réglages d'un problème qui ne font pas partie du modèle mais changent les résultats.

Normalisation SAW, seuils ELECTRE II, matrices de comparaison AHP, coefficient de Hurwicz,
gains ou coûts, arbre de décision et jeu d'origine. Ils sont enregistrés avec le problème
(table ``problem_settings``) sous forme de JSON versionné : leurs formes varient (matrices n × n,
arbre) et ils ne servent jamais de critère de recherche.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from mcda_core.methods.electre import DEFAULTS as ELECTRE_DEFAULTS
from mcda_core.model import FloatArray
from mcda_core.risk import Node

SETTINGS_VERSION = 1


@dataclass
class ProblemSettings:
    normalization: str = "min-max"
    electre: dict[str, float] = field(default_factory=lambda: dict(ELECTRE_DEFAULTS))
    ahp_method: str = "vecteur propre"
    ahp_criteria: FloatArray | None = None  # matrice de Saaty des critères
    ahp_alternatives: list[FloatArray | None] | None = None  # une matrice par critère
    alpha: float = 0.5  # optimisme de Hurwicz
    gains: bool = True  # la matrice contient des gains (sinon des coûts)
    tree: Node | None = None
    dataset_key: str | None = None  # jeu du catalogue d'où vient le problème

    def to_json(self) -> str:
        data: dict[str, Any] = {
            "version": SETTINGS_VERSION,
            "normalization": self.normalization,
            "electre": self.electre,
            "ahp_method": self.ahp_method,
            "ahp_criteria": _matrix_out(self.ahp_criteria),
            "ahp_alternatives": None
            if self.ahp_alternatives is None
            else [_matrix_out(m) for m in self.ahp_alternatives],
            "alpha": self.alpha,
            "gains": self.gains,
            "tree": None if self.tree is None else self.tree.to_dict(),
            "dataset_key": self.dataset_key,
        }
        return json.dumps(data, ensure_ascii=False)

    @classmethod
    def from_json(cls, text: str) -> ProblemSettings:
        """Relit des réglages ; une clé absente prend sa valeur par défaut."""
        data = json.loads(text)
        version = int(data.get("version", 1))
        if version > SETTINGS_VERSION:
            raise ValueError(
                f"Réglages enregistrés par une version plus récente de DeciCore (version {version})"
            )
        default = cls()
        raw = data.get("ahp_alternatives")
        alternatives = None if raw is None else [_matrix_in(m) for m in raw]
        return cls(
            normalization=str(data.get("normalization", default.normalization)),
            electre={**default.electre, **data.get("electre", {})},
            ahp_method=str(data.get("ahp_method", default.ahp_method)),
            ahp_criteria=_matrix_in(data.get("ahp_criteria")),
            ahp_alternatives=alternatives,
            alpha=float(data.get("alpha", default.alpha)),
            gains=bool(data.get("gains", default.gains)),
            tree=Node.from_dict(data["tree"]) if data.get("tree") else None,
            dataset_key=data.get("dataset_key"),
        )


def _matrix_out(matrix: FloatArray | None) -> list[list[float]] | None:
    return None if matrix is None else np.asarray(matrix, dtype=float).tolist()


def _matrix_in(rows: list[list[float]] | None) -> FloatArray | None:
    return None if rows is None else np.asarray(rows, dtype=float)
