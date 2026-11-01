"""Nombres à la française : écriture (écrans, rapport, diagrammes) et lecture des saisies."""

from __future__ import annotations

import math

THIN_SPACE = " "  # séparateur des milliers (espace fine insécable)
MINUS = "−"  # vrai signe moins, pour les diagrammes
_SPACES = (" ", " ", THIN_SPACE)


def fr_number(
    value: float | None, digits: int = 4, *, empty: str = "", typographic_minus: bool = False
) -> str:
    """« 4 200 », « 1 234,5 », « 0,25 ». Les zéros inutiles sont retirés, jamais « -0 ».

    ``empty`` est rendu pour une valeur absente (None ou NaN)."""
    if value is None or math.isnan(value):
        return empty
    rounded = round(float(value), digits) + 0.0  # + 0.0 transforme -0.0 en 0.0
    text = f"{rounded:,.{digits}f}" if abs(rounded) >= 1000 else f"{rounded:.{digits}f}"
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    text = text.replace(",", THIN_SPACE).replace(".", ",")
    return text.replace("-", MINUS) if typographic_minus else text


def parse_number(text: str) -> float | None:
    """Lit une saisie : « 4 200 », « 4200 », « 8,5 », « 8.5 », « −3 ». Vide → None.

    Lève ValueError (message en français) si le texte n'est pas un nombre."""
    cleaned = text.strip().replace(MINUS, "-").replace(",", ".")
    for space in _SPACES:
        cleaned = cleaned.replace(space, "")
    if not cleaned:
        return None
    try:
        return float(cleaned)
    except ValueError as error:
        raise ValueError(f"« {text.strip()} » n'est pas un nombre") from error
