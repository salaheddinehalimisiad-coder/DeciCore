import math

from mcda_core.io.samples import supplier_example
from mcda_core.validation import Validator


def test_supplier_example_shape_and_gap():
    p = supplier_example()
    assert p.matrix.shape == (5, 6)
    assert math.isnan(p.get_value("D", "C3"))
    assert abs(p.weights.sum() - 1) < 1e-9


def test_supplier_example_is_blocked_only_by_the_gap():
    report = Validator().validate(supplier_example())
    assert [i.code for i in report.issues if i.level.value == "BLOQUANT"] == ["V-03"]


import pytest  # noqa: E402

from mcda_core.io.catalog import CATALOG  # noqa: E402
from mcda_core.io.samples import (  # noqa: E402
    launch_risk_example,
    launch_tree_example,
)
from mcda_core.model import ProblemKind  # noqa: E402
from mcda_core.risk import evaluate  # noqa: E402


@pytest.mark.parametrize("dataset", CATALOG, ids=[d.key for d in CATALOG])
def test_every_dataset_is_valid_except_supplier_gap(dataset):
    problem = dataset.problem()
    blocking = [i.code for i in Validator().validate(problem).issues if i.level.value == "BLOQUANT"]
    assert blocking == (["V-03"] if dataset.key == "supplier" else [])
    assert problem.kind == dataset.kind
    assert dataset.source in problem.description  # la provenance suit le problème
    assert abs(problem.weights.sum() - 1) < 1e-9


def test_risk_sample_uses_weights_as_probabilities():
    problem = launch_risk_example()
    assert problem.kind == ProblemKind.RISK
    assert list(problem.weights) == [0.5, 0.3, 0.2]


def test_tree_sample_value():
    assert evaluate(launch_tree_example()) == pytest.approx(28.5)
