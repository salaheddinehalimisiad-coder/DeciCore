import numpy as np

from mcda_core.model import Alternative, Criterion, Direction, Problem
from mcda_core.validation import Level, Validator


def codes(problem: Problem, normalization: str = "min-max") -> set[str]:
    return {i.code for i in Validator(normalization).validate(problem).issues}


def test_valid_problem_has_no_blocking_issue(supplier_problem: Problem) -> None:
    report = Validator().validate(supplier_problem)
    assert not report.is_blocking


def test_v01_minimum_size() -> None:
    p = Problem("vide")
    p.add_alternative(Alternative("A", "a"))
    assert "V-01" in codes(p)


def test_v03_missing_value_is_located(supplier_problem: Problem) -> None:
    supplier_problem.set_value("D", "C3", None)
    report = Validator().validate(supplier_problem)
    issue = report.by_code("V-03")[0]
    assert (issue.alternative_id, issue.criterion_id) == ("D", "C3")
    assert report.is_blocking


def test_v04_infinite_value(supplier_problem: Problem) -> None:
    supplier_problem.set_value("A", "C1", float(np.inf))
    assert "V-04" in codes(supplier_problem)


def test_v05_negative_weight(supplier_problem: Problem) -> None:
    supplier_problem.criterion("C3").weight = -0.1
    assert "V-05" in codes(supplier_problem)


def test_v06_weights_sum_is_a_warning(supplier_problem: Problem) -> None:
    supplier_problem.criterion("C1").weight = 0.5
    report = Validator().validate(supplier_problem)
    assert report.by_code("V-06")[0].level == Level.WARNING
    assert not report.is_blocking


def test_v08_constant_criterion(supplier_problem: Problem) -> None:
    for alt in "ABCDE":
        supplier_problem.set_value(alt, "C5", 3)
    assert "V-08" in codes(supplier_problem)


def test_v09_only_for_ratio_normalizations(supplier_problem: Problem) -> None:
    supplier_problem.set_value("A", "C6", 0)
    assert "V-09" not in codes(supplier_problem, "min-max")
    assert "V-09" in codes(supplier_problem, "somme")


def test_v11_promethee_thresholds(supplier_problem: Problem) -> None:
    c = supplier_problem.criterion("C1")
    c.q, c.p = 300, 100
    assert "V-11" in codes(supplier_problem)


def test_v13_dominated_alternative() -> None:
    p = Problem("domination")
    for code in "AB":
        p.add_alternative(Alternative(code, code))
    for cid in ("C1", "C2"):
        p.add_criterion(Criterion(cid, cid, Direction.MAX, 0.5))
    for cid, a, b in (("C1", 5, 3), ("C2", 5, 4)):
        p.set_value("A", cid, a)
        p.set_value("B", cid, b)
    issues = Validator().validate(p).by_code("V-13")
    assert issues[0].alternative_id == "B"


def test_v14_outlier(supplier_problem: Problem) -> None:
    supplier_problem.set_value("A", "C1", 400_000)
    assert "V-14" in codes(supplier_problem)
