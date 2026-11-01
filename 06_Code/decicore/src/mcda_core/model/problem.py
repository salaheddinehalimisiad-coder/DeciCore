"""Modèle du domaine : problème de décision, alternatives, critères et matrice (S1-1 à S1-4)."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]


class Direction(StrEnum):
    """Sens d'optimisation d'un critère."""

    MAX = "MAX"
    MIN = "MIN"


class ProblemKind(StrEnum):
    """Famille du problème de décision."""

    MULTICRITERIA = "MULTICRITERIA"
    UNCERTAINTY = "UNCERTAINTY"
    RISK = "RISK"


class DuplicateIdError(ValueError):
    """Un identifiant ou un nom existe déjà dans le problème."""


class UnknownIdError(KeyError):
    """L'identifiant demandé n'existe pas dans le problème."""


@dataclass
class Alternative:
    """Une option comparée (ex. un fournisseur)."""

    id: str
    name: str
    description: str = ""


@dataclass
class Criterion:
    """Un point de vue d'évaluation.

    ``scale`` associe des libellés qualitatifs à des notes (ex. {"Bon": 4}).
    ``q``, ``p`` et ``s`` sont les seuils de PROMETHEE II (indifférence, préférence, gaussien).
    """

    id: str
    name: str
    direction: Direction = Direction.MAX
    weight: float = 0.0
    unit: str = ""
    scale: dict[str, float] | None = None
    preference_type: int = 1
    q: float = 0.0
    p: float = 0.0
    s: float = 0.0

    @property
    def is_qualitative(self) -> bool:
        return bool(self.scale)

    def to_score(self, value: float | str) -> float:
        """Convertit une valeur (nombre ou libellé de l'échelle) en note numérique."""
        if isinstance(value, str):
            if not self.scale or value not in self.scale:
                raise ValueError(f"« {value} » n'appartient pas à l'échelle du critère {self.id}")
            return float(self.scale[value])
        return float(value)


@dataclass
class Problem:
    """Racine de l'agrégat : garantit la cohérence entre alternatives, critères et matrice.

    La matrice est stockée en NumPy ; ``nan`` signifie « valeur non renseignée ».
    """

    name: str
    description: str = ""
    decision_maker: str = ""
    created_at: date = field(default_factory=date.today)
    kind: ProblemKind = ProblemKind.MULTICRITERIA
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    alternatives: list[Alternative] = field(default_factory=list)
    criteria: list[Criterion] = field(default_factory=list)
    _values: FloatArray = field(default_factory=lambda: np.empty((0, 0)), repr=False)

    # ---------- alternatives
    def add_alternative(self, alternative: Alternative) -> None:
        self._ensure_unique(alternative.id, alternative.name, self.alternatives)
        self.alternatives.append(alternative)
        row = np.full((1, len(self.criteria)), np.nan)
        self._values = np.vstack([self._values, row])

    def rename_alternative(
        self, alternative_id: str, name: str | None = None, description: str | None = None
    ) -> None:
        """Modifie le nom (unique, insensible à la casse) ou la description d'une alternative."""
        alternative = self.alternatives[self._index(alternative_id, self.alternatives)]
        if name is not None and name != alternative.name:
            self._check_name(name, [a for a in self.alternatives if a is not alternative])
            alternative.name = name
        if description is not None:
            alternative.description = description

    def remove_alternative(self, alternative_id: str) -> None:
        index = self._index(alternative_id, self.alternatives)
        del self.alternatives[index]
        self._values = np.delete(self._values, index, axis=0)

    # ---------- critères
    def add_criterion(self, criterion: Criterion) -> None:
        self._ensure_unique(criterion.id, criterion.name, self.criteria)
        self.criteria.append(criterion)
        column = np.full((len(self.alternatives), 1), np.nan)
        self._values = np.hstack([self._values, column])

    def remove_criterion(self, criterion_id: str) -> None:
        index = self._index(criterion_id, self.criteria)
        del self.criteria[index]
        self._values = np.delete(self._values, index, axis=1)

    def rename_criterion(self, criterion_id: str, name: str) -> None:
        """Renomme un critère ; le nom reste unique (insensible à la casse)."""
        criterion = self.criterion(criterion_id)
        if name != criterion.name:
            self._check_name(name, [c for c in self.criteria if c is not criterion])
            criterion.name = name

    def criterion(self, criterion_id: str) -> Criterion:
        return self.criteria[self._index(criterion_id, self.criteria)]

    # ---------- matrice
    def set_value(self, alternative_id: str, criterion_id: str, value: float | str | None) -> None:
        i = self._index(alternative_id, self.alternatives)
        j = self._index(criterion_id, self.criteria)
        self._values[i, j] = np.nan if value is None else self.criteria[j].to_score(value)

    def get_value(self, alternative_id: str, criterion_id: str) -> float:
        i = self._index(alternative_id, self.alternatives)
        j = self._index(criterion_id, self.criteria)
        return float(self._values[i, j])

    def value_at(self, row: int, column: int) -> float:
        """Valeur par position, sans copier la matrice (affichage cellule par cellule)."""
        return float(self._values[row, column])

    def filled_count(self, row: int) -> int:
        """Nombre de valeurs renseignées pour l'alternative de rang ``row``."""
        return int((~np.isnan(self._values[row])).sum())

    @property
    def matrix(self) -> FloatArray:
        """Copie de la matrice de décision (alternatives × critères)."""
        return self._values.copy()

    @property
    def weights(self) -> FloatArray:
        return np.array([c.weight for c in self.criteria], dtype=np.float64)

    @property
    def directions(self) -> list[Direction]:
        return [c.direction for c in self.criteria]

    @property
    def alternative_ids(self) -> list[str]:
        return [a.id for a in self.alternatives]

    # ---------- outils internes
    @classmethod
    def _ensure_unique(
        cls, new_id: str, new_name: str, items: Sequence[Alternative | Criterion]
    ) -> None:
        if not new_id.strip():
            raise ValueError("L'identifiant ne doit pas être vide")
        if any(item.id == new_id for item in items):
            raise DuplicateIdError(f"Identifiant déjà utilisé : {new_id}")
        cls._check_name(new_name, items)

    @staticmethod
    def _check_name(name: str, items: Sequence[Alternative | Criterion]) -> None:
        if not name.strip():
            raise ValueError("Le nom ne doit pas être vide")
        if any(item.name.casefold() == name.casefold() for item in items):
            raise DuplicateIdError(f"Nom déjà utilisé : {name}")

    @staticmethod
    def _index(item_id: str, items: Sequence[Alternative | Criterion]) -> int:
        for index, item in enumerate(items):
            if item.id == item_id:
                return index
        raise UnknownIdError(item_id)
