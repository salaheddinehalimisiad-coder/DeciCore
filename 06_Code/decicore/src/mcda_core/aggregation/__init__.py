"""Comparaison et agrégation des classements."""

from mcda_core.aggregation.consensus import (
    Consensus,
    agreement_matrix,
    borda,
    consensus,
    copeland,
    first_rank_votes,
    kendall_tau,
    mean_rank,
    rank_table,
    spearman_rho,
)

__all__ = [
    "Consensus",
    "agreement_matrix",
    "borda",
    "consensus",
    "copeland",
    "first_rank_votes",
    "kendall_tau",
    "mean_rank",
    "rank_table",
    "spearman_rho",
]
