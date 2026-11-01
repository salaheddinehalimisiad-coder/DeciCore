"""Export Excel du problème et des résultats (S4-7), avec openpyxl.

Les feuilles Problème, Alternatives, Critères et Matrice décrivent le problème au complet :
``excel_import.read_workbook`` les relit à l'identique.
"""

from __future__ import annotations

import math
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from mcda_core.formatting import fr_number
from mcda_core.model import Direction, ProblemKind
from mcda_core.recommendation.report import ReportData
from mcda_core.risk.diagram import decision_table

HEADER = PatternFill("solid", fgColor="212D74")
WHITE = Font(bold=True, color="FFFFFF")
KIND_LABELS = {
    ProblemKind.MULTICRITERIA: "Multicritère",
    ProblemKind.UNCERTAINTY: "Incertitude",
    ProblemKind.RISK: "Risque",
}
CRITERIA_HEADERS = ["Code", "Nom", "Poids", "Sens", "Unité", "Échelle", "Fonction PROMETHEE",
                    "q", "p", "s"]  # fmt: skip
Row = list[object]
Sheet = tuple[str, list[str], list[Row]]  # titre, en-têtes, lignes


def _sheet(ws: Worksheet, headers: list[str], rows: list[Row]) -> None:
    ws.append(headers)
    for cell in ws[1]:
        cell.fill, cell.font = HEADER, WHITE
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    for row in rows:
        ws.append(row)
    for k, header in enumerate(headers, 1):
        width = max([len(str(header)), *(len(str(r[k - 1])) for r in rows)])
        ws.column_dimensions[get_column_letter(k)].width = min(max(width + 2, 9), 45)
    ws.freeze_panes = "B2"


def export_workbook(path: str | Path, data: ReportData) -> Path:
    """Classeur : une feuille descriptive, puis une feuille par résultat disponible."""
    wb = Workbook()
    info = wb.active
    assert info is not None
    _info_sheet(info, data)
    for title, headers, rows in _sheets(data):
        _sheet(wb.create_sheet(title), headers, rows)
    target = Path(path)
    wb.save(target)
    return target


def _info_sheet(ws: Worksheet, data: ReportData) -> None:
    p = data.problem
    ws.title = "Problème"
    for label, value in (
        ("Problème", p.name),
        ("Décideur", p.decision_maker),
        ("Date", data.generated.strftime("%d/%m/%Y")),
        ("Description", p.description),
        ("Type", KIND_LABELS[p.kind]),
    ):
        ws.append([label, value])
        ws.cell(ws.max_row, 1).font = Font(bold=True)
    ws.column_dimensions["A"].width = 14
    ws.column_dimensions["B"].width = 90
    if data.recommendation:
        ws.append([])
        ws.append(["Recommandation", data.recommendation.summary])
        for reserve in data.recommendation.reserves:
            ws.append(["Réserve", reserve])


def _sheets(data: ReportData) -> list[Sheet]:
    """Feuilles à écrire, dans l'ordre ; celles sans données sont omises."""
    names = {a.id: a.name for a in data.problem.alternatives}
    builders = (
        _alternatives,
        _criteria,
        _matrix,
        _ranks,
        _scores,
        _aggregation,
        _uncertainty,
        _tree,
    )
    return [sheet for build in builders if (sheet := build(data, names)) is not None]


def _alternatives(data: ReportData, _names: dict[str, str]) -> Sheet:
    rows: list[Row] = [[a.id, a.name, a.description] for a in data.problem.alternatives]
    return "Alternatives", ["Code", "Nom", "Description"], rows


def _criteria(data: ReportData, _names: dict[str, str]) -> Sheet:
    rows: list[Row] = [
        [c.id, c.name, c.weight, "max" if c.direction == Direction.MAX else "min", c.unit,
         scale_text(c.scale), c.preference_type, c.q, c.p, c.s]
        for c in data.problem.criteria
    ]  # fmt: skip
    return "Critères", CRITERIA_HEADERS, rows


def scale_text(scale: dict[str, float] | None) -> str:
    """« Faible=1; Moyen=2; Bon=3 » : relu par l'import, lisible dans Excel."""
    return "; ".join(f"{label}={fr_number(score)}" for label, score in (scale or {}).items())


def _matrix(data: ReportData, _names: dict[str, str]) -> Sheet:
    p = data.problem
    rows: list[Row] = [
        [a.name, *(_cell_value(v) for v in p.matrix[i])] for i, a in enumerate(p.alternatives)
    ]
    return "Matrice", ["Alternative", *(c.name for c in p.criteria)], rows


def _ranks(data: ReportData, names: dict[str, str]) -> Sheet | None:
    if not data.results:
        return None
    rows: list[Row] = [
        [names[a], *(r.rank_of(a) for r in data.results)] for a in data.problem.alternative_ids
    ]
    return "Rangs", ["Alternative", *(r.method for r in data.results)], rows


def _scores(data: ReportData, names: dict[str, str]) -> Sheet | None:
    if not data.results:
        return None
    rows: list[Row] = [
        [names[a], *(_cell_value(r.scores[i]) for r in data.results)]
        for i, a in enumerate(data.problem.alternative_ids)
    ]
    return "Scores", ["Alternative", *(r.method for r in data.results)], rows


def _aggregation(data: ReportData, names: dict[str, str]) -> Sheet | None:
    c = data.consensus
    if c is None:
        return None
    rows: list[Row] = []
    for a in c.order:
        k = c.alternative_ids.index(a)
        rows.append([c.final_ranks[k], names[a], float(c.mean_rank[k]), float(c.borda[k]),
                     float(c.copeland[k])])  # fmt: skip
    return "Agrégation", ["Rang", "Alternative", "Rang moyen", "Borda", "Copeland"], rows


def _uncertainty(data: ReportData, names: dict[str, str]) -> Sheet | None:
    u = data.uncertainty
    if u is None:
        return None
    rows: list[Row] = [
        [o.name, ", ".join(names[b] for b in o.best), *(_cell_value(v) for v in o.values)]
        for o in u.outcomes
    ]
    return "Incertitude", ["Critère", "Choix", *(names[a] for a in u.alternative_ids)], rows


def _tree(data: ReportData, _names: dict[str, str]) -> Sheet | None:
    if data.tree is None or data.tree.value is None:
        return None
    rows: list[Row] = [
        [r.decision, r.option, r.value, "oui" if r.chosen else ("si atteinte" if r.best else "")]
        for r in decision_table(data.tree)
    ]
    return "Arbre", ["Décision", "Option", "Valeur espérée", "Retenue"], rows


def _cell_value(value: float) -> float | None:
    """Valeur manquante → cellule vide (plutôt qu'une cellule numérique sans valeur)."""
    number = float(value)
    return None if math.isnan(number) else number
