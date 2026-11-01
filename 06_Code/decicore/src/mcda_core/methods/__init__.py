"""Méthodes multicritères. L'import enregistre les méthodes dans le registre (ordre d'affichage)."""

from mcda_core.methods.ahp import AHP
from mcda_core.methods.base import MCDAMethod, MethodRegistry, MethodResult, rank_from_scores
from mcda_core.methods.electre import ELECTRE2
from mcda_core.methods.promethee import PROMETHEE2
from mcda_core.methods.saw_topsis import SAW, TOPSIS

__all__ = [
    "AHP",
    "ELECTRE2",
    "PROMETHEE2",
    "SAW",
    "TOPSIS",
    "MCDAMethod",
    "MethodRegistry",
    "MethodResult",
    "rank_from_scores",
]
