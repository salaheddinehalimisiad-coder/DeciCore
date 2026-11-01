"""Renommage et accès cellule par cellule du modèle Problem (ajoutés lors de la revue)."""

import math

import pytest

from mcda_core.model import DuplicateIdError, Problem


def test_rename_alternative_keeps_names_unique(supplier_problem: Problem) -> None:
    first, second = supplier_problem.alternatives[:2]
    with pytest.raises(DuplicateIdError):
        supplier_problem.rename_alternative(first.id, name=second.name.upper())  # casse ignorée
    supplier_problem.rename_alternative(first.id, name="Nouveau nom", description="note")
    assert (first.name, first.description) == ("Nouveau nom", "note")


def test_rename_to_same_name_is_allowed(supplier_problem: Problem) -> None:
    alternative = supplier_problem.alternatives[0]
    supplier_problem.rename_alternative(alternative.id, name=alternative.name)


def test_empty_name_is_rejected(supplier_problem: Problem) -> None:
    with pytest.raises(ValueError):
        supplier_problem.rename_criterion(supplier_problem.criteria[0].id, "  ")


def test_rename_criterion_rejects_duplicate(supplier_problem: Problem) -> None:
    first, second = supplier_problem.criteria[:2]
    with pytest.raises(DuplicateIdError):
        supplier_problem.rename_criterion(first.id, second.name)
    supplier_problem.rename_criterion(first.id, "Prix TTC")
    assert supplier_problem.criterion(first.id).name == "Prix TTC"


def test_value_at_and_filled_count(supplier_problem: Problem) -> None:
    alternative, criterion = supplier_problem.alternatives[0], supplier_problem.criteria[0]
    expected = supplier_problem.get_value(alternative.id, criterion.id)
    assert supplier_problem.value_at(0, 0) == expected
    full = supplier_problem.filled_count(0)
    supplier_problem.set_value(alternative.id, criterion.id, None)
    assert math.isnan(supplier_problem.value_at(0, 0))
    assert supplier_problem.filled_count(0) == full - 1
