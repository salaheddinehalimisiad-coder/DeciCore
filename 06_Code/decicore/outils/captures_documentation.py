"""Régénère les captures d'écran du manuel, du rapport de validation et de la présentation.

Usage (environnement virtuel activé, depuis 06_Code/decicore) :
    python outils/captures_documentation.py <dossier de sortie>

Chaque capture est prise dans un état décrit par le manuel (jeu d'exemple chargé, calculs
lancés), pour que les figures et le texte restent cohérents. La base utilisée est temporaire.
"""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_app.main_window import MainWindow
from mcda_app.views.analysis_pages import (
    ComparisonPage,
    ParametersPage,
    SensitivityPage,
    WeightingPage,
)
from mcda_app.views.home_page import HomePage
from mcda_app.views.pages import (
    AlternativesPage,
    CriteriaPage,
    MatrixPage,
    ProblemPage,
    ResultsPage,
)
from mcda_app.views.risk_pages import ReportPage, TreePage, UncertaintyPage
from mcda_app.workers import wait_for_tasks

WIDTH, HEIGHT = 1440, 860


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    app.setStyleSheet(theme.STYLESHEET)
    QMessageBox.warning = lambda *a, **k: QMessageBox.StandardButton.Ok  # type: ignore[method-assign]
    QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.Yes  # type: ignore[method-assign]
    folder = Path(tempfile.mkdtemp())
    c = ProjectController(folder / "captures.db")
    for key in ("project", "laptops", "bearings"):  # quelques problèmes « récents »
        c.load_sample(key)
        c.save()
    c.load_sample("supplier")
    w = MainWindow(c)
    w.resize(WIDTH, HEIGHT)
    w.show()

    def shot(name: str, page: type, prepare: Callable[[], object] | None = None) -> None:
        w.show_page(page)
        if prepare is not None:
            prepare()
        app.processEvents()
        wait_for_tasks()
        app.processEvents()
        w.grab().save(str(out / f"{name}.png"))

    shot("06_matrice_erreur", MatrixPage)  # jeu livré : D × Délai manquant (V-03)
    c.set_value("D", "C3", 13)
    c.save()
    shot("00_accueil", HomePage)
    shot("03_alternatives", AlternativesPage)
    criteria = w.pages[CriteriaPage]
    shot("04_criteres", CriteriaPage,
         lambda: criteria.view.selectRow(0))  # type: ignore[attr-defined]  # fmt: skip
    shot("05_ponderation", WeightingPage)
    shot("06_matrice", MatrixPage)
    shot("07_parametres", ParametersPage)
    w.run_methods()
    shot("01_fenetre_probleme", ProblemPage)
    shot("08_resultats", ResultsPage)
    results = w.pages[ResultsPage]
    assert isinstance(results, ResultsPage)
    tabs = results.radar.parentWidget().parentWidget()
    shot("08b_radar", ResultsPage, lambda: tabs.setCurrentWidget(results.radar))  # type: ignore[attr-defined]
    tabs.setCurrentIndex(0)  # type: ignore[attr-defined]
    shot("09_comparaison", ComparisonPage)
    sensitivity = w.pages[SensitivityPage]
    assert isinstance(sensitivity, SensitivityPage)

    def sweep_and_draw() -> None:
        sensitivity.criterion.setCurrentIndex(0)
        sensitivity._sweep()
        sensitivity.samples.setValue(1000)
        sensitivity._monte_carlo()

    shot("10_sensibilite", SensitivityPage, sweep_and_draw)
    report = w.pages[ReportPage]
    assert isinstance(report, ReportPage)
    shot("13_rapport", ReportPage, report.generate)
    w.set_language("ar")
    shot("14_arabe", ResultsPage)
    w.set_language("fr")
    weighting = w.pages[WeightingPage]
    assert isinstance(weighting, WeightingPage)
    shot("05b_entropie", WeightingPage, weighting.apply_entropy)
    c.undo_stack.undo()

    c.dirty = False
    c.load_sample("pdc")
    uncertainty = w.pages[UncertaintyPage]
    assert isinstance(uncertainty, UncertaintyPage)

    def alpha_and_run() -> None:
        uncertainty.alpha.setValue(0.6)
        uncertainty.run()

    shot("11_incertitude", UncertaintyPage, alpha_and_run)
    c.load_sample("goferbroke")
    tree = w.pages[TreePage]
    assert isinstance(tree, TreePage)
    shot("12_arbre", TreePage, tree.evaluate)
    c.load_sample("disagree")
    w.run_methods()
    shot("15_desaccord", ComparisonPage)
    c.dirty = False
    w.close()
    print(f"{len(list(out.glob('*.png')))} captures dans {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "captures"))
