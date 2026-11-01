"""Comparaison et agrégation des classements."""

from mcda_core.aggregation.consensus import (
    Consensus,
    agreement_matrix,
    borda,
    consensus,
    copeland,
    kendall_tau,
    mean_rank,
    rank_table,
)

__all__ = [
    "Consensus",
    "agreement_matrix",
    "borda",
    "consensus",
    "copeland",
    "kendall_tau",
    "mean_rank",
    "rank_table",
]
