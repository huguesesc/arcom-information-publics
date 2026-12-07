# Inventaire visuel et infobulles — T1

Relevé statique du code au 23 novembre 2026 pour la revue collective des cinq membres du M2 DADEE. Les sections 1 à 4 décrivent cet état initial. La section **Décision appliquée** (7 décembre 2026) documente les choix aujourd'hui dans le code. Périmètre : `dashboard/*.py` et `.streamlit/config.toml` ; références ci-dessous relatives à `dashboard/` (fonctions et lignes indicatives). Les adaptateurs et tests ne définissent pas de style. Ce relevé ne remplace pas la revue navigateur encore indiquée comme non réalisée dans [QA.md](QA.md).

## 1. Couleurs actuelles

### Thème, fonds et règles communes

| Élément | Valeur explicite et rôle actuel | Référence |
|---|---|---|
| Thème Streamlit | Accent `primaryColor=#12796C` ; fond `backgroundColor=#FAFBFA` ; fond secondaire `secondaryBackgroundColor=#EEF3F0` ; texte `textColor=#233B35` ; police `sans serif` | `.streamlit/config.toml:1–6` ; chargement depuis `dashboard/` expliqué dans `README.md:Démarrer` |
| CSS injecté par `st.markdown(..., unsafe_allow_html=True)` | Aucune couleur ; espacements, tailles, arrondis seulement (voir §2) | `app.py:10–15` |
| Barres communes | Couleur fournie par l'appel, par défaut `#12796C` ; remplacée par `#477EB2` si le libellé contient exactement `sociaux` ou `vidéo` (test sensible à la casse) | `app.py:bars:18–28` |
| Texte des barres communes | `#233B35` ; Arial, taille 12 | `app.py:bars:28` |
| Fonds Plotly explicitement transparents | `paper_bgcolor` et `plot_bgcolor` = `rgba(0,0,0,0)` dans `bars`, l'historique, les empilées Formats et les points par âge. Aucun fond explicite dans les trois graphiques propres à Jugements | `app.py:27,166` ; `formats.py:32,74` ; `judgments.py:73–74,97–100,120–121` |
| Texte intérieur des empilées | Couleur nommée `white`, sur les segments Formats et exactitude/certitude | `formats.py:stacked:27` ; `judgments.py:show:118` |
| Séquences / templates Plotly | Aucune séquence Plotly nommée, aucun `template`, `colorway` ou réglage global de palette dans les modules. Couleurs de traces données explicitement ; liste locale `COLORS` ci-dessous. Les appels `st.plotly_chart` ne précisent pas `theme` : styles hérités de Plotly/Streamlit, sans palette/fonds supplémentaires fixés par le code du dépôt | `app.py:bars,153–167` ; `formats.py:stacked,show` ; `judgments.py:show` |

### Associations par graphique

Les groupes de modalités ci-dessous couvrent toutes les traces, y compris les variantes optionnelles. « Uniforme » signifie une couleur de série, sans distinction chromatique entre ses catégories.

| Rubrique / graphique | Modalité → couleur ; signification | Référence |
|---|---|---|
| 1 · Canaux utilisés | Réseaux sociaux, Plateformes vidéo → `#477EB2` ; Radio / podcasts, Télévision, Presse, Médias uniquement en ligne, Moteurs de recherche, Portails d’actualité, IA conversationnelle → `#12796C`. Distinction issue du texte du libellé | `app.py:bars,105–108` ; `data.py:CHANNELS:23–25` |
| 1 · Canal préféré | Mêmes deux modalités bleues ; les sept autres → `#6C8579` | `app.py:bars,111–115` ; `data.py:CHANNELS` |
| 1 · Plateformes générales | Les 15 plateformes de `PLATFORMS` (Facebook à Autres plateformes) → `#477EB2`, uniforme | `app.py:121–125` ; `data.py:PLATFORMS:26–28` |
| 1 · Chevauchement | TV et réseaux ; TV, réseaux moins souvent ; Réseaux, TV moins souvent ; Ni TV ni réseaux à cette fréquence → `#8A7562`, uniforme | `app.py:128–141` |
| 1 · Historique TV/radio-podcasts/presse | Terrain 2023 → `#8A7562`, cercle ouvert ; terrain 2025 → `#12796C`, losange ; segments de liaison → `#BCCAC4` (liaison, sans catégorie supplémentaire) | `app.py:150–166` ; `data.py:HISTORY_CHANNELS:34` |
| 2 · Formats privilégiés, sans comparaison | Audio / son, Écrit, Vidéo, Photos / images → `#12796C`, uniforme : `Vidéo` avec majuscule ne déclenche pas le test `vidéo` | `formats.py:FORMATS:7,53–59` ; `app.py:bars` |
| 2 · Formats par âge | Avec tous les âges présents : 15–24 ans → `#12796C`/cercle ; 25–34 ans → `#477EB2`/losange ; 35 ans et plus → `#B08B50`/carré. **Association positionnelle** : `groupby('age', sort=True)` après filtres, puis `COLORS[j]` ; un âge restant seul prend la première couleur et le cercle | `formats.py:11,63–75` ; `data.py:AGES:29` |
| 2 · Longueur par format et durée YouTube | Plus de 20 min → `#12796C` ; 5 à 20 min → `#477EB2` ; Moins de 5 min → `#B08B50`. Couleur = réponse de durée, pas format | `formats.py:LENGTHS:8,COLORS:11,stacked:22–25,82–83,104–105` |
| 2 · Direct / replay | En direct → `#12796C` ; Replay / différé → `#477EB2`, sur les lignes audio et vidéo | `formats.py:stacked,91–93` |
| 2 · Découverte YouTube | Recommandations à l’accueil, Barre de recherche, Onglet abonnements, Onglet explorer, Notifications, Aucun → `#477EB2`, uniforme | `formats.py:DISCOVERY:9–10,98–100` |
| 2 · Quatrième couleur déclarée | `#8B769C` à l'indice 3 de `COLORS` ; aucune trace des appels actuels ne l'utilise (trois âges au plus, trois durées, deux modes direct/replay) | `formats.py:11,22–25,63–67,82–105` |
| 3 · Acceptation moyenne | Publications fausses et Publications vraies → `#12796C` toutes deux | `judgments.py:54–57` ; `judgments_data.py:acceptance:125–128` ; `app.py:bars` |
| 3 · Acceptation par public, optionnelle | Publications fausses → `#B06F54`/cercle ; Publications vraies → `#12796C`/losange. Couleur = statut de vérité dans l'étude | `judgments.py:59–75` |
| 3 · Jugements par publication | Inexacte → `#A96348` ; Plutôt inexacte → `#CF9E88` ; Plutôt exacte → `#83B5A8` ; Exacte → `#12796C`. Couleur = jugement déclaré, **pas vérité** ; réponses inexactes placées à gauche | `judgments.py:85–102` |
| 3 · Exactitude × certitude | Correct / certain → `#12796C` ; Correct / incertain → `#83B5A8` ; Incorrect / certain → `#A96348` ; Incorrect / incertain → `#CF9E88`. Ordre produit par l'adaptateur, puis couleurs affectées par `zip` | `judgments.py:110–124` ; `judgments_data.py:correctness:131–140` |
| 3 · Critères (premier ou top 3) | Images / vidéo → `#477EB2` par la règle de libellé ; La source, Présentation / titre / photo, Élément de fact-checking, Sujet de l’information, Qualité de rédaction, Connaissances personnelles, Autre → `#6C8579` | `judgments.py:127–132` ; `judgments_data.py:CRITERIA:19–20` ; `app.py:bars` |
| 4 · Vérification, partage antérieur, réaction principale, exposition | Toutes les modalités des quatre distributions → `#12796C`, uniforme. Aucun libellé de `specs` ne déclenche le bleu ; pas de code couleur vrai/faux dans le partage antérieur | `behaviour.py:specs:31–34,38–42` ; `app.py:bars` |

**Écarts sémantiques constatés.** Les publications fausses sont vertes dans le résumé et brunes dans la comparaison ; un âge change de couleur selon les groupes restant après filtres. Le vert `#12796C` sert d'accent d'interface, de couleur uniforme, de vague 2025, d'âge, de durée longue, de direct, de statut vrai, de jugement « Exacte » et d'état « Correct / certain ». Le bleu `#477EB2` couvre médias sociaux/vidéo, plateformes générales, critère vidéo, âge, durée moyenne et replay ; le brun `#8A7562` couvre chevauchement et vague 2023. Les deux teintes vertes/brunes de Jugements passent du jugement déclaré à la correction/certitude. Ces constats décrivent les associations ci-dessus, sans présumer d'une intention de design.

## 2. Typographie et hiérarchie

| Usage | Élément / réglage actuel | Référence |
|---|---|---|
| Titre global | `st.title('Information & publics')` ; CSS `h1` à `2.1rem!important`, espacement des lettres `-.04em` | `app.py:12,41` |
| Titre de sidebar | `st.header` ; aucune taille `h2` personnalisée | `app.py:66` ; `judgments.py:25` ; `behaviour.py:13` |
| Titre de rubrique et titres des quatre blocs | Tous en `st.subheader` ; CSS `h3` à `1.1rem!important` : même niveau et taille pour rubrique et blocs dans les quatre panneaux | `app.py:12,90,105–128` ; `formats.py:42,53–96` ; `judgments.py:41,54–127` ; `behaviour.py:23,40` |
| Valeurs principales | `st.metric` (aussi via colonnes) ; CSS `stMetricValue` à `1.65rem`. P1 : effectifs/vagues ; P2 : effectifs ; P3 : effectif et nombres de posts ; P4 : pourcentages ou « Base insuffisante ». Taille des labels non fixée | `app.py:13,92–95` ; `formats.py:47–49` ; `judgments.py:43–46` ; `behaviour.py:26–30` |
| Sous-titres, bases, dates, réserves | `st.caption` sans taille propre fixée ; messages `st.info`, `st.warning`, `st.error` hérités de Streamlit | `app.py:42,91,97,144–149` ; `formats.py:43–46,stacked:34–37` ; `judgments.py:42,47–50,123–124` ; `behaviour.py:24–25,30,43` |
| Texte secondaire / sources | `st.markdown` en gras pour les deux questions YouTube et « Affirmation présentée » ; liens Markdown dans les expanders ; `st.write` pour les explications. Aucun titre Markdown `#`/`##`/`###` dans le code d'interface | `formats.py:98,103,108–115` ; `judgments.py:105,136–144` ; `app.py:175–182` ; `behaviour.py:45–47` |
| Texte Plotly des barres communes | `layout.font`: Arial, taille **12**, couleur `#233B35` ; étiquettes `text` à une décimale, à l'extérieur. Pas de taille spécifique pour axes, ticks, légende ou texte de barre | `app.py:bars:23–28` |
| Texte Plotly des autres graphiques | Aucun `layout.font`, `title.font.size`, `tickfont.size`, `legend.font.size`, `textfont.size` ni taille d'annotation explicite ; aucun titre Plotly ni objet `annotations` ajouté. Légendes horizontales ; empilées Formats : `y=-.25`, ailleurs position non fixée | `app.py:153–166` ; `formats.py:stacked:24–32,66–74` ; `judgments.py:70–74,94–100,116–121` |
| Étiquettes internes | Formats : entiers (`.0f`), seulement si valeur ≥ 9 % ; exactitude/certitude : une décimale (`.1f`), seulement si valeur > 7 % ; blanc dans les deux cas. Pas d'étiquette `text` dans les points et le divergent | `formats.py:26–27` ; `judgments.py:94–96,117–118` |
| Autre CSS | Conteneur : padding haut `2rem`, largeur max `1480px` ; wrappers de blocs : rayon `12px` ; aucune famille de police CSS ajoutée | `app.py:10–15` |

**Incohérences à examiner, sans taille supposée :** seule la famille de graphiques `bars` fixe Arial/12, les autres héritent des styles ; leur écart réel de taille dépend du rendu. La taille effective des captions, labels, ticks et légendes n'est pas définie dans ces fichiers. La rubrique et ses sous-blocs partagent `st.subheader` ; le sous-niveau YouTube utilise du gras. Les valeurs combinent entiers et décimales, ainsi que deux seuils d'affichage différents dans les empilées (références du tableau).

## 3. Infobulles actuelles et écart à T2

Tous les graphiques utilisent `go.Bar`/`go.Scatter`, pas Plotly Express : **aucun `hover_data`**. Voici les chaînes `hovertemplate` exactes ; `<extra></extra>` retire le cartouche secondaire, tandis que `%{fullData.name}` y montre le nom de série lorsqu'il est dans `<extra>`.

| ID | `hovertemplate` exact | Source |
|---|---|---|
| H1 | `%{y}<br>%{x:.1f} % · n = %{customdata[0]}<extra></extra>` | `app.py:bars:24` |
| H2 | `%{y}<br>%{x:.1f} % · n=%{customdata[0]}<extra>%{fullData.name}</extra>` | `app.py:163` |
| H3 | `%{y}<br>%{fullData.name} : %{x:.1f} % · n=%{customdata[0]}<extra></extra>` | `formats.py:stacked:28` |
| H4 | `%{y} : %{x:.1f} %<extra>%{fullData.name}</extra>` | `formats.py:68` |
| H5 | `%{y}<br>%{x:.1f} %<extra>%{fullData.name}</extra>` | `judgments.py:72` |
| H6 | `%{y}<br>%{fullData.name} : %{customdata[0]:.1f} % · n=%{customdata[1]}<extra></extra>` | `judgments.py:96` |
| H7 | `%{fullData.name} : %{x:.1f} %<extra></extra>` | `judgments.py:119` |

Lecture T2 ([BACKLOG.md](../BACKLOG.md), ligne T2) : valeur, unité, question source, terrain, base éligible, n non pondéré, pondération. **Toutes les infobulles affichent une valeur et `%`, mais aucune ne précise la question source (code/libellé complet), la définition de la base éligible ou la pondération.** Un nom de catégorie ou de groupe ne remplace pas ces métadonnées ; `n` est affiché sans mention explicite « non pondéré ». Le terrain est absent sauf l'année dans H2 ; même H2 ne donne pas les dates du terrain. Ces manques communs s'appliquent à chaque ligne ci-dessous.

| Graphique(s), couverture complète | Infobulle et champs effectivement montrés | Complément manquant / limite pour T2 | Référence d'appel |
|---|---|---|---|
| P1 · Canaux ; canal préféré ; plateformes générales ; chevauchement | H1 : modalité `y`, taux `x`, `customdata[0]=n` | Manques communs ; aucun terrain | `app.py:108,115,125,141` |
| P1 · Historique | H2 : canal, taux, n valide de la vague, série « Terrain 2023/2025 ». Segments : `hoverinfo='skip'`, aucune infobulle | Manques communs ; année seule, dates absentes | `app.py:156–163` |
| P2 · Formats privilégiés (sans comparaison) | H1 : format, taux, n | Manques communs ; aucun terrain | `formats.py:59` |
| P2 · Formats par âge (option) | H4 : format, taux ; cartouche `fullData.name` = âge + `n={len(group)}` | n du groupe dans le nom de série, pas champ n valide par point ; manques communs ; aucun terrain | `formats.py:63–68` |
| P2 · Longueur par format ; direct/replay ; durée YouTube | H3 : ligne `group` (format ou YouTube), réponse `fullData.name`, taux, n valide | Manques communs ; aucun terrain | `formats.py:83,93,105` |
| P2 · Découverte YouTube | H1 : mode de découverte, taux, n valide | Manques communs ; aucun terrain | `formats.py:100` |
| P3 · Acceptation moyenne | H1 : Publications fausses/vraies, taux moyen, n personnes | Manques communs ; unité `%` seule n'explicite pas la moyenne par personne ; aucun terrain | `judgments.py:57` |
| P3 · Acceptation par public (option) | H5 : groupe `y` comprenant `n={len(g)}`, taux ; cartouche Publications fausses/vraies | n du groupe dans le libellé ; moyenne non explicitée ; manques communs ; aucun terrain | `judgments.py:64,68–72` |
| P3 · Jugements par publication | H6 : affirmation abrégée `claim`, réponse, taux **positif** via `customdata[0]`, n via `[1]` | Formulation complète et statut vrai/faux absents de l'infobulle (disponibles via sélecteur/caption) ; manques communs ; aucun terrain | `judgments.py:86,93–106` ; `judgments_data.py:SHORT_ITEMS:21–24` |
| P3 · Exactitude × certitude | H7 : état `fullData.name`, taux moyen | **Aucun n**, aucun jeu vrai/faux ni terrain dans l'infobulle ; moyenne non explicitée ; manques communs | `judgments.py:111–124` |
| P3 · Critères (premier / top 3) | H1 : critère, taux, n | Mode premier/top 3 absent de l'infobulle ; manques communs ; aucun terrain | `judgments.py:128–132` |
| P4 · Vérification FAKE3B ; partage FAKE3 ; réaction FAKE2 ; exposition FAKE1 | H1 : réponse, taux, n valide propre à la question | Manques communs ; aucun code FAKE ni terrain dans l'infobulle | `behaviour.py:31–43` |

**Sens de n et informations hors survol.** `data.py:estimate:168–175` compte les réponses non manquantes après filtres (n non pondéré) et calcule le taux avec `weight`. `judgments_data.py:mean_result:113–128,correctness:131–140` compte des personnes et pondère leurs moyennes. Les champs `weight_base`/`weight_numerator` calculés ne sont pas injectés dans les infobulles. `bars` retire les taux masqués ; les autres graphiques reçoivent des taux nuls/absents, sans valeur publiée sous n < 50 (`app.py:19,30–33` ; adaptateurs précités).

Dates, pondération et explications des bases existent dans les captions/expanders, sans constituer des champs d'infobulle : `app.py:91,112–117,175–182` ; `formats.py:43–46,77–115` ; `judgments.py:42,55,106,123–144` ; `behaviour.py:24,30–47`. La réaction FAKE2 a sa propre base valide ; les autres bases conditionnelles ne doivent pas être confondues avec l'effectif sélectionné.

## 4. Points à discuter (D1)

**Propositions et questions pour revue collective uniquement — aucune décision ni refonte engagée.**

| Sujet | Options / question à examiner par l'équipe | Constat de départ |
|---|---|---|
| Sémantique | Conserver des palettes locales avec légendes explicites, ou convenir d'associations stables entre vues ? Souhaite-t-on garder la règle fondée sur les mots du libellé ? | Réemplois de couleurs, « Vidéo »/« vidéo » et faux verts/bruns (§1) |
| Accessibilité | Vérifier les palettes actuelles sous simulations de déficiences de vision des couleurs et en niveaux de gris ; discuter des symboles ou libellés complémentaires | Symboles déjà distincts dans les points, couleurs seules dans les empilées (§1) |
| Contraste | Mesurer le contraste du texte blanc sur chaque segment, du texte de thème sur les deux fonds et des petits textes dans le navigateur ; examiner les fonds hérités avant de conclure | `white`, fonds et textes explicites, transparence/héritage (§1) ; pas d'audit de contraste réalisé ici |
| Hiérarchie | Distinguer ou conserver le même niveau pour titre de rubrique et de bloc ? Harmoniser ou justifier police, taille et précision des valeurs Plotly ? | `st.subheader` commun, Arial/12 seulement dans `bars`, seuils 9 % / 7 % (§2) |
| Stabilité / contexte | Fixer l'association âge/couleur indépendamment des filtres ? Quelle place donner aux futures métadonnées T2 pour garder une lecture claire ? | Couleurs d'âge positionnelles (§1), champs manquants au survol (§3) |

Ces questions préparent D1 ; [PROJECT_SCOPE_DECISION.md](../PROJECT_SCOPE_DECISION.md) reste un document de propositions, sans validation implicite du périmètre analytique par cet inventaire.

## 5. Décision appliquée (7 décembre 2026)

Choix rendus dans le code après relecture des graphiques, sans modifier les effectifs, les poids ni la règle n < 50. Les couleurs vivent dans `palette.py`.

**Couleur par défaut.** Toutes les barres d'une seule série utilisent le teal du thème `#12796C` (`NEUTRAL`). La règle qui bleuissait un libellé contenant `sociaux` ou `vidéo` a été retirée, de même que les couleurs ad hoc du canal préféré (`#6C8579`), des plateformes (`#477EB2`) et du chevauchement (`#8A7562`). Une couleur différente n'apparaît que si elle encode une catégorie, avec légende ou libellé.

**Couleurs conservées, toujours les mêmes d'un graphique à l'autre :**

| Sens | Couleurs et signes | Où |
|---|---|---|
| Vague 2023 vs 2025 | 2023 `#8A7562` + cercle ouvert ; 2025 `#12796C` + losange ; liaison `#BCCAC4` | Historique des canaux comparables |
| Publications fausses vs vraies | Fausses `#B06F54` + cercle ; vraies `#12796C` + losange | Comparaison d'acceptation (le résumé à deux barres reste neutre : les libellés suffisent) |
| Jugement déclaré, échelle ordonnée | Exacte `#12796C` ; Plutôt exacte `#83B5A8` ; Plutôt inexacte `#CF9E88` ; Inexacte `#A96348` | Graphique divergent par publication |
| Exactitude × certitude, même polarité | Correct / certain `#12796C` ; Correct / incertain `#83B5A8` ; Incorrect / certain `#A96348` ; Incorrect / incertain `#CF9E88` | Barre empilée |
| Âge, association stable (plus selon la position après filtre) | 15–24 `#12796C` + cercle ; 25–34 `#477EB2` + losange ; 35+ `#B08B50` + carré | Formats par âge |
| Durée, ordre long → court | Plus de 20 min `#12796C` ; 5 à 20 min `#477EB2` ; Moins de 5 min `#B08B50` | Longueur par format et durée YouTube |
| Direct / replay | En direct `#12796C` ; Replay / différé `#477EB2` | Direct ou à la demande |

**Infobulles.** Le texte n'est plus coupé à 38 caractères mais à 68. La valeur pondérée est en gras sur la première ligne ; l'enquête et le terrain, puis l'effectif et la pondération, partagent une ligne. Les colonnes exportées restent du texte brut, sans balises.

**Note Formats / YouTube.** Le bandeau d'avertissement en tête de rubrique a été retiré. L'information figure en petite légende sous « S'informer sur YouTube », et demeure dans l'encadré Sources.

**Affirmation testée.** Le thème court, le libellé intégral (« Affirmation présentée ») et le statut ARCOM (FAUSSE / VRAIE) sont affichés au-dessus du graphique, pour les dix publications, y compris après un basculement Fausses / Vraies.
