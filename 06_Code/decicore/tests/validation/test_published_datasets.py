"""Validation de DeciCore contre les résultats publiés des jeux du catalogue (S0-3).

Chaque test reprend un résultat écrit dans la source citée par le jeu (voir io/catalog.py).
"""

import numpy as np
import pytest

from mcda_core.io.catalog import BY_KEY, CAR_CRITERIA, CAR_RELIABILITY, CAR_STYLE, CATALOG, Category
from mcda_core.methods import MethodRegistry
from mcda_core.methods.ahp import priorities
from mcda_core.risk import evaluate, optimal_policy
from mcda_core.uncertainty import analyse


def _solve(problem, method, weights=None, **params):
    w = problem.weights if weights is None else np.asarray(weights, float) / np.sum(weights)
    return MethodRegistry.get(method, **params).solve(
        problem.matrix, w, problem.directions, problem.alternative_ids
    )


def _promethee(problem, weights=None):
    c = problem.criteria
    params = {
        "functions": [x.preference_type for x in c],
        "q": [x.q for x in c],
        "p": [x.p for x in c],
        "s": [x.s for x in c],
    }
    return _solve(problem, "PROMETHEE II", weights, **params)


def test_catalog_has_every_category_and_type():
    assert {d.category for d in CATALOG} == set(Category)
    assert sum(d.category == Category.PUBLISHED for d in CATALOG) >= 7
    assert sum(d.category == Category.REAL for d in CATALOG) >= 2
    assert all(d.source and (d.category == Category.TEACHING or d.url) for d in CATALOG)
    assert all(d.published_result for d in CATALOG if d.category == Category.PUBLISHED)


# ------------------------------------------------------------ Hwang et Yoon (1981), TOPSIS
def test_hwang_yoon_topsis_closeness():
    p = BY_KEY["aircraft"].problem()
    result = _solve(p, "TOPSIS")
    published = {"A1": 0.643, "A2": 0.268, "A3": 0.613, "A4": 0.312}
    for alt, value in published.items():
        assert result.scores[p.alternative_ids.index(alt)] == pytest.approx(value, abs=0.002)
    assert result.order == ["A1", "A3", "A4", "A2"]


# ------------------------------------------------------------ Mareschal, PROMETHEE
def test_power_plant_weight_scenarios():
    p = BY_KEY["plant"].problem()
    assert [c.preference_type for c in p.criteria] == [2, 3, 5, 4, 1, 6]  # 6 fonctions
    # « w2 = 50 et 10 ailleurs : la France devient la meilleure localisation »
    assert _promethee(p, [10, 50, 10, 10, 10, 10]).order[0] == "FRA"
    # « w5 = 55 et 9 ailleurs : la Belgique devient le meilleur choix »
    assert _promethee(p, [9, 9, 9, 9, 55, 9]).order[0] == "BEL"


def test_hypermarkets_ranking_by_city():
    p = BY_KEY["hyper"].problem()
    order = _promethee(p).order
    assert set(order[:3]) == {"BRG1", "BRG2", "BRG3"}  # les trois sites de Bruges d'abord
    assert set(order[3:6]) == {"NAM1", "NAM2", "NAM3"}  # puis ceux de Namur
    assert set(order[6:]) == {"ANT1", "ANT2", "BXL1", "BXL2", "BXL3", "BXL4"}


def test_advertising_cmm_is_best():
    p = BY_KEY["advert"].problem()
    result = _promethee(p)
    assert result.order[0] == "CMM"
    phi = sorted(result.scores, reverse=True)
    assert phi[0] - phi[1] > 0.3  # « clairement » en tête
    assert result.scores.sum() == pytest.approx(0, abs=1e-12)


# ------------------------------------------------------------ AHP, choix d'une voiture
def test_car_ahp_published_priorities():
    method = BY_KEY["car"].ahp_method
    weights, _lam, _ci, cr = priorities(CAR_CRITERIA, method)
    assert weights == pytest.approx([0.32, 0.56, 0.12], abs=0.005)
    assert cr < 0.1
    style, *_ = priorities(CAR_STYLE, method)
    reliability, *_ = priorities(CAR_RELIABILITY, method)
    assert style == pytest.approx([0.13, 0.24, 0.07, 0.56], abs=0.005)
    assert reliability == pytest.approx([0.38, 0.29, 0.07, 0.26], abs=0.005)


def test_car_ahp_ranking_and_eigenvector_variant():
    d = BY_KEY["car"]
    p = d.problem()
    pairwise = {
        "criteria_pairwise": d.ahp_criteria(),
        "alternatives_pairwise": d.ahp_alternatives(),
    }
    for method in ("moyenne des colonnes", "vecteur propre", "moyenne géométrique"):
        result = _solve(p, "AHP", priority_method=method, **pairwise)
        assert result.order == ["MIATA", "CIVIC", "SATURN", "ESCORT"]
    exact, *_ = priorities(CAR_STYLE)  # le vecteur propre s'écarte de la source d'environ 0,015
    assert exact[0] == pytest.approx(0.116, abs=0.002)


# ------------------------------------------------------------ PDC (Anderson et al.)
def test_pdc_uncertainty_and_risk():
    p = BY_KEY["pdc"].problem()
    report = analyse(p.matrix, p.alternative_ids, probabilities=p.weights)
    best = {o.name.split(" ")[0]: o.best for o in report.outcomes}
    assert best["Maximax"] == ("D3",)
    assert best["Wald"] == ("D1",)
    assert best["Savage"] == ("D2",)
    assert best["Espérance"] == ("D3",)
    assert list(report.outcome("Espérance mathématique").values) == pytest.approx([7.8, 12.2, 14.2])
    assert report.regrets.tolist() == [[12, 0], [6, 2], [0, 16]]
    assert report.evpi == pytest.approx(3.2)


# ------------------------------------------------------------ Goferbroke (Hillier et Lieberman)
def test_goferbroke_payoff_table():
    p = BY_KEY["goferbroke"].problem()
    report = analyse(p.matrix, p.alternative_ids, probabilities=p.weights)
    assert report.outcome("Wald (maximin)").best == ("SELL",)
    assert report.outcome("Maximax").best == ("DRILL",)
    assert list(report.outcome("Espérance mathématique").values) == pytest.approx([100, 90])
    assert report.evpi == pytest.approx(142.5)  # 242,5 − 100


def test_goferbroke_tree_with_seismic_survey():
    tree = BY_KEY["goferbroke"].tree()
    assert evaluate(tree) == pytest.approx(123)
    assert optimal_policy(tree) == [
        "Étude sismique ? → Faire l'étude",
        "Forer ou vendre (favorable) ? → Forer",
        "Forer ou vendre (défavorable) ? → Vendre",
    ]
    no_survey = tree.branches[0].child
    assert no_survey.value == pytest.approx(100)  # forer sans étude
    unfavorable = tree.branches[1].child.branches[1].child
    # valeur publiée nette des coûts de forage (100) et d'étude (30), retranchés plus haut ici
    drill = unfavorable.branches[0]
    assert drill.child.value - drill.cost - 30 == pytest.approx(-15.714, abs=1e-3)


# ------------------------------------------------------------ offres réelles
@pytest.mark.parametrize("key", ["idoom", "phones"])
def test_real_offers_run_with_every_method(key):
    p = BY_KEY[key].problem()
    assert BY_KEY[key].consulted
    for name in MethodRegistry.names():
        result = _promethee(p) if name == "PROMETHEE II" else _solve(p, name)
        assert len(result.order) == len(p.alternatives)
        assert min(result.ranks) == 1


def test_idoom_prices_are_increasing_with_speed():
    p = BY_KEY["idoom"].problem()
    speed, price = p.matrix[:, 0], p.matrix[:, 1]
    assert list(speed) == sorted(speed) and list(price) == sorted(price)
    assert (speed[0], price[0], speed[-1], price[-1]) == (60, 2200, 1500, 4200)
