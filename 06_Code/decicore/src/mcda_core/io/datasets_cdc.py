"""Jeux de données exigés par le § 13 du cahier des charges (A1, A2, B, D, G).

- A1 : cas publié de sélection de fournisseurs (Menon et Ravi, 2022, AHP-TOPSIS), qui sert de
  test de validation (coefficients de proximité publiés) ;
- A2 : offres réelles relevées en ligne le 22/11/2026 pour une même pièce industrielle (roulement
  SKF 6205-2RSH), avec des critères qualitatifs (délai, stock, avis, retours, franco) et un
  critère de conformité / RSE ;
- B (constructeurs) : ordinateurs portables dont la fiche constructeur et le prix public étaient
  accessibles à la date du relevé ;
- D : décision dans l'incertitude, 4 stratégies × 4 états de la nature (données construites) ;
- G : désaccord entre méthodes, 4 × 4 (données construites pour que les méthodes divergent).
"""

from __future__ import annotations

from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind

MAX, MIN = Direction.MAX, Direction.MIN
DECIDEUR = "EOC Halimi Mohamed Salah Eddine"


def _make(name: str, description: str, kind: ProblemKind = ProblemKind.MULTICRITERIA) -> Problem:
    return Problem(name=name, description=description, decision_maker=DECIDEUR, kind=kind)


def _fill(
    p: Problem,
    alternatives: list[tuple[str, str]],
    criteria: list[Criterion],
    rows: list[list[float | str]],
) -> Problem:
    for code, name in alternatives:
        p.add_alternative(Alternative(code, name))
    total = sum(c.weight for c in criteria)
    for criterion in criteria:
        criterion.weight = criterion.weight / total
        p.add_criterion(criterion)
    for (code, _name), values in zip(alternatives, rows, strict=True):
        for criterion, value in zip(criteria, values, strict=True):
            p.set_value(code, criterion.id, value)
    return p


# ------------------------------------------------------------------ A1 · cas publié
# Menon R.R. et Ravi V., « Using AHP-TOPSIS methodologies in the selection of sustainable
# suppliers in an electronics supply chain », Cleaner Materials 5 (2022) 100130.
# Tableau 9 (matrice), tableau 7 (poids AHP ; le poids d'ECD, absent du tableau 7, est déduit du
# tableau 10 : 0,0091, ce qui ramène la somme des poids à 1).
MENON_RAVI_CLOSENESS = (0.7217, 0.2518, 0.5548, 0.3635, 0.8534, 0.4909)


def menon_ravi_suppliers() -> Problem:
    p = _make(
        "A1 · Fournisseurs durables en électronique (Menon et Ravi, 2022)",
        "Six fournisseurs d'un composant électronique évalués sur seize sous-critères "
        "économiques, environnementaux, sociaux et éthiques ; poids issus d'une AHP.",
    )
    criteria = [
        Criterion("QLY", "Qualité (taux de défauts)", MIN, 0.1941, "%"),
        Criterion("CST", "Coût", MIN, 0.1567, "Rs."),
        Criterion("DLY", "Délai de livraison", MIN, 0.0655, "jours"),
        Criterion("FXY", "Flexibilité (temps de changement)", MIN, 0.0331, "h"),
        Criterion("ECD", "Éco-conception", MAX, 0.0091, "note 1-9"),
        Criterion("RRC", "Réduction des ressources", MAX, 0.0528, "kg"),
        Criterion("PUC", "Contrôle de la pollution", MIN, 0.0583, "ppm"),
        Criterion("EMS", "Système de management environnemental", MAX, 0.0171, "note 1-9"),
        Criterion("GRI", "Image verte", MAX, 0.0334, "note 1-9"),
        Criterion("HUR", "Droits humains (incidents)", MIN, 0.1130, "nombre"),
        Criterion("SSH", "Santé et sécurité (LTIFR)", MIN, 0.0803, "taux"),
        Criterion("CSR", "Responsabilité sociale", MAX, 0.0390, "note 1-9"),
        Criterion("EAT", "Formation", MAX, 0.0274, "sessions"),
        Criterion("COC", "Code de conduite", MAX, 0.0631, "note 1-9"),
        Criterion("COI", "Conflits d'intérêts", MIN, 0.0170, "cas"),
        Criterion("TAB", "Transparence comptable", MAX, 0.0401, "niveau"),
    ]
    suppliers = [(f"S{i}", f"Fournisseur S{i}") for i in range(1, 7)]
    rows: list[list[float | str]] = [
        [0.50, 10000, 90, 5, 7, 10, 390, 3, 7, 1, 7, 5, 14, 7, 1, 5],
        [1.00, 9000, 80, 6, 5, 15, 380, 5, 5, 5, 7, 3, 21, 7, 1, 3],
        [0.50, 10500, 100, 5, 3, 13, 370, 5, 6, 5, 5, 5, 16, 7, 5, 5],
        [0.75, 9500, 110, 4, 5, 18, 380, 4, 6, 7, 3, 9, 11, 9, 3, 3],
        [0.40, 9750, 100, 5, 5, 12, 330, 4, 5, 1, 3, 7, 15, 9, 1, 3],
        [0.80, 10500, 85, 6, 7, 16, 370, 4, 5, 3, 5, 7, 14, 7, 2, 3],
    ]
    return _fill(p, suppliers, criteria, rows)


# ------------------------------------------------------------------ A2 · offres réelles
DELAY_SCALE = {"Non annoncé": 1, "Sous 48 h": 2, "Sous 24 h": 3}
STOCK_SCALE = {"En stock, quantité non affichée": 1, "50 pièces ou plus": 2,
               "500 pièces ou plus": 3}  # fmt: skip
REVIEW_SCALE = {"Aucun avis publié": 1, "Moins de 50 avis": 2, "50 avis ou plus": 3}
RETURN_SCALE = {"Non affichée": 1, "Remboursement sous 14 jours": 2}
FRANCO_SCALE = {"Non affiché": 1, "Franco dès 100 € ou plus": 2, "Franco sous 100 €": 3}
RSE_SCALE = {"Aucune information": 1, "Une mention de conformité ou d'origine": 2}
BEARING_SOURCES = (
    "https://www.123roulement.com/roulement-palier/roulement-bille/simple-rangee/6205-2rsh-c3-skf",
    "https://roultech.fr/produit/6205-2rsh-skf-roulement-rigide-a-billes",
    "https://www.partbase.com/fr/products/skf-6205-2rsh-c3gjn",
    "https://fr.rubix.com/fr/roulements-rigides-a-billes/p-G1321009952",
    "https://sdn-distrib.com/roulement-a-billes/roulement-a-billes-skf-6205-2rsh-c3.html",
    "https://fr.rs-online.com/web/p/roulements-a-billes/6671197",
    "https://www.lebonroulement.com/tous-les-roulements-a-billes/"
    "56795-roulement-a-billes-6205-2rsh-skf-7316571820279.html",
    "https://www.roulements-courroies.com/roulement-a-une-rangee-de-billes/"
    "56795-roulement-rigide-1-rangee-de-billes-skf-ref-6205-2rsh-25x52x15-7316571820279.html",
)


def skf_bearing_offers() -> Problem:
    p = _make(
        "A2 · Achat de roulements SKF 6205-2RSH (offres relevées)",
        "Huit distributeurs en ligne proposant le même roulement rigide à billes SKF "
        "6205-2RSH (25 × 52 × 15 mm). Prix HT unitaire et informations affichées sur la fiche "
        "produit le 22/11/2026 ; une information absente de la fiche est notée comme telle. "
        "Le Bon Roulement et Roulements Courroies partagent la même référence catalogue (même "
        "groupe probable) : ils sont gardés comme deux offres distinctes.",
    )
    criteria = [
        Criterion("PRIX", "Prix unitaire HT", MIN, 0.30, "€"),
        Criterion("DELAI", "Délai d'expédition annoncé", MAX, 0.15, "", dict(DELAY_SCALE)),
        Criterion("STOCK", "Stock affiché", MAX, 0.10, "", dict(STOCK_SCALE)),
        Criterion("AVIS", "Avis clients vérifiables", MAX, 0.15, "", dict(REVIEW_SCALE)),
        Criterion("RETOUR", "Politique de retour affichée", MAX, 0.05, "", dict(RETURN_SCALE)),
        Criterion("FRANCO", "Franco de port", MAX, 0.10, "", dict(FRANCO_SCALE)),
        Criterion("RSE", "Conformité / traçabilité (RSE)", MAX, 0.15, "", dict(RSE_SCALE)),
    ]
    offers = [("D1", "123Roulement"), ("D2", "Roultech"), ("D3", "Partbase"), ("D4", "Rubix"),
              ("D5", "SDN Distrib"), ("D6", "RS Components"), ("D7", "Le Bon Roulement"),
              ("D8", "Roulements Courroies")]  # fmt: skip
    na, h48, h24 = "Non annoncé", "Sous 48 h", "Sous 24 h"
    rows: list[list[float | str]] = [
        [5.73, na, "50 pièces ou plus", "50 avis ou plus", "Non affichée", "Non affiché",
         "Aucune information"],
        [3.32, na, "500 pièces ou plus", "Aucun avis publié", "Non affichée", "Non affiché",
         "Aucune information"],
        [4.95, h48, "50 pièces ou plus", "Aucun avis publié", "Non affichée", "Non affiché",
         "Une mention de conformité ou d'origine"],
        [9.19, h48, "En stock, quantité non affichée", "Aucun avis publié", "Non affichée",
         "Franco dès 100 € ou plus", "Aucune information"],
        [4.73, na, "En stock, quantité non affichée", "Aucun avis publié", "Non affichée",
         "Franco dès 100 € ou plus", "Aucune information"],
        [8.43, h24, "500 pièces ou plus", "Aucun avis publié", "Non affichée",
         "Franco sous 100 €", "Une mention de conformité ou d'origine"],
        [5.41, h24, "En stock, quantité non affichée", "Moins de 50 avis",
         "Remboursement sous 14 jours", "Franco sous 100 €", "Aucune information"],
        [5.41, h24, "En stock, quantité non affichée", "Moins de 50 avis",
         "Remboursement sous 14 jours", "Non affiché", "Aucune information"],
    ]  # fmt: skip
    return _fill(p, offers, criteria, rows)


# ------------------------------------------------------------------ B · fiches constructeurs
LAPTOP_SOURCES = (
    "https://www.apple.com/fr/macbook-air/specs/",
    "https://www.hp.com/fr-fr/shop/products/laptops/hp-omnibook-x-laptop-next-gen-ai-14-ka0014nf-d5ay4ea-abf",
    "https://www.samsung.com/fr/business/computers/galaxy-book/"
    "galaxy-book4-pro-14-inch-ultra-7-16gb-512gb-np940xgk-kg1fr/",
    "https://www.lenovo.com/ie/en/p/laptops/ideapad/ideapad-slim-series/"
    "lenovo-ideapad-slim-5-gen-10-14-inch-amd/len101i0113",
    "https://psref.lenovo.com/syspool/Sys/PDF/IdeaPad/IdeaPad_Slim_5_14AKP10/"
    "IdeaPad_Slim_5_14AKP10_Spec.PDF",
)


def laptops_manufacturers() -> Problem:
    p = _make(
        "B · Ordinateurs portables (fiches constructeurs)",
        "Quatre portables 13-14 pouces dont la fiche constructeur et le prix public (boutique "
        "officielle, prix catalogue hors promotion) étaient accessibles le 22/11/2026. "
        "Configuration de base ; autonomie = lecture vidéo locale annoncée par le constructeur ; "
        "cœurs = cœurs CPU de la fiche Intel/AMD/Apple.",
    )
    criteria = [
        Criterion("PRIX", "Prix", MIN, 0.25, "€"),
        Criterion("CPU", "Cœurs du processeur", MAX, 0.15, "cœurs"),
        Criterion("RAM", "Mémoire vive", MAX, 0.10, "Go"),
        Criterion("SSD", "Stockage", MAX, 0.10, "Go"),
        Criterion("AUTO", "Autonomie (vidéo)", MAX, 0.15, "h"),
        Criterion("POIDS", "Poids", MIN, 0.15, "kg"),
        Criterion("ECRAN", "Diagonale d'écran", MAX, 0.10, "pouces"),
    ]
    models = [("MBA", "Apple MacBook Air 13 (M5)"), ("OMNI", "HP OmniBook X 14-ka0014nf"),
              ("GB4", "Samsung Galaxy Book4 Pro 14 (Ultra 7)"),
              ("IPS5", "Lenovo IdeaPad Slim 5 Gen 10 14 (Ryzen AI 5 330)")]  # fmt: skip
    rows: list[list[float | str]] = [
        [1399.00, 10, 16, 512, 18.0, 1.23, 13.6],
        [1149.00, 8, 16, 512, 14.75, 1.30, 14.0],
        [2003.30, 16, 16, 512, 18.0, 1.23, 14.0],
        [1199.01, 4, 16, 512, 18.5, 1.47, 14.0],
    ]
    return _fill(p, models, criteria, rows)


# ------------------------------------------------------------------ D · incertitude
def production_capacity() -> Problem:
    """Gains (k€) selon la demande : chaque critère d'incertitude désigne un choix différent."""
    p = _make(
        "D · Capacité d'une ligne de production (incertitude)",
        "Quatre stratégies de capacité face à quatre niveaux de demande, probabilités inconnues. "
        "Gains annuels en k€ (données construites). Wald choisit la petite ligne, Maximax la "
        "grande ligne, Laplace et Savage la ligne moyenne ; Hurwicz bascule selon α.",
        ProblemKind.UNCERTAINTY,
    )
    states = [
        Criterion("E1", "Demande faible", MAX, 0.25, "k€"),
        Criterion("E2", "Demande moyenne", MAX, 0.25, "k€"),
        Criterion("E3", "Demande forte", MAX, 0.25, "k€"),
        Criterion("E4", "Demande très forte", MAX, 0.25, "k€"),
    ]
    strategies = [("S1", "Petite ligne"), ("S2", "Ligne moyenne"), ("S3", "Grande ligne"),
                  ("S4", "Sous-traitance partielle")]  # fmt: skip
    rows: list[list[float | str]] = [
        [40, 45, 50, 55],
        [20, 65, 85, 95],
        [-30, 40, 100, 150],
        [30, 50, 70, 70],
    ]
    return _fill(p, strategies, states, rows)


# ------------------------------------------------------------------ G · désaccord
def methods_disagreement() -> Problem:
    """Quatre prestataires : SAW, TOPSIS/AHP, ELECTRE II et PROMETHEE II désignent 4 gagnants."""
    p = _make(
        "G · Choix d'un prestataire de maintenance (désaccord)",
        "Données construites (notes de 1 à 9) pour que les méthodes ne désignent pas le même "
        "gagnant : SAW choisit C, TOPSIS et AHP choisissent B, ELECTRE II choisit A et "
        "PROMETHEE II choisit D. L'agrégation des classements et l'analyse de sensibilité "
        "servent alors à trancher.",
    )
    criteria = [
        Criterion("QUAL", "Qualité d'intervention", MAX, 0.35, "note"),
        Criterion("REAC", "Réactivité", MAX, 0.25, "note"),
        Criterion("COUV", "Couverture géographique", MAX, 0.20, "note"),
        Criterion("EXP", "Expérience du secteur", MAX, 0.20, "note"),
    ]
    providers = [("A", "Prestataire A"), ("B", "Prestataire B"), ("C", "Prestataire C"),
                 ("D", "Prestataire D")]  # fmt: skip
    rows: list[list[float | str]] = [[8, 3, 3, 6], [6, 7, 8, 3], [9, 1, 1, 9], [9, 3, 2, 3]]
    return _fill(p, providers, criteria, rows)
