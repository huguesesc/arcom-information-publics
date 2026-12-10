# Données longues et coupes déjà calculées (tableau de bord `app_arcom.py`)

Fichiers agrégés (aucune donnée individuelle). Ils sont lus par `dashboard/arcom_tables.py`
avec un chemin relatif au fichier (`Path(__file__).parent / 'data_longues'`) : ils fonctionnent
tels quels sur Streamlit Cloud, sans téléchargement.

| Fichier | Contenu | Colonnes |
|---|---|---|
| `series_longues.csv` | Séries dans le temps : Médiamétrie/DEPS (durée TV 2014–2023), Reuters DNR France (sources 2013–2025, confiance 2015–2026, formation, HugoDécrypte), Eurobaromètre Flash (média le plus cité 2022–2025), Arcom Tendances audio-vidéo (vidéos courtes, podcasts 2025–2026), La Croix–Verian (2022–2026), Crédoc, Eurostat, Pew | `source, indicateur, annee, groupe, valeur, unite, url, note_methode, rupture, statut` |
| `oecd_truthquest_france.csv` | OCDE Truth Quest 2024 : score global, scores par thème et par type, confiance et fréquence d’usage par source, France et moyenne des 21 pays, par âge | `source, indicateur, annee, groupe, detail, valeur, unite, url, note_methode, rupture, statut` |
| `coupes_enquete_fausses_infos.csv` | Enquête ARCOM « Les Français et les fausses informations » (nov. 2025, n = 2 001) : coupes pondérées (âge, canal préféré, usage des réseaux, vérification ; étiquettes ; outils ; actions jugées efficaces) | `theme, indicateur, type_groupe, groupe, valeur_pct, n, unite_n, masque, source` |
| `reuters_france_exact.csv` | Reuters Institute, Digital News Report, pages France : sources d’information de la semaine passée (télévision, réseaux sociaux, presse papier, en ligne) 2013–2025 et confiance « la plupart du temps » 2015–2025, valeurs exactes relevées dans les graphiques vectoriels des éditions 2020, 2023, 2024 et 2025, plus des étiquettes imprimées (éditions 2013 et 2018) en contrôle | `annee, indicateur, groupe, valeur, exactitude, document, edition, page, url, retenue` |
| `confiance_barometre_2023_2025.csv` | Baromètre ARCOM 2023 et 2025 : confiance (CONF1, INF3, IA), « source de référence » par marque (SOURCES1TER), par âge | `source, annee, indicateur, groupe, valeur_pct, n, masque, url, note` |

`valeur_pct` est vide et `masque = True` quand le groupe compte moins de 50 personnes (ou
50 jugements pour les tableaux par jugement). `statut` indique si la valeur a été vue dans la
source (`vu`) ou si elle est douteuse.

## Page « Infos complémentaires »

Fichiers lus seulement par `dashboard/infos_ui.py`. Chaque ligne garde `source`, `url`, `page`,
`periode`, `perimetre` et `statut`. Aucun chiffre n’est estimé : le script recopie les CSV déjà
vérifiés du dossier de recherche.

| Fichier | Contenu |
|---|---|
| `infos_mesinfo_climat.csv` | OMÉ, cas et cas par heure de climat (janv.–août 2025, année 2025, 1er semestre 2026) ; Jean-Jaurès, juillet 2025 |
| `infos_decisions_honnetete.csv` | Pages Arcom qui citent l’honnêteté (minimum). La mise en demeure LCI du 8 mars 2023 est reclassée |
| `infos_sanctions.csv` | Amendes et mise en demeure chiffrées dans les rapports annuels 2023 et 2024 |
| `infos_reuters_marques.csv` | Confiance et défiance par marque, Digital News Report 2023–2026 |
| `infos_couverture_sujets.csv` | OMÉ (part d’antenne), RSF mars 2025, INA (JT 2016-2019 et gilets jaunes), tempsdeparole.org, heures Jean-Jaurès |
| `infos_temps_parole.csv` | Temps de parole Arcom, juillet 2026 à septembre 2026 et janvier–septembre 2026 |
| `infos_pres2022_heures.csv` | Heures d’antenne des candidats, présidentielle 2022, deux tours |
| `infos_audience_mediametrie.csv` | Parts d’audience Médiamétrie, 2–29 novembre 2026 (contexte, pas un contenu) |

Script : `analysis/vague2/build_infos_complementaires.py [DOSSIER_RECHERCHE]`.
Dossier par défaut : `/workspace/arcom-supervision/recherche_fake_news`. Le tableau de bord n’exécute pas ce script.

## Scripts d’origine

Dans `analysis/vague2/` (provenance ; le tableau de bord ne les exécute jamais). Aucun chemin de machine :
les chemins sont relatifs au dépôt ou passés en argument, et la sortie va dans `dashboard/data_longues/`.

- `coupes_enquete.py` → `coupes_enquete_fausses_infos.csv` (fichier individuel officiel de l’enquête, feuille RECORDS,
  poids `POIDS`) ; exige le fichier officiel préparé par `bootstrap` (`analysis_misinformation/sources/…xlsx`).
- `confiance_barometre.py` → `confiance_barometre_2023_2025.csv` (fichiers officiels du baromètre à la racine du dépôt,
  poids `POIDS03` et `POIDS`) ; exige les fichiers officiels préparés par `bootstrap`.
- `build_series.py DOSSIER_DE_TRAVAIL [DOSSIER_BRUT]` → `series_longues.csv` et `oecd_truthquest_france.csv` ; exige les
  fichiers téléchargés (PDF DEPS, OCDE, Crédoc, Tendances audio-vidéo, Eurostat, Pew), hors dépôt.
- `reuters_exact.py DOSSIER_DES_PDF [SORTIE]` → `reuters_france_exact.csv` ; exige les PDF Reuters (URL dans le script)
  et `pdfplumber` (hors requirements du tableau de bord).
- `graphiques.py [DOSSIER_DE_SORTIE]` → graphiques PNG de travail (non utilisés par le tableau de bord).

Contrôle (10 décembre 2026) : `coupes_enquete.py`, `confiance_barometre.py` et `build_series.py` relancés ;
les CSV produits sont identiques à ceux du dépôt.

## Contrôles et corrections

- **DEPS, groupe « 15-49 ans » (2019–2022)** : vérifié dans la fiche *Chiffres clés 2024 –
  Télévision*, tableau 2 (`pdftotext -layout`). Le libellé est **exact** : la source publie
  « 35-49 ans » de 2014 à 2018, puis « 15-49 ans » de 2019 à 2022 (« n.d. » ailleurs). Le CSV
  n’est donc pas modifié. Ces deux groupes ne forment pas une série cohérente : le tableau de bord
  n’affiche que « 15-34 ans », « 50 ans et + » et « Ensemble » (continus de 2014 à 2023).
- **Crédoc 2008 et 2012** (« Média qui permet le mieux de suivre l’actualité », statut
  `vu (douteux)`, rupture « NE PAS UTILISER ») : conservées dans le fichier pour la traçabilité,
  **jamais affichées** (filtre dans `arcom_tables.series()`).
- **Reuters DNR** : valeurs exactes (`reuters_france_exact.csv`). Les graphiques en courbes des pages France
  sont vectoriels : la hauteur de chaque point, entre l’axe 0 % et l’axe 100 %, redonne l’entier publié par
  Reuters. Valeurs retenues : édition 2024 pour 2013–2024 (identique aux éditions 2020 et 2023), édition 2025
  pour 2025 ; contrôlées avec les étiquettes imprimées (2013 : TV 84, presse 46, en ligne 68 ; 2018 : TV 71,
  réseaux sociaux 36, presse 20, en ligne 68). Le graphique de l’édition 2025 diffère pour 2014 et 2017
  (points hors entier ou interpolés) : non retenu pour ces années. Toutes les valeurs déjà utilisées dans la
  note (2013, 2018, 2020, 2023–2025) sont confirmées. Méthode : depuis 2021, Reuters garde les personnes qui
  n’ont suivi aucune information le mois passé (2 à 3 % de l’échantillon, retirées de 2012 à 2020 ; DNR 2025,
  p. 6 du PDF, note 2) : les courbes du tableau de bord sont coupées entre 2020 et 2021. Échantillon France :
  973 personnes en 2013, environ 2 000 ensuite (18 ans et plus, en ligne). `series_longues.csv` garde ses
  lignes Reuters d’origine (mêmes valeurs) pour la traçabilité.
- **Médiamétrie** : mesure changée le 30 mars 2020 (écoute hors domicile et autres écrans) : courbes coupées
  entre 2019 et 2020.
- **Eurobaromètre** : question reformulée en 2025.
- **Arcom Tendances audio-vidéo** : échelle de fréquence changée en 2026 (6 → 7 modalités ;
  libellés 2025 supposés).
