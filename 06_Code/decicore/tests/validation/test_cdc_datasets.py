"""Jeux du § 13 du cahier des charges et validations publiées (critère d'acceptation n° 3).

- A1 : TOPSIS reproduit Menon et Ravi (2022) à 10⁻³ ;
- ELECTRE II : à partir des matrices de concordance et de discordance publiées par Huang et
  Chen (2005), la construction des surclassements et la double distillation redonnent les
  préordres publiés (cas A.V.S.D.P., q* = 0,20) ;
- A2, B, C : toutes les méthodes s'appliquent sans modification du code (généricité) ;
- D : chaque critère d'incertitude désigne la stratégie attendue ;
- G : les méthodes divergent, l'agrégation tranche.
"""

import numpy as np
import pytest

from mcda_core.aggregation import consensus
from mcda_core.io.catalog import BY_KEY
from mcda_core.io.datasets_cdc import MENON_RAVI_CLOSENESS
from mcda_core.io.excel import export_workbook
from mcda_core.io.excel_import import read_workbook
from mcda_core.methods import MethodRegistry
from mcda_core.methods.electre import outranking_relations, preorders
from mcda_core.model import ProblemKind
from mcda_core.recommendation.report import ReportData
from mcda_core.uncertainty import analyse
from mcda_core.validation import Validator


def _solve(problem, name, **params):
    p = problem
    return MethodRegistry.get(name, **params).solve(p.matrix, p.weights, p.directions,
                                                     p.alternative_ids)  # fmt: skip


# ------------------------------------------------------------------ A1 · Menon et Ravi (2022)
def test_a1_topsis_reproduces_published_closeness():
    p = BY_KEY["menon"].problem()
    assert (len(p.alternatives), len(p.criteria)) == (6, 16)
    assert p.weights.sum() == pytest.approx(1.0)
    result = _solve(p, "TOPSIS")
    assert result.scores == pytest.approx(MENON_RAVI_CLOSENESS, abs=1e-3)
    assert result.order == ["S5", "S1", "S3", "S6", "S4", "S2"]


# ------------------------------------------------------------------ ELECTRE II · Huang (2005)
# Huang W.-C. et Chen C.-H., « Using the ELECTRE II method to apply and analyze the
# differentiation theory », Proc. Eastern Asia Society for Transportation Studies 5 (2005),
# tableaux 5 (concordance) et 7 (discordance A.V.S.D.P.), seuils p⁻ = 0,5, p⁰ = 0,55, p* = 0,6,
# q⁰ = 0,15, q* = 0,20 ; tableau 8 : V′ = 1,2,3,6—4,5 ; V″ = 1,6—2,3,4,5 ; V = 1,6—2,3—4,5.
HUANG_C = np.array([
    [0, .509, .805, .583, .802, .818], [.258, 0, .492, .572, .452, .432],
    [.15, .289, 0, .194, .5, .234], [.178, .163, .634, 0, .583, .563],
    [.165, .42, .338, .409, 0, .26], [.165, .34, .435, .245, .608, 0],
])  # fmt: skip
HUANG_D_SUM = np.array([
    [0, .296, .75, .176, .488, .891], [.781, 0, .959, .242, .519, .955],
    [.614, .339, 0, .29, .243, .277], [.674, .255, .924, 0, .515, .923],
    [.846, .392, .738, .375, 0, .637], [.742, .322, .286, .276, .13, 0],
])  # fmt: skip
HUANG_PARAMS = {"c_minus": 0.5, "c_zero": 0.55, "c_plus": 0.6, "d_strict": 0.15, "d_loose": 0.20}


def _classes(ranks):
    """« 1,6—2,3—4,5 » : alternatives (numérotées depuis 1) regroupées par classe."""
    groups: dict[float, list[str]] = {}
    for index, rank in enumerate(ranks):
        groups.setdefault(float(rank), []).append(str(index + 1))
    return "—".join(",".join(groups[k]) for k in sorted(groups))


def test_electre2_reproduces_huang_2005_preorders():
    strong, weak = outranking_relations(HUANG_C, HUANG_D_SUM, HUANG_PARAMS)
    down, up, mean = preorders(strong, weak)
    assert _classes(down) == "1,2,3,6—4,5"  # V′, préordre descendant publié
    assert _classes(up) == "1,6—2,3,4,5"  # V″, préordre ascendant publié
    final = [1 + sum(m < x - 1e-9 for m in mean) for x in mean]
    assert _classes(final) == "1,6—2,3—4,5"  # V, classement final publié


# ------------------------------------------------------------------ généricité : A2, B, C
@pytest.mark.parametrize(("key", "shape"), [("bearings", (8, 7)), ("laptops", (4, 7)),
                                            ("project", (5, 5))])  # fmt: skip
def test_datasets_run_with_every_method_without_code_change(key, shape):
    p = BY_KEY[key].problem()
    assert (len(p.alternatives), len(p.criteria)) == shape
    assert not Validator().validate(p).is_blocking
    results = [_solve(p, name) for name in MethodRegistry.names()]
    assert len(consensus(results).order) == shape[0]


def test_a2_has_qualitative_and_rse_criteria_and_imports_from_excel(tmp_path):
    p = BY_KEY["bearings"].problem()
    assert sum(c.is_qualitative for c in p.criteria) == 6  # noqa: PLR2004
    assert any("RSE" in c.name for c in p.criteria)
    path = export_workbook(tmp_path / "a2.xlsx", ReportData(p))
    again = read_workbook(path)
    np.testing.assert_allclose(again.matrix, p.matrix)
    assert [c.scale for c in again.criteria] == [c.scale for c in p.criteria]


# ------------------------------------------------------------------ D · incertitude
@pytest.mark.parametrize(("alpha", "hurwicz"), [(0.3, "S1"), (0.5, "S3"), (0.8, "S3")])
def test_d_uncertainty_criteria_choose_different_strategies(alpha, hurwicz):
    p = BY_KEY["capacity"].problem()
    assert p.kind == ProblemKind.UNCERTAINTY
    report = analyse(p.matrix, p.alternative_ids, alpha=alpha)
    best = {o.name.split(" ")[0]: o.best for o in report.outcomes}
    assert best["Wald"] == ("S1",)
    assert best["Maximax"] == ("S3",)
    assert best["Laplace"] == ("S2",)
    assert best["Savage"] == ("S2",)
    assert best["Hurwicz"] == (hurwicz,)


# ------------------------------------------------------------------ G · désaccord
def test_g_methods_disagree_and_aggregation_decides():
    p = BY_KEY["disagree"].problem()
    winners = {name: _solve(p, name).order[0] for name in MethodRegistry.names()}
    assert winners == {"SAW": "C", "TOPSIS": "B", "AHP": "B", "ELECTRE II": "A",
                       "PROMETHEE II": "D"}  # fmt: skip
    cons = consensus([_solve(p, name) for name in MethodRegistry.names()])
    assert len(cons.order) == 4  # noqa: PLR2004
    assert cons.consensus_level < 0.5  # noqa: PLR2004 — aucun gagnant majoritaire
