"""Import / export JSON d'un problème, import CSV et export JSON des résultats (EF-06, EF-23)."""

import json

import numpy as np
import pytest

from mcda_core.aggregation import consensus
from mcda_core.io import ProblemSettings
from mcda_core.io.csv_import import parse_csv, read_csv, write_csv_template
from mcda_core.io.json_io import (
    DataImportError,
    export_results_json,
    load_problem_json,
    problem_from_dict,
    problem_to_dict,
    save_problem_json,
    to_plain,
)
from mcda_core.io.samples import laptop_example
from mcda_core.methods import MethodRegistry
from mcda_core.model import Direction, ProblemKind
from mcda_core.recommendation import recommend
from mcda_core.recommendation.report import ReportData


def test_json_round_trip_keeps_everything(tmp_path, supplier_problem):
    supplier_problem.set_value("A", "C2", None)  # valeur manquante conservée
    settings = ProblemSettings(normalization="vectorielle", alpha=0.3)
    path = save_problem_json(tmp_path / "p.json", supplier_problem, settings)
    problem, loaded = load_problem_json(path)
    assert problem.name == supplier_problem.name
    assert problem.alternative_ids == supplier_problem.alternative_ids
    assert [c.direction for c in problem.criteria] == supplier_problem.directions
    np.testing.assert_allclose(problem.weights, supplier_problem.weights)
    np.testing.assert_array_equal(np.isnan(problem.matrix), np.isnan(supplier_problem.matrix))
    np.testing.assert_allclose(
        np.nan_to_num(problem.matrix), np.nan_to_num(supplier_problem.matrix)
    )
    assert loaded is not None
    assert (loaded.normalization, loaded.alpha) == ("vectorielle", 0.3)


def test_json_round_trip_qualitative_scale():
    problem = laptop_example()
    again, settings = problem_from_dict(json.loads(json.dumps(problem_to_dict(problem))))
    assert settings is None
    assert [c.scale for c in again.criteria] == [c.scale for c in problem.criteria]
    np.testing.assert_allclose(again.matrix, problem.matrix)


def test_json_reports_all_errors_at_once():
    data = {
        "problem": {"name": "", "kind": "BIDON", "created_at": "hier"},
        "alternatives": [{"id": "A", "name": "X"}, {"id": "B", "name": "x"}],
        "criteria": [{"id": "C1", "name": "Prix", "direction": "haut"}],
        "matrix": [[1]],
    }
    with pytest.raises(DataImportError) as caught:
        problem_from_dict(data)
    text = "\n".join(caught.value.errors)
    for expected in ("nom du problème", "BIDON", "hier", "Nom déjà utilisé", "haut", "ligne"):
        assert expected in text


@pytest.mark.parametrize(
    "data",
    [[], {"format": "autre"}, {"version": 99}, {"problem": {"name": "x"}}],
)
def test_json_rejects_bad_documents(data):
    with pytest.raises(DataImportError):
        problem_from_dict(data)


def test_json_matrix_errors():
    base = {
        "problem": {"name": "P"},
        "alternatives": [{"id": "A", "name": "a"}, {"id": "B", "name": "b"}],
        "criteria": [{"id": "C", "name": "c", "preference_type": 9}],
    }
    with pytest.raises(DataImportError, match="entre 1 et 6"):
        problem_from_dict({**base, "matrix": [[1], [2]]})
    del base["criteria"][0]["preference_type"]
    with pytest.raises(DataImportError, match="booléenne"):
        problem_from_dict({**base, "matrix": [[True], [2]]})
    with pytest.raises(DataImportError, match="1 valeur"):
        problem_from_dict({**base, "matrix": [[1, 2], [2]]})
    with pytest.raises(DataImportError, match="n'appartient pas"):
        problem_from_dict({**base, "matrix": [["Bon"], [2]]})


def test_load_invalid_json_file(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{ pas du json", encoding="utf-8")
    with pytest.raises(DataImportError, match="ligne 1"):
        load_problem_json(path)
    with pytest.raises(DataImportError, match="Lecture impossible"):
        load_problem_json(tmp_path / "absent.json")


def test_to_plain_converts_numpy_and_nan():
    assert to_plain({"a": np.array([1.0, np.nan]), "b": np.float64(2), "c": float("inf")}) == {
        "a": [1.0, None],
        "b": 2.0,
        "c": None,
    }
    assert to_plain(Direction.MAX) == "MAX"
    assert to_plain(object.__new__(type("X", (), {}))).startswith("<")


def test_results_json_is_traceable(tmp_path, supplier_problem):
    p = supplier_problem
    results = [
        MethodRegistry.get(n).solve(p.matrix, p.weights, p.directions, p.alternative_ids)
        for n in ("SAW", "TOPSIS", "PROMETHEE II")
    ]
    cons = consensus(results)
    data = ReportData(p, results, cons, recommend(p, cons, samples=50))
    path = export_results_json(tmp_path / "r.json", data)
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["format"] == "decicore-results"
    saw = doc["methods"][0]
    assert saw["method"] == "SAW"
    assert {"params", "weights", "computed_at"} <= set(saw)  # ENF-10
    assert saw["weights"] == pytest.approx(list(p.weights))
    assert doc["aggregation"]["order"] == cons.order
    assert 0 <= doc["aggregation"]["consensus_level"] <= 1
    assert doc["recommendation"]["winner"] == cons.order[0]


# ---------------------------------------------------------------- CSV
CSV = """Alternative;Prix;Qualité;Délai
#sens;min;max;min
#poids;0,4;0,35;0,25
#unité;DA;/5;jours
Fournisseur A;1 200;4;10
Fournisseur B;1100;3,5;
"""


def test_parse_csv_with_meta_rows():
    problem = parse_csv(CSV, "Achat")
    assert problem.name == "Achat"
    assert [c.name for c in problem.criteria] == ["Prix", "Qualité", "Délai"]
    assert problem.directions == [Direction.MIN, Direction.MAX, Direction.MIN]
    assert problem.weights == pytest.approx([0.4, 0.35, 0.25])
    assert problem.criteria[0].unit == "DA"
    assert problem.get_value("A1", "C1") == 1200
    assert problem.get_value("A2", "C2") == 3.5
    assert np.isnan(problem.get_value("A2", "C3"))  # laissé à la validation (V-03)
    assert problem.kind == ProblemKind.MULTICRITERIA


def test_parse_csv_defaults_and_comma_separator():
    problem = parse_csv("Option,Gain,Coût\nX,1,2\nY,3,4\n")
    assert problem.directions == [Direction.MAX, Direction.MAX]
    assert problem.weights == pytest.approx([0.5, 0.5])


def test_parse_csv_reports_errors():
    text = "Alt;Prix;Prix\n#sens;haut;max\n#poids;abc;1\n#bidon;1;2\nA;x;1;9\nA;1;2\n"
    with pytest.raises(DataImportError) as caught:
        parse_csv(text)
    text_errors = "\n".join(caught.value.errors)
    for expected in ("haut", "abc", "#bidon", "Nom déjà utilisé", "plus de valeurs", "« x »"):
        assert expected in text_errors


@pytest.mark.parametrize("text", ["", "Seul\n", "Alt\nA\n"])
def test_parse_csv_too_small(text):
    with pytest.raises(DataImportError):
        parse_csv(text)


def test_read_csv_file_and_template(tmp_path):
    template = write_csv_template(tmp_path / "modele.csv")
    problem = read_csv(template)
    assert problem.name == "modele"
    assert len(problem.alternatives) == 3  # noqa: PLR2004
    latin = tmp_path / "latin.csv"
    latin.write_bytes("Alt;Qualité\nA;1\nB;2\n".encode("cp1252"))
    assert read_csv(latin).criteria[0].name == "Qualité"


def test_problem_json_handles_numpy_scale_values(tmp_path, supplier_problem):
    """Régression : une échelle lue d'Excel peut contenir des entiers NumPy."""
    supplier_problem.criteria[4].scale = {"Faible": np.int64(1), "Bon": np.int64(4)}
    path = save_problem_json(tmp_path / "np.json", supplier_problem)
    problem, _ = load_problem_json(path)
    assert problem.criteria[4].scale == {"Faible": 1.0, "Bon": 4.0}
