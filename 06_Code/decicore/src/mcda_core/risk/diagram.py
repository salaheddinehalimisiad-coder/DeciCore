"""Diagramme d'un arbre de décision en SVG (sans dépendance graphique).

Conventions des cours : ■ décision, ● hasard, ▲ résultat. L'arbre se lit de gauche à droite ;
le chemin optimal est tracé en trait épais, les options écartées sont barrées (//).
Chaque nœud porte sa valeur (espérance) ; chaque branche son libellé, sa probabilité, son coût.
"""

from __future__ import annotations

from dataclasses import dataclass
from html import escape

from mcda_core.formatting import fr_number
from mcda_core.risk.tree import Node, NodeKind

COL = 175  # écart horizontal entre niveaux
ROW = 46  # écart vertical entre résultats
SIZE = 9  # demi-taille d'un symbole
MARGIN_LEFT, MARGIN_TOP, LEAF_LABEL = 58, 30, 120

INK, MUTED, OPTIMAL, GREY, DROP = "#1d2129", "#5d6270", "#212d74", "#b8bcc6", "#c2410c"


def _value(value: float | None) -> str:
    """Deux décimales, vrai signe moins, « ? » pour un nœud pas encore évalué."""
    return fr_number(value, 2, empty="?", typographic_minus=True)


@dataclass
class _Placed:
    node: Node
    x: float
    y: float
    depth: int
    on_path: bool


def _layout(root: Node) -> tuple[list[_Placed], list[tuple[_Placed, _Placed, int]], int, int]:
    placed: list[_Placed] = []
    edges: list[tuple[_Placed, _Placed, int]] = []
    leaves = 0
    max_depth = 0

    def visit(node: Node, depth: int, on_path: bool) -> _Placed:
        nonlocal leaves, max_depth
        max_depth = max(max_depth, depth)
        children = []
        for k, branch in enumerate(node.branches):
            kept = node.kind != NodeKind.DECISION or node.chosen in (None, k)
            children.append((visit(branch.child, depth + 1, on_path and kept), k))
        if children:
            y = (children[0][0].y + children[-1][0].y) / 2
        else:
            y = MARGIN_TOP + 14 + leaves * ROW
            leaves += 1
        item = _Placed(node, MARGIN_LEFT + SIZE + depth * COL, y, depth, on_path)
        placed.append(item)
        edges.extend((item, child, k) for child, k in children)
        return item

    visit(root, 0, True)
    return placed, edges, leaves, max_depth


def _symbol(p: _Placed) -> str:
    x, y, s = p.x, p.y, SIZE
    stroke = OPTIMAL if p.on_path else GREY
    fill = {NodeKind.DECISION: "#ffffff", NodeKind.CHANCE: "#ffffff", NodeKind.TERMINAL: stroke}
    common = f"fill='{fill[p.node.kind]}' stroke='{stroke}' stroke-width='1.8'"
    if p.node.kind == NodeKind.DECISION:
        return f"<rect x='{x - s}' y='{y - s}' width='{2 * s}' height='{2 * s}' {common}/>"
    if p.node.kind == NodeKind.CHANCE:
        return f"<circle cx='{x}' cy='{y}' r='{s}' {common}/>"
    return f"<polygon points='{x - s},{y} {x + s * 0.7},{y - s} {x + s * 0.7},{y + s}' {common}/>"


def _text(x: float, y: float, text: str, **style: str) -> str:
    attrs = " ".join(f"{k.replace('_', '-')}='{v}'" for k, v in style.items())
    return f"<text x='{x:.1f}' y='{y:.1f}' {attrs}>{escape(text)}</text>"


def tree_svg(root: Node, title: str = "") -> str:
    """SVG autonome de l'arbre (évalué ou non)."""
    placed, edges, leaves, depth = _layout(root)
    width = MARGIN_LEFT + depth * COL + SIZE * 2 + LEAF_LABEL
    height = MARGIN_TOP + max(leaves, 1) * ROW + 30
    out = [
        f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' "
        f"viewBox='0 0 {width} {height}' font-family='Segoe UI, DejaVu Sans, sans-serif' "
        "font-size='11'>",
        f"<rect width='{width}' height='{height}' fill='#ffffff'/>",
    ]
    if title:
        out.append(_text(16, 16, title, fill=INK, font_weight="600", font_size="12"))
    for parent, child, k in edges:
        branch = parent.node.branches[k]
        kept = parent.on_path and child.on_path
        color, weight = (OPTIMAL, 2.4) if kept else (GREY, 1.3)
        elbow = parent.x + SIZE + 22
        out.append(
            f"<polyline points='{parent.x + SIZE},{parent.y} {elbow},{child.y} "
            f"{child.x - SIZE - 2},{child.y}' fill='none' stroke='{color}' "
            f"stroke-width='{weight}'/>"
        )
        mid = (elbow + child.x - SIZE) / 2
        out.append(_text(mid, child.y - 6, branch.label, fill=INK if kept else MUTED,
                         text_anchor="middle", font_weight="600" if kept else "400"))  # fmt: skip
        details = []
        if branch.probability is not None:
            details.append(
                f"p = {fr_number(branch.probability, 2, empty='?', typographic_minus=True)}"
            )
        if branch.cost:
            details.append(f"coût {fr_number(branch.cost, 2, empty='?', typographic_minus=True)}")
        if details:
            out.append(_text(mid, child.y + 15, " · ".join(details), fill=MUTED,
                             text_anchor="middle", font_size="10"))  # fmt: skip
        if parent.node.kind == NodeKind.DECISION and parent.node.chosen not in (None, k):
            cut = elbow + 12
            out.append(
                f"<path d='M{cut - 4},{child.y + 6} L{cut + 1},{child.y - 6} "
                f"M{cut + 2},{child.y + 6} L{cut + 7},{child.y - 6}' stroke='{DROP}' "
                "stroke-width='1.8'/>"
            )
    for p in placed:
        out.append(_symbol(p))
        color = OPTIMAL if p.on_path else MUTED
        if p.node.kind == NodeKind.TERMINAL:
            out.append(_text(p.x + SIZE + 6, p.y + 4, f"{p.node.name} : {_value(p.node.payoff)}",
                             fill=color, font_weight="600" if p.on_path else "400"))  # fmt: skip
        else:
            # valeur au-dessus, alignée à droite sur le symbole : n'empiète pas sur les branches
            out.append(_text(p.x + SIZE, p.y - SIZE - 5, f"E = {_value(p.node.value)}", fill=color,
                             text_anchor="end", font_weight="700", font_size="10.5"))  # fmt: skip
    legend_y = height - 10
    out.append(_text(16, legend_y, "■ décision · ● hasard · ▲ résultat · trait épais : "
                     "chemin optimal · // : option écartée · E : valeur espérée", fill=MUTED,
                     font_size="10"))  # fmt: skip
    out.append("</svg>")
    return "".join(out)


@dataclass(frozen=True)
class DecisionRow:
    decision: str
    option: str
    value: float | None  # valeur espérée nette du coût de la branche
    best: bool  # meilleure option de ce nœud
    on_path: bool  # le nœud est atteint par la stratégie optimale

    @property
    def chosen(self) -> bool:
        return self.best and self.on_path


def decision_table(root: Node) -> list[DecisionRow]:
    """Une ligne par option de chaque nœud de décision, dans l'ordre de l'arbre."""
    rows: list[DecisionRow] = []

    def walk(node: Node, on_path: bool) -> None:
        if node.kind == NodeKind.DECISION:
            for k, b in enumerate(node.branches):
                net = None if b.child.value is None else b.child.value - b.cost
                rows.append(DecisionRow(node.name, b.label, net, node.chosen == k, on_path))
        for k, b in enumerate(node.branches):
            kept = node.kind != NodeKind.DECISION or node.chosen in (None, k)
            walk(b.child, on_path and kept)

    walk(root, True)
    return rows
