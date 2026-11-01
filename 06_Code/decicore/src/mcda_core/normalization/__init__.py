"""Schémas de normalisation."""

from mcda_core.normalization.schemes import (
    NORMALIZERS,
    Normalizer,
    linear_max,
    linear_sum,
    min_max,
    vector,
)

__all__ = ["NORMALIZERS", "Normalizer", "linear_max", "linear_sum", "min_max", "vector"]
