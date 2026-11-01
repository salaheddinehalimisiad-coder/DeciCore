"""Réglages d'un problème : aller-retour JSON sans perte."""

import json

import numpy as np
import pytest

from mcda_core.io.settings import SETTINGS_VERSION, ProblemSettings
from mcda_core.methods.electre import DEFAULTS as ELECTRE_DEFAULTS
from mcda_core.risk import Node, NodeKind


def _tree() -> Node:
    root = Node("Lancer ?", NodeKind.DECISION)
    chance = Node("Marché", NodeKind.CHANCE)
    chance.add("fort", Node("gain", NodeKind.TERMINAL, 100.0), 0.6)
    chance.add("faible", Node("perte", NodeKind.TERMINAL, -30.0), 0.4)
    root.add("oui", chance, None, 10.0)
    root.add("non", Node("rien", NodeKind.TERMINAL, 0.0))
    return root


def test_defaults_match_a_new_problem():
    settings = ProblemSettings()
    assert settings.normalization == "min-max"
    assert settings.electre == ELECTRE_DEFAULTS
    assert settings.electre is not ELECTRE_DEFAULTS  # copie : modifier l'une ne touche pas l'autre
    assert settings.ahp_criteria is None and settings.tree is None


def test_round_trip_keeps_everything():
    original = ProblemSettings(
        normalization="vectorielle",
        electre={**ELECTRE_DEFAULTS, "c_plus": 0.9},
        ahp_method="moyenne géométrique",
        ahp_criteria=np.array([[1, 3], [1 / 3, 1]]),
        ahp_alternatives=[np.array([[1, 5], [0.2, 1]]), None],
        alpha=0.7,
        gains=False,
        tree=_tree(),
        dataset_key="car",
    )
    copy = ProblemSettings.from_json(original.to_json())
    assert copy.normalization == "vectorielle" and copy.electre["c_plus"] == 0.9
    assert copy.ahp_method == "moyenne géométrique"
    np.testing.assert_allclose(copy.ahp_criteria, original.ahp_criteria)
    np.testing.assert_allclose(copy.ahp_alternatives[0], [[1, 5], [0.2, 1]])
    assert copy.ahp_alternatives[1] is None
    assert (copy.alpha, copy.gains, copy.dataset_key) == (0.7, False, "car")
    assert copy.tree.to_dict() == original.tree.to_dict()


def test_json_is_versioned_and_readable():
    data = json.loads(ProblemSettings(alpha=0.3).to_json())
    assert data["version"] == SETTINGS_VERSION and data["alpha"] == 0.3


def test_missing_keys_take_default_values():
    copy = ProblemSettings.from_json(json.dumps({"version": SETTINGS_VERSION, "alpha": 0.2}))
    assert copy.alpha == 0.2 and copy.normalization == "min-max"
    assert copy.electre == ELECTRE_DEFAULTS


def test_newer_version_is_refused():
    with pytest.raises(ValueError, match="version"):
        ProblemSettings.from_json(json.dumps({"version": SETTINGS_VERSION + 1}))
