"""Arbre de décision évalué par remontée (« rollback ») (S4-3).

- nœud de décision (carré) : on choisit la branche de plus grande valeur ;
- nœud de hasard (rond) : espérance des branches, pondérées par leurs probabilités (somme 1) ;
- nœud terminal (triangle) : gain final.
Chaque branche peut porter un coût (ou un gain) immédiat, soustrait de la valeur qui remonte.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class NodeKind(StrEnum):
    DECISION = "décision"
    CHANCE = "hasard"
    TERMINAL = "terminal"


@dataclass
class Node:
    name: str
    kind: NodeKind
    payoff: float = 0.0  # nœuds terminaux seulement
    branches: list[Branch] = field(default_factory=list)
    value: float | None = None  # rempli par evaluate()
    chosen: int | None = None  # index de la branche retenue (nœuds de décision)

    def add(
        self, label: str, child: Node, probability: float | None = None, cost: float = 0.0
    ) -> Node:
        if self.kind == NodeKind.TERMINAL:
            raise ValueError("Un nœud terminal n'a pas de branche")
        self.branches.append(Branch(label, child, probability, cost))
        return child

    # ---------- (dé)sérialisation, pour la base et les fichiers
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "kind": self.kind.value,
            "payoff": self.payoff,
            "branches": [
                {"label": b.label, "probability": b.probability, "cost": b.cost,
                 "child": b.child.to_dict()}
                for b in self.branches
            ],
        }  # fmt: skip

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Node:
        node = cls(data["name"], NodeKind(data["kind"]), float(data.get("payoff", 0.0)))
        for b in data.get("branches", []):
            node.add(b["label"], cls.from_dict(b["child"]), b.get("probability"),
                     float(b.get("cost", 0.0)))  # fmt: skip
        return node


@dataclass
class Branch:
    label: str
    child: Node
    probability: float | None = None
    cost: float = 0.0


def validate(node: Node, path: str = "") -> list[str]:
    """Liste des erreurs de structure (vide si l'arbre est évaluable)."""
    errors: list[str] = []
    where = f"{path}/{node.name}" if path else node.name
    if node.kind != NodeKind.TERMINAL and not node.branches:
        errors.append(f"« {where} » : un nœud de {node.kind.value} doit avoir des branches")
    if node.kind == NodeKind.CHANCE and node.branches:
        probs = [b.probability for b in node.branches]
        if any(p is None or p < 0 for p in probs):
            errors.append(f"« {where} » : chaque branche de hasard a une probabilité ≥ 0")
        elif abs(sum(p for p in probs if p is not None) - 1.0) > 1e-6:
            errors.append(f"« {where} » : les probabilités doivent avoir une somme de 1")
    for branch in node.branches:
        errors.extend(validate(branch.child, where))
    return errors


def evaluate(node: Node) -> float:
    """Remonte les valeurs (espérances) et marque le choix optimal de chaque décision."""
    errors = validate(node)
    if errors:
        raise ValueError("; ".join(errors))
    return _rollback(node)


def _rollback(node: Node) -> float:
    if node.kind == NodeKind.TERMINAL:
        node.value = node.payoff
        return node.value
    values = [_rollback(b.child) - b.cost for b in node.branches]
    if node.kind == NodeKind.DECISION:
        node.chosen = max(range(len(values)), key=values.__getitem__)
        node.value = values[node.chosen]
    else:
        node.value = sum((b.probability or 0.0) * v for b, v in zip(node.branches, values,
                                                                     strict=True))  # fmt: skip
    return node.value


def optimal_policy(node: Node, path: str = "") -> list[str]:
    """Décisions retenues, dans l'ordre : « Nœud → branche »."""
    out: list[str] = []
    if node.kind == NodeKind.DECISION and node.chosen is not None:
        out.append(f"{node.name} → {node.branches[node.chosen].label}")
    for branch in node.branches:
        if node.kind == NodeKind.DECISION and branch is not node.branches[node.chosen or 0]:
            continue
        out.extend(optimal_policy(branch.child, path))
    return out
