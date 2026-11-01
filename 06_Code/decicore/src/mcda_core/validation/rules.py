"""Règles de validation V-01 à V-14 du cahier des charges (S1-5).

Une règle = une classe. Le validateur les exécute toutes et renvoie un rapport ; un calcul n'est
lancé que si le rapport ne contient aucune erreur bloquante.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import StrEnum
from typing import ClassVar

import numpy as np

from mcda_core.model import Direction, Problem

WEIGHT_TOLERANCE = 1e-6


class Level(StrEnum):
    BLOCKING = "BLOQUANT"
    WARNING = "AVERTISSEMENT"
    INFO = "INFORMATION"


@dataclass(frozen=True)
class Issue:
    """Un problème détecté, localisé si possible sur une alternative et un critère."""

    code: str
    level: Level
    message: str
    alternative_id: str | None = None
    criterion_id: str | None = None


@dataclass
class ValidationReport:
    issues: list[Issue] = field(default_factory=list)

    @property
    def is_blocking(self) -> bool:
        return any(i.level == Level.BLOCKING for i in self.issues)

    def by_code(self, code: str) -> list[Issue]:
        return [i for i in self.issues if i.code == code]


class ValidationRule(ABC):
    code: ClassVar[str]
    level: ClassVar[Level]

    @abstractmethod
    def check(self, problem: Problem) -> list[Issue]: ...

    def issue(
        self, message: str, alternative_id: str | None = None, criterion_id: str | None = None
    ) -> Issue:
        return Issue(self.code, self.level, message, alternative_id, criterion_id)


class MinimumSize(ValidationRule):
    code, level = "V-01", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        issues = []
        if len(problem.alternatives) < 2:
            issues.append(self.issue("Il faut au moins 2 alternatives."))
        if len(problem.criteria) < 2:
            issues.append(self.issue("Il faut au moins 2 critères pour une analyse multicritère."))
        return issues


class UniqueNames(ValidationRule):
    code, level = "V-02", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        issues = []
        for label, items in (("alternative", problem.alternatives), ("critère", problem.criteria)):
            seen: set[str] = set()
            for item in items:
                key = item.name.strip().casefold()
                if not key:
                    issues.append(self.issue(f"Nom d'{label} vide ({item.id})."))
                elif key in seen:
                    issues.append(self.issue(f"Nom d'{label} en double : {item.name}."))
                seen.add(key)
        return issues


class MissingValues(ValidationRule):
    code, level = "V-03", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        return [
            self.issue(
                f"Valeur manquante : {problem.alternatives[i].name}, {problem.criteria[j].name}.",
                problem.alternatives[i].id,
                problem.criteria[j].id,
            )
            for i, j in zip(*np.where(np.isnan(matrix)), strict=True)
        ]


class FiniteValues(ValidationRule):
    code, level = "V-04", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        return [
            self.issue(
                f"Valeur non numérique ou infinie : {problem.alternatives[i].name}, "
                f"{problem.criteria[j].name}.",
                problem.alternatives[i].id,
                problem.criteria[j].id,
            )
            for i, j in zip(*np.where(np.isinf(matrix)), strict=True)
        ]


class NonNegativeWeights(ValidationRule):
    code, level = "V-05", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        return [
            self.issue(f"Le poids du critère {c.id} est négatif.", criterion_id=c.id)
            for c in problem.criteria
            if c.weight < 0
        ]


class WeightsSumToOne(ValidationRule):
    code, level = "V-06", Level.WARNING

    def check(self, problem: Problem) -> list[Issue]:
        total = float(problem.weights.sum()) if problem.criteria else 0.0
        if problem.criteria and abs(total - 1.0) > WEIGHT_TOLERANCE:
            return [self.issue(f"La somme des poids vaut {total:.4f} au lieu de 1 : normaliser ?")]
        return []


class DirectionDefined(ValidationRule):
    code, level = "V-07", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        return [
            self.issue(f"Sens max/min non défini pour {c.name}.", criterion_id=c.id)
            for c in problem.criteria
            if not isinstance(c.direction, Direction)
        ]


class ConstantCriterion(ValidationRule):
    code, level = "V-08", Level.WARNING

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        issues = []
        for j, criterion in enumerate(problem.criteria):
            column = matrix[:, j]
            column = column[~np.isnan(column)]
            if len(column) > 1 and np.ptp(column) == 0:
                issues.append(
                    self.issue(
                        f"Le critère {criterion.name} a la même valeur partout : "
                        "il ne départage pas.",
                        criterion_id=criterion.id,
                    )
                )
        return issues


class PositiveForRatioNormalization(ValidationRule):
    """V-09 : vérifiée par le validateur seulement si une normalisation par ratio est choisie."""

    code, level = "V-09", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        return [
            self.issue(
                f"Valeur ≤ 0 incompatible avec la normalisation choisie : "
                f"{problem.alternatives[i].name}, {problem.criteria[j].name}.",
                problem.alternatives[i].id,
                problem.criteria[j].id,
            )
            for i, j in zip(*np.where(matrix <= 0), strict=True)
        ]


class PrometheeThresholds(ValidationRule):
    code, level = "V-11", Level.BLOCKING

    def check(self, problem: Problem) -> list[Issue]:
        return [
            self.issue(f"Seuils PROMETHEE incohérents pour {c.name} : q > p.", criterion_id=c.id)
            for c in problem.criteria
            if c.p > 0 and c.q > c.p
        ]


class DominatedAlternative(ValidationRule):
    code, level = "V-13", Level.INFO

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        if np.isnan(matrix).any() or not problem.criteria:
            return []
        oriented = np.where([d == Direction.MAX for d in problem.directions], matrix, -matrix)
        issues = []
        for a, alt_a in enumerate(problem.alternatives):
            for b, alt_b in enumerate(problem.alternatives):
                better_or_equal = np.all(oriented[b] >= oriented[a])
                if a != b and better_or_equal and np.any(oriented[b] > oriented[a]):
                    issues.append(
                        self.issue(f"{alt_a.name} est dominée par {alt_b.name}.", alt_a.id)
                    )
                    break
        return issues


class Outlier(ValidationRule):
    code, level = "V-14", Level.WARNING
    factor: ClassVar[float] = 3.0

    def check(self, problem: Problem) -> list[Issue]:
        matrix = problem.matrix
        issues = []
        for j, criterion in enumerate(problem.criteria):
            column = matrix[:, j]
            valid = column[np.isfinite(column)]
            if len(valid) < 4:
                continue
            q1, q3 = np.percentile(valid, [25, 75])
            iqr = q3 - q1
            low, high = q1 - self.factor * iqr, q3 + self.factor * iqr
            for i, value in enumerate(column):
                if np.isfinite(value) and (value < low or value > high):
                    issues.append(
                        self.issue(
                            f"Valeur à vérifier : {problem.alternatives[i].name}, "
                            f"{criterion.name} ({value:g}).",
                            problem.alternatives[i].id,
                            criterion.id,
                        )
                    )
        return issues


DEFAULT_RULES: tuple[type[ValidationRule], ...] = (
    MinimumSize,
    UniqueNames,
    MissingValues,
    FiniteValues,
    NonNegativeWeights,
    WeightsSumToOne,
    DirectionDefined,
    ConstantCriterion,
    PrometheeThresholds,
    DominatedAlternative,
    Outlier,
)


class Validator:
    """Exécute les règles. V-09 n'est ajoutée que pour les normalisations par ratio.

    V-10 (cohérence AHP) et V-12 (probabilités, α de Hurwicz) sont vérifiées par les modules
    de pondération et de décision dans l'incertitude, qui en ont les données.
    """

    def __init__(self, normalization: str = "min-max") -> None:
        rules: list[ValidationRule] = [rule() for rule in DEFAULT_RULES]
        if normalization in {"somme", "max"}:
            rules.append(PositiveForRatioNormalization())
        self.rules = rules

    def validate(self, problem: Problem) -> ValidationReport:
        report = ValidationReport()
        for rule in self.rules:
            report.issues.extend(rule.check(problem))
        return report
