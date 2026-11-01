"""Rapport d'aide à la décision en HTML (S4-6).

HTML volontairement simple (tableaux, styles en ligne) : il doit s'afficher dans le moteur de
texte de Qt, qui l'imprime en PDF avec un rendu correct de l'arabe (en-tête EMP).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date
from html import escape as _escape
from pathlib import Path

from mcda_core.aggregation import Consensus
from mcda_core.formatting import fr_number
from mcda_core.methods import MethodResult
from mcda_core.model import Direction, Problem, ProblemKind
from mcda_core.recommendation.advisor import Recommendation, explain_methods
from mcda_core.risk import Node, optimal_policy
from mcda_core.risk.diagram import decision_table
from mcda_core.uncertainty import UncertaintyReport

MARINE = "#212d74"
MUTED = "#5d6270"
LINE = "#d6d6cf"

LETTERHEAD_FR = (
    "MINISTÈRE DE LA DÉFENSE NATIONALE",
    "ÉTAT-MAJOR DE L'ARMÉE NATIONALE POPULAIRE",
    "ÉCOLE MILITAIRE POLYTECHNIQUE",
    "CHAHID ABDERRAHMANE TALEB",
)
LETTERHEAD_AR = (
    "وزارة الدفاع الوطني",
    "أركان الجيش الوطني الشعبي",
    "المدرسة العسكرية المتعددة التقنيات",
    "الشهيد عبد الرحمن طالب",
)


def _number(value: float | None, digits: int = 4) -> str:
    return fr_number(value, digits, empty="—")


def escape(text: str) -> str:
    """Échappe &, < et > ; les apostrophes restent lisibles (texte, jamais d'attribut)."""
    return _escape(text, quote=False)


REPUBLIC_AR = "الجمهورية الجزائرية الديمقراطية الشعبية"
REPUBLIC_FR = "RÉPUBLIQUE ALGÉRIENNE DÉMOCRATIQUE ET POPULAIRE"


@dataclass
class ReportData:
    problem: Problem
    results: Sequence[MethodResult] = ()
    consensus: Consensus | None = None
    recommendation: Recommendation | None = None
    uncertainty: UncertaintyReport | None = None
    tree: Node | None = None  # déjà évalué
    tree_image: Path | None = None  # diagramme rastérisé par l'interface (optionnel)
    logo: Path | None = None
    letterhead: bool = True
    generated: date = field(default_factory=date.today)


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], align: str = "") -> str:
    """``align`` : une lettre par colonne (l, c, r)."""

    def cell(tag: str, text: str, k: int) -> str:
        a = {"l": "left", "c": "center", "r": "right"}.get(align[k] if k < len(align) else "l")
        wrap = ";white-space:nowrap" if k == 0 else ""
        style = f"border-bottom:1px solid {LINE};padding:4px 8px;text-align:{a}{wrap}"
        return f"<{tag} style='{style}'>{text}</{tag}>"

    head = "".join(cell("th", h, k) for k, h in enumerate(headers))
    body = "".join(
        "<tr>" + "".join(cell("td", c, k) for k, c in enumerate(row)) + "</tr>" for row in rows
    )
    return (
        "<table width='100%' cellspacing='0' style='border-collapse:collapse;margin:6px 0 10px'>"
        f"<tr style='background:#f0f2f9'>{head}</tr>{body}</table>"
    )


def _letterhead(logo: Path | None) -> str:
    left = "<br>".join(escape(x) for x in LETTERHEAD_FR)
    right = "<br>".join(escape(x) for x in LETTERHEAD_AR)
    image = f"<img src='{logo.as_posix()}' height='70'>" if logo and logo.exists() else ""
    return (
        "<table width='100%' cellspacing='0' style='font-size:7pt;margin-bottom:8px'><tr>"
        f"<td width='34%' valign='bottom' align='center'><b>{left}</b></td>"
        f"<td width='32%' align='center'><span dir='rtl'>{REPUBLIC_AR}</span><br>"
        f"<b>{REPUBLIC_FR}</b><br>{image}</td>"
        f"<td width='34%' valign='bottom' align='center' dir='rtl'><b>{right}</b></td>"
        f"</tr></table><hr style='color:{LINE}'>"
    )


def _title(problem: Problem, generated: date) -> str:
    return (
        "<p align='center' style='margin-top:14px;font-size:15pt'>"
        "<b>Rapport d'aide à la décision du problème de</b></p>"
        f"<p align='center' style='font-size:15pt;color:{MARINE}'><b>{escape(problem.name)}</b></p>"
        f"<p align='center' style='color:{MUTED}'>Décideur : "
        f"{escape(problem.decision_maker or '—')}<br>{generated.strftime('%d/%m/%Y')}</p>"
    )


def _h(n: int, text: str) -> str:
    return f"<h2 style='color:{MARINE};font-size:12pt;margin-top:16px'>{n}. {escape(text)}</h2>"


def _data_section(problem: Problem) -> str:
    risk = problem.kind == ProblemKind.RISK
    criteria = _table(
        ["Code", "Critère" if problem.kind == ProblemKind.MULTICRITERIA else "État",
         "Probabilité" if risk else "Poids", "Sens", "Unité"],
        [
            [escape(c.id), escape(c.name), _number(c.weight),
             "à maximiser" if c.direction == Direction.MAX else "à minimiser", escape(c.unit)]
            for c in problem.criteria
        ],
        "llrcl",
    )  # fmt: skip
    rows = []
    for i, alt in enumerate(problem.alternatives):
        cells = []
        for j, c in enumerate(problem.criteria):
            value = float(problem.matrix[i, j])
            label = next((k for k, v in (c.scale or {}).items() if v == value), None)
            cells.append(escape(label) if label else _number(value))
        rows.append([escape(alt.name), *cells])
    matrix = _table(
        ["Alternative", *(escape(c.name) for c in problem.criteria)],
        rows,
        "l" + "r" * len(problem.criteria),
    )
    description = f"<p>{escape(problem.description)}</p>" if problem.description else ""
    return description + criteria + matrix


def _methods_section(results: Sequence[MethodResult], problem: Problem) -> str:
    names = {a.id: a.name for a in problem.alternatives}
    rows = [
        [escape(names[a]), *(str(r.rank_of(a)) for r in results)] for a in problem.alternative_ids
    ]
    text = "".join(
        f"<li><b>{m}</b> : {escape(t)}</li>" for m, t in explain_methods([r.method for r in
                                                                           results]).items()
    )  # fmt: skip
    return f"<ul>{text}</ul>" + _table(
        ["Alternative", *(r.method for r in results)], rows, "l" + "c" * len(results)
    )


def _consensus_section(consensus: Consensus, problem: Problem) -> str:
    names = {a.id: a.name for a in problem.alternatives}
    rows = []
    for alt in consensus.order:
        a = consensus.alternative_ids.index(alt)
        rows.append([
            str(consensus.final_ranks[a]), escape(names[alt]), _number(consensus.mean_rank[a], 2),
            _number(consensus.borda[a], 0), _number(consensus.copeland[a], 0),
        ])  # fmt: skip
    return (
        "<p>Rang moyen sur les méthodes ; à égalité, Borda puis Copeland départagent.</p>"
        + _table(["Rang", "Alternative", "Rang moyen", "Borda", "Copeland"], rows, "clrrr")
    )


def _uncertainty_section(u: UncertaintyReport, problem: Problem) -> str:
    names = {a.id: a.name for a in problem.alternatives}
    unit = "coût" if not u.gains else "gain"
    rows = [
        [escape(o.name), ", ".join(escape(names[b]) for b in o.best),
         *(_number(v, 2) for v in o.values)]
        for o in u.outcomes
    ]  # fmt: skip
    out = _table(
        ["Critère", "Choix", *(escape(names[a]) for a in u.alternative_ids)],
        rows,
        "ll" + "r" * len(u.alternative_ids),
    )
    out += f"<p style='color:{MUTED}'>Valeurs en {unit} ; Savage : regret maximal.</p>"
    if u.evpi is not None:
        out += (
            f"<p>Valeur espérée de l'information parfaite (VEIP) : <b>{_number(u.evpi, 2)}</b>. "
            "C'est le prix maximal à payer pour connaître l'état de la nature à l'avance.</p>"
        )
    return out


def _tree_section(tree: Node, image: Path | None) -> str:
    steps = optimal_policy(tree)
    out = (
        f"<p>Valeur espérée de la meilleure stratégie : <b>{_number(tree.value or 0, 2)}</b>. "
        "Stratégie : " + " ; puis ".join(f"<b>{escape(s)}</b>" for s in steps) + ".</p>"
    )
    if image is not None and image.exists():
        out += f"<p align='center'><img src='{image.as_posix()}' width='672'></p>"
    rows = []
    previous = None
    for row in decision_table(tree):
        label = escape(row.decision) if row.decision != previous else ""
        previous = row.decision
        if row.chosen:
            mark, option = "✔ retenue", f"<b>{escape(row.option)}</b>"
        else:
            mark = f"<span style='color:{MUTED}'>meilleure si atteinte</span>" if row.best else ""
            option = escape(row.option)
        value = _number(row.value, 2) if row.value is not None else "—"
        rows.append([label, option, value, mark])
    out += (
        "<p>Comparaison des options à chaque décision (valeur nette du coût). « Meilleure si "
        "atteinte » : décision que la stratégie optimale ne rencontre pas.</p>"
    )
    return out + _table(["Décision", "Option", "Valeur espérée", ""], rows, "llrl")


def build_report_html(data: ReportData, *, footer: bool = True) -> str:
    """``footer=False`` quand l'export PDF place lui-même la mention finale en bas de la
    dernière page ; sinon (aperçu à l'écran) elle termine le document, centrée."""
    p = data.problem
    parts = [
        "<html><head><meta charset='utf-8'></head>"
        '<body style=\'font-family:"Segoe UI","DejaVu Sans",sans-serif;font-size:10pt\'>'
    ]
    if data.letterhead:
        parts.append(_letterhead(data.logo))
    parts.append(_title(p, data.generated))
    n = 0
    if data.recommendation:
        n += 1
        rec = data.recommendation
        parts.append(_h(n, "Recommandation"))
        parts.append(f"<p>{escape(rec.summary)}</p>")
        if rec.reserves:
            parts.append(_h(n + 1, "Réserves"))
            n += 1
            parts.append("<ul>" + "".join(f"<li>{escape(r)}</li>" for r in rec.reserves)
                         + "</ul>")  # fmt: skip
    n += 1
    parts.append(_h(n, "Données du problème"))
    parts.append(_data_section(p))
    if data.results:
        n += 1
        parts.append(_h(n, "Résultats par méthode (rangs, 1 = meilleur)"))
        parts.append(_methods_section(data.results, p))
    if data.consensus:
        n += 1
        parts.append(_h(n, "Classement agrégé"))
        parts.append(_consensus_section(data.consensus, p))
    if data.uncertainty:
        n += 1
        parts.append(_h(n, "Décision dans l'incertitude et le risque"))
        parts.append(_uncertainty_section(data.uncertainty, p))
    if data.tree is not None and data.tree.value is not None:
        n += 1
        parts.append(_h(n, "Arbre de décision"))
        parts.append(_tree_section(data.tree, data.tree_image))
    if footer:
        parts.append(
            f"<p align='center' style='color:{MUTED};font-size:8pt;margin-top:18px'>"
            f"{footer_text(data)}</p>"
        )
    parts.append("</body></html>")
    return "".join(parts)


def footer_text(data: ReportData) -> str:
    """Mention finale ; l'export PDF la centre tout en bas de la dernière page."""
    return f"Rapport généré par DeciCore le {data.generated.strftime('%d/%m/%Y')}."
