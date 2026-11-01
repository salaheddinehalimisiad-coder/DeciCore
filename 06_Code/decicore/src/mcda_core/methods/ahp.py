"""AHP (Saaty, 1980) : priorités par vecteur propre principal et contrôle de cohérence (S2-1).

Deux sources pour les comparaisons par paires :
- ``criteria_pairwise`` (n × n) : matrice de Saaty des critères ; sinon les poids saisis.
- ``alternatives_pairwise`` : liste (une matrice m × m par critère, ou ``None``). Pour un critère
  sans matrice, elle est déduite des performances par rapports x_a / x_b (ou l'inverse pour un
  critère à minimiser), ce qui donne une matrice parfaitement cohérente.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

import numpy as np

from mcda_core.methods.base import MCDAMethod, MethodRegistry
from mcda_core.model import Direction, FloatArray

# Indices aléatoires de Saaty (n = 1..15).
RANDOM_INDEX = (0.0, 0.0, 0.0, 0.58, 0.90, 1.12, 1.24, 1.32, 1.41, 1.45, 1.49, 1.51, 1.48, 1.56,
                1.57, 1.59)  # fmt: skip
CR_LIMIT = 0.10


def check_pairwise(matrix: FloatArray) -> None:
    m = np.asarray(matrix, dtype=float)
    if m.ndim != 2 or m.shape[0] != m.shape[1]:
        raise ValueError("Une matrice de comparaison doit être carrée")
    if np.any(m <= 0) or not np.allclose(np.diag(m), 1.0):
        raise ValueError("Une matrice de comparaison a des termes > 0 et une diagonale de 1")
    if not np.allclose(m * m.T, 1.0, rtol=1e-3):
        raise ValueError("Une matrice de comparaison doit être réciproque (a_ji = 1 / a_ij)")


PRIORITY_METHODS = {
    "vecteur propre": "vecteur propre principal (Saaty, méthode exacte)",
    "moyenne des colonnes": "moyenne des lignes de la matrice normalisée par colonnes "
    "(approximation enseignée en cours)",
    "moyenne géométrique": "moyenne géométrique des lignes (Crawford et Williams)",
}


def priorities(
    matrix: FloatArray, method: str = "vecteur propre"
) -> tuple[FloatArray, float, float, float]:
    """Priorités normalisées, λmax, indice CI et ratio de cohérence CR.

    λmax, CI et CR viennent toujours de la plus grande valeur propre : seule la façon de
    calculer les priorités change d'une méthode à l'autre."""
    if method not in PRIORITY_METHODS:
        raise ValueError(f"Méthode de calcul des priorités inconnue : {method}")
    m = np.asarray(matrix, dtype=float)
    n = m.shape[0]
    values, vectors = np.linalg.eig(m)
    k = int(np.argmax(values.real))
    if method == "vecteur propre":
        vector = np.abs(vectors[:, k].real)
    elif method == "moyenne des colonnes":
        vector = (m / m.sum(axis=0)).mean(axis=1)
    else:
        vector = np.prod(m, axis=1) ** (1.0 / n)
    vector = vector / vector.sum()
    lam = float(values[k].real)
    ci = (lam - n) / (n - 1) if n > 2 else 0.0
    ri = RANDOM_INDEX[n] if n < len(RANDOM_INDEX) else RANDOM_INDEX[-1]
    cr = ci / ri if ri > 0 else 0.0
    return vector, lam, max(ci, 0.0), max(cr, 0.0)


def ratio_matrix(column: FloatArray, direction: Direction, label: str = "") -> FloatArray:
    if np.any(column <= 0):
        where = f"le critère « {label} »" if label else "un critère"
        raise ValueError(
            f"AHP compare les performances par rapports, or {where} contient une valeur nulle "
            "ou négative : saisissez ses comparaisons par paires ou utilisez une autre méthode"
        )
    ratio = column[:, None] / column[None, :]
    return ratio if direction == Direction.MAX else ratio.T


@MethodRegistry.register
class AHP(MCDAMethod):
    name = "AHP"

    def validate_params(self) -> None:
        method = self.params.setdefault("priority_method", "vecteur propre")
        if method not in PRIORITY_METHODS:
            raise ValueError(f"Méthode de calcul des priorités inconnue : {method}")
        criteria = self.params.get("criteria_pairwise")
        if criteria is not None:
            check_pairwise(criteria)
        for item in self.params.get("alternatives_pairwise") or []:
            if item is not None:
                check_pairwise(item)

    def _compute(
        self, matrix: FloatArray, weights: FloatArray, directions: Sequence[Direction]
    ) -> tuple[FloatArray, dict[str, Any]]:
        n_alt, n_crit = matrix.shape
        steps: dict[str, Any] = {}
        criteria = self.params.get("criteria_pairwise")
        consistency = np.zeros(n_crit + 1)  # CR des critères puis de chaque critère
        if criteria is not None:
            if np.shape(criteria) != (n_crit, n_crit):
                raise ValueError("La matrice des critères doit être de taille n × n")
            weights, _lam, _ci, consistency[0] = priorities(
                criteria, self.params["priority_method"]
            )
        alt_matrices = list(self.params.get("alternatives_pairwise") or [None] * n_crit)
        if len(alt_matrices) != n_crit:
            raise ValueError("Il faut une matrice d'alternatives (ou None) par critère")
        local = np.zeros((n_alt, n_crit))
        for j in range(n_crit):
            pairwise = alt_matrices[j]
            if pairwise is None:
                labels = self.params.get("criterion_names") or []
                label = labels[j] if j < len(labels) else ""
                pairwise = ratio_matrix(matrix[:, j], directions[j], label)
            elif np.shape(pairwise) != (n_alt, n_alt):
                raise ValueError("Chaque matrice d'alternatives doit être de taille m × m")
            local[:, j], _lam, _ci, consistency[j + 1] = priorities(
                pairwise, self.params["priority_method"]
            )
        scores = local @ weights
        steps["poids des critères"] = weights
        steps["priorités locales"] = local
        steps["CR des critères"] = float(consistency[0])
        steps["CR des alternatives par critère"] = consistency[1:]
        steps["priorité globale"] = scores
        return scores, steps

    @staticmethod
    def inconsistent(result_steps: dict[str, Any]) -> bool:
        """Vrai si un CR dépasse 10 % (règle de Saaty) : à signaler à l'utilisateur."""
        alternatives = result_steps["CR des alternatives par critère"]
        worst = max(result_steps["CR des critères"], *alternatives)
        return bool(worst > CR_LIMIT)
