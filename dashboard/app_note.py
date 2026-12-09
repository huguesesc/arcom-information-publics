"""Version ciblée pour la note ARCOM : migration vers les réseaux sociaux, qualité de l'information, recommandations.

Tout est descriptif : pourcentages pondérés et comparaisons simples (aucune régression, aucun intervalle
de confiance, aucun test). Un groupe de moins de 50 personnes n'affiche aucun pourcentage.

Trois rubriques, dans l'ordre de la note (voir docs/plan_note.md) :
  1 · Migration            : où s'informent les jeunes et les autres, et comment cela évolue
  2 · Problème de qualité  : exposition aux fausses informations, vérification, jugements corrects
  3 · Recommandations      : bandeaux de vérification (comparaison avec / sans) et formats
Le tableau de bord complet (dashboard/app.py) n'est pas modifié par ce fichier.
"""
import os
os.environ['NOTE_MODE'] = '1'

import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from hover import customdata, template
from palette import NEUTRAL, WAVE, TEXT, HOVERLABEL, AGE
from data import AGES, SOURCE_URL, CACHE, load_snapshot
import judgments_data as jd
import judgments as J
import note_tables as nt
from formats import LENGTHS, stacked
from palette import LENGTH

st.set_page_config(page_title='Information & publics · note ARCOM', page_icon='◉', layout='wide')
st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1380px}
h1{font-size:2.1rem!important;letter-spacing:-.04em}h3{font-size:1.1rem!important}
div[data-testid="stMetricValue"]{font-size:1.65rem}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:12px}
</style>''', unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def prepare_cloud_data():
    from bootstrap import prepare_local_data
    return prepare_local_data()


def ensure_official_data():
    from bootstrap import needs_preparation
    error_intro = (
        "Impossible de préparer les données officielles. "
        "Vérifiez que l'application peut télécharger les fichiers data.gouv.fr "
        "et que leur empreinte SHA256 correspond à data_sources.json."
    )
    try:
        if needs_preparation():
            with st.status('Préparation des données officielles ARCOM…', expanded=True) as status:
                status.write('Téléchargement, vérification SHA256 et construction des caches…')
                prepare_cloud_data()
                status.update(label='Données officielles prêtes', state='complete')
        else:
            prepare_cloud_data()
    except Exception as exc:
        st.error(f'{error_intro}\n\n{exc}')
        st.stop()


ensure_official_data()


@st.cache_data(show_spinner=False)
def barometer():
    try:
        snapshot = load_snapshot()
    except Exception as exc:
        if not CACHE.exists():
            raise
        snapshot = json.loads(CACHE.read_text(encoding='utf-8'))
    return {year: pd.DataFrame(rows) for year, rows in snapshot['waves'].items()}


@st.cache_data(show_spinner=False)
def _survey_cached(_schema='cred-fc-v2'):
    try:
        snapshot = jd.load_snapshot()
    except Exception:
        if not jd.CACHE.exists():
            raise
        snapshot = json.loads(jd.CACHE.read_text(encoding='utf-8'))
    if jd.missing_columns(snapshot):
        # Le fichier de cache local est ancien ou incomplet : on le reconstruit depuis la source officielle.
        snapshot = jd.rebuild()
    return pd.DataFrame(snapshot['records']), snapshot['labels']


def survey():
    """Enquête fausses informations, avec les colonnes CRED_* (jugements) et FC_* (étiquette tirée au hasard).

    Contrôle fait à chaque exécution, hors cache Streamlit : un résultat gardé en mémoire par une
    ancienne version du code (sans ces colonnes) est écarté et recalculé.
    """
    full, labels = _survey_cached()
    if jd.missing_columns({'records': [dict.fromkeys(full.columns)]}):
        _survey_cached.clear()
        snapshot = jd.rebuild()
        full, labels = pd.DataFrame(snapshot['records']), snapshot['labels']
    return full, labels


def fr(x, digits=1):
    return f'{x:.{digits}f}'.replace('.', ',')


def value(table, row, series=None, column='row'):
    sub = table[table[column] == row]
    if series is not None:
        sub = sub[sub.series == series]
    return None if sub.empty or pd.isna(sub.percent.iloc[0]) else float(sub.percent.iloc[0])


LAYOUT = dict(hoverlabel=HOVERLABEL, margin=dict(l=0, r=20, t=10, b=20), paper_bgcolor='rgba(0,0,0,0)',
              plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Arial', size=12, color=TEXT))


def dots(table, styles, key, height=None, order=None, legend_below=False):
    """Un point par (ligne, série). La couleur et la forme identifient la série."""
    fig = go.Figure()
    for series, (color, symbol) in styles.items():
        sub = table[(table.series == series) & table.percent.notna()]
        fig.add_trace(go.Scatter(x=sub.percent, y=sub.row, mode='markers', name=series,
            marker=dict(color=color, size=11, symbol=symbol), customdata=customdata(sub),
            hovertemplate=template('%{y}<br>%{fullData.name}')))
    rows = order or list(dict.fromkeys(table.row))
    fig.update_layout(**LAYOUT, height=height or max(260, 46 * len(rows) + 80),
        xaxis=dict(range=[0, 100], ticksuffix=' %'),
        yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=rows, automargin=True),
        legend=dict(orientation='h', y=-0.15 if legend_below else 1.05, yanchor='top' if legend_below else 'bottom'))
    st.plotly_chart(fig, width='stretch', key=key, config={'displayModeBar': False})


def age_styles(table):
    return {s: AGE[s.split(' · ')[0]] for s in dict.fromkeys(table.series)}


def bars(table, key, colors=None):
    shown = table[table.percent.notna()]
    fig = go.Figure(go.Bar(x=shown.percent, y=shown.row, orientation='h',
        marker_color=[(colors or {}).get(r, NEUTRAL) for r in shown.row],
        text=[f'{v:.1f} %' for v in shown.percent], textposition='outside',
        customdata=customdata(shown), hovertemplate=template()))
    fig.update_layout(**LAYOUT, height=max(190, 52 * len(shown) + 60),
        xaxis=dict(range=[0, 100], ticksuffix=' %', tickvals=[0, 25, 50, 75, 100]),
        yaxis=dict(autorange='reversed', automargin=True))
    st.plotly_chart(fig, width='stretch', key=key, config={'displayModeBar': False})


def csv_button(label, tables, name, key):
    frames = [t.assign(vue=v) for v, t in tables.items()]
    st.download_button(label, pd.concat(frames, ignore_index=True).to_csv(index=False).encode('utf-8-sig'),
                       name, 'text/csv', key=key)


def footer(extra=''):
    st.caption('Résultats pondérés · groupe de moins de 50 personnes : pourcentage masqué · '
               'la taille de chaque groupe (n) figure dans la légende ou au survol. ' + extra)


# ---------------------------------------------------------------- 1 · Migration
GREY = '#8A8F8C'
AGE_CHOICES = [nt.ALL_AGES] + AGES
MODE_NOW = 'Aujourd’hui (2025)'
MODE_EVOLUTION = 'Évolution 2023→2025'
# Évolution : la couleur ne distingue que l’année (2025 = couleur unique de l’application).
YEAR_COLORS = {'2023': WAVE['2023'], '2025': NEUTRAL}


def simple_bars(table, key, color=NEUTRAL, label_col='row', keep_order=False):
    """Barres horizontales simples : une barre par catégorie, pourcentage écrit au bout de la barre.

    Toutes les barres ont la même couleur : la couleur ne sert pas à distinguer les catégories.
    """
    if not keep_order:
        table = table.sort_values('percent', ascending=False, na_position='last', kind='stable')
    shown = table[table.percent.notna()]
    masked = table[table.percent.isna()]
    fig = go.Figure(go.Bar(
        x=shown.percent, y=shown[label_col], orientation='h', marker_color=color, showlegend=False,
        text=[f'{fr(v)} %' for v in shown.percent], textposition='outside', cliponaxis=False,
        customdata=customdata(shown), hovertemplate=template()))
    fig.update_layout(**LAYOUT, height=max(220, 36 * len(table) + 70), bargap=0.35,
        xaxis=dict(range=[0, 100], ticksuffix=' %', tickvals=[0, 25, 50, 75, 100]),
        yaxis=dict(autorange='reversed', automargin=True))
    fig.update_layout(margin=dict(l=0, r=60, t=10, b=20))
    st.plotly_chart(fig, width='stretch', key=key, config={'displayModeBar': False})
    if len(masked):
        st.caption('Masqué (moins de 50 personnes) : ' + ', '.join(masked[label_col].astype(str)))


def pct(table, row):
    sub = table[table.row == row]
    return None if sub.empty or pd.isna(sub.percent.iloc[0]) else float(sub.percent.iloc[0])


def show_migration():
    frames = barometer()
    st.subheader('Les jeunes s’informent d’abord sur les réseaux sociaux, leurs aînés devant la télévision')
    st.caption('Baromètre ARCOM « Les Français et l’information » · barres horizontales, pourcentage pondéré')

    f1, f2, _ = st.columns([2, 3, 2])
    with f1:
        age = st.selectbox('Âge', AGE_CHOICES, index=1, key='m_age')
    with f2:
        mode = st.radio('Affichage du graphique 1.1', [MODE_NOW, MODE_EVOLUTION], horizontal=True, key='m_mode')
    evolution = mode == MODE_EVOLUTION
    who = 'tous âges' if age == nt.ALL_AGES else age
    frame = nt.select_age(frames['2025'], age)
    st.caption(f'Public affiché : {who} · n={len(frame)} personnes en 2025')

    a23 = nt.daily_channels(nt.select_age(frames['2023'], age), '2023')
    daily = nt.daily_channels(frame, '2025')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1.1 Canaux utilisés chaque jour pour s’informer')
        if not evolution:
            st.caption('Plusieurs canaux possibles par personne · terrain 2025.')
            simple_bars(daily, 'note_daily')
            s, t = pct(daily, 'Réseaux sociaux'), pct(daily, 'Télévision')
            if None not in (s, t):
                lead = 'devant' if s > t else 'derrière'
                st.markdown(f'**Lecture.** {who.capitalize()} (2025) : {fr(s)} % s’informent chaque jour sur les réseaux sociaux, '
                            f'{lead} la télévision ({fr(t)} %).')
        else:
            st.caption('Deux barres par canal : 2023 et 2025 · plusieurs canaux possibles par personne.')
            order23 = a23.assign(series='2023')
            order25 = daily.assign(series='2025')
            evo = pd.concat([order23, order25], ignore_index=True)
            rows = list(daily.row)  # ordre 2025, du plus utilisé au moins utilisé
            evo['row'] = pd.Categorical(evo.row, categories=rows, ordered=True)
            evo = evo.sort_values(['row', 'series'], kind='stable')
            evo['row'] = evo.row.astype(str)
            grouped_bars(evo, ['2023', '2025'], YEAR_COLORS, 'note_daily_evo')
            bits = []
            for ch in list(daily.row):
                v3, v5 = pct(a23, ch), pct(daily, ch)
                if None not in (v3, v5):
                    bits.append(f'{ch.lower()} {fr(v3)} % → {fr(v5)} %')
            if bits:
                st.markdown(f'**Évolution 2023 → 2025 ({who}), usage quotidien :** ' + ' ; '.join(bits) + '.')
            st.caption('Comparaison indicative : deux enquêtes distinctes, saisons différentes. '
                       'Terrain 2023 : 133 personnes n’ont pas répondu pour les canaux en ligne (médias uniquement en ligne, '
                       'moteurs de recherche, portails d’actualité, réseaux sociaux, plateformes vidéo) ; ces barres portent sur les réponses valides. '
                       'L’IA conversationnelle n’était pas proposée en 2023.')

    exports = {'Canaux quotidiens 2025': daily.assign(annee='2025', age=age),
               'Canaux quotidiens 2023': a23.assign(annee='2023', age=age)}
    with right, st.container(border=True):
        st.subheader('1.2 Canal préféré pour s’informer')
        st.caption('Un seul canal préféré par personne · terrain 2025 seulement (question absente en 2023).')
        pref = nt.preferred_channels(frame)
        simple_bars(pref, 'note_pref')
        s, t = pct(pref, 'Réseaux sociaux'), pct(pref, 'Télévision')
        if None not in (s, t):
            st.markdown(f'**Lecture.** Les réseaux sociaux sont le canal préféré de {fr(s)} % '
                        f'({who}) ; la télévision de {fr(t)} %.')
        exports['Canal préféré 2025'] = pref.assign(age=age)

    with st.container(border=True):
        st.subheader('1.3 Réseaux et plateformes utilisés chaque jour')
        st.caption('Usage quotidien en général, tous motifs confondus, pas uniquement l’actualité · terrain 2025 seulement.')
        plat = nt.platforms_daily(frame)
        simple_bars(plat, 'note_plat')
        top = plat[plat.percent.notna()].head(4)
        if len(top):
            st.markdown('**Lecture.** Les plus utilisées chaque jour (' + who + ') : '
                        + ', '.join(f'{r.row} {fr(r.percent)} %' for r in top.itertuples()) + '.')
        exports['Plateformes 2025'] = plat.assign(age=age)

    csv_button('Télécharger les chiffres affichés (CSV)', exports, 'migration.csv', 'note_csv_1')
    footer(f'Source : [ARCOM — baromètre]({SOURCE_URL}).')


# ---------------------------------------------------------------- 2 · Problème de qualité
def show_quality():
    full, labels = survey()
    st.subheader('Beaucoup sont exposés aux fausses informations, peu vérifient, et beaucoup se trompent')
    st.caption('Enquête ARCOM « Les Français et les fausses informations » · 14–26 novembre 2025 · '
               f'n={len(full)} · 10 publications testées (7 fausses, 3 vraies)')
    expo = nt.exposure_by_age(full)
    measures = list(nt.MEASURES)
    cols = st.columns(3)
    for col, label in zip(cols, measures):
        field, accepted = nt.MEASURES[label]
        from data import estimate
        col.metric(label, f'{fr(estimate(full, field, accepted)["percent"])} %')

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('2.1 Exposition, partage et vérification, par âge')
        styles = {measures[0]: ('#B06F54', 'circle'), measures[1]: ('#477EB2', 'diamond'), measures[2]: ('#12796C', 'square')}
        dots(expo, styles, 'note_expo', legend_below=True, height=430)
        young = expo[expo.row.str.startswith('15–24')]
        old = expo[expo.row.str.startswith('60')]
        y, o = value(young, young.row.iloc[0], measures[0]), value(old, old.row.iloc[0], measures[0])
        if None not in (y, o):
            st.markdown(f'**Lecture.** {fr(y)} % des 15–24 ans voient de fausses informations au moins chaque semaine, '
                        f'contre {fr(o)} % des 60 ans et plus.')
    with right, st.container(border=True):
        st.subheader('2.2 Part des personnes qui ont correctement jugé chaque publication')
        st.caption('Fausse : correcte si jugée « plutôt inexacte » ou « inexacte ». Vraie : correcte si jugée « exacte » ou « plutôt exacte ».')
        items, overall = J.correct_items(full, labels), J.correct_overall(full)
        st.plotly_chart(J.correct_figure(items, overall), key='note_correct', width='stretch', config={'displayModeBar': False})
        f_ = overall[overall.channel == J.CORRECT_FALSE].percent.iloc[0]
        t_ = overall[overall.channel == J.CORRECT_TRUE].percent.iloc[0]
        fi = items[(items.statut == 'Fausse') & items.percent.notna()]
        st.markdown(f'**Lecture.** En moyenne, {fr(f_)} % jugent correctement les publications fausses et {fr(t_)} % les publications vraies ; '
                    f'selon la publication fausse, de {fr(fi.percent.min())} % à {fr(fi.percent.max())} %.')

    with st.container(border=True):
        st.subheader('2.3 Selon le canal préféré pour s’informer')
        st.caption('Seuls les canaux préférés par au moins 50 personnes sont affichés. Comparaison simple : elle ne prouve pas que le canal est la cause.')
        pref = nt.by_preferred_channel(full)
        styles = {measures[0]: ('#B06F54', 'circle'), nt.CORRECT_FALSE_SHARE: ('#12796C', 'diamond')}
        dots(pref, styles, 'note_pref_quality', legend_below=True, height=400)
        soc = [r for r in pref.row.unique() if r.startswith('Réseaux sociaux')][0]
        tel = [r for r in pref.row.unique() if r.startswith('Télévision')][0]
        vals = [value(pref, soc, measures[0]), value(pref, tel, measures[0]),
                value(pref, soc, nt.CORRECT_FALSE_SHARE), value(pref, tel, nt.CORRECT_FALSE_SHARE)]
        if None not in vals:
            st.markdown(f'**Lecture.** Ceux qui préfèrent les réseaux sociaux sont plus exposés chaque semaine ({fr(vals[0])} % contre {fr(vals[1])} % pour la télévision) '
                        f'et jugent un peu moins souvent les fausses publications comme fausses ({fr(vals[2])} % contre {fr(vals[3])} %).')
    csv_button('Télécharger les chiffres de cette rubrique (CSV)',
               {'Exposition par âge': expo, 'Jugements corrects par publication': items,
                'Jugements corrects moyenne': overall, 'Par canal préféré': pref}, 'qualite.csv', 'note_csv_2')
    footer(f'Source : [ARCOM — enquête fausses informations]({jd.URL}).')


# ---------------------------------------------------------------- 3 · Recommandations
BANNER_COLORS = {'Sans étiquette': GREY, 'Bandeau de vérification': NEUTRAL, 'Note de la communauté': '#B08B50'}
LABEL_CHOICES = ['Bandeau de vérification', 'Note de la communauté', 'Sans étiquette']


def grouped_bars(table, order, colors, key):
    """Barres horizontales groupées : une ligne par publication, une barre par étiquette, pourcentage écrit au bout."""
    fig = go.Figure()
    for label in order:
        sub = table[(table.series == label) & table.percent.notna()]
        fig.add_trace(go.Bar(x=sub.percent, y=sub.row, orientation='h', name=label,
            marker_color=colors.get(label, NEUTRAL) if len(order) > 1 else NEUTRAL,
            text=[f'{fr(v)} %' for v in sub.percent], textposition='outside', cliponaxis=False,
            customdata=customdata(sub), hovertemplate=template('%{y}<br>%{fullData.name}')))
    rows = list(dict.fromkeys(table.row))
    fig.update_layout(**LAYOUT, barmode='group', bargap=0.3, bargroupgap=0.08,
        height=max(260, 34 * len(rows) * len(order) + 90),
        xaxis=dict(range=[0, 100], ticksuffix=' %', tickvals=[0, 25, 50, 75, 100]),
        yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=rows, automargin=True),
        legend=dict(orientation='h', y=1.04, yanchor='bottom'), showlegend=len(order) > 1)
    fig.update_layout(margin=dict(l=0, r=60, t=30, b=20))
    st.plotly_chart(fig, width='stretch', key=key, config={'displayModeBar': False})


def duration_bars(table, key):
    """Durée préférée : une barre horizontale par durée, dans l’ordre long → court."""
    t = table.rename(columns={'response': 'row'})
    simple_bars(t, key, keep_order=True)


def show_recommendations():
    full, _ = survey()
    frames = barometer()
    st.subheader('Deux pistes pour l’ARCOM : étiqueter sur les plateformes, produire dans les formats où vont les publics')

    with st.container(border=True):
        st.subheader('3.1 Les bandeaux de vérification : moins de personnes croient aux fausses publications')
        st.caption('Dans l’enquête, chaque personne voyait chaque publication au hasard avec un bandeau de vérification, une note de la communauté ou sans étiquette : '
                   'les groupes sont donc comparables. Part qui juge exactes les fausses publications 1 à 6.')
        try:
            pooled = nt.banner_pooled(full)
            chosen = st.multiselect('Étiquettes à comparer, publication par publication', LABEL_CHOICES,
                                    default=['Bandeau de vérification', 'Sans étiquette'], key='r_labels')
            order = [l for l in LABEL_CHOICES if l in chosen] or ['Sans étiquette']
            post = nt.banner_by_post(full, labels=tuple(order))
            left, right = st.columns([2, 3], gap='large')
            with left:
                st.markdown('**Ensemble des six fausses publications**')
                simple_bars(pooled, 'note_banner', keep_order=True)
                st.caption('n = nombre de jugements (personnes × publications).')
            with right:
                st.markdown('**Publication par publication**')
                grouped_bars(post, order, BANNER_COLORS, 'note_banner_post')
            b, n_ = value(pooled, 'Bandeau de vérification'), value(pooled, 'Sans étiquette')
            wide = nt.banner_by_post(full).pivot(index='row', columns='series', values='percent')
            lower = int((wide['Bandeau de vérification'] < wide['Sans étiquette']).sum())
            if None not in (b, n_):
                st.markdown(f'**Lecture.** Avec un bandeau, {fr(b)} % jugent exactes les fausses publications, contre {fr(n_)} % sans étiquette '
                            f'(soit {fr(n_ - b)} points de moins) ; le bandeau est plus bas pour {lower} publication(s) sur {len(wide)}. '
                            'La différence est modeste. La note de la communauté ne fait pas reculer la croyance.')
        except Exception as exc:
            pooled = post = None
            st.warning('La comparaison des bandeaux n’a pas pu être calculée avec les données disponibles sur ce serveur. '
                       f'Détail technique : {type(exc).__name__} : {exc}')
        st.info('**Recommandation.** L’ARCOM, comme coordinateur des services numériques, peut pousser les plateformes à afficher '
                'un bandeau de vérification sur les contenus signalés comme faux.')

    with st.container(border=True):
        st.subheader('3.2 Formats : la vidéo pour les jeunes, l’audio pour les plus âgés')
        st.warning('Limite des données : le baromètre ne mesure pas les podcasts ni la vidéo courte comme formats à part. '
                   '« Audio / son » (2023) et « Moins de 5 min » (2023 ; YouTube en 2025) sont les repères les plus proches. '
                   'Les formats ne figurent que dans le terrain 2023.')
        age = st.selectbox('Âge', AGE_CHOICES, key='r_age')
        who = 'tous âges' if age == nt.ALL_AGES else age
        old = nt.select_age(frames['2023'], age)
        recent = nt.select_age(frames['2025'], age)
        fmt = nt.formats_preferred(old)
        length = nt.video_length(old)
        yt = nt.youtube_length_one(recent)
        c1, c2, c3 = st.columns(3, gap='large')
        with c1:
            st.markdown(f'**Format privilégié pour s’informer · terrain 2023 · {who}**')
            simple_bars(fmt, 'note_formats')
        with c2:
            st.markdown(f'**Durée préférée pour une vidéo d’information · terrain 2023 · {who}**')
            st.caption('Parmi les personnes qui privilégient la vidéo.')
            duration_bars(length, 'note_length')
        with c3:
            st.markdown(f'**Durée préférée pour s’informer sur YouTube · terrain 2025 · {who}**')
            duration_bars(yt, 'note_yt')
        # Comparaison jeunes / plus âgés en texte, pour ne pas multiplier les séries.
        y_fmt = nt.formats_preferred(frames['2023'][frames['2023'].age == '15–24 ans'])
        o_fmt = nt.formats_preferred(frames['2023'][frames['2023'].age == '35 ans et plus'])
        vals = [pct(y_fmt, 'Vidéo'), pct(o_fmt, 'Vidéo'), pct(y_fmt, 'Audio / son'), pct(o_fmt, 'Audio / son')]
        if None not in vals:
            st.markdown(f'**Lecture.** La vidéo est privilégiée par {fr(vals[0])} % des 15–24 ans et {fr(vals[1])} % des 35 ans et plus ; '
                        f'l’audio par {fr(vals[2])} % et {fr(vals[3])} %. Changez l’âge dans le filtre pour voir les barres de chaque groupe.')
        y_len = nt.video_length(frames['2023'][frames['2023'].age == '15–24 ans']).rename(columns={'response': 'row'})
        o_len = nt.video_length(frames['2023'][frames['2023'].age == '35 ans et plus']).rename(columns={'response': 'row'})
        v1, v2 = pct(y_len, 'Moins de 5 min'), pct(o_len, 'Moins de 5 min')
        if None not in (v1, v2):
            st.markdown(f'**Lecture.** Parmi ceux qui privilégient la vidéo, {fr(v1)} % des 15–24 ans préfèrent les vidéos de moins de 5 minutes, '
                        f'contre {fr(v2)} % des 35 ans et plus.')
        y_yt = nt.youtube_length_one(frames['2025'][frames['2025'].age == '15–24 ans']).rename(columns={'response': 'row'})
        o_yt = nt.youtube_length_one(frames['2025'][frames['2025'].age == '35 ans et plus']).rename(columns={'response': 'row'})
        y1, y2 = pct(y_yt, 'Moins de 5 min'), pct(o_yt, 'Moins de 5 min')
        if None not in (y1, y2):
            st.markdown(f'**Lecture.** Sur YouTube (2025), les moins de 5 minutes sont préférées par {fr(y1)} % des 15–24 ans et {fr(y2)} % des 35 ans et plus : '
                        'pas de différence nette selon l’âge.')
        st.info('**Recommandation.** Demander à l’audiovisuel public d’adapter une partie de ses contenus d’information aux formats où vont les publics : '
                'vidéos courtes pour les jeunes, audio à la demande pour les plus âgés.')
    tables = {'Formats par âge 2023': fmt, 'Durée vidéo 2023': length, 'Durée YouTube 2025': yt}
    if pooled is not None:
        tables = {'Bandeaux : ensemble': pooled, 'Bandeaux : par publication': post, **tables}
    csv_button('Télécharger les chiffres de cette rubrique (CSV)', tables, 'recommandations.csv', 'note_csv_3')
    footer(f'Sources : [ARCOM — enquête fausses informations]({jd.URL}) ; [ARCOM — baromètre]({SOURCE_URL}).')


st.title('Les jeunes s’informent surtout sur les réseaux sociaux : que peut faire l’ARCOM ?')
st.caption('Version ciblée pour la note ARCOM · descriptive : pourcentages pondérés et comparaisons simples')
PAGES = ['1 · Migration', '2 · Problème de qualité', '3 · Recommandations']
page = st.radio('Rubrique', PAGES, horizontal=True)
if page == PAGES[0]:
    show_migration()
elif page == PAGES[1]:
    show_quality()
else:
    show_recommendations()
