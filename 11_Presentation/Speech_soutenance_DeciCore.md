# Speech de soutenance — DeciCore (MOAD 2026-2027)

Diaporama : https://claude.ai/artifact/SYmzfY8erX73DaNkZ8V5pc (19 diapositives, style « Salah Eddine — EMP »)
Durée visée : **19 min** de présentation + questions. Transitions : *magic* vers chaque diapositive de section, *fade* sur les autres ; les éléments apparaissent seuls à l'arrivée, en cascade (pas de clic à prévoir). Les pastilles rouges numérotées (diapositive 10) se lisent dans l'ordre 1 → 4.

| # | Diapositive | Durée | Cumul | Orateur |
|---|---|---|---|---|
| 1 | Page de garde | 0:30 | 0:30 | HALIMI |
| 2 | Contexte et problématique (3 difficultés + question) | 1:00 | 1:30 | HALIMI |
| 3 | Plan en frise | 0:30 | 2:00 | HALIMI |
| 4–6 | 1. Méthodes (3 situations) + notre apport (schéma) | 2:25 | 4:25 | MEHALAIN |
| 7–10 | 2. Démarche en 6 étapes, architecture, interface annotée | 3:40 | 8:05 | HALIMI |
| 11–14 | 3. Carte de chaleur des rangs, robustesse, validation | 4:40 | 12:45 | MEHALAIN |
| 15–16 | 4. Démonstration en direct | 4:10 | 16:55 | HALIMI (clavier) |
| 17–18 | 5. Conclusion | 1:40 | 18:35 | MEHALAIN |
| 19 | Merci — questions | 0:20 | 18:55 | les deux |

*(Répartition des orateurs indicative : à ajuster dans le trinôme.)*

## Texte par diapositive

**1 — Page de garde.** « Bonjour. Nous présentons DeciCore, un outil d'aide à la décision multicritère sous incertitude et risque, réalisé dans le cadre du module MOAD. »

**2 — Contexte.** « Choisir un fournisseur, un projet ou un ordinateur, c'est arbitrer entre des critères contradictoires. Chaque méthode d'aide à la décision peut donner un classement différent, et les données sont parfois incertaines. D'où notre question : *comment choisir la meilleure alternative quand les critères se contredisent, que l'avenir est incertain et que les méthodes ne sont pas d'accord ?* »

**3 — Plan.** Annoncer les cinq parties.

**4–6 — Méthodes et apport.** Parcourir le tableau ligne par ligne : multicritère (agrégation complète vs surclassement), incertitude (cinq critères), risque (espérance, VEIP, arbre). Insister sur la ligne surlignée : l'agrégation des classements et la mesure d'accord sont notre apport.

**7–9 — Démarche et architecture.** « mcda_core ne dépend jamais de l'interface — un test le vérifie. mcda_app suit le MVC avec un contrôleur unique. Ajouter une méthode revient à écrire une classe et l'enregistrer. »

**10 — Interface (pastilles 1 à 4).** Parcours guidé, état des étapes, erreurs dans la cellule, français/arabe.

**11–12 — Étude de cas (carte de chaleur).** « Cinq fournisseurs, cinq méthodes, et pas d'unanimité : C ou E. L'agrégation donne C, avec 60 % de consensus. »

**13 — Robustesse.** « C reste premier tant que le poids du prix ne dépasse pas 0,3. En Monte-Carlo, C gagne 71 % des tirages. Recommandation : C, modérément robuste ; E est une alternative sérieuse. »

**14 — Validation.** 457 tests, 97,6 % de couverture, résultats publiés retrouvés (Menon et Ravi, Huang et Chen), 32 ms pour 50 × 20.

**15–16 — Démonstration** (≈ 4 min) :
1. Accueil → exemple « Choix d'un fournisseur ».
2. Matrice : saisir une valeur invalide → message dans la cellule → Ctrl+Z.
3. F5 : exécuter toutes les méthodes ; résultats, radar.
4. Comparaison : consensus, Spearman.
5. Sensibilité : balayer le poids du prix, lancer le Monte-Carlo.
6. Générer le rapport.
7. Passer en arabe ; revenir au diaporama.
*Plan B : si l'application ne démarre pas, commenter la diapositive 16 (captures).*

**17–18 — Conclusion.** Les quatre ✓, puis les limites (honnêtement) et les perspectives.

**19 — Merci.** « Merci pour votre attention. Nous sommes prêts pour vos questions. »

## Questions probables du jury

1. **Pourquoi les méthodes donnent-elles des classements différents ?** Hypothèses différentes : SAW est compensatoire et linéaire, TOPSIS mesure une distance à l'idéal, AHP compare par paires, ELECTRE et PROMETHEE refusent la compensation totale (seuils de veto, préférences). Le désaccord est une information, pas une erreur.
2. **Comment agrégez-vous les classements ?** Rang moyen (par défaut), Borda, Copeland et vote au premier rang ; l'accord est mesuré par Kendall τ et Spearman ρ moyens.
3. **Que vaut le « consensus 60 % » ?** Part des méthodes qui placent en tête l'alternative choisie (3 sur 5).
4. **Comment est vérifiée la cohérence AHP ?** Ratio de cohérence CR = IC/IA ; au-delà de 0,10, l'outil avertit l'utilisateur.
5. **Comment fonctionne votre Monte-Carlo ?** Tirage de vecteurs de poids selon une loi de Dirichlet centrée sur les poids courants (concentration c = 50), puis comptage de la fréquence de chaque gagnant.
6. **Pourquoi ELECTRE II ne départage-t-il pas C et E ?** Les deux surclassent les autres sans se surclasser mutuellement de façon forte ; la distillation donne un ex æquo.
7. **Comment avez-vous validé les résultats ?** Comparaison avec des études publiées (Menon et Ravi 2022, Huang et Chen 2005) et avec pymcdm pour l'entropie ; tests automatisés.
8. **Pourquoi séparer mcda_core et mcda_app ?** Testabilité sans écran, réutilisation en script, respect du MVC ; un test interdit toute importation de PySide6 dans le cœur.
9. **Comment gérez-vous les critères qualitatifs ?** Échelles ordinales (ex. Faible/Moyen/Élevé) converties en valeurs numériques déclarées pour chaque critère.
10. **Quelles sont les limites ?** Jeu « ordinateurs » à 4 modèles (prix vérifiables), traduction arabe à relire, interface non essayée sur un vrai bureau Linux (les 457 tests passent sous Linux Debian, et le cœur fonctionne sans PySide6), pas de décision de groupe.
11. **Que se passe-t-il avec une donnée manquante ou négative ?** La validation (règles V-01 à V-14) bloque le calcul et indique la cellule ; AHP refuse les valeurs ≤ 0.
12. **Et la performance ?** 50 × 20 toutes méthodes en 0,032 s ; 10 000 tirages Monte-Carlo en 1,4 à 6 s, exécutés en arrière-plan pour ne pas figer l'interface.
