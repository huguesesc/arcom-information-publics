# Validation du prototype — 28 octobre 2026

## Résultat

**Extension Jugements testée :** `python test_judgments.py` réussit. Les dix taux d'acceptation par post et les deux moyennes réconcilient l'analyse indépendante déjà exécutée. Les distributions CRED et les quatre états exactitude/certitude totalisent 100 %. Le premier critère cité totalise 100 % ; les modalités brutes et « non cité » sont réconciliées lors de la préparation. Tests AppTest : navigation, comparaison par âge, sélecteurs vrai/faux, lecture du statut, critère premier/top 3, filtre TV (n=801), petits groupes, réinitialisation (n=2001), retour au baromètre (n=3377). Rendu visuel navigateur non vérifié ; la restriction Computer Use rencontrée précédemment n'a pas été contournée. Résultats : `test_judgments_results.json`.

**Extension Formats testée :** décodage indépendant des réponses multiples depuis le XLSX 2024 ; réconciliation exacte des bases conditionnelles longueur et direct/replay avec les formats sélectionnés ; distributions de longueur totalisant 100 % ; bases YouTube de 2 107 et recalcul indépendant de la part de formats très courts. AppTest vérifie les deux rubriques, l'interrupteur de comparaison des âges, les filtres, petits groupes, réinitialisation et retour à la première rubrique. Aucun changement des données sources. Vérification visuelle navigateur toujours non réalisée ; ne pas présenter AppTest comme une validation du rendu.

Contrôles de données et tests natifs Streamlit réussis (`python -B test_data.py`). Application démarrée sur http://127.0.0.1:8501.

| Contrôle | État | Preuve / limite |
|---|---|---|
| Bases | Réussi | 3 346 répondants en 2023 ; 3 377 en 2025 |
| Références publiées | Réussi | Neuf taux quotidiens arrondis reproduisent la page PDF 45 du rapport ARCOM 2026 |
| Décodage | Réussi | Recalcul indépendant depuis les codes détaillés 5/6 du CSV brut pour neuf canaux |
| Filtres et bases | Réussi | Recalcul pondéré par âge, partitions d'âge et hebdomadaire ≥ quotidien |
| Petites bases / vide | Réussi | Pourcentages masqués, absence de division par zéro |
| Source invalide | Réussi | Refus simulé et snapshot précédent inchangé |
| Chargement de l'app | Réussi | AppTest exécute le vrai script sans exception |
| Interactions de l'app | Réussi | Filtre 15–24, petit groupe non binaire, réinitialisation, navigation vers une rubrique à construire |
| Rendu navigateur et console | Non réalisé | L'in-app browser était indisponible ; Computer Use s'est ensuite arrêté car l'URL du navigateur Windows ne pouvait pas être établie avec fiabilité. Aucun contournement de cette restriction n'a été tenté. |
| Responsive / lisibilité visuelle | Non vérifié | À examiner dans le navigateur par l'équipe ; les tests AppTest ne prouvent pas le rendu des graphiques |
| Acquisition distante / tâche planifiée | Non implémenté | Surveillance locale uniquement ; ne pas annoncer un téléchargement périodique de nouvelles enquêtes |

Un défaut d'identifiants de graphiques identiques lorsque les petits groupes étaient masqués a été détecté par AppTest et corrigé par des clés explicites. Le même test passe après correction.

## Revue visuelle à faire

**Audit de comparabilité ultérieur :** les cinq canaux en ligne ont été retirés de l'historique car leurs bases 2023/2025 diffèrent (133 réponses absentes en 2023). Voir `COMPARABILITE.md`. L'historique conservé couvre uniquement TV, radio/podcasts et presse.

1. Ouvrir la page, vérifier quatre sous-blocs et leurs labels.
2. Filtrer l'âge, puis les études ; vérifier les effectifs et les taux.
3. Passer en hebdomadaire et ouvrir l'onglet d'évolution.
4. Tester un petit groupe, réinitialiser, télécharger les CSV filtrés.
5. Vérifier le graphique de plateformes : il doit rester intitulé usage général et non usage d'actualité.

Les taux sont des déclarations pondérées. L'historique reste indicatif : ajout d'un item, terrains et saisons différents, échantillons indépendants.
