import numpy as np
import pytest

from mcda_core.methods import ELECTRE2
from mcda_core.methods.electre import concordance_discordance, distill
from mcda_core.model import Direction

# Exemple calculé à la main : 3 critères à maximiser, poids 0,5 / 0,3 / 0,2.
X = np.array(
    [
        [10.0, 8.0, 6.0],  # a
        [8.0, 9.0, 5.0],  # b
        [6.0, 5.0, 9.0],  # c
        [5.0, 4.0, 4.0],  # d : dominée par a et b
    ]
)
W = np.array([0.5, 0.3, 0.2])
DIRS = [Direction.MAX] * 3


def test_hand_computed_concordance_and_discordance():
    c, d = concordance_discordance(X, W, DIRS)
    # a ≥ b sur g1 et g3 → 0,5 + 0,2 ; b ≥ a sur g2 seulement → 0,3
    assert c[0, 1] == pytest.approx(0.7)
    assert c[1, 0] == pytest.approx(0.3)
    # a contre c : pire écart sur g3 = (9 − 6) / étendue 5 = 0,6
    assert d[0, 2] == pytest.approx(0.6)
    # d est battue partout par a : concordance 0 et discordance maximale 1 (g1 : 5/5)
    assert c[3, 0] == pytest.approx(0.0)
    assert d[3, 0] == pytest.approx(1.0)


def test_hand_computed_ranking():
    result = ELECTRE2().solve(X, W, DIRS, ["a", "b", "c", "d"])
    # a, b, c S^F d (C = 1, D = 0) ; a S^f b (C = 0,7 ≥ c-, D = 1/5 = 0,2) ;
    # a–c et b–c bloqués par la discordance sur g3 (0,6 et 0,8 > 0,5)
    assert result.steps["surclassement fort (a,b)"][0, 3] == 1
    assert result.steps["surclassement faible (a,b)"][0, 1] == 1
    assert result.steps["surclassement fort (a,b)"][0, 1] == 0
    assert list(result.steps["préordre descendant"]) == [1, 2, 1, 3]
    assert list(result.steps["préordre ascendant"]) == [1, 2, 2, 3]
    assert list(result.steps["rang moyen"]) == [1, 2, 1.5, 3]
    assert result.order == ["a", "c", "b", "d"]


def test_distill_handles_cycles():
    cycle = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], dtype=bool)
    none = np.zeros((3, 3), dtype=bool)
    assert distill(cycle, cycle, descending=True) == [1, 1, 1]
    assert distill(none, none, descending=False) == [1, 1, 1]


@pytest.mark.parametrize(
    "params",
    [{"c_minus": 0.9}, {"c_plus": 1.2}, {"d_strict": 0.6}, {"d_loose": 1.5}],
)
def test_invalid_thresholds(params):
    with pytest.raises(ValueError):
        ELECTRE2(**params)
