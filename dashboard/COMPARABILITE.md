# Revue des sources et de la comparabilité — 28 octobre 2026

## Origine des graphiques

Toute la vue récente repose sur le **même baromètre ARCOM, édition 2026, terrain juin–juillet 2025**, 3 377 répondants. Les graphiques n'utilisent ni les séries CNC d'audiences TV/VOD, ni l'enquête dédiée aux fausses informations.

| Graphique | Variable | Base avant filtres | Interprétation |
|---|---|---|---|
| Canaux d'information | `NEWS1_R5_*` | 3 377 | Usage déclaré pour s'informer, canaux non exclusifs |
| Canal préféré | `NEWS1BIS_R1_*` | 3 324 réponses valides ; 53 hors base/absentes | Préférence parmi les personnes interrogées à cette question, pas part de temps |
| Plateformes | `RSINFO_1_LR_R6_*` | 3 377 | Usage général, pas nécessairement pour les actualités |
| Chevauchement TV/réseaux | TV et réseaux de `NEWS1_R5_*` | 3 377 | Même personne, même question et fréquence ; quatre groupes exclusifs |

Poids 2025 : `POIDS`. Les neuf taux quotidiens des canaux reproduisent les chiffres publiés arrondis, page PDF 45 du rapport ARCOM. La préférence est calculée sur les réponses valides ; ses neuf parts somment à 100 %. Ce n'est pas la même base que l'ensemble et cette différence est affichée.

## Défaut historique trouvé et corrigé

La première version du prototype comparait les taux valides de huit canaux en 2023/2025. En 2023, les cinq questions de canaux en ligne ont **133 réponses absentes**, soit n = 3 213 et une somme des poids différente. Les trois canaux TV/radio/presse couvrent n = 3 346. En 2025, tous les canaux couvrent n = 3 377.

Exemple : le taux quotidien réseaux 2023 calculé parmi les réponses valides était **55,4 %**, alors que le rapport ARCOM rappelle **47 %** sur sa base d'ensemble. La part pondérée d'utilisateurs dans l'ensemble, si les 133 cas étaient traités comme non-utilisateurs, serait proche de cette référence ; cela ne suffit pas à autoriser cette imputation. Il faut vérifier le questionnaire, la population hors ligne et le traitement officiel.

**Correction appliquée :** historique limité à TV, radio/podcasts et presse, bases complètes dans les deux vagues. Les canaux en ligne sont retirés du graphique et de l'export historique. Aucune absence n'a été remplacée par zéro.

Même pour les trois canaux restants, garder « comparaison indicative » : enquêtes indépendantes, saison différente, ajout d'une option IA en 2025 et avertissement explicite de non-stricte comparabilité dans le rapport. Les écarts ne sont pas des effets causaux ni un suivi des mêmes personnes.

## Ce qui reste à faire

- Réconcilier les non-réponses/routages Internet 2023 avec la documentation avant réintégration de l'historique numérique.
- Si le but est une lecture fine de la vague récente, ajouter des classes d'âge propres à 2025 : les trois classes actuelles servent surtout à l'harmonisation historique et regroupent trop largement les 35+.
- Pour éclairer la communication, compléter l'usage général des plateformes avec une mesure explicitement liée à l'information, lorsqu'une question et sa base le permettent. Ne pas réétiqueter la question actuelle.
- Petites bases : n < 50 constitue un garde-fou proposé, pas une garantie de précision dès n = 50. Les poids et les petits écarts nécessitent encore une lecture prudente.

## Appréciation

La vue récente est une base descriptive pertinente, avec des mesures différentes conservées dans des blocs distincts. Elle ne prouve pas l'efficacité d'une campagne, ne mesure pas des heures de consommation et ne doit pas être présentée comme la situation actuelle de 2026. L'historique numérique initial était insuffisamment harmonisé ; sa suppression corrige une comparaison trompeuse sans toucher aux graphiques récents.
