# Transmission du projet ARCOM — équipe et agents IA

**État au 28 octobre 2026.** Document autonome de reprise du projet. Les chemins ci-dessous sont relatifs à la racine du dossier partagé, sauf indication contraire. Les résultats quantitatifs mentionnés proviennent de l'analyse exécutée le 25 octobre 2026 ; ce document n'annonce pas une nouvelle collecte.

> **Mise à jour après rédaction :** un premier prototype Streamlit a été ajouté dans `dashboard/`. La rubrique canaux et plateformes est implémentée, avec filtres, comparaison indicative 2023/2025 et surveillance des fichiers locaux. Les rubriques 2–4 sont encore des emplacements de navigation. Les tests de données et tests natifs Streamlit passent ; le rendu navigateur n'a pas pu être contrôlé, Computer Use ayant bloqué l'accès. Voir `dashboard/README.md`, `dashboard/QA.md` et `dashboard/test_results.json`. Les mentions ci-dessous « dashboard à construire » décrivent l'état antérieur à ce premier prototype et restent valables pour les autres rubriques et la livraison finale.

> **Extension suivante :** les rubriques **2 · Formats** et **3 · Jugements** sont désormais implémentées et testées ; seule la rubrique 4 reste à construire. La comparaison historique du premier panneau est limitée à TV/radio/presse après audit des bases en ligne 2023. Les filtres du panneau Jugements sont propres à l'étude fausses informations (2 001 personnes) et ne joignent pas les enquêtes. Les détails opérationnels les plus récents sont dans `dashboard/README.md` et `dashboard/QA.md`.

## 1. Lecture rapide et mandat pour un nouvel agent

Nous sommes une équipe de **cinq étudiants de M2 DADEE** travaillant sur les pratiques d'information, les fausses informations et les implications possibles pour la communication d'ARCOM.

Deux livrables sont attendus :

1. **Un dashboard interactif**, documenté, avec des indicateurs vérifiables et un mécanisme de mise à jour à définir et tester.
2. **Une note d'information destinée à ARCOM**, utilisant les résultats et figures du dashboard, avec leurs limites. Une dimension de recommandation est envisagée ; son contenu doit découler des résultats.

Le dashboard est prioritaire parce qu'il servira à l'analyse et alimentera la note. **Il n'existe pas encore de dashboard fonctionnel dans le travail décrit ici.** Nous disposons de données, documentation, scripts, notebooks exécutés, tableaux et figures.

La question de travail actuellement proposée est :

> Comment adapter les canaux et les formats des messages d'information ou de sensibilisation d'ARCOM aux pratiques et aux besoins des différents publics ?

Cette formulation constitue une **orientation à valider en équipe**, pas une démonstration déjà obtenue ni une commande officielle d'ARCOM. Préciser si nous visons la communication propre d'ARCOM, ses actions d'éducation aux médias avec des partenaires, ou des recommandations plus générales aux acteurs de l'information.

Trois sous-questions structurent la suite :

- **Où toucher les publics ?** Canaux et plateformes utilisés pour s'informer.
- **Sous quelle forme ?** Préférences de format, de longueur et de consultation.
- **Sur quels besoins intervenir ?** Vérification, partage et réponses aux publications testées.

Pour reprendre : lire ce document, puis `analysis_misinformation/dashboard_direction.md`, le notebook `analysis_misinformation/dashboard_exploration.ipynb` et les dictionnaires des enquêtes concernées. Les fichiers et scripts locaux priment sur une affirmation conversationnelle non vérifiée.

## 2. Principes de travail et périmètre

- Cadre de gestion : **CRISP-DM**, mis en œuvre de façon itérative, avec revue des résultats à chaque séance.
- Philosophie Agile : livrer tôt des éléments utilisables, revoir les priorités selon les résultats, garder une charge soutenable et éviter les fonctionnalités sans utilité démontrée.
- Ne pas forcer un modèle statistique : un dashboard descriptif rigoureux peut constituer le cœur de l'analyse. Les régressions restent optionnelles.
- Distinguer usage d'un canal, préférence, exposition déclarée, jugement expérimental et prévalence de contenus faux.
- Aucun contact institutionnel, publication ou envoi externe n'a été réalisé dans ce travail. Un document préparé n'est pas un document envoyé.
- Ne pas inventer de résultats, de responsabilités attribuées, de dates calendaires ou de validations utilisateur.
- Les attributions aux membres restent à compléter par l'équipe.

## 3. Organisation, échéance et feuille de route

La séance de planification ne compte pas parmi les **quatre séances d'exécution S3 à S6**. Livraison finale en **S6** ; ne pas inventer de date précise.

| Séance | Objectif prévu | Résultat à montrer en revue |
|---|---|---|
| S3 | Fondations des données | Premier indicateur vérifié et premier graphique dans une structure de dashboard |
| S4 | Prototype interactif | Vues principales, filtres, préparation reproductible et plan de la note |
| S5 | Actualisation et évaluation | Test de mise à jour, résultats et limites revus, brouillon de note |
| S6 | Livraison | Dashboard, documentation, note finale et contrôle de cohérence |

Ces objectifs sont une planification, pas un relevé de ce qui a déjà été livré.

| Étape du backlog | Période de travail prévue |
|---|---|
| Recherche de données | S3–S4 |
| Périmètre / scope | S3–S5 |
| Exploration | S3 |
| Sélection | S3–S4 |
| Préparation / wrangling | S3–S4 |
| Analyse | S3–S5 |
| Identification des résultats pertinents | S4–S5 |
| Visualisation | S3–S5 |
| Dashboard et documentation | S3–S6 |
| Rédaction de la note | S4–S6 |
| Cohérence entre livrables et avec la littérature, limites | S4–S6 |

**Arbitrage déjà pris :** en cas de divergence avec l'export du tableur de l'équipe, utiliser les périodes du PDF de roadmap : recherche jusqu'en S4, scope jusqu'en S5.

Fichiers de gestion :

- `Feuille de route - structure corrigee.xlsx` : version de structure fournie.
- `Feuille de route - google_sheet.xlsx` : export local du travail d'équipe ; ne pas le présenter comme une consultation en direct du Google Sheet.
- `Feuille de route - presentation.xlsx` : version réconciliée et enrichie pour présentation.
- `visuals/roadmap_sessions_3_6.pdf` : référence du calendrier.
- `presentation_roadmap_backlog.tex` et `.pdf` : présentation Beamer initiale au style personnalisé.
- `visuals/presentation_build/presentation_roadmap_backlog.pdf` : version recompilée, **9 diapositives**, avec le PDF de roadmap intégré en diapositive 3.
- `presentation_roadmap_backlog_simple.tex` et `.pdf` : autre version, style Beamer plus simple, conservée séparément.
- `Project management - cleaned.docx` et `Project managment-shared doc.docx` : documents de cadrage.
- `M2DADEE_2026_2027_ProjectManagement_S2.pdf` : consignes de cours à consulter pour toute exigence d'évaluation.

Le backlog conserve **11 lignes d'étapes et 9 colonnes** : tâche, priorité, propriétaire, état, session de début, session de fin, étape, livrable, notes. Ne pas transformer sans demande cette structure en des dizaines de lignes. Conserver les propriétaires vides tant que l'équipe ne les a pas attribués. Les priorités P0–P3 existantes ne constituent pas encore une hiérarchie complète de toutes les étapes.

## 4. Inventaire principal des données

Les quatre jeux initiaux distincts sont les deux éditions du baromètre, les audiences TV et la consommation de vidéo à la demande. L'ajout principal est l'étude dédiée aux fausses informations. Le fichier trade-off est une seconde table de cette dernière étude, pas une enquête indépendante.

| Jeu | Unité / échantillon | Période réelle | Rôle proposé |
|---|---|---|---|
| ARCOM — Les Français et l'information, édition 2024 | 3 346 répondants diffusés ; 1 076 colonnes | 22 novembre–20 décembre **2023** | Usages, formats, longueur, direct/replay ; complément pertinent |
| ARCOM — Les Français et l'information, édition 2026 | 3 377 répondants ; 3 817 colonnes | 16 juin–23 juillet **2025** | Canaux, plateformes, longueur, YouTube, confiance |
| ARCOM — Les Français et les fausses informations, publication 2026 | 2 001 répondants ; 2 340 colonnes | 14–26 novembre **2025** | Source de l'analyse initiale : jugements, vérification, partage et habitudes |
| Même étude : table trade-off | 20 010 lignes ; 1 103 colonnes ; 10 observations par répondant | Même terrain de novembre 2025 | Caractéristiques des publications et réponses répétées |
| CNC — Audience de la télévision | Tableaux agrégés historiques, périodes variables selon les séries | Selon la feuille | Contexte TV ; pas une mesure individuelle de désinformation |
| CNC — Consommation des ménages en vidéo à la demande | Tableaux agrégés de marché | Selon la feuille | Faible pertinence pour le périmètre actuel ; à écarter du cœur du dashboard |

**Année d'édition ≠ année d'enquête.** Les trois enquêtes ARCOM ne sont pas un panel et ne permettent pas de suivre les mêmes individus dans le temps.

### Origines publiques

- Baromètres 2024 et 2026 : https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre
- Fausses informations, données individuelles et trade-off : https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations
- Audiences TV : https://www.data.gouv.fr/datasets/audience-de-la-television
- Vidéo à la demande : https://www.data.gouv.fr/datasets/consommation-des-menages-en-video-a-la-demande
- Rapport ARCOM sur les fausses informations : https://www.arcom.fr/sites/default/files/2026-03/Arcom_Etude_Fausses_Informations_0.pdf

Ces pages ont été vérifiées pendant la session. **Aucun outil MCP data.gouv n'était exposé dans cette session** : les pages et l'API officielle ont été utilisées directement. La présence sur data.gouv ne garantit pas qu'un agent donné dispose d'un connecteur fonctionnel ni qu'il puisse interroger directement tout XLSX comme une base SQL.

## 5. Variables : baromètre ARCOM 2024

Fichiers bruts à la racine :

- `les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx`
- `les-francais-et-l-information-arcom-2024-base-anonymisee.txt`

Ce sont deux formats de la même vague, pas deux échantillons à concaténer.

| Domaine | Contenu | Familles du dictionnaire, à rapprocher des colonnes brutes |
|---|---|---|
| Profil | Âge, genre, études, emploi, profession, géographie, ménage | `RS*`, `CSPIND`, `UDA*` |
| Intérêt | Intérêt général et thématique, sentiment d'être informé | `INT1–3` |
| Canaux d'information | Fréquence par moyen d'information, principal moyen | `NEWS1`, `NEWS1BIS` |
| Supports et moments | Supports pour écouter, regarder ou lire ; moments de consultation par équipement | `NEWS1_1B–3B`, `DEVICEXMOMENTS` |
| Provenance | Sources consultées via recherche, agrégateurs, réseaux et plateformes vidéo ; médias/non-médias | `NEWS1SOURCES*` |
| **Format préféré** | Audio, écrit, vidéo | `FORMAT` |
| **Longueur préférée** | Questions distinctes selon audio, écrit et vidéo | `FORMAT3*` |
| **Direct / replay** | Audio et vidéo | `FORMAT2*` |
| Réseaux et plateformes | Usage général ET usage pour s'informer, motivations, interactions en ligne | `RSINFO*`, `MOTIVRS`, `ENGA*` |
| Services | Paiement pour l'information, agrégateurs, notifications | `PAY`, `AGREG`, `NOTIF` |
| Marques et programmes | Radios, presse, TV, chaînes d'info, plateformes, journaux et émissions suivis | `SOURCES1*`, `TV2A–C` |
| Évolution des pratiques | Plus/moins d'information, raisons, évitement | `DYN1–3`, `EVITE1–2` |
| Confiance | Confiance générale et envers des sources/personnes, critères de fiabilité, accès à l'information fiable, doutes | `CONF1`, `INF3`, `ATTSOURCES`, `INFOFIABLE*`, `DOUTE`, `DEFIANCEJ` |
| Journalisme et opinion | Attentes, attitudes envers les journalistes, formation des opinions | `ATTENTESJ`, `VALEURJ`, `OP2` |
| Croyances | Exposition et adhésion à des affirmations complotistes | `COMPLOT1–2` |
| Algorithmes et IA | Connaissance, acceptation, craintes, sélection algorithmique/éditoriale, connaissance des contenus générés par IA | `CONNAISSALGO*`, `CRAINTESALGOIA`, `SELECT`, `IA1` |
| Autres attitudes | Institutions, démocratie, politique, vote, personnalité, optimisme, attachements, questions clivantes | `CONFINST`, `DEM`, `NOU1`, `PP3`, `PERS`, `OPTI`, `ATTA`, `VA1` |
| Connaissances | Questions d'actualité propres à la période | `QUIZZ1–4` |

**Attention :** les familles du dictionnaire ne sont pas nécessairement les noms exacts de chaque colonne. Une question peut produire plusieurs colonnes, modalités et recodages. Certaines parties relèvent du questionnaire long ou d'un sous-échantillon. Toujours vérifier le routage et la base.

Le dictionnaire explique le passage de **3 356 personnes initiales à 3 346 diffusées** : dix suppressions lors de l'anonymisation. Ne pas recréer ces personnes. Pondération locale : **`POIDS03`**.

## 6. Variables : baromètre ARCOM 2026

Fichier brut à la racine : `2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv` ; séparateur point-virgule, encodage UTF-8.

| Domaine | Contenu | Familles |
|---|---|---|
| Profil et numérique | Âge, genre, diplôme/études, profession, emploi, revenu, région, ménage, taille d'agglomération, usage d'Internet | `RS*`, `CSPIND`, `UDA*`, `CC`, `ILLECTRO` |
| Intérêt et motivations | Intérêt général/thématique, sentiment d'être informé, motivations | `INT1–3`, `MOTIV` |
| Canaux et provenance | Fréquences, moyen préféré, provenance sur recherche/agrégateurs/réseaux/vidéo | `NEWS1`, `NEWS1BIS`, `NEWS1SOURCES*` |
| **Longueur** | Moins de 5 min ; 5–20 min ; plus de 20 min | `FORMAT3_NEW` |
| Plateformes et engagement | Usage des plateformes, interactions, agrégateurs, notifications | `RSINFO*`, `ENGA*`, `AGREG`, `NOTIF` |
| **YouTube** | Équipements, compte, types/provenance de contenus, durée préférée, abonnements aux médias traditionnels | `YT1–5` |
| IA conversationnelle | Fréquence, usage pour s'informer, motifs, modalités, vérification et partage | `IA1–5` |
| Médias | Marques consommées, supports, fréquence, confiance, nombre de sources | `SOURCES1*`, `SOURCES1BIS`, `SOURCES1TER`, `SOURCES_NB*` |
| TV | Journaux, émissions quotidiennes, magazines d'information suivis | `TV2A–C` |
| Paiement et évitement | Gratuit/payant, évolution de la consommation, raisons et stratégies d'évitement | `PAY`, `PAY2`, `DYN1–3`, `EVITE1–2` |
| Fiabilité et vérification | Confiance, fiabilité des sources, critères, accès, doutes et vérifications | `CONF1`, `INF4`, `INFOFIABLE*`, `DOUTE`, `DEFIANCE*` |
| Attentes | Journalistes et créateurs de contenus | `ATTENTESJ`, `ATTENTESCREATEURS` |
| Indépendance | Perceptions, actionnariat, abandon d'un média, quiz sur les propriétaires | `MEN1–2`, `QUIZZMEN` |
| Algorithmes et régulation | Craintes, sélection éditoriale/algorithmique, régulation/circulation de l'information | `CRAINTESALGOIA`, `SELECT`, `REG1` |
| Autres | Démocratie, politique, optimisme, attachements, rôle d'influence, quiz d'actualité et question ouverte sur les menaces pour la fiabilité | `DEM`, `NOU1`, `OPTI`, `ATTA`, `INFLUENCE`, `QUIZZ1–4`, `QOF` |

Ne pas importer automatiquement toutes les questions de 2024 dans cette édition. **Audio/écrit/vidéo et direct/replay ont été vérifiés pour 2024 ; leur reconduction identique en 2026 ne doit pas être supposée.**

Le guide indique encore `POIDS03`, mais le CSV local contient **`POIDS`**. Documenter ce décalage ; ne pas copier aveuglément le nom de poids de l'ancienne vague.

## 7. Variables : enquête sur les fausses informations

Fichier individuel : `analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx`, feuille `RECORDS`.

| Domaine | Contenu | Variables / familles |
|---|---|---|
| Profil | Âge, genre, études, profession, emploi, région, agglomération et ménage | `RS1`, `RS2C`, `RS2D`, `RS3–5`, `CSPIND`, `UDA*`, `RS7` |
| Habitudes d'information | Fréquence des différents canaux ; canal préféré | `NEWS1`, `NEWS1BIS` |
| Intérêt et confiance | Intérêt thématique, sentiment d'être informé, confiance générale | `INT2`, `INT3`, `CONF1` |
| Exposition déclarée | Fréquence de rencontre d'informations jugées fausses | `FAKE1` |
| Réaction et partage | Réaction principale, partage antérieur, vérification avant partage | `FAKE2`, `FAKE3`, `FAKE3B` |
| Fact-checking | Connaissance/utilisation des outils, efficacité perçue | `FACT1`, `FACT2` |
| Risques et solutions | Impact perçu, importance de la lutte, démocratie, actions jugées efficaces | `IMP1–3`, `FAKE5` |
| Capacité déclarée | Évaluation de sa propre capacité et de celle des Français | `EVAL1`, `EVAL2` |
| Jugement des dix publications | Exactitude, certitude, émotions, exposition antérieure et raisons perçues de la fausse information | `CRED`, `DEG`, `EMO`, `EXPO`, `WHY` |
| Critères de jugement | Éléments utilisés, intérêt pour les sujets | `CRITEVAL`, `BOUCLEINT` |
| Présentation | Format, source, ton du titre, fact-checking, réactions affichées | `FORMAT`, `SOURCE`, `TITRE`, `FACTCHECKING`, `COMMENTAIRES` |
| Attitudes | Politique, institutions, démocratie, sujets clivants et complotisme | `NOU1`, `CONFINST`, `DEM`, `VA1`, `COMPLOTA/B` |
| Dérivés et technique | Scores fournis, identifiants anonymes, durée, appareil/navigateur, variables de programmation | `SCORE_*`, `NB_EVAL_*`, `RECORD`, etc. |

### Table trade-off : une piste importante, non encore analysée

Fichier : `analysis_misinformation/sources/arcom_misinformation_2026_tradeoff_data.xlsx`.

Les attributs comprennent notamment :

- **Format :** image + texte ; vidéo + texte ; texte seul.
- **Source :** média connu/peu connu, influenceur, inconnu, selon les modalités du dictionnaire.
- **Titre :** neutre ou sensationnaliste.
- **Fact-checking :** présence/absence et type de signal, dont community note.
- **Engagement :** réactions affichées.
- Thème de l'information et réponses aux publications.

Le rapport présente une analyse conjointe à partir de la page PDF 59. Avant estimation, vérifier l'affectation des attributs, le codage exact, les combinaisons possibles, les identifiants et le lien avec la table individuelle. **Les 20 010 lignes ne sont pas 20 010 personnes** : les analyses doivent tenir compte des dix réponses répétées par personne. Les modalités récapitulatives du dictionnaire ne doivent pas être prises sans contrôle pour des catégories brutes exclusives.

La table individuelle et la table trade-off peuvent être reliées **au sein de cette étude**, avec une clé vérifiée. Aucune jointure individuelle entre cette étude et les baromètres n'est valide.

## 8. Contenu des deux classeurs CNC initiaux

### Audience de la télévision

Fichier : `audience-de-la-television.xlsx`.

| Feuille | Contenu |
|---|---|
| `DuréeEcoute1` | Durée quotidienne par cible et par âge, selon les années disponibles |
| `DuréeEcoute2` | Durée quotidienne par mois et moyenne annuelle |
| `PartdAudience` | Parts d'audience par chaîne et année |
| `O&C` | Structure de l'offre et de la consommation par genre, en % |
| `TopAudiences` | Classement par genre des meilleures audiences des chaînes ; journaux d'information exclus |
| `Définitions`, `Sommaire` | Définitions, sources et navigation |

Il s'agit de statistiques agrégées, pas de personnes associables aux répondants ARCOM. Les notes décrivent des changements de périmètre : différé, replay, autres écrans, hors domicile. **Depuis 2024, l'indicateur de durée de référence devient la durée vidéo incluant des plateformes.** Les anciennes séries d'âge et de durée mensuelle ne sont plus communiquées à partir de 2024 dans ce fichier. Éviter une courbe prétendant mesurer la même chose sur toute la période.

### Consommation des ménages en vidéo à la demande

Fichier : `consommation-des-menages-en-video-a-la-demande.xlsx`.

- `CA 100% TypeAchat` : chiffre d'affaires estimé par type d'achat, en millions d'euros.
- `100% Acte` : marché transactionnel, location/achat et support.
- `StructureGenre` : structure du marché par genre, revenus/volumes.
- `StructureNatioCinema` : nationalité des films, parts de revenus/volumes ; rupture méthodologique signalée avant 2021.
- `PoidsTop` : part des transactions des 10, 20 et 30 films les plus performants.
- `StructureGenreAV` : genres des programmes audiovisuels, série historique.
- `CA 100% Support` : revenus par support, série historique.

Les dates disponibles varient selon les tables. Ce fichier ne mesure ni l'usage des réseaux sociaux pour s'informer, ni la désinformation. **Le conserver comme source initiale, mais ne pas l'intégrer au cœur du dashboard sans question précise.**

## 9. Autres sources repérées : contexte, pas périmètre principal

| Source | Ce qui a été collecté / vérifié | Limite et statut |
|---|---|---|
| INSEE, fausses informations en ligne | Tableaux 2023 téléchargés : exposition déclarée et vérification | Internautes de 15 ans et plus, France hors Mayotte ; pas une comparaison TV/réseaux |
| VIGINUM, RRN et Portal Kombat | Deux listes de domaines téléchargées, respectivement 637 et 371 lignes | Campagnes d'ingérence identifiées, pas exposition de la population ni ensemble des fausses informations |
| ARCOM, bilan plateformes 2026 | Rapport réglementaire téléchargé | Mesures de lutte/transparence, pas une mesure de prévalence |
| OME / Science Feedback / QuotaClimat / Data for Good | 529 cas TV/radio téléchargés, janvier–août 2025 | Source non gouvernementale, climat, programmes suivis ; pas de dénominateur de temps d'antenne comparable |
| SIMODS / Science Feedback et partenaires | Publication et méthode consultées | Données brutes non collectées dans cet incrément ; vérifier France seule, échantillonnage et comparabilité |

Le tableau OME téléchargé s'arrête en août même si la requête visait l'année entière. Ne pas le présenter comme un recensement annuel ; des résultats annuels plus larges existent dans une autre publication.

Origines :

- INSEE : https://www.insee.fr/fr/statistiques/8616815?sommaire=8616883
- VIGINUM : https://github.com/VIGINUM-FR/Rapports-Techniques
- OME : https://observatoiremediaecologie.fr/desinformation-climatique/audiovisuel/
- SIMODS : https://science.feedback.org/second-measurement-mis-disinformation-major-platforms-europe/

Voir `analysis_misinformation/source_inventory.csv` pour le registre. **Aucun jeu gouvernemental prêt à l'emploi offrant une prévalence vérifiée et directement comparable TV/réseaux n'a été identifié pendant cette recherche.** Ce constat ne prouve pas qu'il n'en existe aucun.

## 10. Comment les données répondent à nos questions

| Question | Données à mobiliser | Conclusion possible | Conclusion non justifiée |
|---|---|---|---|
| Où toucher un public ? | Baromètres : plateformes, fréquence, canal principal/préféré, profil | Un public déclare utiliser certains canaux pour l'information | Une campagne sur ce canal atteindra nécessairement ce public |
| Quel format lui proposer ? | 2024 : audio/écrit/vidéo, longueur, direct/replay ; 2026 : longueur et YouTube | Préférences déclarées par groupe | Format qui améliore nécessairement compréhension ou discernement |
| Quels besoins de sensibilisation ? | Enquête fausses informations : vérification, partage, réactions, outils | Habitudes et besoins possibles à explorer | Actions réellement observées ou efficacité d'une intervention |
| Comment juge-t-il des publications ? | Réponses `CRED` et `DEG` aux dix posts | Exactitude perçue et certitude sur ces stimuli | Capacité générale universelle ; classement définitif des publics |
| Quels éléments de présentation comptent ? | Volet trade-off, après audit | Différences de jugement associées aux attributs dans le dispositif étudié | Effet généralisable d'une campagne ARCOM en conditions réelles |
| TV ou réseaux diffusent-ils davantage de faux ? | Nos enquêtes seules ne suffisent pas | Décrire habitudes et perceptions des audiences | Prévalence comparative de contenus faux ou effet causal du canal |

**Canal ≠ format ≠ producteur.** Un média télévisé peut diffuser une vidéo sur YouTube ; un réseau peut héberger de l'écrit, de l'audio et de la vidéo. Préférer un canal ne signifie pas l'utiliser exclusivement. Usage général d'une plateforme ≠ usage pour les actualités.

Les enquêtes peuvent être rapprochées dans la discussion, pas fusionnées artificiellement au niveau individuel. On ne peut pas attribuer à une personne de l'enquête fausses informations la préférence de format d'une autre personne du baromètre.

## 11. Analyse déjà effectuée : périmètre exact

L'analyse étroite et reproductible utilise **uniquement le fichier individuel de l'étude fausses informations**, son dictionnaire et les contrôles avec le rapport. Les baromètres, le trade-off et les autres sources ne sont pas intégrés aux résultats ci-dessous.

Contrôles déjà réalisés sur les champs sélectionnés :

- 2 001 répondants uniques, poids complets et positifs ; codes sélectionnés valides.
- Conservation des 41 personnes sans canal préféré enregistré dans les résultats d'ensemble.
- Routage vérifié : 70 personnes déclarant ne jamais être exposées n'ont pas de réponse à `FAKE2` ; base de cette question **1 931**, pas 2 001.
- Réconciliation des groupes avec le total et des poids avec les agrégats.
- **13 résultats publiés arrondis reproduits** : dix jugements de publications et trois références de vérification/partage/réaction.
- Notebook exécuté, cinq figures produites et inspectées ; empreintes des fichiers enregistrées.

Ce n'est pas un audit complet des milliers de colonnes ni une validation de tous les scores fournis.

### Résultats exploratoires pondérés

| Mesure | Ensemble | Préfèrent la TV | Préfèrent les réseaux sociaux |
|---|---:|---:|---:|
| Effectif non pondéré | 2 001 | 801 | 238 |
| Exposition déclarée au moins hebdomadaire | 70,2 % | 66,5 % | 82,5 % |
| Vérifient toujours avant partage | 25,0 % | 25,4 % | 20,8 % |
| Déclarent avoir partagé une information ensuite reconnue fausse | 34,3 % | 27,3 % | 40,6 % |
| Acceptation moyenne des sept publications fausses | 42,5 % | 39,9 % | 44,5 % |
| Acceptation moyenne des trois publications vraies | 67,4 % | 64,7 % | 68,9 % |

Les audiences se chevauchent : **31,3 %** déclarent utiliser quotidiennement à la fois la TV et les réseaux pour s'informer ; 32,5 % la TV quotidiennement et les réseaux moins souvent ; 15,8 % l'inverse ; 20,4 % aucun des deux quotidiennement. Ces groupes peuvent utiliser d'autres sources.

Les personnes préférant la TV acceptent moins de faux **mais aussi moins de vrai**. On ne peut donc pas conclure simplement qu'elles discernent mieux. Leurs profils diffèrent : 46,4 % ont 60 ans ou plus, contre 6,0 % parmi celles préférant les réseaux ; la part d'études supérieures est respectivement de 42,0 % et 55,6 %.

Des différences descriptives selon les études apparaissent : acceptation des faux de 39,4 % dans le groupe supérieur, BTS/DUT inclus, contre 45,0 % sous le bac ; vérification systématique de 29,4 % contre 18,0 %. Cela n'établit pas un effet causal des études. Les plus jeunes ne sont pas systématiquement ceux qui acceptent le plus les faux : ne pas construire ce récit par défaut.

**44 des 58 cellules occupées canal préféré × âge × études ont n < 50.** Les standardisations exploratoires comportent des cellules de n = 18 pour l'âge et n = 4 pour âge × études. Elles restent des diagnostics, pas des résultats ajustés à promouvoir dans l'interface.

## 12. Définition des principaux indicateurs calculés

Pondération : pour un indicateur individuel `y`, calculer `somme(POIDS × y) / somme(POIDS)` sur la **base valide de la question et du filtre**, puis multiplier par 100. Toujours afficher aussi l'effectif non pondéré.

| Indicateur | Règle actuelle | Base et précaution |
|---|---|---|
| Exposition au moins hebdomadaire | `FAKE1` dans `{1,2,3}` | Exposition déclarée, tous médias/Internet ; non attribuée au canal préféré |
| Vérification systématique | `FAKE3B == 1` | Comportement déclaré |
| Partage de faux | `FAKE3` dans `{1,2}` | Partage en sachant faux ou en pensant vrai ; réponses « autre » conservées dans la base valide |
| Réaction : essayer de vérifier | `FAKE2 == 4` | Parmi les 1 931 répondants routés ayant une réponse valide ; réaction la plus fréquente |
| Acceptation des faux | Pour chaque personne, moyenne de `CRED_1…7` dans `{1,2}`, puis moyenne pondérée des personnes | Ce n'est pas « % de personnes trompées », ni prévalence de faux sur une plateforme |
| Acceptation du vrai | Même calcul avec `CRED_8…10` | À montrer avec les faux ; sujets et présentations sélectionnés |
| Acceptation des faux avec certitude | `CRED_i` dans `{1,2}` et `DEG_i` dans `{1,2}`, moyenne sur les sept faux puis pondération | Pas un score validé de vulnérabilité générale |
| Capacité personnelle déclarée | `EVAL2` dans `{1,2}` | Unité différente des taux de réponses aux posts ; ne pas soustraire pour inventer un score de surconfiance |
| Usage quotidien TV/réseaux | `NEWS1_2` / `NEWS1_7` dans `{1,2}` | Réseaux distincts des plateformes vidéo `NEWS1_8` |

`NEWS1BIS` : 1 radio/podcasts ; 2 TV ; 3 presse ; 4 médias uniquement en ligne ; 5 recherche ; 6 agrégateurs ; 7 réseaux sociaux ; 8 vidéo ; 9 IA conversationnelle. Une valeur absente reste identifiée séparément.

Les groupes d'âge préparés sont 15–24, 25–34, 35–44, 45–59 et 60+. Les études sont regroupées en sous-bac, bac, supérieur incluant BTS/DUT. Consulter `recode_rules.json` avant réutilisation ; ce sont des regroupements d'analyse, pas de nouvelles données observées.

## 13. Limites et points non résolus à conserver

1. **Effectif fausses informations :** publication/guide annoncent 2 000 ; fichier diffusé contient 2 001. Tous conservés ; explication non établie.
2. **Exposition au moins une fois :** calcul local 96,49 %, titre publié 97 %. Écart non résolu ; ne pas remplacer le calcul par le chiffre publié.
3. **Scores dérivés de détection :** `NB_EVAL_CORRECTE_INFOS_FAUSSES` ne se réconcilie pas avec un comptage naïf strict ou large. Ne pas l'utiliser avant clarification.
4. **Questionnaire 2026 du baromètre :** dictionnaire, guide et rapport disponibles ; pas de questionnaire autonome récupéré. Celui de 2024 l'est.
5. **Pondération 2026 du baromètre :** décalage de nom entre guide et CSV, expliqué plus haut.
6. **Stimuli :** les dix posts ne sont pas un échantillon aléatoire représentatif de tous les contenus. Le faux sur les cartes météo de TF1 est une publication en ligne *à propos* de TF1, pas une preuve que TF1 a diffusé cette affirmation.
7. **Comparaisons :** associations descriptives ; pas de causalité, de classement définitif ni d'étoiles de significativité sans méthode justifiée pour l'échantillon par quotas.
8. **Temporalité :** pas de suivi individuel ni de tendance annuelle construite à partir d'une seule vague. Comparer 2024/2026 exige un tableau de correspondance des questions, codes, bases et populations.
9. **Efficacité :** préférence, crédibilité perçue, compréhension, mémorisation et changement de comportement sont des résultats différents.

## 14. Proposition de dashboard à construire

L'ancienne note `dashboard_direction.md` proposait quatre vues basées uniquement sur l'enquête fausses informations. **La discussion a depuis élargi la proposition aux préférences de formats issues des baromètres.** Ce document décrit cette évolution ; aucun changement de périmètre n'a encore été implémenté dans les calculs.

| Vue proposée | Source | Indicateurs / visuels |
|---|---|---|
| 1. Publics et canaux | Baromètre choisi + module fausses informations clairement séparé | Fréquences, préférence, plateformes, chevauchement des usages |
| 2. Formats et longueur | Baromètres, en panneaux distincts par vague | Audio/écrit/vidéo en 2024 ; longueur, direct/replay ; détail YouTube en 2026 |
| 3. Jugements | Enquête fausses informations | Acceptation des faux ET du vrai, détail par post, certitude |
| 4. Vérification et partage | Enquête fausses informations | Vérification, réaction, partage déclaré, éventuellement outils de fact-checking |
| Extension ultérieure | Trade-off après audit | Attributs de présentation et jugements, avec méthode explicitée |

L'exposition déclarée peut rester un panneau de contexte ou un indicateur d'introduction. Les trois chiffres déjà calculés sont 70,2 % d'exposition hebdomadaire, 25,0 % de vérification systématique et 34,3 % de partage antérieur déclaré.

### Règles d'interface proposées

- Afficher source, dates du terrain, définition, base et effectif non pondéré pour chaque résultat.
- Séparer explicitement les enquêtes ; pas de filtre global laissant croire à une population unique fusionnée.
- Recalculer numérateur et dénominateur lors des filtres ; ne pas moyenner des pourcentages de groupes.
- Commencer avec une dimension démographique à la fois.
- **Garde-fou proposé : n < 50 → effectif et message de base insuffisante, sans pourcentage comparatif.** Ce seuil est une proposition du projet, pas une règle ARCOM officielle.
- Préserver les modalités manquantes et les non-réponses routées ; elles ne valent pas zéro.
- Ne pas publier par défaut le fichier individuel préparé dans les ressources d'un site public ; privilégier les agrégats utiles.
- Vérifier navigation, filtres, erreurs et lisibilité dans un navigateur ; un test syntaxique ne suffit pas.

### Ce que signifie « auto-actualisation »

Il faut encore choisir : fichiers/API suivis, déclenchement manuel ou programmé, fréquence, hébergement et outil technique. Aucun framework n'est arrêté dans ce handoff.

Une nouvelle publication compatible peut déclencher la préparation et la reconstruction. Une modification de schéma ou de questionnaire nécessite un contrôle humain. **Actualiser un calcul ne crée pas une nouvelle vague d'enquête.** Prévoir date de dernière acquisition, date du terrain, journal de validation et conservation de la dernière version valide si une mise à jour échoue.

## 15. Fichiers de reprise et reproductibilité

Racine sur l'ordinateur d'origine : `C:\Users\Hugues Esclapez\Desktop\AMSE\gestion_projet`.

Sur un autre ordinateur, remplacer cette racine et conserver l'arborescence relative. Ne pas supposer l'existence d'un disque ou du compte Windows d'origine.

```text
gestion_projet/
  HANDOFF_EQUIPE_ARCOM.md
  [fichiers bruts initiaux .xlsx/.txt/.csv]
  [backlogs, cadrage, présentations .tex/.pdf]
  visuals/
    roadmap_sessions_3_6.pdf
    presentation_build/
  analysis_misinformation/
    README.md
    source_inventory.csv
    dashboard_direction.md
    first_exploration.ipynb
    dashboard_exploration.ipynb
    documentation/
    sources/
    scripts/
    outputs/
      decoded_dictionary.csv
      file_integrity.json
      dashboard_eda/
```

### Documentation disponible

Dans `analysis_misinformation/documentation/` :

- `arcom_2024_questionnaire.pdf`, `arcom_2024_dictionary.xlsx`, `arcom_2024_guide.pdf`.
- `arcom_2026_dictionary.xlsx`, `arcom_2026_guide.pdf`, `arcom_barometer_2026_report.pdf`.
- `arcom_misinformation_2026_individual_dictionary.xlsx`, `arcom_misinformation_2026_individual_guide.pdf`.
- `arcom_misinformation_2026_tradeoff_dictionary.xlsx`, `arcom_misinformation_2026_report.pdf`.
- `arcom_platforms_2026_report.pdf`.

Les CSV décodés et copies texte aident la recherche, mais les originaux et leurs notes méthodologiques restent les références.

### Code et sorties

Langage : **Python**, scripts `.py` et notebooks Jupyter `.ipynb`. Documentation existante principalement en anglais ; labels sources en français. Ce handoff est en français.

| Fichier / dossier | Usage |
|---|---|
| `scripts/dashboard_eda.py` | Chemin principal reproductible de l'analyse étroite |
| `scripts/make_dashboard_notebook.py` | Génération et exécution du notebook correspondant |
| `dashboard_exploration.ipynb` | Présentation exécutée des contrôles, résultats et cinq figures |
| `outputs/dashboard_eda/analysis_sample.csv` | 2 001 lignes, champs sélectionnés et dérivés ; pas d'UUID ni de texte libre exporté |
| `metric_definitions.csv`, `recode_rules.json` | Formules, bases et regroupements |
| `overall.csv`, `by_age.csv`, `by_education.csv`, `by_preferred_source.csv` | Résultats agrégés |
| `daily_tv_social_overlap.csv`, `preferred_sources.csv` | Usages et préférences |
| `verification_frequency.csv`, `sharing_history.csv`, `reaction_among_exposed.csv` | Comportements déclarés |
| `filter_cell_sizes.csv`, `source_composition.csv`, `standardised_comparison.csv` | Diagnostics de composition et de petits effectifs |
| `quality_checks.json`, `published_benchmark_reconciliation.csv`, `findings.json` | Validation et résultats structurés |
| PNG/PDF de `dashboard_eda/` | Cinq figures : chevauchement, comparaison des sources, âge, études, comportements |

Les premiers scripts et `first_exploration.ipynb` sont conservés pour la traçabilité. Pour étendre les résultats principaux, partir du script et notebook **dashboard**, pas d'une ancienne table sans vérifier sa définition.

Les fichiers de manifeste dans `sources/` enregistrent les URL, ressources et empreintes. Scripts d'acquisition : `acquire_sources.py`, `acquire_context.py`, `download_selected.py`, `collect_tv_inventory.py`. Ils ne sont pas nécessaires pour une première lecture des données locales ; relire leurs options avant une acquisition réseau.

### Recalcul local

Depuis la racine du projet, dans un environnement Python disposant des dépendances :

```powershell
Set-Location analysis_misinformation
python -B scripts/dashboard_eda.py
python -B scripts/make_dashboard_notebook.py
```

Bibliothèques utilisées dans le travail : `openpyxl`, `numpy`, `matplotlib`, `pandas`, `nbformat`, `nbclient`, `ipykernel`. Vérifier les imports des scripts pour l'environnement requis ; aucun verrouillage complet de versions ni environnement portable n'est garanti par ce document. Les scripts régénèrent des sorties : préserver une copie de référence avant de modifier la méthode.

Références de validation à retrouver après reproduction : 2 001 lignes, 41 préférences absentes, 70 absences routées de réaction et 13 rapprochements publiés. Empreinte du fichier individuel analysé :

```text
a622c5a58ba4e6559a1bfdcbc45fbcbe444f356108727899cd26f2407d46dd99
```

Une empreinte différente n'est pas automatiquement une erreur, mais impose d'identifier la version avant de comparer les résultats.

## 16. Travail restant et lots possibles pour l'équipe

Ces lots sont proposés, **sans attribution de personnes**. Chaque lot devrait produire un fichier vérifiable et être relu par un autre membre.

| Lot | Action concrète | Sortie attendue / critère de fin |
|---|---|---|
| A. Canaux et plateformes | Sélectionner les questions pertinentes du baromètre 2026 ; vérifier bases, poids, codes et modalités | Tableau de variables exactes + premiers agrégats pondérés avec n |
| B. Formats | Explorer 2024 audio/écrit/vidéo, longueur et direct/replay ; examiner les questions 2026/YouTube | Tableaux par profil, définitions, non-réponses et note sur les comparaisons possibles |
| C. Jugements et comportements | Relire et reproduire l'analyse existante, examiner des items et outils de vérification utiles | Reproduction des contrôles + extension limitée et documentée |
| D. Trade-off | Auditer schéma, identifiants, modalités, affectation et observations répétées avant modélisation | Note de méthode avec décision « exploitable / à clarifier » ; pas de régression prématurée |
| E. Dashboard et note | Construire un premier prototype alimenté par les agrégats et préparer le plan de note | Une vue fonctionnelle avec filtre correct, source, base, message petits effectifs ; plan de note |

Ordre recommandé : **clarifier le destinataire de la recommandation → préparer les indicateurs baromètres → construire une première vue fonctionnelle → ajouter progressivement les modules validés**. Le trade-off ne doit pas bloquer un premier prototype descriptif.

Ne pas multiplier les données externes maintenant : le besoin immédiat est d'exploiter proprement les sources ARCOM déjà disponibles.

## 17. Questions à trancher collectivement

- Quelle action précise voulons-nous éclairer : campagne ARCOM, éducation aux médias avec partenaires, ou recommandations aux producteurs d'information ?
- Quel public prioritaire, si un ciblage est nécessaire ? Ne pas décider automatiquement « les jeunes » avant les résultats.
- Quelle place donner à 2024 : module propre sur les formats ou comparaison harmonisée avec 2026 ?
- Quel outil, hébergement et déclenchement pour le dashboard ?
- Quelle définition exacte du « terminé » pour chaque indicateur et pour la mise à jour ?
- Quels membres portent et relisent chaque lot ?
- Que doit contenir la note au regard des consignes de cours : information descriptive seule ou recommandations argumentées ?

## 18. Consignes à transmettre à tout agent IA

> Tu reprends un projet collectif, pas une page blanche. Lis ce handoff et vérifie les fichiers nécessaires avant d'agir. Distingue décisions, propositions, résultats et questions ouvertes. Ne présente pas le dashboard comme déjà construit. Préserve les fichiers bruts, les documents de gestion et les autres versions. Travaille sur un lot borné et annonce les fichiers modifiés. Vérifie les noms bruts et les modalités dans les dictionnaires ; ne transforme pas un intitulé de famille en colonne inventée. Utilise les poids et les bases propres à chaque enquête. N'effectue aucune jointure individuelle entre enquêtes distinctes. Ne prends pas dix réponses d'une personne pour dix personnes. Ne confonds pas exposition déclarée et prévalence de contenus faux, ni préférence et efficacité. Produis des calculs reproductibles, des effectifs et des limites. Ne contacte personne et ne publie rien sans instruction explicite. Si les données ne permettent pas de répondre, indique précisément pourquoi et propose une question soutenable.

### Exemples de demandes utiles

- « À partir de ce handoff et des fichiers joints, propose les cinq indicateurs les plus solides pour notre module formats, avec variables, bases et limites. »
- « Audite les variables du baromètre 2026 concernant les réseaux sociaux et YouTube. Sépare usage général, usage pour l'information et préférence. »
- « Reproduis les résultats existants de l'enquête fausses informations avant de proposer une extension. »
- « Vérifie si les préférences de formats et les canaux peuvent être croisés dans la même enquête et propose un premier tableau pondéré. »
- « Examine le plan du trade-off et explique quelles comparaisons sont défendables avant d'estimer un modèle. »
- « Relis notre proposition de recommandation ARCOM et identifie chaque affirmation qui dépasse les données. »

## 19. Paquet minimal à transmettre hors de cet ordinateur

**Ce Markdown suffit pour le contexte, mais pas pour recalculer des résultats.** Un agent sans accès aux fichiers ne doit pas prétendre les avoir inspectés.

Pour une reprise complète, partager une copie du dossier de projet en conservant sa structure. Pour un lot ciblé, transmettre :

1. Ce document.
2. Le fichier brut concerné et son dictionnaire/guide ; le questionnaire lorsqu'il existe.
3. Les scripts, définitions de métriques et contrôles concernés.
4. Le notebook exécuté et la note de résultats, si le lot étend l'analyse existante.
5. Pour la gestion, le backlog et le PDF de roadmap.

Les liens data.gouv permettent de retrouver les sources publiques si les fichiers sont trop volumineux. Comparer la version téléchargée aux manifestes avant d'affirmer qu'elle est identique à celle analysée. Ne pas transmettre uniquement les captures de graphiques : elles ne permettent pas de vérifier les codes, bases ou pondérations.

**Statut final à retenir :** sources principales acquises et documentées ; première analyse pondérée de l'enquête fausses informations réalisée ; exploration des préférences et audit trade-off à mener ; dashboard et note finale à construire.
