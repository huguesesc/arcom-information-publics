from pathlib import Path
import json
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from bases import base_note
from hover import metadata, channel_metadata, customdata, template
from palette import NEUTRAL, CONNECTOR, WAVE, TEXT, HOVERLABEL
from data import (AGES, EDUCATION, CHANNELS, PLATFORMS, SOURCE_URL, HISTORY_CHANNELS,
                  CACHE, signature, load_snapshot, filter_rows, estimate, channel_table)
from narrative import (MODE_COMPARE, audience_phrase, channel_subject, explanatory_text,
                       filters_active, render_sentence, sidebar_control)
from export_xlsx import download_pair, prototype_layout

st.set_page_config(page_title='Information & publics · ARCOM', page_icon='◉', layout='wide')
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
    """Download, verify and cache official files once per container."""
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


st.title('Information & publics')
st.caption('Pratiques d’information, formats et vérification · Projet de note pour ARCOM')
page = st.radio('Rubrique', ['1 · Canaux et plateformes', '2 · Vérification et partage',
    '3 · Jugements', '4 · Annexe : qui croit ?', '5 · Formats'], horizontal=True)
if page == '3 · Jugements':
    from judgments import show
    show(bars)
    st.stop()
if page == '2 · Vérification et partage':
    from behaviour import show
    show(bars)
    st.stop()
if page == '4 · Annexe : qui croit ?':
    from annexe import show
    show()
    st.stop()

try:
    snapshot = load_snapshot()
    refresh_error = None
except Exception as exc:
    refresh_error = str(exc)
    if not CACHE.exists():
        st.error(f'Préparation impossible : {refresh_error}')
        st.stop()
    snapshot = json.loads(CACHE.read_text(encoding='utf-8'))
    st.error(f'Actualisation refusée : {refresh_error}. Dernière version valide conservée.')

with st.sidebar:
    st.header('Public observé')
    age = st.selectbox('Âge', ['Tous'] + AGES, key='age')
    education = st.selectbox('Niveau d’études', ['Tous'] + EDUCATION, key='education')
    gender = st.selectbox('Genre', ['Tous', 'Homme', 'Femme', 'Non binaire'], key='gender')
    st.button('Réinitialiser les filtres', on_click=reset, width='stretch')
    st.divider()
    weekly = False
    if page == '1 · Canaux et plateformes':
        weekly = st.radio('Fréquence d’usage', ['Quotidien', 'Au moins hebdomadaire']) == 'Au moins hebdomadaire'
    st.caption('Les filtres s’appliquent aux deux vagues. Les classes d’âge communes sont volontairement larges.')
    narrative_mode = sidebar_control()
    if st.button('Recalculer les données locales', width='stretch'):
        try:
            load_snapshot(force=True)
            st.rerun()
        except Exception as exc:
            st.error(f'Actualisation refusée : {exc}')

frames = {year: filter_rows(pd.DataFrame(rows), age, education, gender)
          for year, rows in snapshot['waves'].items()}
if page == '5 · Formats':
    from formats import show
    show(frames, snapshot, bars, {
        'Âge': age, 'Niveau d’études': education, 'Genre': gender,
    }, narrative_mode=narrative_mode, age=age, education=education, gender=gender)
    st.stop()
current = frames['2025']
st.subheader('Comment les Français s’informent-ils ?')
st.caption('Dernier terrain du baromètre : 16 juin–23 juillet 2025 · Français de 15 ans et plus · Résultats pondérés')
metrics = st.columns(3)
metrics[0].metric('Répondants sélectionnés · 2025', f'{len(current):,}'.replace(',', ' '))
metrics[1].metric('Répondants sélectionnés · 2023', f'{len(frames["2023"]):,}'.replace(',', ' '))
metrics[2].metric('Vagues disponibles', '2', help='Éditions 2024 et 2026, terrains 2023 et 2025. Enquêtes indépendantes.')
if len(current) < 50:
    st.warning('Base 2025 insuffisante pour comparer les pourcentages (n < 50). Élargissez les filtres.')

frequency = 'au moins hebdomadaire' if weekly else 'quotidien'
latest, history = st.tabs(['Vue récente · terrain 2025', 'Évolution · 2023 → 2025'])
exports = []
with latest:
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('1. Canaux utilisés pour s’informer')
        st.caption(f'Usage {frequency} · Plusieurs canaux possibles')
        tab = channel_metadata(channel_table(current, weekly), '2025')
        bars(tab, 'channel', key='channels')
        base_note(tab, len(snapshot['waves']['2025']), len(current), 'channels', '2025')
        reference = None
        if narrative_mode == MODE_COMPARE and filters_active(age, education, gender):
            reference = channel_table(pd.DataFrame(snapshot['waves']['2025']), weekly)
        render_sentence(explanatory_text(
            tab, mode=narrative_mode, audience=audience_phrase(age, education, gender),
            subject=channel_subject(weekly), reference=reference))
        exports.append(tab.assign(view='Canaux', wave='2025'))
    with right, st.container(border=True):
        st.subheader('2. Canal préféré pour s’informer')
        st.caption('Question posée aux personnes s’informant régulièrement · Une réponse détaillée')
        pref = pd.DataFrame([dict(channel=c, **estimate(current, 'preferred', [i]))
                            for i, c in enumerate(CHANNELS, 1)])
        pref = metadata(pref, 'preferred', '2025', 'NEWS1BIS_R1_*')
        bars(pref, 'channel', key='preference')
        base_note(pref, len(snapshot['waves']['2025']), len(current), 'preferred', '2025',
                  missing=int(current.preferred.isna().sum()))
        exports.append(pref.assign(view='Préférence', wave='2025'))
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        st.subheader('3. Réseaux et plateformes utilisés')
        st.caption(f'Usage {frequency} en général, tous motifs confondus — pas uniquement pour l’actualité')
        platform = pd.DataFrame([dict(channel=c, **estimate(current, f'platform_{i}',
            [5, 6, 7, 8] if weekly else [5, 6])) for i, c in enumerate(PLATFORMS, 1)])
        platform = metadata(platform, 'platforms', '2025',
                            [f'RSINFO_1_LR_R6_{i}_*' for i in range(1, 16)])
        bars(platform, 'channel', key='platforms')
        base_note(platform, len(snapshot['waves']['2025']), len(current), 'platforms', '2025')
        exports.append(platform.assign(view='Plateformes générales', wave='2025'))
    with right, st.container(border=True):
        st.subheader('4. TV et réseaux : des usages qui se croisent')
        st.caption(f'Usage {frequency} pour s’informer · Autres canaux possibles dans chaque groupe')
        accepted = [1, 2, 3] if weekly else [1, 2]
        valid = current.channel_2.notna() & current.channel_7.notna()
        both = current.loc[valid].copy()
        tv, social = both.channel_2.isin(accepted), both.channel_7.isin(accepted)
        both['overlap'] = pd.Series('Ni TV ni réseaux à cette fréquence', index=both.index)
        both.loc[tv & social, 'overlap'] = 'TV et réseaux'
        both.loc[tv & ~social, 'overlap'] = 'TV, réseaux moins souvent'
        both.loc[~tv & social, 'overlap'] = 'Réseaux, TV moins souvent'
        labels = ['TV et réseaux', 'TV, réseaux moins souvent', 'Réseaux, TV moins souvent',
                  'Ni TV ni réseaux à cette fréquence']
        overlap = pd.DataFrame([dict(channel=c, **estimate(both, 'overlap', [c])) for c in labels])
        overlap = metadata(overlap, 'overlap', '2025', 'NEWS1_R5_2_* ; NEWS1_R5_7_*')
        bars(overlap, 'channel', key='overlap')
        base_note(overlap, len(snapshot['waves']['2025']), len(current), 'overlap', '2025')
        exports.append(overlap.assign(view='Chevauchement', wave='2025'))
with history:
    st.warning('Comparaison indicative : enquêtes indépendantes, saisons différentes et ajout d’un item IA en 2025. '
               'Le rapport ARCOM signale un historique non strictement comparable. Deux observations, pas une tendance continue.')
    st.caption('TV, radio/podcasts et presse : bases complètes dans les deux vagues. '
               'Les canaux en ligne sont exclus : 133 personnes sans réponse en 2023, contre une base complète en 2025. '
               'Le traitement du routage doit être vérifié avant comparaison. '
               'Pas de comparaison du canal principal/préféré, dont la formulation change.')
    a = channel_metadata(channel_table(frames['2023'], weekly), '2023')
    b = channel_metadata(channel_table(current, weekly), '2025')
    compare = a.merge(b, on='channel', suffixes=('_2023', '_2025'))
    compare = compare[compare.channel.isin(HISTORY_CHANNELS)].copy()
    fig = go.Figure()
    valid = compare.dropna(subset=['percent_2023', 'percent_2025'])
    for _, r in valid.iterrows():
        fig.add_trace(go.Scatter(x=[r.percent_2023, r.percent_2025], y=[r.channel, r.channel],
                                mode='lines', line=dict(color=CONNECTOR, width=2), showlegend=False,
                                hoverinfo='skip'))
    for year, symbol in [('2023', 'circle-open'), ('2025', 'diamond')]:
        fig.add_trace(go.Scatter(x=valid[f'percent_{year}'], y=valid.channel, mode='markers',
            name=f'Terrain {year}', marker=dict(color=WAVE[year], size=11, symbol=symbol),
            customdata=customdata(valid.rename(columns={f'{c}_{year}': c for c in a.columns if c != 'channel'})),
            hovertemplate=template()))
    fig.update_layout(hoverlabel=HOVERLABEL, height=400, margin=dict(l=0, r=20, t=10, b=20),
        xaxis=dict(range=[0, 100], ticksuffix=' %'), yaxis=dict(autorange='reversed'),
        legend=dict(orientation='h'), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
    st.plotly_chart(fig, width='stretch', config={'displayModeBar': False})
    compare['Écart 2025−2023 (points)'] = compare.percent_2025 - compare.percent_2023
    st.dataframe(compare[['channel', 'percent_2023', 'n_2023', 'percent_2025', 'n_2025',
        'Écart 2025−2023 (points)']].rename(columns={'channel': 'Canal', 'percent_2023': '2023 (%)',
        'percent_2025': '2025 (%)', 'n_2023': 'n 2023', 'n_2025': 'n 2025'}), hide_index=True)
    st.caption('Une comparaison nécessite deux bases suffisantes : si une vague est masquée, '
               'les deux points du canal sont masqués dans le graphique.')
    for year, table in [('2023', a), ('2025', b)]:
        base_note(table[table.channel.isin(HISTORY_CHANNELS)], len(snapshot['waves'][year]),
                  len(frames[year]), 'channels', year)

with st.expander('Sources, bases et téléchargement'):
    st.markdown(f'[ARCOM — Les Français et l’information, baromètre]({SOURCE_URL})')
    st.write('Terrains : 22 novembre–20 décembre 2023 (édition 2024) ; 16 juin–23 juillet 2025 (édition 2026). '
             'Population : Français de 15 ans et plus, recueil Internet et téléphone. '
             'Chaque taux utilise les poids et les réponses valides de sa vague et de sa question.')
    st.write('Les sous-totaux du fichier 2026 ont été exclus du décodage des réponses détaillées. '
             'Les filtres d’âge communs sont 15–24, 25–34 et 35+ ; les autres bornes diffèrent entre vagues. '
             'n < 50 : pourcentage masqué selon une règle de projet, pas une règle officielle ARCOM.')
    st.caption('Préparation UTC : ' + snapshot['prepared_utc'])
    layout = prototype_layout('p1_layout')
    filters = {
        'Âge': age,
        'Niveau d’études': education,
        'Genre': gender,
        'Fréquence d’usage': 'Au moins hebdomadaire' if weekly else 'Quotidien',
    }
    caveats = [
        'Les sous-totaux du fichier 2026 ont été exclus du décodage des réponses détaillées.',
        'Les filtres d’âge communs sont 15–24, 25–34 et 35+ ; les autres bornes diffèrent entre vagues.',
        'Comparaison indicative : enquêtes indépendantes, saisons différentes et ajout d’un item IA en 2025. Le rapport ARCOM signale un historique non strictement comparable.',
        'Les canaux en ligne sont exclus de la comparaison : 133 personnes sans réponse en 2023, contre une base complète en 2025.',
        'Pas de comparaison du canal principal/préféré, dont la formulation change.',
    ]
    download_pair(
        'Télécharger les résultats filtrés · 2025',
        pd.concat(exports).to_csv(index=False).encode('utf-8-sig'),
        'canaux_2025_filtres.csv',
        xlsx_key='p1_xlsx', xlsx_name='canaux_2025_filtres.xlsx',
        exports=exports, layout=layout,
        panel_title='Canaux et plateformes · terrain 2025', filters=filters,
        sources=[('ARCOM — Les Français et l’information, baromètre', SOURCE_URL)],
        fieldwork='16 juin–23 juillet 2025 (édition 2026). Population : 15 ans et plus.',
        weighting='POIDS (édition 2026, terrain 2025).',
        prepared_utc=snapshot['prepared_utc'], caveats=caveats)
    download_pair(
        'Télécharger la comparaison filtrée',
        compare.to_csv(index=False).encode('utf-8-sig'),
        'canaux_comparaison_filtree.csv',
        xlsx_key='p1_xlsx_compare', xlsx_name='canaux_comparaison_filtree.xlsx',
        exports=[compare.assign(view='Comparaison indicative')], layout=layout,
        panel_title='Canaux et plateformes · comparaison indicative', filters=filters,
        sources=[('ARCOM — Les Français et l’information, baromètre', SOURCE_URL)],
        fieldwork='22 novembre–20 décembre 2023 (édition 2024) et 16 juin–23 juillet 2025 (édition 2026). Enquêtes indépendantes.',
        weighting='POIDS03 (édition 2024, terrain 2023) ; POIDS (édition 2026, terrain 2025).',
        prepared_utc=snapshot['prepared_utc'], caveats=caveats)


@st.fragment(run_every=60)
def monitor_local_sources():
    # Poll file metadata, not the Internet. Rebuild only on actual source changes.
    try:
        if not refresh_error and signature() != snapshot['signature']:
            load_snapshot()
            st.rerun()
    except Exception as exc:
        st.error(f'Actualisation automatique refusée : {exc}. Version valide précédente affichée.')
    st.caption('Mise à jour : surveillance des fichiers locaux toutes les 60 s pendant l’ouverture. '
               'Acquisition automatique de nouvelles publications non configurée.')


monitor_local_sources()
