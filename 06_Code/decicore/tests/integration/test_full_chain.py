"""Chaîne complète, du problème au rapport, pour les trois problèmes obligatoires (§ 13, § 15).

Fichier → validation → cinq méthodes → agrégation → recommandation → rapport HTML, classeur
Excel et JSON traçable, sans aucune modification du code d'un problème à l'autre.
"""

import json

import pytest

from mcda_core.aggregation import consensus
from mcda_core.io.catalog import BY_KEY
from mcda_core.io.excel import export_workbook
from mcda_core.io.json_io import export_results_json, load_problem_json, save_problem_json
from mcda_core.methods import MethodRegistry
from mcda_core.recommendation import recommend
from mcda_core.recommendation.report import ReportData, build_report_html
from mcda_core.sensitivity import DecisionInputs, monte_carlo, weight_sweep
from mcda_core.validation import Validator


@pytest.mark.parametrize("key", ["menon", "laptops", "project", "bearings"])
def test_problem_to_report(tmp_path, key):
    original = BY_KEY[key].problem()
    path = save_problem_json(tmp_path / "probleme.json", original)
    problem, _settings = load_problem_json(path)  # passage par un fichier, comme l'utilisateur

    report = Validator().validate(problem)
    assert not report.is_blocking
    results = [
        MethodRegistry.get(name).solve(problem.matrix, problem.weights, problem.directions,
                                       problem.alternative_ids)
        for name in MethodRegistry.names()
    ]  # fmt: skip
    cons = consensus(results)
    recommendation = recommend(problem, cons, report=report, samples=50)
    data = DecisionInputs.from_problem(problem)
    sweep = weight_sweep(MethodRegistry.get("SAW"), data, 0, points=11, span=0.5)
    robustness = monte_carlo(MethodRegistry.get("TOPSIS"), data, samples=100)
    assert sweep.values.size >= 2  # noqa: PLR2004
    assert robustness.stability_index is None or 0 <= robustness.stability_index <= 1

    rd = ReportData(problem, results, cons, recommendation)
    html = build_report_html(rd)
    assert problem.name.split(" (")[0][:20] in html
    assert recommendation.winner_name in html
    workbook = export_workbook(tmp_path / "resultats.xlsx", rd)
    assert workbook.stat().st_size > 0
    doc = json.loads(export_results_json(tmp_path / "resultats.json", rd).read_text("utf-8"))
    assert [m["method"] for m in doc["methods"]] == MethodRegistry.names()
    assert all({"params", "weights", "computed_at"} <= set(m) for m in doc["methods"])
    assert doc["aggregation"]["order"] == cons.order
