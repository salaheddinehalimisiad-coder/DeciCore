"""Comparaison et agrégation des classements de plusieurs méthodes (S3-1, S3-2).

Quatre règles d'agrégation, toutes à partir des rangs (1 = meilleur) :
- rang moyen : moyenne des rangs, plus petit = meilleur ;
- Borda : chaque méthode donne (m − rang) points à chaque alternative ;
- Copeland (vote majoritaire) : pour chaque paire (a, b), a gagne si une majorité de méthodes la
  classe devant b ; score = victoires − défaites ;
- vote du premier rang (pluralité) : nombre de méthodes qui placent l'alternative en tête.

Mesures d'accord entre méthodes : τ-b de Kendall et ρ de Spearman. Le niveau de consensus de la
recommandation est la part des méthodes qui placent le gagnant agrégé premier.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from mcda_core.methods.base import MethodResult
from mcda_core.model import FloatArray


def rank_table(results: Sequence[MethodResult]) -> FloatArray:
    """Matrice m × k des rangs (ligne = alternative, colonne = méthode)."""
    if not results:
        raise ValueError("Aucun résultat à agréger")
    ids = results[0].alternative_ids
    if any(r.alternative_ids != ids for r in results):
        raise ValueError("Les résultats ne portent pas sur les mêmes alternatives")
    return np.array([r.ranks for r in results], dtype=float).T


def mean_rank(ranks: FloatArray) -> FloatArray:
    return np.asarray(ranks.mean(axis=1))


def borda(ranks: FloatArray) -> FloatArray:
    m = ranks.shape[0]
    return np.asarray((m - ranks).sum(axis=1))


def copeland(ranks: FloatArray) -> FloatArray:
    better = (ranks[:, None, :] < ranks[None, :, :]).sum(axis=2)  # better[a, b] = nb de méthodes
    wins = (better > better.T).sum(axis=1)
    losses = (better < better.T).sum(axis=1)
    return np.asarray(wins - losses, dtype=float)


def first_rank_votes(ranks: FloatArray) -> FloatArray:
    """Nombre de méthodes qui placent chaque alternative au premier rang (ex aequo compris)."""
    return np.asarray((ranks == 1).sum(axis=1), dtype=float)


def kendall_tau(x: FloatArray, y: FloatArray) -> float:
    """τ-b de Kendall entre deux classements (gère les ex-aequo)."""
    n = len(x)
    concordant = discordant = ties_x = ties_y = 0
    for i in range(n):
        for j in range(i + 1, n):
            dx, dy = np.sign(x[i] - x[j]), np.sign(y[i] - y[j])
            if dx == 0 and dy == 0:
                continue
            if dx == 0:
                ties_x += 1
            elif dy == 0:
                ties_y += 1
            elif dx == dy:
                concordant += 1
            else:
                discordant += 1
    denominator = np.sqrt((concordant + discordant + ties_x) * (concordant + discordant + ties_y))
    return float((concordant - discordant) / denominator) if denominator else 1.0


def _average_ranks(values: FloatArray) -> FloatArray:
    """Rangs moyens (1, 2.5, 2.5, 4) : traitement standard des ex aequo pour Spearman."""
    order = np.argsort(values, kind="mergesort")
    out = np.empty(len(values), dtype=float)
    sorted_values = values[order]
    start = 0
    while start < len(values):
        stop = start
        while stop + 1 < len(values) and sorted_values[stop + 1] == sorted_values[start]:
            stop += 1
        out[order[start : stop + 1]] = (start + stop) / 2 + 1
        start = stop + 1
    return out


def spearman_rho(x: FloatArray, y: FloatArray) -> float:
    """ρ de Spearman : corrélation de Pearson entre les rangs (ex aequo : rangs moyens)."""
    rx = _average_ranks(np.asarray(x, dtype=float))
    ry = _average_ranks(np.asarray(y, dtype=float))
    dx, dy = rx - rx.mean(), ry - ry.mean()
    denominator = float(np.sqrt((dx**2).sum() * (dy**2).sum()))
    return float((dx * dy).sum() / denominator) if denominator else 1.0


def agreement_matrix(ranks: FloatArray, measure: str = "kendall") -> FloatArray:
    """Accord entre chaque paire de méthodes (k × k) : τ de Kendall ou ρ de Spearman."""
    measures = {"kendall": kendall_tau, "spearman": spearman_rho}
    if measure not in measures:
        raise ValueError(f"Mesure d'accord inconnue : {measure}")
    correlation = measures[measure]
    k = ranks.shape[1]
    out = np.ones((k, k))
    for a in range(k):
        for b in range(a + 1, k):
            out[a, b] = out[b, a] = correlation(ranks[:, a], ranks[:, b])
    return out


@dataclass(frozen=True)
class Consensus:
    alternative_ids: tuple[str, ...]
    methods: tuple[str, ...]
    ranks: FloatArray  # m × k
    mean_rank: FloatArray
    borda: FloatArray
    copeland: FloatArray
    final_ranks: tuple[int, ...]  # rang moyen, départagé par Borda puis Copeland
    agreement: FloatArray  # k × k, τ de Kendall
    first_votes: FloatArray  # nombre de méthodes qui placent l'alternative première
    spearman: FloatArray  # k × k, ρ de Spearman

    @property
    def order(self) -> list[str]:
        pairs = sorted(zip(self.final_ranks, self.alternative_ids, strict=True))
        return [a for _, a in pairs]

    @property
    def winners(self) -> list[str]:
        return [a for a, r in zip(self.alternative_ids, self.final_ranks, strict=True) if r == 1]

    @property
    def consensus_level(self) -> float:
        """Part des méthodes (0 à 1) qui placent le gagnant agrégé au premier rang."""
        if len(self.winners) != 1:
            return 0.0
        a = self.alternative_ids.index(self.winners[0])
        return float(self.first_votes[a] / len(self.methods))

    @property
    def plurality_order(self) -> list[str]:
        """Classement par vote du premier rang (départagé par le classement agrégé)."""
        pairs = sorted(
            zip(self.alternative_ids, self.first_votes, self.final_ranks, strict=True),
            key=lambda t: (-t[1], t[2]),
        )
        return [a for a, _v, _r in pairs]

    @property
    def unanimous(self) -> bool:
        """Vrai si toutes les méthodes placent le même gagnant seul en tête."""
        return bool(
            len(self.winners) == 1
            and np.all(self.ranks[self.alternative_ids.index(self.winners[0])] == 1)
        )


def consensus(results: Sequence[MethodResult]) -> Consensus:
    ranks = rank_table(results)
    mean = mean_rank(ranks)
    b = borda(ranks)
    c = copeland(ranks)
    # Clé lexicographique : rang moyen (petit), puis Borda (grand), puis Copeland (grand).
    keys = [(round(float(mean[i]), 9), -b[i], -c[i]) for i in range(len(mean))]
    final = tuple(1 + sum(other < key for other in keys) for key in keys)
    return Consensus(
        alternative_ids=results[0].alternative_ids,
        methods=tuple(r.method for r in results),
        ranks=ranks,
        mean_rank=mean,
        borda=b,
        copeland=c,
        final_ranks=final,
        agreement=agreement_matrix(ranks),
        first_votes=first_rank_votes(ranks),
        spearman=agreement_matrix(ranks, "spearman"),
    )
