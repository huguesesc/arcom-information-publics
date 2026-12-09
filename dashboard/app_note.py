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
from palette import NEUTRAL, CONNECTOR, WAVE, TEXT, HOVERLABEL, AGE, FALSE
from data import SOURCE_URL, CACHE, load_snapshot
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
def survey():
    try:
        snapshot = jd.load_snapshot()
    except Exception:
        if not jd.CACHE.exists():
            raise
        snapshot = json.loads(jd.CACHE.read_text(encoding='utf-8'))
    return pd.DataFrame(snapshot['records']), snapshot['labels']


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
def show_migration():
    frames = barometer()
    recent, old = frames['2025'], frames['2023']
    st.subheader('Les jeunes s’informent d’abord sur les réseaux sociaux, leurs aînés devant la télévision')
    st.caption('Baromètre ARCOM « Les Français et l’information » · terrain 16 juin–23 juillet 2025')
    daily = nt.age_table(recent, nt.DAILY_CHANNELS, 'daily')
    pref = nt.age_table(recent, nt.PREFERRED_CHANNELS, 'preferred')
    plat = nt.age_table(recent, nt.PLATFORMS_SHOWN, 'platform')
    trend = nt.trend(frames)

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1.1 Canaux utilisés chaque jour pour s’informer, par âge')
        st.caption('Plusieurs canaux possibles par personne.')
        dots(daily, age_styles(daily), 'note_daily', order=nt.DAILY_CHANNELS)
        s = value(daily, 'Réseaux sociaux', f'15–24 ans · n={int((recent.age == "15–24 ans").sum())}')
        t = value(daily, 'Télévision', f'15–24 ans · n={int((recent.age == "15–24 ans").sum())}')
        so = value(daily, 'Réseaux sociaux', f'35 ans et plus · n={int((recent.age == "35 ans et plus").sum())}')
        to = value(daily, 'Télévision', f'35 ans et plus · n={int((recent.age == "35 ans et plus").sum())}')
        if None not in (s, t, so, to):
            st.markdown(f'**Lecture.** Chez les 15–24 ans, {fr(s)} % s’informent chaque jour sur les réseaux sociaux '
                        f'et {fr(t)} % par la télévision ; chez les 35 ans et plus, {fr(so)} % et {fr(to)} %.')
    with right, st.container(border=True):
        st.subheader('1.2 Canal préféré pour s’informer, par âge')
        st.caption('Un seul canal préféré par personne.')
        dots(pref, age_styles(pref), 'note_pref', order=nt.PREFERRED_CHANNELS)
        g = lambda ch, age: value(pref, ch, f'{age} · n={int((recent.age == age).sum())}')
        s, t, so, to = g('Réseaux sociaux', '15–24 ans'), g('Télévision', '15–24 ans'), g('Réseaux sociaux', '35 ans et plus'), g('Télévision', '35 ans et plus')
        if None not in (s, t, so, to):
            st.markdown(f'**Lecture.** Les réseaux sociaux sont le canal préféré de {fr(s)} % des 15–24 ans '
                        f'(télévision : {fr(t)} %) et de {fr(so)} % des 35 ans et plus (télévision : {fr(to)} %).')

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1.3 Réseaux et plateformes utilisés chaque jour, par âge')
        st.caption('Usage quotidien en général, tous motifs confondus, pas uniquement l’actualité.')
        dots(plat, age_styles(plat), 'note_plat', order=nt.PLATFORMS_SHOWN)
        st.markdown('**Lecture.** Chez les 15–24 ans, les plateformes d’images et de vidéo (Instagram, Snapchat, TikTok, YouTube) '
                    'sont les plus utilisées au quotidien.')
    with right, st.container(border=True):
        st.subheader('1.4 Évolution 2023 → 2025 : télévision, radio, presse')
        st.caption('Comparaison indicative : deux enquêtes distinctes, saisons différentes. Les canaux en ligne sont exclus '
                   '(133 personnes sans réponse en 2023).')
        rows = list(dict.fromkeys(trend.row))
        fig = go.Figure()
        a, b = trend[trend.wave == '2023'].set_index('row'), trend[trend.wave == '2025'].set_index('row')
        for row in rows:
            if pd.notna(a.percent[row]) and pd.notna(b.percent[row]):
                fig.add_trace(go.Scatter(x=[a.percent[row], b.percent[row]], y=[row, row], mode='lines',
                    line=dict(color=CONNECTOR, width=2), showlegend=False, hoverinfo='skip'))
        for year, symbol in [('2023', 'circle-open'), ('2025', 'diamond')]:
            sub = trend[(trend.wave == year) & trend.percent.notna()]
            fig.add_trace(go.Scatter(x=sub.percent, y=sub.row, mode='markers', name=f'Terrain {year}',
                marker=dict(color=WAVE[year], size=11, symbol=symbol),
                customdata=customdata(sub), hovertemplate=template()))
        fig.update_layout(**LAYOUT, height=520, xaxis=dict(range=[0, 100], ticksuffix=' %'),
            yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=rows, automargin=True),
            legend=dict(orientation='h', y=1.05, yanchor='bottom'))
        st.plotly_chart(fig, width='stretch', key='note_trend', config={'displayModeBar': False})
        tv = lambda y: value(trend[trend.wave == y], 'Télévision · Tous âges')
        ty = lambda y: value(trend[trend.wave == y], 'Télévision · 15–24 ans')
        if None not in (tv('2023'), tv('2025'), ty('2023'), ty('2025')):
            st.markdown(f'**Lecture.** La télévision recule légèrement ({fr(tv("2023"))} % → {fr(tv("2025"))} % tous âges ; '
                        f'{fr(ty("2023"))} % → {fr(ty("2025"))} % chez les 15–24 ans). '
                        'Le contraste est surtout entre générations, pas entre 2023 et 2025.')
    csv_button('Télécharger les chiffres de cette rubrique (CSV)',
               {'Canaux quotidiens par âge 2025': daily, 'Canal préféré par âge 2025': pref,
                'Plateformes par âge 2025': plat, 'Évolution 2023-2025': trend}, 'migration.csv', 'note_csv_1')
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
def show_recommendations():
    full, _ = survey()
    frames = barometer()
    st.subheader('Deux pistes pour l’ARCOM : étiqueter sur les plateformes, produire dans les formats où vont les publics')
    pooled, post = nt.banner_pooled(full), nt.banner_by_post(full)
    with st.container(border=True):
        st.subheader('3.1 Les bandeaux de vérification : moins de personnes croient aux fausses publications')
        st.caption('Dans l’enquête, chaque personne voyait chaque publication au hasard avec un bandeau de vérification, une note de la communauté ou sans étiquette : '
                   'les groupes sont donc comparables. Part qui juge exactes les fausses publications 1 à 6.')
        left, right = st.columns([2, 3], gap='large')
        with left:
            st.markdown('**Ensemble des six fausses publications**')
            bars(pooled, 'note_banner', colors={'Sans étiquette': '#8A8F8C', 'Bandeau de vérification': NEUTRAL, 'Note de la communauté': '#B08B50'})
            st.caption('n = nombre de jugements (personnes × publications).')
        with right:
            st.markdown('**Publication par publication : sans étiquette ou avec bandeau**')
            sub = post[post.series.isin(['Sans étiquette', 'Bandeau de vérification'])]
            dots(sub, {'Sans étiquette': ('#8A8F8C', 'circle-open'), 'Bandeau de vérification': (NEUTRAL, 'diamond')},
                 'note_banner_post', legend_below=True, height=380)
        b, n_ = value(pooled, 'Bandeau de vérification'), value(pooled, 'Sans étiquette')
        wide = post.pivot(index='row', columns='series', values='percent')
        lower = int((wide['Bandeau de vérification'] < wide['Sans étiquette']).sum())
        if None not in (b, n_):
            st.markdown(f'**Lecture.** Avec un bandeau, {fr(b)} % jugent exactes les fausses publications, contre {fr(n_)} % sans étiquette '
                        f'(soit {fr(n_ - b)} points de moins) ; le bandeau est plus bas pour {lower} publication(s) sur {len(wide)}. '
                        'La différence est modeste. La note de la communauté ne fait pas reculer la croyance.')
        st.info('**Recommandation.** L’ARCOM, comme coordinateur des services numériques, peut pousser les plateformes à afficher '
                'un bandeau de vérification sur les contenus signalés comme faux.')
    with st.container(border=True):
        st.subheader('3.2 Formats : la vidéo pour les jeunes, l’audio pour les plus âgés')
        st.warning('Limite des données : le baromètre ne mesure pas les podcasts ni la vidéo courte comme formats à part. '
                   '« Audio / son » (2023) et « Moins de 5 min » (2023 ; YouTube en 2025) sont les repères les plus proches. '
                   'Les formats ne figurent que dans le terrain 2023.')
        fmt = nt.formats_by_age(frames['2023'])
        length = nt.video_length_by_age(frames['2023'])
        yt = nt.youtube_length(frames['2025'])
        left, right = st.columns(2, gap='large')
        with left:
            st.markdown('**Format privilégié pour s’informer, par âge · terrain 2023**')
            dots(fmt, age_styles(fmt), 'note_formats', order=list(nt.FORMATS.values()))
            v = lambda f, a: value(fmt, f, f'{a} · n={int((frames["2023"].age == a).sum())}')
            vals = [v('Vidéo', '15–24 ans'), v('Vidéo', '35 ans et plus'), v('Audio / son', '15–24 ans'), v('Audio / son', '35 ans et plus')]
            if None not in vals:
                st.markdown(f'**Lecture.** La vidéo est privilégiée par {fr(vals[0])} % des 15–24 ans et {fr(vals[1])} % des 35 ans et plus ; '
                            f'l’audio par {fr(vals[2])} % et {fr(vals[3])} %.')
        with right:
            st.markdown('**Durée préférée pour une vidéo d’information, par âge · terrain 2023**')
            stacked(length, 'note_length', LENGTH)
            short = lambda t, g: value(t[(t.group == g) & (t.response == 'Moins de 5 min')].assign(row=g), g)
            v1, v2 = short(length, '15–24 ans · vidéo'), short(length, '35 ans et plus · vidéo')
            if None not in (v1, v2):
                st.markdown(f'**Lecture.** Parmi ceux qui privilégient la vidéo, {fr(v1)} % des 15–24 ans préfèrent les vidéos de moins de 5 minutes, '
                            f'contre {fr(v2)} % des 35 ans et plus.')
            st.markdown('**Durée préférée pour s’informer sur YouTube · terrain 2025**')
            stacked(yt, 'note_yt', LENGTH)
            y1, y2 = short(yt, '15–24 ans · YouTube'), short(yt, '35 ans et plus · YouTube')
            if None not in (y1, y2):
                st.markdown(f'**Lecture.** Sur YouTube (2025), les moins de 5 minutes sont préférées par {fr(y1)} % des 15–24 ans et {fr(y2)} % des 35 ans et plus : '
                            'pas de différence nette selon l’âge.')
        st.info('**Recommandation.** Demander à l’audiovisuel public d’adapter une partie de ses contenus d’information aux formats où vont les publics : '
                'vidéos courtes pour les jeunes, audio à la demande pour les plus âgés.')
    csv_button('Télécharger les chiffres de cette rubrique (CSV)',
               {'Bandeaux : ensemble': pooled, 'Bandeaux : par publication': post, 'Formats par âge 2023': fmt,
                'Durée vidéo par âge 2023': length, 'Durée YouTube 2025': yt}, 'recommandations.csv', 'note_csv_3')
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
