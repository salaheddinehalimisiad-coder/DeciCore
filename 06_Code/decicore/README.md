# DeciCore

Logiciel générique d'aide à la décision multicritère — TP MOAD, École Militaire Polytechnique, 2026-2027.

- `src/mcda_core` : cœur de calcul (modèle, validation, méthodes, agrégation, sensibilité), sans interface graphique.
- `src/mcda_app` : application de bureau PySide6 (`views`, `controllers`, `charts` pour le radar
  et la carte de chaleur, `workers` pour les calculs longs hors du fil de l'interface).

## Fonctions principales

- Méthodes : SAW, TOPSIS, AHP, ELECTRE II, PROMETHEE II ; incertitude (Wald, Maximax, Laplace,
  Hurwicz, Savage), risque (espérance, arbre de décision).
- Pondération (`mcda_core.weighting`) : saisie directe, AHP avec ratio de cohérence, entropie de
  Shannon.
- Agrégation : rang moyen, Borda, Copeland, vote du premier rang ; accord τ de Kendall et ρ de
  Spearman ; niveau de consensus.
- Sensibilité : balayage du poids d'un critère sur [0, 1] ou à ±10 … ±50 % ; Monte-Carlo
  (fréquence de victoire, indice de stabilité) ; poids critiques.
- Échanges : import Excel, CSV et JSON ; export du problème en JSON ; rapport PDF, Excel et JSON
  des résultats (méthode, paramètres, poids et date de chaque calcul).

## Interface

- **Accueil** : nouveau problème (multicritère, incertitude, risque), ouverture, import, jeux
  de tests A, B, C, problèmes récents et méthodes disponibles.
- **Explorateur des étapes** (à gauche) : les 8 étapes du cahier des charges avec une icône
  d'état (à faire, valide, à vérifier, erreur) et un compteur ; barre d'activité pour les
  problèmes enregistrés et l'historique des calculs.
- **Panneau d'information** (à droite, F9) : classement agrégé, accord entre méthodes,
  paramètres, historique des modifications (cliquer pour revenir à un état), raccourcis.
- **Clavier** : Ctrl+0…9 pour changer d'étape, F5 lancer, F7 vérifier, Alt + lettre soulignée
  sur chaque bouton ; chaque contrôle a un nom accessible.
- **Langue** : *Affichage → Langue* bascule en arabe, de droite à gauche. Les libellés sont
  externalisés dans `src/mcda_app/i18n/ar.json` (texte français → traduction) : ajouter une
  langue revient à ajouter un fichier.

### Format CSV

```text
Alternative;Prix;Qualité;Délai
#sens;min;max;min
#poids;0,4;0,35;0,25
#unité;DA;/5;jours
Fournisseur A;1200;4;10
```

Les lignes `#sens`, `#poids` et `#unité` sont facultatives (par défaut : à maximiser, poids
égaux). Le menu *Fichier → Modèles à remplir* produit un modèle Excel ou CSV.

## Installation (Windows, PowerShell)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[app,dev]"
```

## Commandes

```powershell
pytest --cov            # tests + couverture de mcda_core
ruff check src tests    # style
mypy                    # typage strict de mcda_core
decicore                # lance l'application
```
