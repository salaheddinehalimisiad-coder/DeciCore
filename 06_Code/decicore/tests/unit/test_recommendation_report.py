import numpy as np
import pytest
from openpyxl import load_workbook

from mcda_core.aggregation import consensus
from mcda_core.io.excel import export_workbook
from mcda_core.io.samples import (
    launch_risk_example,
    launch_tree_example,
    project_example,
    supplier_example,
)
from mcda_core.methods import MethodRegistry, MethodResult
from mcda_core.recommendation import recommend
from mcda_core.recommendation.report import ReportData, build_report_html
from mcda_core.risk import evaluate
from mcda_core.risk.diagram import decision_table, tree_svg
from mcda_core.uncertainty import analyse
from mcda_core.validation import Validator


def _run(problem):
    args = (problem.matrix, problem.weights, problem.directions, problem.alternative_ids)
    results = [MethodRegistry.get(n).solve(*args) for n in MethodRegistry.names()]
    return results, consensus(results)


@pytest.fixture(scope="module")
def supplier():
    p = supplier_example()
    p.set_value("D", "C3", 13)
    results, cons = _run(p)
    rec = recommend(p, cons, report=Validator().validate(p), samples=150)
    return p, results, cons, rec


def test_supplier_recommendation(supplier):
    _p, _r, _c, rec = supplier
    assert rec.winner == "C"
    assert rec.runner_up == "E"
    assert "3 méthode(s) sur 5" in rec.summary
    assert "seul concurrent sérieux" in rec.summary
    assert 0 < rec.robustness < 1
    assert rec.fragile_criterion[0] == "Prix unitaire"
    assert rec.fragile_criterion[2] == pytest.approx(0.3, abs=0.011)


def test_tie_gives_no_winner():
    p = project_example()
    ids = tuple(p.alternative_ids)
    tie = [
        MethodResult("X", ids, np.zeros(5), (1, 2, 3, 4, 5)),
        MethodResult("Y", ids, np.zeros(5), (2, 1, 3, 4, 5)),
    ]
    rec = recommend(p, consensus(tie))
    assert rec.winner is None
    assert "ne départagent pas" in rec.summary


def test_report_html_contents(supplier):
    p, results, cons, rec = supplier
    html = build_report_html(ReportData(p, results, cons, rec))
    assert "<b>Rapport d'aide à la décision du problème de</b>" in html
    assert "Sélection d'un fournisseur de pièces usinées" in html
    assert "Décideur : EOC Halimi Mohamed Salah Eddine" in html
    assert "المدرسة العسكرية المتعددة التقنيات" in html
    assert html.index("Recommandation") < html.index("Classement agrégé")
    assert "Excellent" in html  # libellés qualitatifs restitués
    assert "Département" not in html and "Réalisé par" not in html


def test_report_without_letterhead_and_risk_sections():
    p = launch_risk_example()
    tree = launch_tree_example()
    evaluate(tree)
    u = analyse(p.matrix, p.alternative_ids, alpha=0.6, probabilities=p.weights)
    html = build_report_html(ReportData(p, uncertainty=u, tree=tree, letterhead=False))
    assert "ÉCOLE MILITAIRE" not in html
    assert "Probabilité" in html
    assert "VEIP" in html and "<b>16</b>" in html
    assert "Faire l'étude" in html and "28,5" in html
    assert "✔ retenue" in html and "Valeur espérée" in html
    assert "<img" not in html.split("Arbre de décision")[1]  # pas d'image fournie


def test_excel_export(supplier, tmp_path):
    p, results, cons, rec = supplier
    path = export_workbook(tmp_path / "r.xlsx", ReportData(p, results, cons, rec))
    wb = load_workbook(path)
    assert wb.sheetnames == [
        "Problème",
        "Alternatives",
        "Critères",
        "Matrice",
        "Rangs",
        "Scores",
        "Agrégation",
    ]
    assert wb["Problème"]["B1"].value == p.name
    assert wb["Matrice"].cell(2, 2).value == 4200
    assert wb["Agrégation"].cell(2, 2).value == "Fournisseur C"
    assert wb["Problème"]["A4"].font.bold


def test_excel_export_without_results_and_with_gap(tmp_path):
    p = supplier_example()  # D × C3 non renseigné
    path = export_workbook(tmp_path / "vide.xlsx", ReportData(p, [], None, None))
    wb = load_workbook(path)
    assert wb.sheetnames == [
        "Problème",
        "Alternatives",
        "Critères",
        "Matrice",
    ]  # pas de feuille vide
    gap = [row for row in wb["Matrice"].iter_rows(values_only=True) if None in row]
    assert len(gap) == 1


def test_excel_export_risk_sheets(tmp_path):
    p = launch_risk_example()
    tree = launch_tree_example()
    evaluate(tree)
    data = ReportData(
        p, [], None, None, uncertainty=analyse(p.matrix, p.alternative_ids, alpha=0.6), tree=tree
    )
    wb = load_workbook(export_workbook(tmp_path / "risque.xlsx", data))
    assert {"Incertitude", "Arbre"} <= set(wb.sheetnames)
    assert any(row[3] == "oui" for row in wb["Arbre"].iter_rows(min_row=2, values_only=True))


def test_tree_diagram_svg_and_table():
    tree = launch_tree_example()
    evaluate(tree)
    svg = tree_svg(tree, "Étude ?")
    assert svg.startswith("<svg") and svg.endswith("</svg>")
    assert "E = 28,5" in svg and "E = 33,5" in svg and "Perte : −30" in svg
    assert svg.count("<rect x=") == 4  # 4 nœuds de décision
    rows = decision_table(tree)
    chosen = [(r.decision, r.option) for r in rows if r.chosen]
    assert chosen == [
        ("Étude de marché ?", "Faire l'étude"),
        ("Lancer (Favorable) ?", "Lancer"),
        ("Lancer (Défavorable) ?", "Ne pas lancer"),
    ]
    off_path = [r for r in rows if r.decision == "Lancer le produit ?"]
    assert any(r.best for r in off_path) and not any(r.on_path for r in off_path)
    study = next(r.value for r in rows if r.option == "Faire l'étude")
    assert study == pytest.approx(28.5)  # 33,5 − coût 5


def test_tree_diagram_unevaluated():
    assert "E = ?" in tree_svg(launch_tree_example())
