"""Import d'un problème depuis Excel : relit l'export à l'identique, tolère la saisie à la main."""

import numpy as np
import pytest
from openpyxl import Workbook, load_workbook

from mcda_core.io.catalog import CATALOG
from mcda_core.io.excel import export_workbook
from mcda_core.io.excel_import import ExcelImportError, read_workbook, write_template
from mcda_core.model import Direction, ProblemKind
from mcda_core.recommendation.report import ReportData


def _same_problem(a, b):
    assert b.name == a.name and b.kind == a.kind and b.description == a.description
    assert [(x.id, x.name, x.description) for x in b.alternatives] == [
        (x.id, x.name, x.description) for x in a.alternatives
    ]
    for ca, cb in zip(a.criteria, b.criteria, strict=True):
        assert (cb.id, cb.name, cb.direction, cb.unit, cb.scale) == (
            ca.id,
            ca.name,
            ca.direction,
            ca.unit,
            ca.scale,
        )
        assert cb.weight == pytest.approx(ca.weight)
        assert (cb.preference_type, cb.q, cb.p, cb.s) == pytest.approx(
            (ca.preference_type, ca.q, ca.p, ca.s)
        )
    np.testing.assert_allclose(b.matrix, a.matrix, equal_nan=True)


@pytest.mark.parametrize("dataset", CATALOG, ids=[d.key for d in CATALOG])
def test_export_then_import_gives_the_same_problem(dataset, tmp_path):
    original = dataset.problem()
    path = export_workbook(tmp_path / "p.xlsx", ReportData(original))
    _same_problem(original, read_workbook(path))


def _write(path, criteria, matrix, info=None):
    wb = Workbook()
    ws = wb.active
    ws.title = "Critères"
    for row in criteria:
        ws.append(row)
    m = wb.create_sheet("Matrice")
    for row in matrix:
        m.append(row)
    if info:
        p = wb.create_sheet("Problème", 0)
        for row in info:
            p.append(row)
    wb.save(path)
    return path


def test_hand_made_workbook_is_tolerated(tmp_path):
    path = _write(
        tmp_path / "main.xlsx",
        [
            ["Nom", "Poids", "Sens", "Unité"],
            ["Prix", "0,5", "Minimiser", "DA"],
            ["Qualité", 0.3, "↑", ""],
            ["Délai", "0.2", "min", "jours"],
        ],
        [
            ["Fournisseur", "Prix", "qualité", "Délai"],  # casse ignorée
            ["Alpha", "4 200", 7, 10],
            ["Beta", 3900, None, "8,5"],  # cellule vide = valeur manquante
            [None, None, None, None],  # ligne vide ignorée
        ],
        info=[["Problème", "Achat de pièces"], ["Type", "Multicritère"]],
    )
    p = read_workbook(path)
    assert p.name == "Achat de pièces" and p.kind == ProblemKind.MULTICRITERIA
    assert [c.id for c in p.criteria] == ["C1", "C2", "C3"]  # codes créés
    assert [a.id for a in p.alternatives] == ["A", "B"]
    assert [c.direction for c in p.criteria] == [Direction.MIN, Direction.MAX, Direction.MIN]
    assert p.criteria[0].weight == 0.5
    assert p.get_value("A", "C1") == 4200 and p.get_value("B", "C3") == 8.5
    assert np.isnan(p.get_value("B", "C2"))


def test_problem_name_defaults_to_file_name(tmp_path):
    path = _write(tmp_path / "Choix voiture.xlsx", [["Nom", "Poids", "Sens"], ["Prix", 1, "min"]],
                  [["Alternative", "Prix"], ["X", 1]])  # fmt: skip
    assert read_workbook(path).name == "Choix voiture"


def test_qualitative_labels_are_read_with_the_scale(tmp_path):
    path = _write(
        tmp_path / "q.xlsx",
        [["Nom", "Poids", "Sens", "Échelle"], ["Service", 1, "max", "Faible=1; Moyen=2; Bon=3"]],
        [["Alternative", "Service"], ["X", "Bon"], ["Y", 2]],
    )
    p = read_workbook(path)
    assert p.criteria[0].scale == {"Faible": 1, "Moyen": 2, "Bon": 3}
    assert p.get_value("A", "C1") == 3 and p.get_value("B", "C1") == 2


def test_all_errors_are_reported_together(tmp_path):
    path = _write(
        tmp_path / "faux.xlsx",
        [["Nom", "Poids", "Sens"], ["Prix", "beaucoup", "min"], ["Qualité", 0.5, "haut"],
         ["Prix", 0.1, "max"]],
        [["Alternative", "Prix", "Couleur"], ["X", "abc", 1], ["X", 3, 2]],
    )  # fmt: skip
    with pytest.raises(ExcelImportError) as caught:
        read_workbook(path)
    errors = "\n".join(caught.value.errors)
    assert "Critères, ligne 2" in errors and "« beaucoup » n'est pas un nombre" in errors
    assert "Critères, ligne 3" in errors and "« haut »" in errors
    assert "Prix" in errors and "en double" in errors
    assert "Couleur" in errors and "critère inconnu" in errors
    assert "Matrice, ligne 2" in errors and "« abc »" in errors
    assert "« X »" in errors  # alternative en double
    assert str(caught.value).count("\n") >= 5  # message lisible : une erreur par ligne


def test_missing_sheet_is_explained(tmp_path):
    wb = Workbook()
    wb.active.title = "Feuil1"
    wb.save(tmp_path / "vide.xlsx")
    with pytest.raises(ExcelImportError, match="feuille « Critères »"):
        read_workbook(tmp_path / "vide.xlsx")


def test_not_an_excel_file(tmp_path):
    path = tmp_path / "texte.xlsx"
    path.write_text("bonjour")
    with pytest.raises(ExcelImportError, match="classeur Excel"):
        read_workbook(path)


def test_template_is_importable_and_explained(tmp_path):
    path = write_template(tmp_path / "modele.xlsx")
    wb = load_workbook(path)
    assert wb.sheetnames[0] == "Mode d'emploi"
    p = read_workbook(path)
    assert len(p.alternatives) >= 3 and len(p.criteria) >= 3
