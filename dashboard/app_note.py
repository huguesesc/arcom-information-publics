"""Version ciblée pour la note ARCOM : « Qui croit aux fausses informations, et qu'est-ce qui les fait reculer ? »

Rubriques, dans l'ordre de la note :
  1 · Canaux d'information par âge (télévision vs réseaux sociaux, 2025) et évolution 2023 → 2025 (TV, radio, presse)
  2 · Exposition aux fausses informations, vérification et partage, auto-évaluation (annexe 5)
  3 · Acceptation des publications fausses et vraies, publication par publication (énoncé au-dessus), par âge
  4 · Annexe : qui croit ? (les cinq figures de l'analyse R)

Aucun sélecteur « prototype » : texte explicatif = Aucun, représentation = Divergent (actuel),
navigation des publications = Actuel, classeur = une feuille par vue. CSV et Excel restent téléchargeables.
Le tableau de bord complet (dashboard/app.py) n'est pas modifié par ce fichier.
"""
import os
os.environ['NOTE_MODE'] = '1'

import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from bases import base_note
from hover import channel_metadata, customdata, template
from palette import NEUTRAL, CONNECTOR, WAVE, TEXT, HOVERLABEL
from data import (AGES, EDUCATION, SOURCE_URL, HISTORY_CHANNELS, CACHE, load_snapshot, filter_rows, channel_table)

st.set_page_config(page_title='Information & publics · note ARCOM', page_icon='◉', layout='wide')
st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1480px}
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


def bars(table, label, color=NEUTRAL, key=None):
    shown = table[table.percent.notna()].sort_values('percent')
    fig = go.Figure(go.Bar(x=shown.percent, y=shown[label], orientation='h',
        marker_color=color,
        text=[f'{v:.1f} %' for v in shown.percent], textposition='outside',
        customdata=customdata(shown), hovertemplate=template()))
    fig.update_layout(hoverlabel=HOVERLABEL, height=max(280, 32 * len(shown) + 65), margin=dict(l=0, r=55, t=8, b=20),
        xaxis=dict(range=[0, 110], ticksuffix=' %', tickvals=[0, 25, 50, 75, 100], title=None),
        yaxis=dict(title=None, automargin=True), paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Arial', size=12, color=TEXT))
    st.plotly_chart(fig, width='stretch', key=key, config={'displayModeBar': False})


def reset():
    for k in ['age', 'education', 'gender']:
        st.session_state[k] = 'Tous'


AGE_STYLE = {'15–24 ans': ('#12796C', 'circle'), '25–34 ans': ('#477EB2', 'diamond'), '35 ans et plus': ('#B08B50', 'square')}
KEEP_CHANNELS = ['Télévision', 'Réseaux sociaux', 'Plateformes vidéo', 'Moteurs de recherche', 'Radio / podcasts', 'Presse']


def channels_by_age(snapshot):
    """Daily news use of the main channels, by age group, terrain 2025."""
    full = pd.DataFrame(snapshot['waves']['2025'])
    fig = go.Figure()
    rows = []
    for age in AGES:
        sub = full[full.age == age]
        tab = channel_metadata(channel_table(sub, False), '2025')
        tab = tab[tab.channel.isin(KEEP_CHANNELS)].copy()
        tab['age'] = age
        tab['n_group'] = len(sub)
        rows.append(tab)
        color, symbol = AGE_STYLE[age]
        fig.add_trace(go.Scatter(x=tab.percent, y=tab.channel, mode='markers', name=f'{age} · n={len(sub)}',
            marker=dict(color=color, size=11, symbol=symbol),
            customdata=customdata(tab), hovertemplate=template('%{y}<br>%{fullData.name}')))
    order = [c for c in KEEP_CHANNELS]
    fig.update_layout(hoverlabel=HOVERLABEL, height=380, margin=dict(l=0, r=20, t=10, b=20),
        xaxis=dict(range=[0, 100], ticksuffix=' %'), yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=order),
        legend=dict(orientation='h'), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Arial', size=12, color=TEXT))
    return fig, pd.concat(rows)


def history(frames, snapshot):
    a = channel_metadata(channel_table(frames['2023'], False), '2023')
    b = channel_metadata(channel_table(frames['2025'], False), '2025')
    compare = a.merge(b, on='channel', suffixes=('_2023', '_2025'))
    compare = compare[compare.channel.isin(HISTORY_CHANNELS)].copy()
    fig = go.Figure()
    valid = compare.dropna(subset=['percent_2023', 'percent_2025'])
    for _, r in valid.iterrows():
        fig.add_trace(go.Scatter(x=[r.percent_2023, r.percent_2025], y=[r.channel, r.channel],
                                mode='lines', line=dict(color=CONNECTOR, width=2), showlegend=False, hoverinfo='skip'))
    for year, symbol in [('2023', 'circle-open'), ('2025', 'diamond')]:
        fig.add_trace(go.Scatter(x=valid[f'percent_{year}'], y=valid.channel, mode='markers',
            name=f'Terrain {year}', marker=dict(color=WAVE[year], size=11, symbol=symbol),
            customdata=customdata(valid.rename(columns={f'{c}_{year}': c for c in a.columns if c != 'channel'})),
            hovertemplate=template()))
    fig.update_layout(hoverlabel=HOVERLABEL, height=260, margin=dict(l=0, r=20, t=10, b=20),
        xaxis=dict(range=[0, 100], ticksuffix=' %'), yaxis=dict(autorange='reversed'),
        legend=dict(orientation='h'), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='Arial', size=12, color=TEXT))
    return fig, compare


def show_channels():
    try:
        snapshot = load_snapshot()
    except Exception as exc:
        if not CACHE.exists():
            st.error(f'Préparation impossible : {exc}')
            return
        snapshot = json.loads(CACHE.read_text(encoding='utf-8'))
        st.error(f'Actualisation refusée : {exc}. Dernière version valide conservée.')
    with st.sidebar:
        st.header('Public observé')
        st.caption('Cette rubrique compare les tranches d’âge ; seuls les filtres études et genre s’appliquent.')
        education = st.selectbox('Niveau d’études', ['Tous'] + EDUCATION, key='education')
        gender = st.selectbox('Genre', ['Tous', 'Homme', 'Femme', 'Non binaire'], key='gender')
        st.button('Réinitialiser les filtres', on_click=reset, width='stretch')
    frames = {year: filter_rows(pd.DataFrame(rows), 'Tous', education, gender) for year, rows in snapshot['waves'].items()}
    snap = {**snapshot, 'waves': {y: frames[y].to_dict('records') for y in frames}}

    st.subheader('Où s’informent les Français ? Les jeunes ont basculé vers les réseaux sociaux')
    st.caption('Baromètre ARCOM « Les Français et l’information » · usage quotidien pour s’informer · résultats pondérés')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1. Canaux d’information quotidiens par âge · terrain 2025')
        st.caption('Plusieurs canaux possibles · canaux principaux retenus')
        fig, tab = channels_by_age(snap)
        st.plotly_chart(fig, width='stretch', key='note_age', config={'displayModeBar': False})
        def val(age, ch):
            r = tab[(tab.age == age) & (tab.channel == ch)]
            return None if r.empty or pd.isna(r.percent.iloc[0]) else float(r.percent.iloc[0])
        s, t, so, to = val('15–24 ans', 'Réseaux sociaux'), val('15–24 ans', 'Télévision'), val('35 ans et plus', 'Réseaux sociaux'), val('35 ans et plus', 'Télévision')
        if None not in (s, t, so, to):
            f = lambda x: f'{x:.1f}'.replace('.', ',')
            st.markdown(f'**Lecture.** Chez les 15–24 ans, {f(s)} % s’informent chaque jour via les réseaux sociaux, contre {f(t)} % par la télévision ; '
                        f'chez les 35 ans et plus, c’est l’inverse ({f(so)} % réseaux, {f(to)} % télévision).')
        st.download_button('Télécharger · Canaux par âge (CSV)', tab.to_csv(index=False).encode('utf-8-sig'),
                           'canaux_quotidiens_par_age_2025.csv', 'text/csv', key='note_age_csv')
    with right, st.container(border=True):
        st.subheader('2. Évolution 2023 → 2025 · télévision, radio, presse')
        st.warning('Comparaison indicative : enquêtes indépendantes et saisons différentes. '
                   'Les canaux en ligne sont exclus (133 personnes sans réponse en 2023).')
        fig, compare = history(frames, snapshot)
        st.plotly_chart(fig, width='stretch', key='note_hist', config={'displayModeBar': False})
        st.download_button('Télécharger · Comparaison 2023 → 2025 (CSV)', compare.to_csv(index=False).encode('utf-8-sig'),
                           'canaux_comparaison_2023_2025.csv', 'text/csv', key='note_hist_csv')
    st.caption(f'Source : [ARCOM — Les Français et l’information, baromètre]({SOURCE_URL}) · terrains 22 nov.–20 déc. 2023 et 16 juin–23 juil. 2025 · '
               'n < 50 : pourcentage masqué.')


st.title('Qui croit aux fausses informations, et qu’est-ce qui les fait reculer ?')
st.caption('Version ciblée pour la note ARCOM · pratiques d’information et jugements des publics')
PAGES = ['1 · Canaux d’information', '2 · Exposition et vigilance', '3 · Jugements', '4 · Annexe : qui croit ?']
page = st.radio('Rubrique', PAGES, horizontal=True)
if page == PAGES[1]:
    from behaviour import show
    show(bars)
    import annexe
    annexe.show_section(5)
elif page == PAGES[2]:
    from judgments import show
    show(bars)
elif page == PAGES[3]:
    from annexe import show
    show()
else:
    show_channels()
