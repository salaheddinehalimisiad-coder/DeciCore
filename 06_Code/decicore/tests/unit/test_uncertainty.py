"""Exemple calculé à la main : 3 actions × 3 états (gains).

    s1   s2   s3
A   50   30   10
B   80   20  -10
C   40   40   40
"""

import numpy as np
import pytest

from mcda_core.uncertainty import (
    analyse,
    expected_value,
    expected_value_of_perfect_information,
    hurwicz,
    laplace,
    maximax,
    regret_matrix,
    savage,
    standard_deviation,
    wald,
)

M = np.array([[50.0, 30.0, 10.0], [80.0, 20.0, -10.0], [40.0, 40.0, 40.0]])
P = np.array([0.5, 0.3, 0.2])
IDS = ["A", "B", "C"]


def test_wald_maximax_laplace():
    assert list(wald(M)) == [10, -10, 40]  # C
    assert list(maximax(M)) == [50, 80, 40]  # B
    assert list(laplace(M)) == [30, 30, 40]  # C


def test_hurwicz():
    assert hurwicz(M, 0.6) == pytest.approx([34, 44, 40])  # B
    assert list(hurwicz(M, 0.0)) == list(wald(M))
    assert list(hurwicz(M, 1.0)) == list(maximax(M))
    with pytest.raises(ValueError):
        hurwicz(M, 1.2)


def test_savage():
    assert regret_matrix(M).tolist() == [[30, 10, 30], [0, 20, 50], [40, 0, 0]]
    assert list(savage(M)) == [-30, -50, -40]  # A : regret max le plus petit


def test_expected_value_and_risk():
    assert expected_value(M, P) == pytest.approx([36, 44, 40])  # B
    assert expected_value_of_perfect_information(M, P) == pytest.approx(16)  # 60 − 44
    assert standard_deviation(M, P)[2] == pytest.approx(0)  # C sans risque
    with pytest.raises(ValueError):
        expected_value(M, np.array([0.5, 0.5, 0.5]))
    with pytest.raises(ValueError):
        expected_value(M, np.array([0.5, 0.5]))


def test_costs_are_handled_by_negation():
    costs = -M  # mêmes décisions attendues
    assert list(wald(costs, gains=False)) == list(wald(M))
    report = analyse(costs, IDS, alpha=0.6, gains=False, probabilities=P)
    assert report.outcome("Wald (maximin)").best == ("C",)
    assert list(report.outcome("Wald (maximin)").values) == [-10, 10, -40]  # coût du pire cas
    assert list(report.outcome("Savage (minimax regret)").values) == [30, 50, 40]


def test_analyse_each_criterion_disagrees():
    report = analyse(M, IDS, alpha=0.6, probabilities=P)
    best = {o.name: o.best for o in report.outcomes}
    assert best == {
        "Wald (maximin)": ("C",),
        "Maximax": ("B",),
        "Laplace": ("C",),
        "Hurwicz (α = 0,6)": ("B",),
        "Savage (minimax regret)": ("A",),
        "Espérance mathématique": ("B",),
    }
    assert report.evpi == pytest.approx(16)


def test_invalid_matrices():
    with pytest.raises(ValueError):
        wald(np.array([[1.0, 2.0]]))
    with pytest.raises(ValueError):
        laplace(np.array([[1.0, np.nan], [2.0, 3.0]]))
