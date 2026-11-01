"""Contrat commun des méthodes multicritères et registre (ADR-02, S2-6)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, ClassVar, TypeVar

import numpy as np

from mcda_core.model import Direction, FloatArray

TOLERANCE = 1e-9


def rank_from_scores(scores: FloatArray, higher_is_better: bool = True) -> list[int]:
    """Rangs « compétition » (1, 2, 2, 4) : les ex-aequo, à TOLERANCE près, partagent un rang."""
    values = scores if higher_is_better else -scores
    ranks = []
    for value in values:
        better = int(np.sum(values > value + TOLERANCE))
        ranks.append(better + 1)
    return ranks


@dataclass(frozen=True)
class MethodResult:
    """Résultat d'une méthode : scores, rangs (1 = meilleur) et étapes intermédiaires."""

    method: str
    alternative_ids: tuple[str, ...]
    scores: FloatArray
    ranks: tuple[int, ...]
    steps: dict[str, Any] = field(default_factory=dict)
    params: dict[str, Any] = field(default_factory=dict)
    computed_at: datetime = field(default_factory=datetime.now)

    @property
    def order(self) -> list[str]:
        """Alternatives de la meilleure à la moins bonne."""
        return [a for _, a in sorted(zip(self.ranks, self.alternative_ids, strict=True))]

    def rank_of(self, alternative_id: str) -> int:
        return self.ranks[self.alternative_ids.index(alternative_id)]


class MCDAMethod(ABC):
    """Méthode d'aide à la décision multicritère (patron Template Method)."""

    name: ClassVar[str]

    def __init__(self, **params: Any) -> None:
        self.params = params
        self.validate_params()

    def validate_params(self) -> None:  # noqa: B027 — à surcharger si besoin
        """Vérifie les paramètres propres à la méthode."""

    def solve(
        self,
        matrix: FloatArray,
        weights: FloatArray,
        directions: Sequence[Direction],
        alternative_ids: Sequence[str],
    ) -> MethodResult:
        matrix = np.asarray(matrix, dtype=np.float64)
        weights = np.asarray(weights, dtype=np.float64)
        self._check_inputs(matrix, weights, directions, alternative_ids)
        scores, steps = self._compute(matrix, weights, directions)
        return MethodResult(
            method=self.name,
            alternative_ids=tuple(alternative_ids),
            scores=scores,
            ranks=tuple(rank_from_scores(scores)),
            steps=steps,
            params=dict(self.params),
        )

    @abstractmethod
    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        """Calcule les scores (plus grand = meilleur) et les étapes à afficher."""

    @staticmethod
    def _check_inputs(
        matrix: FloatArray,
        weights: FloatArray,
        directions: Sequence[Direction],
        alternative_ids: Sequence[str],
    ) -> None:
        n_alt, n_crit = matrix.shape
        if n_alt < 2 or n_crit < 1:
            raise ValueError("Il faut au moins 2 alternatives et 1 critère")
        if len(weights) != n_crit or len(directions) != n_crit:
            raise ValueError("Le nombre de poids et de sens doit égaler le nombre de critères")
        if len(alternative_ids) != n_alt:
            raise ValueError("Le nombre d'identifiants doit égaler le nombre d'alternatives")
        if np.isnan(matrix).any():
            raise ValueError("La matrice contient des valeurs manquantes")
        if np.any(weights < 0) or abs(weights.sum() - 1.0) > 1e-6:
            raise ValueError("Les poids doivent être positifs et de somme 1")


M = TypeVar("M", bound=type[MCDAMethod])


class MethodRegistry:
    """Catalogue des méthodes : l'interface construit sa liste à partir de lui."""

    _methods: ClassVar[dict[str, type[MCDAMethod]]] = {}

    @classmethod
    def register(cls, method: M) -> M:
        cls._methods[method.name] = method
        return method

    @classmethod
    def get(cls, name: str, **params: Any) -> MCDAMethod:
        if name not in cls._methods:
            raise KeyError(f"Méthode inconnue : {name}")
        return cls._methods[name](**params)

    ORDER: ClassVar[tuple[str, ...]] = ("SAW", "TOPSIS", "AHP", "ELECTRE II", "PROMETHEE II")

    @classmethod
    def names(cls) -> list[str]:
        """Ordre du cahier des charges, puis les méthodes ajoutées ensuite (PFE)."""
        known = [n for n in cls.ORDER if n in cls._methods]
        return known + [n for n in cls._methods if n not in cls.ORDER]
