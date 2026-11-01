import pytest

from mcda_core.risk import Node, NodeKind, evaluate, optimal_policy, validate


def _launch_tree() -> Node:
    """Lancer (coût 20) : succès 0,6 → 100 ; échec 0,4 → −30. Ne pas lancer → 0.
    E[lancer] = 0,6·100 + 0,4·(−30) − 20 = 28 > 0."""
    root = Node("Lancer le produit ?", NodeKind.DECISION)
    market = root.add("Lancer", Node("Marché", NodeKind.CHANCE), cost=20)
    market.add("Succès", Node("Gain", NodeKind.TERMINAL, 100), probability=0.6)
    market.add("Échec", Node("Perte", NodeKind.TERMINAL, -30), probability=0.4)
    root.add("Ne pas lancer", Node("Rien", NodeKind.TERMINAL, 0))
    return root


def test_rollback_hand_computed():
    root = _launch_tree()
    assert evaluate(root) == pytest.approx(28)
    assert root.branches[0].child.value == pytest.approx(48)
    assert optimal_policy(root) == ["Lancer le produit ? → Lancer"]


def test_nested_decision_with_study():
    """Étude (coût 5) : favorable 0,5 → (lancer : 0,9·100 + 0,1·−30 − 20 = 67 | 0) ;
    défavorable 0,5 → (lancer : 0,2·100 + 0,8·−30 − 20 = −24 | 0 → ne pas lancer).
    E[étude] = 0,5·67 + 0,5·0 − 5 = 28,5 > 28 (sans étude)."""
    root = Node("Étude de marché ?", NodeKind.DECISION)
    root.add("Sans étude", _launch_tree())
    study = root.add("Faire l'étude", Node("Résultat", NodeKind.CHANCE), cost=5)
    for label, p, success in (("Favorable", 0.5, 0.9), ("Défavorable", 0.5, 0.2)):
        decide = study.add(label, Node(f"Lancer ({label}) ?", NodeKind.DECISION), probability=p)
        market = decide.add("Lancer", Node("Marché", NodeKind.CHANCE), cost=20)
        market.add("Succès", Node("Gain", NodeKind.TERMINAL, 100), probability=success)
        market.add("Échec", Node("Perte", NodeKind.TERMINAL, -30), probability=1 - success)
        decide.add("Ne pas lancer", Node("Rien", NodeKind.TERMINAL, 0))
    assert evaluate(root) == pytest.approx(28.5)
    assert optimal_policy(root) == [
        "Étude de marché ? → Faire l'étude",
        "Lancer (Favorable) ? → Lancer",
        "Lancer (Défavorable) ? → Ne pas lancer",
    ]


def test_validation_errors():
    root = Node("D", NodeKind.DECISION)
    chance = root.add("x", Node("C", NodeKind.CHANCE))
    chance.add("a", Node("t1", NodeKind.TERMINAL, 1), probability=0.5)
    chance.add("b", Node("t2", NodeKind.TERMINAL, 2), probability=0.3)
    root.add("y", Node("D2", NodeKind.DECISION))
    errors = validate(root)
    assert any("somme de 1" in e for e in errors)
    assert any("doit avoir des branches" in e for e in errors)
    with pytest.raises(ValueError):
        evaluate(root)
    with pytest.raises(ValueError):
        Node("t", NodeKind.TERMINAL).add("z", Node("u", NodeKind.TERMINAL))


def test_round_trip_dict():
    root = _launch_tree()
    copy = Node.from_dict(root.to_dict())
    assert evaluate(copy) == pytest.approx(28)
    assert copy.to_dict() == root.to_dict()
