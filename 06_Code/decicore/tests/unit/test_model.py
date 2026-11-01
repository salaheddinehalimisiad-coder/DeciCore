import numpy as np
import pytest

from mcda_core.model import (
    Alternative,
    Criterion,
    Direction,
    DuplicateIdError,
    Problem,
    UnknownIdError,
)


def test_matrix_grows_and_shrinks_with_alternatives_and_criteria() -> None:
    p = Problem("test")
    p.add_alternative(Alternative("A", "a"))
    p.add_criterion(Criterion("C1", "c1"))
    p.add_alternative(Alternative("B", "b"))
    p.add_criterion(Criterion("C2", "c2"))
    assert p.matrix.shape == (2, 2)
    assert np.isnan(p.matrix).all()
    p.set_value("B", "C2", 7)
    p.remove_criterion("C1")
    assert p.matrix.shape == (2, 1)
    assert p.get_value("B", "C2") == 7
    p.remove_alternative("A")
    assert p.matrix.tolist() == [[7.0]]


def test_duplicate_id_or_name_is_refused() -> None:
    p = Problem("test")
    p.add_alternative(Alternative("A", "Fournisseur A"))
    with pytest.raises(DuplicateIdError):
        p.add_alternative(Alternative("A", "autre"))
    with pytest.raises(DuplicateIdError):
        p.add_alternative(Alternative("B", "fournisseur a"))
    with pytest.raises(ValueError):
        p.add_alternative(Alternative("C", "  "))


def test_unknown_id_raises() -> None:
    p = Problem("test")
    with pytest.raises(UnknownIdError):
        p.remove_alternative("X")


def test_qualitative_scale_converts_labels() -> None:
    c = Criterion("C5", "Service", Direction.MAX, scale={"Faible": 2, "Bon": 4})
    assert c.is_qualitative
    assert c.to_score("Bon") == 4.0
    with pytest.raises(ValueError):
        c.to_score("Excellent")


def test_supplier_fixture(supplier_problem: Problem) -> None:
    assert supplier_problem.matrix.shape == (5, 6)
    assert supplier_problem.weights.sum() == pytest.approx(1.0)
    assert supplier_problem.get_value("C", "C1") == 4500
