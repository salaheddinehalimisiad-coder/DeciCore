"""Écrans du sprint 4 pilotés hors écran (boîtes modales neutralisées)."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
QtWidgets = pytest.importorskip("PySide6.QtWidgets")

from openpyxl import load_workbook  # noqa: E402

from mcda_app.controllers.project import ProjectController  # noqa: E402
from mcda_app.main_window import MainWindow  # noqa: E402
from mcda_app.views.risk_pages import ReportPage, TreePage, UncertaintyPage  # noqa: E402
from mcda_core.risk import NodeKind  # noqa: E402


@pytest.fixture
def window(monkeypatch):
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    warnings = []
    monkeypatch.setattr(QtWidgets.QMessageBox, "warning", lambda *a, **k: warnings.append(a[2]))
    monkeypatch.setattr(QtWidgets.QMessageBox, "information", lambda *a, **k: None)
    c = ProjectController(":memory:")
    w = MainWindow(c)
    w.warnings = warnings
    yield w
    c.dirty = False
    w.close()
    app.processEvents()


def test_risk_sample_uncertainty_page(window):
    window.controller.load_sample("launch")
    page = window.pages[UncertaintyPage]
    page.alpha.setValue(0.6)
    page.run()
    table = page.table
    choices = {table.item(r, 0).text(): table.item(r, 1).text() for r in range(table.rowCount())}
    assert choices["Wald (maximin)"] == "Sous-traitance"
    assert choices["Savage (minimax regret)"] == "Lancement progressif"
    assert choices["Espérance mathématique"] == "Lancement national"
    assert "16" in page.extra.text()  # VEIP


def test_tree_loaded_with_risk_sample_and_reevaluated(window):
    window.controller.load_sample("launch")
    page = window.pages[TreePage]
    assert window.controller.tree.value == pytest.approx(28.5)
    assert "Faire l'étude" in page.policy.text()
    assert page.diagram.width() > 600  # diagramme affiché sous l'éditeur
    # on modifie le coût de l'étude dans l'éditeur : 5 → 10 ; l'étude ne vaut plus le coup
    study = page.tree.topLevelItem(0).child(1)
    study.setText(4, "10")
    page.evaluate()
    assert window.controller.tree.value == pytest.approx(28.0)
    assert "Sans étude" in page.policy.text()


def test_tree_editor_new_add_and_invalid(window):
    page = window.pages[TreePage]
    page.new_tree()
    root = page.tree.topLevelItem(0)
    page.tree.setCurrentItem(root)
    page.add_child(NodeKind.CHANCE)
    chance = page.tree.currentItem()
    page.add_child(NodeKind.TERMINAL)  # probabilité 0 → somme ≠ 1
    page.tree.setCurrentItem(chance)
    page.evaluate()
    assert window.warnings and "somme de 1" in window.warnings[-1]
    chance.child(0).setText(3, "1")
    chance.child(0).setText(5, "7")
    page.evaluate()
    assert window.controller.tree.value == pytest.approx(7)


def test_report_exports(window, tmp_path):
    window.controller.load_sample("project")
    window.run_methods()
    page = window.pages[ReportPage]
    assert page.generate()
    html = page.preview.toHtml()
    assert "Unité de recyclage" in html and "Recommandation" in html
    pdf = page.save_pdf(str(tmp_path / "r.pdf"))
    assert pdf.read_bytes()[:5] == b"%PDF-"
    xlsx = page.save_excel(str(tmp_path / "r.xlsx"))
    assert "Agrégation" in load_workbook(xlsx).sheetnames


def test_report_with_tree_image(window, tmp_path):
    window.controller.load_sample("launch")
    page = window.pages[ReportPage]
    data = window.controller.report_data()
    assert data.tree_image is not None and data.tree_image.stat().st_size > 10_000
    assert page.save_pdf(str(tmp_path / "risque.pdf")).stat().st_size > 20_000
    assert "Arbre" in load_workbook(page.save_excel(str(tmp_path / "r.xlsx"))).sheetnames


def test_report_blocked_problem_still_previews(window):
    window.controller.load_sample()  # fournisseur : valeur manquante, pas de résultats
    page = window.pages[ReportPage]
    assert page.generate()
    assert "Données du problème" in page.preview.toHtml()
