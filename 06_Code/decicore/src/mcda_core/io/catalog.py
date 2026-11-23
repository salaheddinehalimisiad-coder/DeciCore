"""Catalogue des jeux de données (S0-3 jeux publiés, S0-4 offres réelles, jeux pédagogiques).

Chaque jeu indique sa provenance. Les jeux publiés reprennent les données de la source et, quand
elle les donne, les résultats publiés : ils servent de tests de validation. Les offres réelles
portent la date du relevé ; leurs poids ne viennent d'aucune source, ce sont des propositions
que le décideur ajuste.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

import numpy as np

from mcda_core.io import datasets_cdc, samples
from mcda_core.methods.ahp import priorities
from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind
from mcda_core.risk import Node, NodeKind

MAX, MIN = Direction.MAX, Direction.MIN
DECIDEUR = "EOC Halimi Mohamed Salah Eddine"


class Category(StrEnum):
    PUBLISHED = "Jeux publiés"
    REAL = "Offres réelles"
    TEACHING = "Exemples pédagogiques"


@dataclass(frozen=True)
class Dataset:
    key: str
    title: str
    category: Category
    kind: ProblemKind
    source: str
    build: Callable[[], Problem]
    url: str = ""
    consulted: str = ""  # date du relevé ou de la consultation (jj/mm/aaaa)
    published_result: str = ""
    note: str = ""
    tree: Callable[[], Node] | None = None
    ahp_criteria: Callable[[], np.ndarray] | None = None
    ahp_alternatives: Callable[[], list[np.ndarray | None]] | None = None
    ahp_method: str = "vecteur propre"  # calcul des priorités AHP utilisé par la source
    tags: tuple[str, ...] = field(default_factory=tuple)

    def problem(self) -> Problem:
        """Le problème, avec la provenance ajoutée à sa description (reprise dans le rapport)."""
        p = self.build()
        lines = [p.description.strip(), "", f"Source : {self.source}."]
        if self.url:
            lines.append(f"Lien : {self.url}")
        if self.consulted:
            lines.append(f"Consulté le {self.consulted}.")
        if self.published_result:
            lines.append(f"Résultat publié : {self.published_result}")
        if self.note:
            lines.append(f"Remarque : {self.note}")
        p.description = "\n".join(line for line in lines if line is not None).strip()
        p.decision_maker = p.decision_maker or DECIDEUR
        return p


def _problem(name: str, description: str, kind: ProblemKind = ProblemKind.MULTICRITERIA) -> Problem:
    return Problem(name=name, description=description, decision_maker=DECIDEUR, kind=kind)


def _fill(
    p: Problem,
    alternatives: list[tuple[str, str]],
    criteria: list[Criterion],
    rows: list[list[Any]],
) -> Problem:
    for code, name in alternatives:
        p.add_alternative(Alternative(code, name))
    total = sum(c.weight for c in criteria)
    for criterion in criteria:
        criterion.weight = criterion.weight / total  # poids publiés ramenés à une somme de 1
        p.add_criterion(criterion)
    for (code, _name), values in zip(alternatives, rows, strict=True):
        for criterion, value in zip(criteria, values, strict=True):
            p.set_value(code, criterion.id, value)
    return p


# ======================================================================= jeux publiés
def fighter_aircraft() -> Problem:
    p = _problem(
        "Choix d'un avion de chasse (Hwang et Yoon)",
        "Exemple de référence de la méthode TOPSIS : quatre avions évalués sur six attributs, "
        "dont deux qualitatifs déjà convertis en notes par la source.",
    )
    criteria = [
        Criterion("X1", "Vitesse maximale", MAX, 0.2, "Mach"),
        Criterion("X2", "Rayon d'action", MAX, 0.1, "NM"),
        Criterion("X3", "Charge utile maximale", MAX, 0.1, "lb"),
        Criterion("X4", "Coût d'acquisition", MIN, 0.1, "M$"),
        Criterion("X5", "Fiabilité", MAX, 0.2, "note"),
        Criterion("X6", "Manœuvrabilité", MAX, 0.3, "note"),
    ]
    rows = [
        [2.0, 1500, 20000, 5.5, 5, 9],
        [2.5, 2700, 18000, 6.5, 3, 5],
        [1.8, 2000, 21000, 4.5, 7, 7],
        [2.2, 1800, 20000, 5.0, 5, 5],
    ]
    return _fill(p, [(f"A{i}", f"Avion A{i}") for i in range(1, 5)], criteria, rows)


def power_plant() -> Problem:
    p = _problem(
        "Implantation d'une centrale hydroélectrique (Mareschal)",
        "Six projets nationaux pour une nouvelle centrale ; six critères, chacun avec sa fonction "
        "de préférence PROMETHEE (U, V, linéaire, à paliers, usuelle, gaussienne). Poids égaux.",
    )
    criteria = [
        Criterion("F1", "Main-d'œuvre", MIN, 1, "personnes", None, 2, q=10),
        Criterion("F2", "Puissance", MAX, 1, "10 MW", None, 3, p=30),
        Criterion("F3", "Coût de construction", MIN, 1, "10⁶ €", None, 5, q=50, p=500),
        Criterion("F4", "Coût d'exploitation", MIN, 1, "10⁶ €", None, 4, q=1, p=6),
        Criterion("F5", "Villages à évacuer", MIN, 1, "nombre", None, 1),
        Criterion("F6", "Niveau de sûreté", MAX, 1, "note", None, 6, s=5),
    ]
    sites = [("ITA", "Italie"), ("BEL", "Belgique"), ("ALL", "Allemagne"), ("SUE", "Suède"),
             ("AUT", "Autriche"), ("FRA", "France")]  # fmt: skip
    rows = [
        [80, 90, 600, 5.4, 8, 5],
        [65, 58, 200, 9.7, 1, 1],
        [83, 60, 400, 7.2, 4, 7],
        [40, 80, 1000, 7.5, 7, 10],
        [52, 72, 600, 2.0, 3, 8],
        [94, 96, 700, 3.6, 5, 6],
    ]
    return _fill(p, sites, criteria, rows)


def hypermarkets() -> Problem:
    p = _problem(
        "Implantation d'hypermarchés en Belgique (Mareschal)",
        "Douze emplacements dans quatre villes, cinq critères avec fonctions de préférence "
        "PROMETHEE et poids inégaux (3 ; 1 ; 1 ; 1 ; 2,5).",
    )
    criteria = [
        Criterion("F1", "Coût de construction", MIN, 3, "M€", None, 5, q=0.5, p=3.2),
        Criterion("F2", "Population", MAX, 1, "milliers", None, 6, s=75),
        Criterion("F3", "Parking", MAX, 1, "places", None, 6, s=225),
        Criterion("F4", "Réseau routier", MAX, 1, "note", None, 4, q=1, p=2),
        Criterion("F5", "Concurrents", MIN, 2.5, "nombre", None, 3, p=3),
    ]
    sites = [("ANT1", "Anvers 1"), ("ANT2", "Anvers 2"), ("BRG1", "Bruges 1"),
             ("BRG2", "Bruges 2"), ("BRG3", "Bruges 3"), ("BXL1", "Bruxelles 1"),
             ("BXL2", "Bruxelles 2"), ("BXL3", "Bruxelles 3"), ("BXL4", "Bruxelles 4"),
             ("NAM1", "Namur 1"), ("NAM2", "Namur 2"), ("NAM3", "Namur 3")]  # fmt: skip
    rows = [
        [21.0, 425, 500, 2, 1], [21.3, 475, 522, 2, 0], [8.2, 120, 860, 5, 2],
        [6.6, 45, 722, 3, 1], [4.9, 52, 1050, 4, 3], [21.3, 755, 850, 3, 5],
        [17.9, 625, 200, 2, 5], [17.3, 524, 780, 2, 5], [14.2, 540, 690, 4, 6],
        [10.4, 80, 675, 4, 3], [12.9, 310, 786, 5, 2], [9.6, 275, 1020, 2, 3],
    ]  # fmt: skip
    return _fill(p, sites, criteria, rows)


def advertising() -> Problem:
    p = _problem(
        "Choix d'un support publicitaire (Mareschal)",
        "Un fabricant de vélos compare six supports publicitaires (presse, affichage, mailing, "
        "télévision) sur cinq critères, à poids égaux.",
    )
    criteria = [
        Criterion("F1", "Coût", MIN, 1, "k$", None, 5, q=5, p=50),
        Criterion("F2", "Audience cible", MAX, 1, "×10 000 pers.", None, 3, p=300),
        Criterion("F3", "Durée", MAX, 1, "jours", None, 2, q=10),
        Criterion("F4", "Efficacité", MAX, 1, "note", None, 6, s=30),
        Criterion("F5", "Personnel", MIN, 1, "ETP", None, 1),
    ]
    supports = [("NEWS", "Journal News"), ("HER", "Journal Herald"), ("BOARD", "Affichage"),
                ("MAIL", "Mailing"), ("CMM", "TV CMM"), ("NCB", "TV NCB")]  # fmt: skip
    rows = [
        [60, 900, 22, 51, 8], [30, 520, 31, 13, 1], [40, 650, 20, 58, 2],
        [92, 750, 60, 36, 3], [52, 780, 58, 90, 1], [80, 920, 4, 75, 6],
    ]  # fmt: skip
    return _fill(p, supports, criteria, rows)


CAR_CRITERIA = np.array([[1, 1 / 2, 3], [2, 1, 4], [1 / 3, 1 / 4, 1]])
CAR_STYLE = np.array([[1, 1 / 4, 4, 1 / 6], [4, 1, 4, 1 / 4], [1 / 4, 1 / 4, 1, 1 / 5],
                      [6, 4, 5, 1]])  # fmt: skip
CAR_RELIABILITY = np.array([[1, 2, 5, 1], [1 / 2, 1, 3, 2], [1 / 5, 1 / 3, 1, 1 / 4],
                            [1, 1 / 2, 4, 1]])  # fmt: skip


CAR_METHOD = "moyenne des colonnes"  # méthode de la source ; le vecteur propre diffère de 0,02


def car_ahp() -> Problem:
    p = _problem(
        "Choix d'une voiture par AHP",
        "Exemple classique d'enseignement de l'AHP : style, fiabilité et consommation. Les "
        "colonnes Style et Fiabilité contiennent les priorités locales issues des matrices de "
        "comparaison par paires (onglet Pondération pour celle des critères) ; la consommation "
        "est en miles par gallon.",
    )
    style, *_ = priorities(CAR_STYLE, CAR_METHOD)
    reliability, *_ = priorities(CAR_RELIABILITY, CAR_METHOD)
    weights, *_ = priorities(CAR_CRITERIA, CAR_METHOD)
    criteria = [
        Criterion("STYLE", "Style", MAX, float(weights[0]), "priorité"),
        Criterion("FIAB", "Fiabilité", MAX, float(weights[1]), "priorité"),
        Criterion("CONSO", "Consommation", MAX, float(weights[2]), "mpg"),
    ]
    mpg = [34, 27, 24, 28]
    rows = [[round(float(style[i]), 4), round(float(reliability[i]), 4), mpg[i]] for i in range(4)]
    cars = [("CIVIC", "Civic"), ("SATURN", "Saturn"), ("ESCORT", "Escort"), ("MIATA", "Miata")]
    return _fill(p, cars, criteria, rows)


def pdc_condominium() -> Problem:
    p = _problem(
        "Projet immobilier PDC (Anderson, Sweeney et Williams)",
        "Pittsburgh Development Corporation choisit la taille d'un ensemble de logements face à "
        "une demande forte ou faible. Gains en millions de dollars ; poids = probabilités.",
        ProblemKind.RISK,
    )
    states = [
        Criterion("S1", "Demande forte", MAX, 0.8, "M$"),
        Criterion("S2", "Demande faible", MAX, 0.2, "M$"),
    ]
    options = [("D1", "Petit ensemble (30 lots)"), ("D2", "Ensemble moyen (60 lots)"),
               ("D3", "Grand ensemble (90 lots)")]  # fmt: skip
    return _fill(p, options, states, [[8, 7], [14, 5], [20, -9]])


def goferbroke() -> Problem:
    p = _problem(
        "Forage pétrolier Goferbroke (Hillier et Lieberman)",
        "La société Goferbroke peut forer (coût 100 k$, recette 800 k$ s'il y a du pétrole) ou "
        "vendre le terrain 90 k$. Gains nets en k$ ; poids = probabilités a priori. Une étude "
        "sismique (30 k$) est modélisée dans l'onglet Arbre.",
        ProblemKind.RISK,
    )
    states = [
        Criterion("OIL", "Pétrole", MAX, 0.25, "k$"),
        Criterion("DRY", "Sec", MAX, 0.75, "k$"),
    ]
    return _fill(p, [("DRILL", "Forer"), ("SELL", "Vendre le terrain")], states,
                 [[700, -100], [90, 90]])  # fmt: skip


def goferbroke_tree() -> Node:
    """Étude sismique à 30 k$ : P(favorable) = 0,3 ; P(pétrole | favorable) = 0,5 ;
    P(pétrole | défavorable) = 1/7. Valeur publiée de l'arbre : 123 k$."""

    def drill_or_sell(name: str, p_oil: float) -> Node:
        node = Node(name, NodeKind.DECISION)
        well = node.add("Forer", Node("Pétrole ?", NodeKind.CHANCE), cost=100)
        well.add("Pétrole", Node("Recette", NodeKind.TERMINAL, 800), probability=p_oil)
        well.add("Sec", Node("Rien", NodeKind.TERMINAL, 0), probability=1 - p_oil)
        node.add("Vendre", Node("Vente", NodeKind.TERMINAL, 90))
        return node

    root = Node("Étude sismique ?", NodeKind.DECISION)
    root.add("Sans étude", drill_or_sell("Forer ou vendre ?", 0.25))
    survey = root.add("Faire l'étude", Node("Résultat du sondage", NodeKind.CHANCE), cost=30)
    survey.add("Favorable", drill_or_sell("Forer ou vendre (favorable) ?", 0.5), probability=0.3)
    survey.add("Défavorable", drill_or_sell("Forer ou vendre (défavorable) ?", 1 / 7),
               probability=0.7)  # fmt: skip
    return root


# ======================================================================= offres réelles
def idoom_fibre() -> Problem:
    p = _problem(
        "Abonnement internet fibre Idoom (Algérie Télécom)",
        "Grille Idoom Fibre résidentielle en vigueur : débit et prix mensuel. Le choix dépend du "
        "poids que le décideur donne au prix face au débit (poids proposés : 50 / 50).",
    )
    criteria = [
        Criterion("DEBIT", "Débit", MAX, 0.5, "Mbps"),
        Criterion("PRIX", "Prix mensuel", MIN, 0.5, "DA"),
    ]
    offers = [(60, 2200), (120, 2400), (240, 2600), (480, 2800), (600, 3000), (1000, 3600),
              (1500, 4200)]  # fmt: skip
    names = [(f"F{d}", f"Idoom Fibre {_speed(d)}") for d, _ in offers]
    return _fill(p, names, criteria, [[d, price] for d, price in offers])


def _speed(mbps: int) -> str:
    if mbps < 1000:
        return f"{mbps} Mbps"
    return f"{mbps / 1000:g} Gbps".replace(".", ",")


def smartphones_dz() -> Problem:
    p = _problem(
        "Achat d'un smartphone en Algérie (prix relevés)",
        "Huit smartphones disponibles en Algérie, prix en DZD relevés sur un comparateur et "
        "caractéristiques constructeur. Poids proposés, à ajuster par le décideur.",
    )
    criteria = [
        Criterion("PRIX", "Prix", MIN, 0.30, "DZD"),
        Criterion("RAM", "Mémoire vive", MAX, 0.10, "Go"),
        Criterion("STOCK", "Stockage", MAX, 0.10, "Go"),
        Criterion("BATT", "Batterie", MAX, 0.20, "mAh"),
        Criterion("PHOTO", "Capteur principal", MAX, 0.10, "Mpx"),
        Criterion("GRAV", "Finesse de gravure du processeur", MIN, 0.20, "nm"),
    ]
    phones = [("S25", "Samsung Galaxy S25 12/256"), ("A56", "Samsung Galaxy A56 8/256"),
              ("A36", "Samsung Galaxy A36 8/256"), ("A16", "Samsung Galaxy A16 8/256"),
              ("IP16", "Apple iPhone 16 8/128"), ("IP15", "Apple iPhone 15 6/128"),
              ("X15", "Xiaomi 15 12/512"), ("RN14", "Redmi Note 14 5G 8/256")]  # fmt: skip
    rows = [
        [139000, 12, 256, 4000, 50, 3], [83000, 8, 256, 5000, 50, 4],
        [69000, 8, 256, 5000, 50, 4], [43000, 8, 256, 5000, 50, 6],
        [186000, 8, 128, 3561, 48, 3], [161000, 6, 128, 3349, 48, 4],
        [148000, 12, 512, 5400, 50, 3], [45000, 8, 256, 5110, 108, 6],
    ]  # fmt: skip
    return _fill(p, phones, criteria, rows)


# ======================================================================= catalogue
CATALOG: tuple[Dataset, ...] = (
    Dataset(
        "aircraft", "Avions de chasse · TOPSIS", Category.PUBLISHED, ProblemKind.MULTICRITERIA,
        "Hwang C.L. et Yoon K., Multiple Attribute Decision Making: Methods and Applications, "
        "Springer, 1981 (exemple numérique repris dans le support de cours IE102, Bilkent)",
        fighter_aircraft,
        url="https://courses.ie.bilkent.edu.tr/ie102/wp-content/uploads/sites/13/2023/04/TOPSIS.pdf",
        consulted="30/10/2026",
        published_result="proximités TOPSIS A1 = 0,643 ; A3 = 0,613 ; A4 = 0,312 ; A2 = 0,268 "
        "(classement A1, A3, A4, A2).",
        note="la source note les attributs X1 à X6 ; les intitulés sont ceux de l'exemple.",
        tags=("TOPSIS",),
    ),
    Dataset(
        "plant", "Centrale hydroélectrique · PROMETHEE", Category.PUBLISHED,
        ProblemKind.MULTICRITERIA,
        "Mareschal B., Exercises with Visual PROMETHEE (ULB, 2016), exercice 1",
        power_plant,
        url="https://bertrand.mareschal.web.ulb.be/assets/exercises-vp-2016.pdf",
        consulted="30/10/2026",
        published_result="avec un poids de 50 % sur la puissance (10 % ailleurs), la France "
        "passe en tête ; avec 55 % sur les villages (9 % ailleurs), c'est la Belgique.",
        tags=("PROMETHEE", "6 fonctions de préférence"),
    ),
    Dataset(
        "hyper", "Hypermarchés (12 sites) · PROMETHEE", Category.PUBLISHED,
        ProblemKind.MULTICRITERIA,
        "Mareschal B., Exercises with Visual PROMETHEE (ULB, 2016), exercice 2",
        hypermarkets,
        url="https://bertrand.mareschal.web.ulb.be/assets/exercises-vp-2016.pdf",
        consulted="30/10/2026",
        published_result="PROMETHEE II classe d'abord les trois sites de Bruges, puis ceux de "
        "Namur, enfin ceux d'Anvers et de Bruxelles.",
        tags=("PROMETHEE",),
    ),
    Dataset(
        "advert", "Supports publicitaires · PROMETHEE", Category.PUBLISHED,
        ProblemKind.MULTICRITERIA,
        "Mareschal B., Exercises with Visual PROMETHEE (ULB, 2016), exercice 3",
        advertising,
        url="https://bertrand.mareschal.web.ulb.be/assets/exercises-vp-2016.pdf",
        consulted="30/10/2026",
        published_result="avec les poids égaux, la chaîne TV CMM apparaît clairement comme le "
        "meilleur choix.",
        tags=("PROMETHEE",),
    ),
    Dataset(
        "car", "Choix d'une voiture · AHP", Category.PUBLISHED, ProblemKind.MULTICRITERIA,
        "Exemple d'enseignement de l'AHP (Saaty) « Selecting a new car », support de cours "
        "« Analytic Hierarchy Process »",
        car_ahp,
        url="https://www.slideshare.net/ujjmishra1/analytic-hierarchy-process",
        consulted="30/10/2026",
        published_result="poids style 0,32 ; fiabilité 0,56 ; consommation 0,12 ; priorités "
        "style (0,13 ; 0,24 ; 0,07 ; 0,56), fiabilité (0,38 ; 0,29 ; 0,07 ; 0,26) ; Miata "
        "première, puis Civic, Saturn et Escort.",
        note="la source calcule les priorités par la moyenne des colonnes normalisées ; le "
        "vecteur propre exact (réglable dans Paramètres) donne un style de Civic à 0,12 au lieu "
        "de 0,13, sans changer le classement.",
        ahp_criteria=CAR_CRITERIA.copy,
        ahp_method=CAR_METHOD,
        ahp_alternatives=lambda: [CAR_STYLE.copy(), CAR_RELIABILITY.copy(), None],
        tags=("AHP",),
    ),
    Dataset(
        "pdc", "Projet immobilier PDC · risque", Category.PUBLISHED, ProblemKind.RISK,
        "Anderson D.R., Sweeney D.J., Williams T.A. et al., An Introduction to Management "
        "Science, chap. « Decision Analysis » (cas Pittsburgh Development Corporation)",
        pdc_condominium,
        url="https://faculty.kfupm.edu.sa/cem/alkhalil/PDF_CEM_516/03%20Decision%20Analysis.pdf",
        consulted="30/10/2026",
        published_result="maximax : grand ensemble ; maximin : petit ensemble ; minimax "
        "regret : ensemble moyen ; espérances 7,8 / 12,2 / 14,2 M$ (grand ensemble) ; VEIP = "
        "17,4 − 14,2 = 3,2 M$.",
        tags=("incertitude", "risque"),
    ),
    Dataset(
        "goferbroke", "Forage Goferbroke · risque et arbre", Category.PUBLISHED, ProblemKind.RISK,
        "Hillier F.S. et Lieberman G.J., Introduction to Operations Research, chap. « Decision "
        "Analysis » (cas Goferbroke Co.)",
        goferbroke,
        url="https://highered.mheducation.com/sites/dl/free/0073523453/1039643/Ch16_supplement.pdf",
        consulted="30/10/2026",
        published_result="maximin : vendre ; maximax : forer ; espérance : forer (100 k$) ; "
        "VEIP = 242,5 − 100 = 142,5 k$ ; avec l'étude sismique : forer si favorable, vendre "
        "sinon, valeur 123 k$.",
        tree=goferbroke_tree,
        tags=("incertitude", "risque", "arbre"),
    ),
    Dataset(
        "idoom", "Fibre Idoom (Algérie Télécom)", Category.REAL, ProblemKind.MULTICRITERIA,
        "Algérie Télécom, offres Idoom Fibre (site officiel) ; grille complète annoncée par "
        "l'APS le 3 août 2025, reprise par Ntic-dz le 4 août 2025",
        idoom_fibre,
        url="https://www.ntic-dz.com/idoom-fibre-de-nouvelles-offres-allant-jusqua-15-gbps/",
        consulted="30/10/2026",
        note="tarifs publics à la date du relevé ; vérifier la grille en vigueur avant usage.",
        tags=("offre réelle", "Algérie"),
    ),
    Dataset(
        "phones", "Smartphones en Algérie (prix DZD)", Category.REAL, ProblemKind.MULTICRITERIA,
        "Mobolist, liste des prix des smartphones en Algérie (DZD) et fiches techniques",
        smartphones_dz,
        url="https://www.mobolist.net/de/prices-list/algeria",
        consulted="30/10/2026",
        note="prix indicatifs relevés sur un comparateur, variables selon le revendeur.",
        tags=("offre réelle", "Algérie"),
    ),
    Dataset(
        "menon", "A1 · Fournisseurs durables (Menon et Ravi) · TOPSIS", Category.PUBLISHED,
        ProblemKind.MULTICRITERIA,
        "Menon R.R. et Ravi V., Using AHP-TOPSIS methodologies in the selection of sustainable "
        "suppliers in an electronics supply chain, Cleaner Materials 5 (2022) 100130",
        datasets_cdc.menon_ravi_suppliers,
        url="https://doi.org/10.1016/j.clema.2022.100130",
        consulted="22/11/2026",
        published_result="proximités TOPSIS S1 = 0,7217 ; S2 = 0,2518 ; S3 = 0,5548 ; "
        "S4 = 0,3635 ; S5 = 0,8534 ; S6 = 0,4909 (classement S5, S1, S3, S6, S4, S2).",
        note="poids AHP du tableau 7 ; celui d'ECD (0,0091) est déduit du tableau 10.",
        tags=("jeu A1 du sujet", "TOPSIS", "fournisseurs"),
    ),
    Dataset(
        "bearings", "A2 · Roulements SKF 6205-2RSH (8 offres)", Category.REAL,
        ProblemKind.MULTICRITERIA,
        "fiches produit de huit distributeurs en ligne (prix HT, délai, stock, avis, retours, "
        "franco, conformité) relevées le 22/11/2026",
        datasets_cdc.skf_bearing_offers,
        url=datasets_cdc.BEARING_SOURCES[0],
        consulted="22/11/2026",
        note="autres sources : " + " ; ".join(datasets_cdc.BEARING_SOURCES[1:]),
        tags=("jeu A2 du sujet", "offre réelle", "qualitatif", "RSE"),
    ),
    Dataset(
        "laptops", "B · Portables (fiches constructeurs)", Category.REAL,
        ProblemKind.MULTICRITERIA,
        "fiches techniques et boutiques officielles Apple, HP, Samsung et Lenovo (PSREF), "
        "relevées le 22/11/2026",
        datasets_cdc.laptops_manufacturers,
        url=datasets_cdc.LAPTOP_SOURCES[0],
        consulted="22/11/2026",
        note="autres sources : " + " ; ".join(datasets_cdc.LAPTOP_SOURCES[1:])
        + ". Dell, Microsoft, ASUS et Acer n'affichaient pas de prix public exploitable.",
        tags=("jeu B du sujet", "offre réelle"),
    ),
    Dataset(
        "capacity", "D · Capacité de production · incertitude", Category.TEACHING,
        ProblemKind.UNCERTAINTY, "données construites (jeu D du sujet)",
        datasets_cdc.production_capacity, tags=("jeu D du sujet", "incertitude"),
    ),
    Dataset(
        "disagree", "G · Désaccord entre méthodes", Category.TEACHING,
        ProblemKind.MULTICRITERIA, "données construites (jeu G du sujet)",
        datasets_cdc.methods_disagreement, tags=("jeu G du sujet", "agrégation"),
    ),
    Dataset(
        "supplier", "A · Fournisseur de pièces usinées", Category.TEACHING,
        ProblemKind.MULTICRITERIA, "données fictives des maquettes de DeciCore",
        samples.supplier_example, tags=("jeu A du sujet", "valeur manquante"),
    ),
    Dataset(
        "laptop", "B · Ordinateur portable", Category.TEACHING, ProblemKind.MULTICRITERIA,
        "caractéristiques indicatives, modèles anonymisés", samples.laptop_example,
        tags=("jeu B du sujet",),
    ),
    Dataset(
        "project", "C · Projet d'investissement", Category.TEACHING, ProblemKind.MULTICRITERIA,
        "données fictives", samples.project_example, tags=("jeu C du sujet",),
    ),
    Dataset(
        "launch", "Lancement d'une gamme · risque et arbre", Category.TEACHING, ProblemKind.RISK,
        "exemple pédagogique construit pour que chaque critère désigne une action différente",
        samples.launch_risk_example, tree=samples.launch_tree_example,
        tags=("incertitude", "risque", "arbre"),
    ),
)  # fmt: skip

BY_KEY = {d.key: d for d in CATALOG}
BY_TITLE = {d.title: d for d in CATALOG}


def by_category() -> dict[Category, list[Dataset]]:
    out: dict[Category, list[Dataset]] = {c: [] for c in Category}
    for dataset in CATALOG:
        out[dataset.category].append(dataset)
    return out
