"""Scénario de démonstration du § 12, de bout en bout dans l'application (critère d'acceptation 1).

Créer un problème → ajouter les fournisseurs → ajouter les critères → saisir les données →
définir les poids → lancer les cinq méthodes → comparer → analyser la sensibilité → afficher la
recommandation → exporter (PDF, Excel, JSON).
"""

import json
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.risk_pages import ReportPage  # noqa: E402
from mcda_core.methods import MethodRegistry  # noqa: E402
from mcda_core.model import Direction  # noqa: E402

SUPPLIERS = {"Fournisseur A": [4200, 8.5, 12], "Fournisseur B": [3800, 7.2, 18],
             "Fournisseur C": [4500, 9.1, 10]}  # fmt: skip
CRITERIA = [("Prix", Direction.MIN, 0.5), ("Qualité", Direction.MAX, 0.3),
            ("Délai", Direction.MIN, 0.2)]  # fmt: skip


def test_demo_scenario_end_to_end(tmp_path, monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a, **k: None)
    c = ProjectController(tmp_path / "demo.db")
    window = MainWindow(c)

    c.new_problem()  # 1. créer le problème
    c.update_metadata(name="Démonstration fournisseurs")
    for name in SUPPLIERS:  # 2. fournisseurs
        c.new_alternative()
        c.rename_alternative(c.problem.alternative_ids[-1], name)
    for name, direction, weight in CRITERIA:  # 3. critères et 5. poids
        c.new_criterion()
        code = c.problem.criteria[-1].id
        c.rename_criterion(code, name)
        c.update_criterion(code, direction=direction, weight=weight)
    for alternative, values in zip(c.problem.alternatives, SUPPLIERS.values(), strict=True):
        for criterion, value in zip(c.problem.criteria, values, strict=True):  # 4. données
            c.set_value(alternative.id, criterion.id, value)
    assert not c.validate().is_blocking
    c.save()

    window.run_methods()  # 6. cinq méthodes
    assert [r.method for r in c.results] == MethodRegistry.names()
    assert c.consensus is not None  # 7. comparaison
    sweep = c.sweep("SAW", 0, span=0.5)  # 8. sensibilité
    assert sweep.values.min() >= 0.25 - 1e-9
    recommendation = c.recommendation()  # 9. recommandation
    assert recommendation is not None and recommendation.winner_name in SUPPLIERS

    report = window.pages[ReportPage]  # 10. export
    assert isinstance(report, ReportPage)
    pdf = report.save_pdf(str(tmp_path / "rapport.pdf"))
    xlsx = report.save_excel(str(tmp_path / "rapport.xlsx"))
    doc = json.loads(report.save_json(str(tmp_path / "rapport.json")).read_text("utf-8"))
    assert pdf.read_bytes()[:4] == b"%PDF"
    assert xlsx.stat().st_size > 0
    assert doc["recommendation"]["winner_name"] == recommendation.winner_name
    assert len(c.repository.runs(c.problem.id)) == len(MethodRegistry.names())  # traçabilité

    c.dirty = False
    window.close()
    app.processEvents()
