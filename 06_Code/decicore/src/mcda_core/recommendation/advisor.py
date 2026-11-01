"""Recommandation finale argumentée, avec ses réserves (S4-5).

La recommandation suit le classement agrégé (rang moyen, Borda, Copeland). Elle est nuancée par :
- l'unanimité ou non des méthodes ;
- l'écart de rang moyen avec le second ;
- la robustesse aux poids (part des tirages de Dirichlet où le gagnant reste premier, moyenne
  sur les méthodes) ;
- le critère dont une petite variation de poids suffit à changer le gagnant (balayage avec SAW,
  méthode compensatoire de référence) ;
- les avertissements de validation (valeurs aberrantes, critère constant…).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

import numpy as np

from mcda_core.aggregation import Consensus
from mcda_core.formatting import fr_number
from mcda_core.methods import MethodRegistry
from mcda_core.model import Problem
from mcda_core.sensitivity import DecisionInputs, monte_carlo, weight_sweep
from mcda_core.validation import Level, ValidationReport

ROBUST, FRAGILE = 0.75, 0.50


@dataclass(frozen=True)
class Recommendation:
    winner: str | None  # identifiant, None si ex aequo
    winner_name: str
    runner_up: str | None
    robustness: float | None  # part moyenne des tirages où le gagnant est premier
    fragile_criterion: tuple[str, float, float] | None  # (critère, poids actuel, seuil)
    summary: str
    reserves: tuple[str, ...] = field(default_factory=tuple)

    @property
    def level(self) -> str:
        if self.robustness is None:
            return "non évaluée"
        if self.robustness >= ROBUST:
            return "robuste"
        return "modérément robuste" if self.robustness >= FRAGILE else "fragile"


def _number(value: float, digits: int = 2) -> str:
    return fr_number(value, digits)


def recommend(
    problem: Problem,
    consensus: Consensus,
    *,
    method_params: dict[str, dict[str, object]] | None = None,
    report: ValidationReport | None = None,
    samples: int = 300,
) -> Recommendation:
    names = {a.id: a.name for a in problem.alternatives}
    if len(consensus.winners) != 1:
        tied = " et ".join(names[w] for w in consensus.winners)
        return Recommendation(
            None, tied, None, None, None,
            f"Les méthodes ne départagent pas {tied} : la décision revient au décideur, "
            "par exemple en revoyant les poids ou en ajoutant un critère.",
        )  # fmt: skip
    winner, runner = consensus.order[0], consensus.order[1]
    data = DecisionInputs.from_problem(problem)
    robustness = _robustness(data, consensus, winner, method_params or {}, samples)
    fragile = _fragile_criterion(problem, data, winner)
    reserves = [
        f"Robustesse aux poids : {names[winner]} reste premier dans "
        f"{_number(robustness * 100, 0)} % des tirages aléatoires de poids proches des poids "
        f"saisis ({samples} tirages par méthode) ; décision {_level(robustness)}."
    ]
    if fragile:
        name, current, edge = fragile
        sens = "dépasse" if edge > current else "descend sous"
        reserves.append(
            f"Point de bascule : si le poids de « {name} » {sens} {_number(edge, 2)} "
            f"(actuellement {_number(current, 2)}), {names[winner]} perd la première place (SAW)."
        )
    if report:
        reserves.extend(
            f"Donnée à vérifier ({i.code}) : {i.message}"
            for i in report.issues
            if i.level == Level.WARNING
        )
    return Recommendation(
        winner,
        names[winner],
        runner,
        robustness,
        fragile,
        _summary(consensus, names, winner, runner),
        tuple(reserves),
    )


def _summary(consensus: Consensus, names: dict[str, str], winner: str, runner: str) -> str:
    w = consensus.alternative_ids.index(winner)
    r = consensus.alternative_ids.index(runner)
    if consensus.unanimous:
        return f"{names[winner]} est recommandé : il est premier pour toutes les méthodes."
    firsts = [m for k, m in enumerate(consensus.methods) if consensus.ranks[w, k] == 1]
    head = (
        f"{names[winner]} est recommandé. Il est premier pour {len(firsts)} méthode(s) sur "
        f"{len(consensus.methods)}"
        + (f" ({', '.join(firsts)})" if firsts else "")
        + f" et en tête du classement agrégé (rang moyen {_number(consensus.mean_rank[w])} ; "
        f"Borda {_number(consensus.borda[w], 0)})."
    )
    if consensus.mean_rank[r] - consensus.mean_rank[w] < 0.5:
        head += (
            f" {names[runner]} le suit de très près (rang moyen "
            f"{_number(consensus.mean_rank[r])}) : c'est son seul concurrent sérieux."
        )
    return head


def _robustness(
    data: DecisionInputs,
    consensus: Consensus,
    winner: str,
    params: dict[str, dict[str, object]],
    samples: int,
) -> float:
    w = consensus.alternative_ids.index(winner)
    shares = [
        float(
            monte_carlo(
                MethodRegistry.get(m, **params.get(m, {})), data, samples=samples
            ).first_rank_share[w]
        )
        for m in consensus.methods
    ]
    return float(np.mean(shares))


def _fragile_criterion(
    problem: Problem, data: DecisionInputs, winner: str
) -> tuple[str, float, float] | None:
    """Critère dont le poids est le plus proche d'un point de bascule (balayage SAW)."""
    margins = []
    for j, criterion in enumerate(problem.criteria):
        sweep = weight_sweep(MethodRegistry.get("SAW"), data, j, points=101)
        if sweep.winner != winner:
            continue
        low, high = sweep.stability
        edges = [(sweep.current_weight - low, low), (high - sweep.current_weight, high)]
        edges = [(d, e) for d, e in edges if 0 < e < 1]
        if edges:
            distance, edge = min(edges)
            margins.append((distance, criterion.name, sweep.current_weight, edge))
    if len(problem.criteria) < 2 or not margins:
        return None
    _d, name, current, edge = min(margins)
    return name, current, edge


def _level(share: float) -> str:
    if share >= ROBUST:
        return "robuste"
    return "modérément robuste" if share >= FRAGILE else "fragile"


def explain_methods(methods: Sequence[str]) -> dict[str, str]:
    """Une phrase par méthode, pour le rapport."""
    text = {
        "SAW": "somme pondérée des performances normalisées (compensatoire).",
        "TOPSIS": "proximité relative à la solution idéale et éloignement de l'anti-idéale.",
        "AHP": "priorités par comparaisons par paires (vecteur propre) et contrôle de cohérence.",
        "ELECTRE II": "surclassement : concordance, discordance (veto) et double distillation.",
        "PROMETHEE II": "flux nets de surclassement avec fonctions de préférence par critère.",
    }
    return {m: text.get(m, "") for m in methods}
