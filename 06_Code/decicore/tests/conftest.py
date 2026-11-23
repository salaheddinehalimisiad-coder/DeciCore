"""Données partagées : le problème d'exemple des maquettes (5 fournisseurs × 6 critères)."""

import pytest

from mcda_core.model import Alternative, Criterion, Direction, Problem

SUPPLIERS = {
    "A": [4200, 8.5, 12, 96, 4, 3],
    "B": [3800, 7.2, 18, 91, 3, 4],
    "C": [4500, 9.1, 10, 98, 5, 3],
    "D": [3600, 6.8, 13, 88, 3, 2],
    "E": [4000, 8.0, 14, 94, 4, 5],
}
CRITERIA = [
    ("C1", "Prix unitaire", Direction.MIN, 0.25),
    ("C2", "Qualité", Direction.MAX, 0.20),
    ("C3", "Délai de livraison", Direction.MIN, 0.15),
    ("C4", "Fiabilité", Direction.MAX, 0.15),
    ("C5", "Service après-vente", Direction.MAX, 0.10),
    ("C6", "Engagement RSE", Direction.MAX, 0.15),
]


def build_supplier_problem() -> Problem:
    problem = Problem(name="Sélection d'un fournisseur", decision_maker="EOC Halimi")
    for code in SUPPLIERS:
        problem.add_alternative(Alternative(code, f"Fournisseur {code}"))
    for cid, name, direction, weight in CRITERIA:
        problem.add_criterion(Criterion(cid, name, direction, weight))
    for code, row in SUPPLIERS.items():
        for (cid, *_), value in zip(CRITERIA, row, strict=True):
            problem.set_value(code, cid, value)
    return problem


@pytest.fixture(autouse=True)
def _isolated_settings(tmp_path_factory: pytest.TempPathFactory) -> None:
    """Préférences de l'interface (langue…) dans un dossier temporaire, jamais celles de
    l'utilisateur : un test ne doit pas démarrer en arabe parce que l'application l'était."""
    try:
        from PySide6.QtCore import QSettings  # noqa: PLC0415 — facultatif hors interface
    except ImportError:
        return
    folder = str(tmp_path_factory.getbasetemp() / "qsettings")
    QSettings.setPath(QSettings.Format.IniFormat, QSettings.Scope.UserScope, folder)


@pytest.fixture
def supplier_problem() -> Problem:
    return build_supplier_problem()
