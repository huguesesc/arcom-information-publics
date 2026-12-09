# Dashboard ARCOM — premier prototype

Application **Streamlit + Plotly**, interface en français. Les données restent sur le serveur Python local ; le navigateur reçoit les graphiques et tableaux agrégés. Aucun déploiement public n'a été effectué.

## Démarrer

Depuis ce dossier, avec Python 3.12 testé :

```powershell
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Ouvrir http://127.0.0.1:8501. Depuis la racine du projet, utiliser `dashboard/app.py` et `dashboard/requirements.txt`. Le fichier de thème est lu en lançant depuis `dashboard/`.

## Périmètre

- Vue 1 fonctionnelle : canaux d'information, préférence, plateformes (usage **général**, pas usage d'actualité), chevauchement TV/réseaux ; filtres âge, études, genre ; choix quotidien/hebdomadaire.
- Comparaison indicative 2023/2025 pour **TV, radio/podcasts et presse uniquement**. Audit supplémentaire : les cinq canaux en ligne ont 133 réponses absentes en 2023, soit une base valide de 3 213 (contre 3 377 personnes pour tous les canaux en 2025). Ils ont été retirés de la comparaison tant que le routage n'est pas réconcilié. Le rapport ARCOM page PDF 45 signale aussi un historique non strictement comparable avec l'ajout de l'IA. Les saisons diffèrent et les personnes ne sont pas suivies.
- Vue 2 fonctionnelle : préférences audio/écrit/vidéo/photos, comparaison par âge, longueur selon format, direct/replay (terrain 2023) ; découverte des vidéos et durée sur YouTube (terrain 2025). Les bases et périodes restent séparées. Les formats sont des réponses multiples, les autres distributions ont des bases conditionnelles.
- Vue 3 fonctionnelle : acceptation moyenne vraie/fausse ; détail divergent des jugements par publication avec lecture de l'affirmation et statut ; exactitude × certitude ; critères déclarés (premier ou top 3). Données de l'étude dédiée fausses informations, novembre 2025, filtres propres à cette enquête, aucune jointure avec les baromètres.
- Vue 4 fonctionnelle : v?rification avant partage (FAKE3B), partage ant?rieur (FAKE3), r?action principale (FAKE2) et exposition d?clar?e (FAKE1). Base totale 2 001 ; r?action 1 931 avant filtres. Comportements d?clar?s, non observ?s.
- Règle n < 50 : taux masqués, effectifs préservés. Les exports suivent les mêmes filtres et suppressions que les graphiques.

Les survols indiquent le % pondéré, les codes et libellés de question, l’enquête/édition, le terrain, la base éligible, le n valide non pondéré et le poids. Ces métadonnées sont centralisées dans `hover.py` et ajoutées aux mêmes tableaux que les CSV filtrés (colonnes suffixées par vague dans l’historique). Les taux masqués restent absents des survols. Les trois tests vérifient les figures Plotly contre les octets CSV transmis aux boutons, y compris sous filtres et sur petites bases.

## Lecture des bases

Chaque graphique ou bloc utilise la même note compacte (`bases.py`). Les effectifs sont **non pondérés** :

- **Échantillon total de l’enquête (N)** : tous les répondants diffusés de la vague, avant filtres ; les enquêtes restent distinctes.
- **Public filtré (N)** : répondants conservés après les filtres latéraux.
- **Base valide de la question (n)** : personnes entrant dans le calcul affiché ; les bases par ligne/groupe sont détaillées lorsqu’elles diffèrent, et pour les formats conditionnels. Pour les moyennes de jugements, n compte les personnes, pas leurs réponses répétées.
- **Base conditionnelle** : population à laquelle la question est adressée (personnes s’informant régulièrement, privilégiant le format, répondant aux questions YouTube, ou exposées pour FAKE2 (FAKE1 ≠ 6)). Le libellé reprend `hover.py` ; l’éligibilité et la réponse valide restent deux notions distinctes, même si leurs effectifs coïncident. « Sans condition supplémentaire » désigne une question sur le public filtré.
- **Non-réponses / hors base** : effectif exclu de la base valide dans le public filtré, affiché là où il était déjà calculé. Il réunit absences et routage ; il ne mesure pas à lui seul la non-réponse parmi les seules personnes éligibles.

Les **taux sont pondérés** par `POIDS03` (terrain 2023) ou `POIDS` (terrain 2025 et enquête fausses informations). La note rappelle systématiquement : **n < 50 : pourcentage masqué (règle du projet, pas une règle ARCOM)**, avec les lignes masquées et leurs effectifs. Les dénominateurs, calculs, métadonnées de survol et exports restent inchangés.

## Sources et préparation

Deux baromètres originaux à la racine. Aucune fusion avec l'enquête fausses informations. Les réponses détaillées 2026 sont stockées sous forme de listes comprenant des sous-totaux : `data.py` sélectionne les modalités élémentaires, pas les sous-totaux.

- `NEWS1_R5_{canal}_{slot}` : une modalité élémentaire 5–10 (plusieurs fois/jour à jamais), ramenée à 1–6.
- `NEWS1BIS_R1_{slot}` : modalités élémentaires 4–12, ramenées à neuf canaux. Les absences restent hors base valide.
- `RSINFO_1_LR_R6_{plateforme}_{slot}` : modalités 5–12 ; quotidien = 5/6 ; hebdomadaire = 5–8.
- `RS5_R_{slot}` : exclusions des sous-totaux 2/8 ; regroupement sous-bac, bac, supérieur BTS/DUT inclus.
- Âges harmonisés 15–24, 25–34, 35+ : bornes détaillées incompatibles entre vagues.
- Pondération `POIDS03` en 2024, `POIDS` en 2026, conversion de la virgule décimale.
- Formats 2024 : `FORMAT_R_1…4` sont des emplacements de réponses multiples (1 audio, 2 écrit, 3 vidéo, 4 photos/images), pas quatre indicatrices brutes. Les variables `FORMAT3_LR{i}_FORMAT3_{i}_R` et `FORMAT2_LR{i}_FORMAT2_{i}_R` sont conditionnelles au format sélectionné ; leur routage est vérifié exactement.
- YouTube 2026 : `YT2_R1` décrit le **premier moyen d'accès** aux vidéos (accueil, recherche, abonnements, explorer, notifications), pas leurs genres. `YT4_R` donne la durée privilégiée. Base valide des deux questions : 2 107 avant filtres. Ne pas comparer cette base aux bases 2024 comme une évolution temporelle.

Recalcul : `python data.py`. Snapshot local `data/snapshot.json`, version de schéma 2 (régénération automatique des anciens snapshots), sans identifiants individuels ; il contient des lignes de travail et doit rester côté serveur. Empreintes SHA256 et date de préparation incluses. Ne pas publier ce JSON comme fichier statique de téléchargement.

## Actualisation

L'application vérifie les dates/tailles des fichiers à chaque interaction et toutes les 60 secondes pendant une session ouverte. Un changement compatible déclenche la préparation. Le bouton de recalcul force le même chemin. Poids invalides, schéma absent ou réponses détaillées ambiguës → erreur visible et conservation atomique du dernier snapshot valide. Un fichier initial manquant sans snapshot valide bloque l'affichage.

Il n'y a **pas encore de téléchargement automatique depuis data.gouv ni de tâche planifiée**. Pour cette étape : surveiller les ressources officielles, télécharger en zone temporaire, vérifier le dictionnaire/schéma et la période, valider, puis promouvoir le fichier compatible. Une nouvelle enquête ne doit jamais hériter automatiquement de l'étiquette 2025. Ajouter une configuration de vague et adapter l'harmonisation avant intégration.

## Validation

`python test_data.py` effectue des contrôles de calcul et de décodage indépendants, des bases/sous-groupes, des états petits effectifs et du refus d'une source invalide. Les résultats et la QA navigateur sont enregistrés dans `QA.md` après exécution.

Pour la rubrique 3, exécuter aussi `python test_judgments.py`. La préparation séparée `judgments_data.py` lit le XLSX individuel, son dictionnaire et les libellés décodés de `analysis_misinformation/`. Elle valide les poids, codes, identifiants uniques, réponses aux dix posts et rapproche `CRITEVAL` de `CRITEVAL_BASETOTALE` avant de classer les absences brutes comme « non cité ». Cache privé côté serveur : `data/judgments.json`, sans identifiants ni texte libre. Même surveillance locale et promotion atomique des données validées. En cas d'échec, le cache précédent reste affiché avec erreur visible.

La préparation calcule d'abord une moyenne sur sept faux ou trois vrais **pour chaque personne**, puis pondère les personnes. `n` est toujours un nombre de répondants, pas de réponses multipliées. La certitude regroupe DEG 1/2 ; un jugement est correct si CRED 3/4 pour un faux et 1/2 pour un vrai. Le canal préféré absent reste une modalité explicite (41 personnes). Les critères top 3 peuvent totaliser plus de 100 % ; les premiers critères cités totalisent 100 %.

Inventaire pour la revue collective T1/D1 : [couleurs, typographie et infobulles actuelles](DESIGN_INVENTORY.md).

## Références techniques

- https://docs.streamlit.io/develop/concepts/architecture/caching
- https://docs.streamlit.io/develop/api-reference/execution-flow/st.fragment

Pour partager avec l'équipe, copier ce dossier **avec les deux fichiers bruts à leur emplacement relatif**, ou déployer ultérieurement avec accès convenu. Le lien localhost ne fonctionne que sur l'ordinateur qui exécute le serveur.


## Reproducible team setup

See [TEAM_SETUP.md](../TEAM_SETUP.md) and [DATA_SETUP.md](../DATA_SETUP.md). Use the root Windows scripts to create and launch `.venv`. Four official inputs are downloaded and verified; respondent caches stay out of Git. Also run `python test_behaviour.py` for panel 4.
