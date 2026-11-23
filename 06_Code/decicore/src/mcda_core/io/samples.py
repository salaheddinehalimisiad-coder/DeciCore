"""Jeux de données intégrés (S4-4). Données d'exemple des maquettes, signalées comme fictives."""

from __future__ import annotations

from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind
from mcda_core.risk import Node, NodeKind

QUALITY_SCALE = {"Très faible": 1, "Faible": 2, "Moyen": 3, "Bon": 4, "Excellent": 5}


def supplier_example() -> Problem:
    """5 fournisseurs × 6 critères (données fictives, valeur D × Délai volontairement absente)."""
    problem = Problem(
        name="Sélection d'un fournisseur de pièces usinées",
        description=(
            "Choisir le fournisseur principal de pièces usinées pour la ligne d'assemblage, "
            "en tenant compte du coût, de la qualité, des délais, de la fiabilité, du service "
            "et de l'engagement RSE. Données d'exemple (fictives)."
        ),
        decision_maker="EOC Halimi Mohamed Salah Eddine",
    )
    descriptions = {
        "A": "Usinage CNC, région centre",
        "B": "Fonderie et usinage, export",
        "C": "Pièces de précision, ISO 9001",
        "D": "Sous-traitant à bas coût",
        "E": "Usinage, démarche RSE avancée",
    }
    for code, text in descriptions.items():
        problem.add_alternative(Alternative(code, f"Fournisseur {code}", text))
    criteria = [
        Criterion("C1", "Prix unitaire", Direction.MIN, 0.25, "DA/pièce"),
        Criterion("C2", "Qualité", Direction.MAX, 0.20, "note /10"),
        Criterion("C3", "Délai de livraison", Direction.MIN, 0.15, "jours"),
        Criterion("C4", "Fiabilité", Direction.MAX, 0.15, "%"),
        Criterion("C5", "Service après-vente", Direction.MAX, 0.10, "1–5", dict(QUALITY_SCALE)),
        Criterion("C6", "Engagement RSE", Direction.MAX, 0.15, "1–5", dict(QUALITY_SCALE)),
    ]
    for criterion in criteria:
        problem.add_criterion(criterion)
    rows: dict[str, list[float | str | None]] = {
        "A": [4200, 8.5, 12, 96, "Bon", "Moyen"],
        "B": [3800, 7.2, 18, 91, "Moyen", "Bon"],
        "C": [4500, 9.1, 10, 98, "Excellent", "Moyen"],
        "D": [3600, 6.8, None, 88, "Moyen", "Faible"],
        "E": [4000, 8.0, 14, 94, "Bon", "Excellent"],
    }
    for code, values in rows.items():
        for criterion, value in zip(criteria, values, strict=True):
            problem.set_value(code, criterion.id, value)
    return problem


LEVEL_SCALE = {"Entrée de gamme": 1, "Milieu de gamme": 2, "Haut de gamme": 3, "Station": 4}
RISK_SCALE = {"Faible": 1, "Modéré": 2, "Élevé": 3, "Très élevé": 4}


def _fill(problem: Problem, criteria: list[Criterion], rows: dict[str, list[float | str]]) -> None:
    for criterion in criteria:
        problem.add_criterion(criterion)
    for code, values in rows.items():
        for criterion, value in zip(criteria, values, strict=True):
            problem.set_value(code, criterion.id, value)


def laptop_example() -> Problem:
    """Jeu B du sujet : choix d'un ordinateur portable (caractéristiques indicatives)."""
    problem = Problem(
        name="Choix d'un ordinateur portable",
        description=(
            "Choisir un portable pour le développement et les TP : prix, processeur, mémoire, "
            "stockage, autonomie et poids. Caractéristiques indicatives (modèles anonymisés)."
        ),
        decision_maker="EOC Halimi Mohamed Salah Eddine",
    )
    names = {
        "P1": ("Portable 1", "Ultraportable 14 pouces"),
        "P2": ("Portable 2", "Polyvalent 15 pouces"),
        "P3": ("Portable 3", "Station mobile 16 pouces"),
        "P4": ("Portable 4", "Entrée de gamme 15 pouces"),
        "P5": ("Portable 5", "Joueur 16 pouces"),
    }
    for code, (name, text) in names.items():
        problem.add_alternative(Alternative(code, name, text))
    criteria = [
        Criterion("PRIX", "Prix", Direction.MIN, 0.25, "DA"),
        Criterion("CPU", "Processeur", Direction.MAX, 0.20, "gamme", dict(LEVEL_SCALE)),
        Criterion("RAM", "Mémoire vive", Direction.MAX, 0.15, "Go"),
        Criterion("SSD", "Stockage", Direction.MAX, 0.10, "Go"),
        Criterion("AUTO", "Autonomie", Direction.MAX, 0.15, "h"),
        Criterion("POIDS", "Poids", Direction.MIN, 0.15, "kg"),
    ]
    rows: dict[str, list[float | str]] = {
        "P1": [165000, "Milieu de gamme", 16, 512, 12, 1.3],
        "P2": [120000, "Milieu de gamme", 16, 512, 8, 1.8],
        "P3": [260000, "Station", 32, 1024, 6, 2.3],
        "P4": [75000, "Entrée de gamme", 8, 256, 7, 1.9],
        "P5": [210000, "Haut de gamme", 32, 1024, 5, 2.5],
    }
    _fill(problem, criteria, rows)
    return problem


def project_example() -> Problem:
    """Jeu C du sujet : choix d'un projet (coût, rentabilité, risque, délai, emplois)."""
    problem = Problem(
        name="Choix d'un projet d'investissement",
        description=(
            "Sélectionner un projet parmi cinq propositions selon le coût, la rentabilité, "
            "le risque, le délai de réalisation et le nombre d'emplois créés. Données fictives."
        ),
        decision_maker="EOC Halimi Mohamed Salah Eddine",
    )
    names = {
        "PR1": ("Unité de recyclage", "Valorisation des déchets plastiques"),
        "PR2": ("Centrale solaire", "Photovoltaïque 5 MW"),
        "PR3": ("Plateforme logistique", "Entrepôt régional"),
        "PR4": ("Atelier numérique", "Maintenance de matériel informatique"),
        "PR5": ("Ferme aquacole", "Élevage en bassins à terre"),
    }
    for code, (name, text) in names.items():
        problem.add_alternative(Alternative(code, name, text))
    criteria = [
        Criterion("COUT", "Coût", Direction.MIN, 0.25, "M DA"),
        Criterion("RENT", "Rentabilité", Direction.MAX, 0.30, "% / an"),
        Criterion("RISQ", "Risque", Direction.MIN, 0.20, "niveau", dict(RISK_SCALE)),
        Criterion("DELAI", "Délai", Direction.MIN, 0.10, "mois"),
        Criterion("EMPL", "Emplois créés", Direction.MAX, 0.15, "postes"),
    ]
    rows: dict[str, list[float | str]] = {
        "PR1": [120, 14, "Modéré", 18, 45],
        "PR2": [450, 11, "Faible", 24, 20],
        "PR3": [300, 16, "Élevé", 15, 80],
        "PR4": [60, 9, "Faible", 8, 15],
        "PR5": [200, 13, "Élevé", 20, 55],
    }
    _fill(problem, criteria, rows)
    return problem


def launch_risk_example() -> Problem:
    """Décision dans le risque : colonnes = états de la nature, poids = probabilités.

    Gains en millions de DA ; chaque critère d'incertitude désigne une action différente.
    """
    problem = Problem(
        name="Lancement d'une gamme de produits",
        description=(
            "Trois stratégies de lancement face à une demande incertaine. Gains nets en M DA ; "
            "les poids des colonnes sont les probabilités des états (exemple pédagogique)."
        ),
        decision_maker="EOC Halimi Mohamed Salah Eddine",
        kind=ProblemKind.RISK,
    )
    for code, name, text in (
        ("A", "Lancement progressif", "Une région puis extension"),
        ("B", "Lancement national", "Investissement massif"),
        ("C", "Sous-traitance", "Marge faible mais garantie"),
    ):
        problem.add_alternative(Alternative(code, name, text))
    states = [
        Criterion("S1", "Demande forte", Direction.MAX, 0.5, "M DA"),
        Criterion("S2", "Demande moyenne", Direction.MAX, 0.3, "M DA"),
        Criterion("S3", "Demande faible", Direction.MAX, 0.2, "M DA"),
    ]
    _fill(problem, states, {"A": [50, 30, 10], "B": [80, 20, -10], "C": [40, 40, 40]})
    return problem


def launch_tree_example() -> Node:
    """Arbre : faut-il commander une étude de marché avant de lancer ? (valeur 28,5 M DA)."""
    root = Node("Étude de marché ?", NodeKind.DECISION)
    direct = root.add("Sans étude", Node("Lancer le produit ?", NodeKind.DECISION))
    market = direct.add("Lancer", Node("Marché", NodeKind.CHANCE), cost=20)
    market.add("Succès", Node("Gain", NodeKind.TERMINAL, 100), probability=0.6)
    market.add("Échec", Node("Perte", NodeKind.TERMINAL, -30), probability=0.4)
    direct.add("Ne pas lancer", Node("Rien", NodeKind.TERMINAL, 0))
    study = root.add("Faire l'étude", Node("Résultat de l'étude", NodeKind.CHANCE), cost=5)
    for label, p, success in (("Favorable", 0.5, 0.9), ("Défavorable", 0.5, 0.2)):
        decide = study.add(label, Node(f"Lancer ({label}) ?", NodeKind.DECISION), probability=p)
        market = decide.add("Lancer", Node("Marché", NodeKind.CHANCE), cost=20)
        market.add("Succès", Node("Gain", NodeKind.TERMINAL, 100), probability=success)
        market.add(
            "Échec", Node("Perte", NodeKind.TERMINAL, -30), probability=round(1 - success, 10)
        )
        decide.add("Ne pas lancer", Node("Rien", NodeKind.TERMINAL, 0))
    return root
