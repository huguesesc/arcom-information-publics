"""Tableau de bord ARCOM : suit la note d'information (Constat → Problème → Recommandations).

Descriptif uniquement : pourcentages pondérés, groupes de moins de 50 personnes masqués,
aucune régression, aucun intervalle de confiance, aucun test.
Les calculs sont dans arcom_tables.py (testables sans Streamlit) ; ce fichier ne fait que l'affichage.
"""
import os
os.environ['NOTE_MODE'] = '1'

import json
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from palette import NEUTRAL, WAVE, TEXT, HOVERLABEL, TRUE, FALSE
from data import CACHE, SOURCE_URL, load_snapshot
import judgments_data as jd
import arcom_tables as at
from arcom_tables import fr, pct, hm, nfr, lookup

st.set_page_config(page_title='Information & publics · tableau de bord ARCOM', page_icon='◉', layout='wide')
st.markdown('''<style>
.block-container{padding-top:2rem;max-width:1380px}
h1{font-size:2.1rem!important;letter-spacing:-.04em}h3{font-size:1.1rem!important}
div[data-testid="stMetricValue"]{font-size:1.65rem}
div[data-testid="stMetricLabel"], div[data-testid="stMetricLabel"] *{white-space:normal!important;overflow:visible!important;text-overflow:clip!important}
div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:12px}
.pastille{display:inline-block;padding:1px 10px;margin:0 6px 4px 0;border-radius:999px;font-size:.78rem;
  background:#E3F0EC;color:#0E5E54;border:1px solid #9CC9BD}
.chiffre{border-left:4px solid #12796C;padding:2px 0 2px 12px;margin-bottom:10px;font-size:.92rem}
.chiffre .valeur{font-size:1.75rem;font-weight:600;color:#12796C;line-height:1.2}
.pastille.alerte{background:#F6EDE4;color:#7A4A2A;border-color:#DDB89A}
@media (max-width:640px){h1{font-size:1.5rem!important}.block-container{padding-left:.8rem;padding-right:.8rem}}
</style>''', unsafe_allow_html=True)


# ---------------------------------------------------------------- données (même logique qu'app_note.py)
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
    except Exception:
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
    """Contrôle hors cache Streamlit : un résultat ancien sans colonnes CRED_*/FC_* est recalculé."""
    full, labels = _survey_cached()
    if jd.missing_columns({'records': [dict.fromkeys(full.columns)]}):
        _survey_cached.clear()
        snapshot = jd.rebuild()
        full, labels = pd.DataFrame(snapshot['records']), snapshot['labels']
    return full, labels


@st.cache_data(show_spinner=False)
def long_data():
    return at.load_long()


@st.cache_data(show_spinner=False)
def _catalog(age, _schema='v1'):
    return at.catalog(barometer(), survey()[0], long_data(), age)


def catalog(age):
    survey()  # contrôle des colonnes avant d'utiliser le résultat mis en cache
    return _catalog(age)


# ---------------------------------------------------------------- graphiques
GREY = '#8A8F8C'
GOLD = '#B08B50'
BLUE = '#477EB2'
LAYOUT = dict(hoverlabel=HOVERLABEL, margin=dict(l=0, r=60, t=10, b=20), paper_bgcolor='rgba(0,0,0,0)',
              plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Arial', size=12, color=TEXT), separators=', ')
CONFIG = {'displayModeBar': False}
NOFILTER = 'Ce graphique montre tous les âges ; le filtre Âge ne s’applique pas.'
EXTERNAL = 'Source externe : le filtre Âge ne s’applique pas.'
BANNER_COLORS = {'Sans étiquette': GREY, 'Bandeau de vérification': NEUTRAL, 'Note de la communauté': GOLD}


def label(text, width=34):
    return '<br>'.join(wrap(str(text), width)) or str(text)


def n_text(n):
    return '—' if pd.isna(n) else nfr(n)


def show(fig, key, height, top=10):
    fig.update_layout(**LAYOUT, height=height)
    fig.update_layout(margin=dict(t=top))
    st.plotly_chart(fig, width='stretch', key=key, config=CONFIG)


def masked_note(t):
    masked = t[t.value.isna()]
    if len(masked):
        st.caption('Masqué (moins de 50 personnes) : '
                   + ', '.join(f'{r.row} (n = {n_text(r.n)})' for r in masked.itertuples()))


def hbars(t, key, unit=' %', xmax=100, digits=1, sort=True):
    """Barres horizontales d'une seule couleur, la plus grande en haut ; n au survol."""
    if sort:
        t = t.sort_values('value', ascending=False, na_position='last', kind='stable')
    shown = t[t.value.notna()]
    fig = go.Figure(go.Bar(
        x=shown.value, y=[label(r) for r in shown.row], orientation='h', marker_color=NEUTRAL, showlegend=False,
        text=[fr(v, digits) + unit for v in shown.value], textposition='outside', cliponaxis=False,
        customdata=[n_text(n) for n in shown.n],
        hovertemplate='%{y}<br><b>%{text}</b><br>n = %{customdata}<extra></extra>'))
    fig.update_layout(bargap=0.35, xaxis=dict(range=[0, xmax], ticksuffix=unit, showgrid=True, gridcolor='#E6ECEA'),
                      yaxis=dict(autorange='reversed', automargin=True))
    show(fig, key, max(170, 38 * len(shown) + 60))
    masked_note(t)


def gbars(t, order, colors, key, unit=' %', xmax=100, digits=1, overlay=False):
    """Barres horizontales groupées : la couleur porte le sens (année, étiquette, groupe comparé)."""
    fig = go.Figure()
    rows = [label(r) for r in dict.fromkeys(t.row)]
    for s in order:
        sub = t[(t.series == s) & t.value.notna()]
        fig.add_trace(go.Bar(
            x=sub.value, y=[label(r) for r in sub.row], orientation='h', name=s, marker_color=colors[s],
            text=[fr(v, digits) + unit for v in sub.value], textposition='outside', cliponaxis=False,
            customdata=[n_text(n) for n in sub.n],
            hovertemplate='%{y}<br>%{fullData.name} : <b>%{text}</b><br>n = %{customdata}<extra></extra>'))
    fig.update_layout(barmode='overlay' if overlay else 'group', bargap=0.35 if overlay else 0.28, bargroupgap=0.06, showlegend=len(order) > 1,
                      legend=dict(orientation='h', y=1.0, yanchor='bottom', x=0, xanchor='left'),
                      xaxis=dict(range=[0, xmax], ticksuffix=unit, showgrid=True, gridcolor='#E6ECEA'),
                      yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=rows, automargin=True))
    per_row = 38 if overlay else 23 * len(order) + 22
    show(fig, key, max(230, per_row * len(rows) + 80), top=40 if len(order) > 1 else 10)
    masked_note(t)


def lines(t, colors, key, unit, ymax, text=None, labelled=None, vline=None, height=330):
    """Courbes : seulement pour les séries dans le temps."""
    text = text or (lambda v: fr(v, 0) + unit)
    fig = go.Figure()
    for s, color in colors.items():
        sub = t[t.series == s].sort_values('row')
        shown = [text(v) if labelled is None or r in labelled else '' for r, v in zip(sub.row, sub.value)]
        fig.add_trace(go.Scatter(
            x=sub.row, y=sub.value, name=s, mode='lines+markers+text', line=dict(color=color, width=3),
            marker=dict(size=7, color=color), text=shown, textposition='top center', textfont=dict(color=color, size=12),
            customdata=[text(v) for v in sub.value],
            hovertemplate='%{x} · %{fullData.name}<br><b>%{customdata}</b><extra></extra>'))
    if vline:
        fig.add_vline(x=vline[0], line_dash='dot', line_color='#9AA3A0')
        fig.add_annotation(x=vline[0], y=ymax * 0.06, text=vline[1], showarrow=False, xanchor='left', xshift=4,
                           font=dict(size=11, color='#5F6B67'), align='left')
    fig.update_layout(showlegend=len(colors) > 1, legend=dict(orientation='h', y=1.0, yanchor='bottom', x=0),
                      xaxis=dict(tickmode='array', tickvals=sorted(t.row.unique()), showgrid=False),
                      yaxis=dict(range=[0, ymax], ticksuffix=unit if unit.strip() == '%' else '', showgrid=True,
                                 gridcolor='#E6ECEA'))
    show(fig, key, height, top=30)


def badge(*texts, warn=False):
    cls = 'pastille alerte' if warn else 'pastille'
    st.markdown(' '.join(f'<span class="{cls}">{t}</span>' for t in texts), unsafe_allow_html=True)


def lecture(text):
    st.markdown(f'**Lecture.** {text}')


def csv_button(cat, page, key, label='Télécharger les chiffres de cette page (CSV)'):
    table = at.export(cat)
    if page:
        table = table[table.page == page]
    st.download_button(label, table.to_csv(index=False).encode('utf-8-sig'),
                       f'arcom_{key}.csv', 'text/csv', key=f'csv_{key}')


def who_of(age):
    return 'tous âges' if age == at.ALL_AGES else age


# ---------------------------------------------------------------- navigation
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode']
RECOS = ['R1 · Bandeau de vérification', 'R2 · Vidéo courte', 'R3 · Éducation aux médias', 'R4 · Transparence']


def open_reco(reco):
    st.session_state['page'] = PAGES[3]
    st.session_state['reco'] = reco


# ---------------------------------------------------------------- 0 · L'essentiel
CARDS = [
    ('Défendre l’affichage rapide d’un bandeau de vérification sur les contenus signalés comme faux',
     'Avec un bandeau, 38,9 % jugent exacte une fausse publication, contre 43,2 % sans étiquette.', 'moyenne'),
    ('Encourager l’audiovisuel public à produire de l’information en vidéo courte pour les 15–34 ans',
     'Les 15–24 ans privilégient la vidéo ; ils font confiance à la télé publique mais la regardent peu.', 'faible'),
    ('Cibler l’éducation aux médias sur les 25–34 ans et sur les outils de vérification',
     'Les 25–34 ans jugent le moins bien (52,5 %) ; les outils de vérification sont mal connus.', 'faible'),
    ('Demander aux plateformes de la transparence, y compris pour les IA conversationnelles',
     'Aucune donnée publique ne mesure la part de faux vue sur chaque canal.', 'faible (manque de données)'),
]


def page_home(age):
    cat = catalog(age)
    k = cat['K']['table']
    v = list(k.value)
    st.subheader('Les jeunes s’informent surtout sur les réseaux sociaux, où l’information est plus risquée ; '
                 'un bandeau de vérification aide un peu')
    figures = [(pct(v[0]), 'des 15–24 ans s’informent chaque jour sur les réseaux sociaux (2025)'),
               (pct(v[1]), 'des Français voient de fausses informations au moins chaque semaine'),
               (pct(v[2]), 'acceptent en moyenne les fausses publications qu’on leur montre'),
               (f'{fr(v[4] - v[3])} points', f'avec un bandeau de vérification ({pct(v[3])} → {pct(v[4])})')]
    for col, (value, text) in zip(st.columns(4), figures):
        col.markdown(f'<div class="chiffre"><div class="valeur">{value}</div><div>{text}</div></div>',
                     unsafe_allow_html=True)
    st.caption(f'Baromètre ARCOM 2025 (15–24 ans : n = {nfr(k.n[0])}) ; enquête ARCOM fausses informations, nov. 2025 '
               f'(n = {nfr(k.n[1])} ; bandeau : {nfr(k.n[4])} jugements, sans étiquette : {nfr(k.n[3])}). '
               'Ces chiffres sont ceux de la note : le filtre Âge ne s’applique pas.')
    with st.container(border=True):
        st.markdown('**Le message en trois phrases**')
        st.markdown(
            f'1. **La télévision perd du terrain, les réseaux sociaux en gagnent, surtout chez les jeunes** : '
            f'{pct(v[0])} des 15–24 ans s’informent chaque jour sur les réseaux sociaux, contre 42,6 % par la télévision.\n'
            f'2. **Cette information est plus risquée** : {pct(v[1])} des Français voient de fausses informations au moins '
            f'chaque semaine, et {pct(v[2])} acceptent en moyenne les fausses publications qu’on leur montre.\n'
            f'3. **Un levier simple a un effet mesuré** : un bandeau de vérification réduit de {fr(v[3] - v[4])} points la part '
            f'des personnes qui croient une fausse publication ({pct(v[3])} → {pct(v[4])}).')
    st.markdown('#### Quatre actions réalistes pour l’ARCOM')
    for i, (reco, (title, fact, force)) in enumerate(zip(RECOS, CARDS)):
        if i % 2 == 0:
            cols = st.columns(2)  # une rangée par paire : l'ordre R1 → R4 reste juste sur portable
        with cols[i % 2], st.container(border=True):
            st.markdown(f'**{reco.split(" · ")[0]}. {title}**')
            st.markdown(fact)
            badge(f'Force de la preuve : {force}')
            st.button(f'Voir {reco.split(" · ")[0]} →', key=f'go_{i}', on_click=open_reco, args=(reco,))
    csv_button(cat, 'L’essentiel', 'essentiel')


# ---------------------------------------------------------------- 1 · Constat
MODE_NOW = 'Aujourd’hui (2025)'
MODE_EVOLUTION = 'Évolution 2023→2025'
YEAR_COLORS = {'2023': WAVE['2023'], '2025': NEUTRAL}


def page_constat(age):
    cat = catalog(age)
    who = who_of(age)
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['C1']['table']
        st.subheader('Les 15–34 ans regardent la télé deux fois moins qu’il y a dix ans')
        badge('Séries 2014–2023', 'Rupture de mesure en mars 2020', warn=False)
        lines(t, {'15–34 ans': NEUTRAL, '50 ans et plus': GREY, 'Ensemble (4 ans et plus)': BLUE}, 'c1', ' min', 380,
              text=hm, labelled={2014, 2023}, vline=(2019.75, 'mars 2020 :<br>nouvelle mesure'))
        g = lambda s, y: lookup(t, y, s)
        lecture(f'Les 15–34 ans regardaient la télévision {hm(g("15–34 ans", 2014))} par jour en 2014 et '
                f'{hm(g("15–34 ans", 2023))} en 2023 ; les 50 ans et plus, {hm(g("50 ans et plus", 2014))} puis '
                f'{hm(g("50 ans et plus", 2023))}.')
        st.caption('Durée d’écoute individuelle sur téléviseur. Depuis mars 2020, l’écoute hors domicile et sur les autres '
                   'écrans est comptée (15 ans et plus). Les groupes 35–49 ans et 15–49 ans changent selon les années dans la '
                   f'source : non affichés. {EXTERNAL} Source : {cat["C1"]["source"]}.')
    with right, st.container(border=True):
        t = cat['C2']['table']
        st.subheader('La télé recule, les réseaux sociaux ont doublé depuis 2013')
        badge('Valeurs lues sur graphique', 'Changement de méthode en 2021', warn=True)
        lines(t, {'Télévision': NEUTRAL, 'Réseaux sociaux': GOLD, 'Presse papier': GREY}, 'c2', ' %', 100,
              vline=(2021, 'changement<br>de méthode'))
        g = lambda s, y: lookup(t, y, s)
        lecture(f'La part des Français qui utilisent la télévision pour s’informer dans la semaine passe de '
                f'{pct(g("Télévision", 2013), 0)} (2013) à {pct(g("Télévision", 2025), 0)} (2025), celle des réseaux sociaux de '
                f'{pct(g("Réseaux sociaux", 2013), 0)} à {pct(g("Réseaux sociaux", 2025), 0)}, celle de la presse papier de '
                f'{pct(g("Presse papier", 2013), 0)} à {pct(g("Presse papier", 2025), 0)}.')
        st.caption('Seules les années 2013, 2018, 2020, 2023, 2024 et 2025 sont lues ; panel en ligne d’environ 2 000 personnes. '
                   f'{EXTERNAL} Source : {cat["C2"]["source"]}.')

    with st.container(border=True):
        st.subheader('Les jeunes s’informent d’abord sur les réseaux sociaux, leurs aînés devant la télé')
        mode = st.radio('Affichage', [MODE_NOW, MODE_EVOLUTION], horizontal=True, key='c3_mode')
        now = cat['C3']['table']
        s_, t_ = lookup(now, 'Réseaux sociaux', '2025'), lookup(now, 'Télévision', '2025')
        if mode == MODE_NOW:
            badge('Terrain 2025')
            hbars(now, 'c3')
            if None not in (s_, t_):
                lecture(f'{who.capitalize()} (2025) : {pct(s_)} s’informent chaque jour sur les réseaux sociaux, '
                        f'{"devant" if s_ > t_ else "derrière"} la télévision ({pct(t_)}).')
        else:
            badge('Comparaison prudente : deux enquêtes, deux saisons', warn=True)
            before = cat['C3b']['table']
            gbars(at.daily_evolution_from(before, now), ['2023', '2025'], YEAR_COLORS, 'c3_evo')
            bits = [f'{ch.lower()} {pct(a)} → {pct(b)}' for ch in now.row
                    for a, b in [(lookup(before, ch, '2023'), lookup(now, ch, '2025'))] if None not in (a, b)]
            st.markdown(f'**Évolution 2023 → 2025 ({who}), usage quotidien :** ' + ' ; '.join(bits) + '.')
            st.caption('Terrain 2023 : 22 novembre–20 décembre 2023 ; terrain 2025 : 16 juin–23 juillet 2025. '
                       'En 2023, 133 personnes n’ont pas répondu pour les canaux en ligne (médias uniquement en ligne, moteurs de '
                       'recherche, portails d’actualité, réseaux sociaux, plateformes vidéo) : ces barres portent sur les réponses '
                       'valides. L’IA conversationnelle n’était pas proposée en 2023.')
        st.caption(f'Plusieurs canaux possibles par personne · public : {who} · n = {n_text(now.n.max())} personnes en 2025 · '
                   f'n de chaque barre au survol. Source : {cat["C3"]["source"]}.')

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['C4']['table']
        s_, t_ = lookup(t, 'Réseaux sociaux'), lookup(t, 'Télévision')
        st.subheader('Le canal préféré : la télé reste en tête, sauf chez les plus jeunes'
                     if not (s_ and t_ and s_ > t_) else 'Chez ce public, le canal préféré est un réseau social')
        badge('Terrain 2025 seulement')
        hbars(t, 'c4')
        if None not in (s_, t_):
            lecture(f'Les réseaux sociaux sont le canal préféré de {pct(s_)} ({who}) ; la télévision de {pct(t_)}.')
        st.caption(f'Un seul canal par personne, parmi celles qui s’informent régulièrement (question absente en 2023). '
                   f'Source : {cat["C4"]["source"]}.')
    with right, st.container(border=True):
        t = cat['C5']['table']
        top = t[t.value.notna()].head(4)
        st.subheader(f'{top.row.iloc[0]} et {top.row.iloc[1]} en tête des plateformes utilisées chaque jour ({who})')
        badge('Terrain 2025 seulement')
        hbars(t, 'c5')
        lecture('Les plus utilisées chaque jour : ' + ', '.join(f'{r.row} {pct(r.value)}' for r in top.itertuples()) + '.')
        st.caption(f'Usage quotidien en général, tous motifs confondus. Source : {cat["C5"]["source"]}.')

    with st.container(border=True):
        t = cat['C6']['table']
        st.subheader('Chez les 15–24 ans, les réseaux sociaux ont dépassé la télé comme média le plus cité')
        badge('Question reformulée en 2025', warn=True)
        hbars(t, 'c6', sort=False, digits=0)
        lecture('Chez les 15–24 ans en France, le média le plus cité pour s’informer est la télévision en 2022 ('
                + pct(t.value[0], 0) + '), puis les réseaux sociaux en 2023 (' + pct(t.value[1], 0) + ') et 2025 ('
                + pct(t.value[2], 0) + ').')
        st.caption(f'Une barre par année : le média le plus cité cette année-là. {EXTERNAL} Source : {cat["C6"]["source"]}.')
    csv_button(cat, 'Constat', 'constat')


# ---------------------------------------------------------------- 2 · Problème
def page_probleme(age):
    cat = catalog(age)
    who = who_of(age)
    full, _ = survey()
    st.caption(f'Enquête ARCOM « Les Français et les fausses informations » · 14–26 novembre 2025 · n = {nfr(len(full))} · '
               '10 publications testées (7 fausses, 3 vraies)')
    names = list(at.INDICATORS)
    ind = st.selectbox('Indicateur (graphiques P1 et P3)', names, key='indicator')
    overall = at.indicator(full, ind)['percent']

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat[f'P1:{ind}']['table']
        hi, lo = t.iloc[0], t[t.value.notna()].iloc[-1]
        st.subheader(f'{ind} : le plus chez les {hi.row}, le moins chez les {lo.row}')
        hbars(t, 'p1')
        lecture(f'{ind} : {pct(hi.value)} des {hi.row}, {pct(lo.value)} des {lo.row} ; {pct(overall)} pour l’ensemble.')
        st.caption(f'n de chaque groupe au survol. {NOFILTER}')
    with right, st.container(border=True):
        t = cat[f'P3:{ind}']['table']
        shown = t[t.value.notna()]
        st.subheader(f'Selon le canal préféré : {shown.row.iloc[0].lower()} en tête' if len(shown)
                     else 'Selon le canal préféré')
        hbars(t, 'p3')
        soc, tv = lookup(t, 'Réseaux sociaux'), lookup(t, 'Télévision')
        if None not in (soc, tv):
            lecture(f'{ind} ({who}) : {pct(soc)} chez ceux qui préfèrent les réseaux sociaux, {pct(tv)} chez ceux qui '
                    'préfèrent la télévision.')
        st.caption(f'Public : {who}. Comparaison simple : elle ne prouve pas que le canal est la cause.')

    with st.container(border=True):
        t = cat['P2']['table']
        st.subheader('Les fausses publications sont moins bien jugées que les vraies')
        gbars(t, ['Fausse', 'Vraie'], {'Fausse': FALSE, 'Vraie': TRUE}, 'p2', overlay=True)
        sub = at.survey_age(full, age)
        f_ = at.indicator(sub, at.CORRECT_FALSE)['percent']
        v_ = at.indicator(sub, 'Juge correctement les vraies publications')['percent']
        fi = t[(t.series == 'Fausse') & t.value.notna()]
        lecture(f'En moyenne ({who}), {pct(f_)} jugent correctement les fausses publications (de {pct(fi.value.min())} à '
                f'{pct(fi.value.max())} selon la publication) et {pct(v_)} les vraies.')
        st.caption('Fausse : correcte si jugée « plutôt inexacte » ou « inexacte ». Vraie : correcte si jugée « exacte » ou '
                   f'« plutôt exacte ». Public : {who} ; n au survol.')

    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['P4']['table']
        st.subheader('Usagers quotidiens des réseaux : plus exposés, plus de partages, un jugement un peu moins bon')
        gbars(t, ['Chaque jour', 'Rarement ou jamais'], {'Chaque jour': NEUTRAL, 'Rarement ou jamais': GREY}, 'p4')
        g = lambda r, s: pct(lookup(t, r, s))
        lecture(f'Parmi ceux qui s’informent chaque jour sur les réseaux sociaux (n = {nfr(t.n[0])}), '
                f'{g(t.row[0], "Chaque jour")} voient de fausses informations chaque semaine, contre '
                f'{g(t.row[0], "Rarement ou jamais")} chez ceux qui s’en servent rarement ou jamais (n = {nfr(t.n[1])}).')
        st.caption(f'Association observée, pas une preuve de cause. {NOFILTER}')
    with right, st.container(border=True):
        t = cat['P5']['table']
        st.subheader('La France sous la moyenne des 21 pays au test vrai / faux de l’OCDE')
        badge('2024 seulement')
        gbars(t, ['France', 'Moyenne des 21 pays'], {'France': NEUTRAL, 'Moyenne des 21 pays': GREY}, 'p5',
              unit='', digits=1)
        fr_ = t[(t.series == 'France') & (t.row != t.row[0])]
        low = fr_.sort_values('value').iloc[0]
        lecture(f'La France obtient {fr(lookup(t, t.row[0], "France"))} sur 100, contre '
                f'{fr(lookup(t, t.row[0], "Moyenne des 21 pays"))} en moyenne dans 21 pays ; les {low.row} français ont le '
                f'score le plus bas ({fr(low.value)}).')
        st.caption(f'Score sur 100 (part de bonnes réponses au test). {EXTERNAL} Source : {cat["P5"]["source"]}.')

    with st.container(border=True):
        t = cat['P6']['table']
        lc = cat['P6b']['table']
        st.subheader('La confiance dans l’information a baissé en dix ans')
        badge('Valeurs lues sur graphique', 'Changement d’échantillonnage en 2021', warn=True)
        lines(t, {'Ensemble': NEUTRAL}, 'p6', ' %', 60, vline=(2021, 'changement<br>d’échantillonnage'), height=290)
        lecture(f'{pct(lookup(t, 2025, "Ensemble"), 0)} des Français font confiance à l’information « la plupart du temps » '
                f'en 2025, contre {pct(lookup(t, 2015, "Ensemble"), 0)} en 2015.')
        st.markdown(f'En janvier 2026, {pct(lookup(lc, "Réseaux sociaux"), 0)} des Français font confiance aux réseaux sociaux '
                    f'pour s’informer, contre {pct(lookup(lc, "Journaux télévisés"), 0)} aux journaux télévisés '
                    f'(La Croix – Verian, 1 500 personnes).')
        st.caption(f'Seules les années lues sont tracées. {EXTERNAL} Sources : {cat["P6"]["source"]} ; {cat["P6b"]["source"]}.')
    csv_button(cat, 'Problème', 'probleme')


# ---------------------------------------------------------------- 3 · Recommandations
LABEL_CHOICES = ['Bandeau de vérification', 'Note de la communauté', 'Sans étiquette']


def action_box(action, force):
    st.info(f'**Ce que l’ARCOM peut faire.** {action}')
    badge(f'Force de la preuve : {force}')


def limit(text):
    st.warning(f'**Limite.** {text}')


def reco_r1(cat, age, who):
    action_box('Porter cette recommandation auprès de la Commission et des plateformes (évaluations des risques, codes de '
               'conduite), avec des bandeaux établis par des vérificateurs ou des experts, et demander que leur efficacité '
               'soit évaluée.', 'moyenne (expérience dans l’enquête + études extérieures, mais pas une plateforme réelle)')
    pooled, post = cat['R1']['table'], cat['R1post']['table']
    with st.container(border=True):
        st.subheader('Avec un bandeau de vérification, moins de personnes croient une fausse publication')
        st.caption('Chaque personne voyait chaque publication au hasard avec un bandeau, une note de la communauté ou sans '
                   'étiquette : les groupes sont comparables. Part qui juge exactes les fausses publications 1 à 6.')
        chosen = st.multiselect('Étiquettes à comparer, publication par publication', LABEL_CHOICES,
                                default=['Bandeau de vérification', 'Sans étiquette'], key='r1_labels')
        order = [l for l in LABEL_CHOICES if l in chosen] or ['Sans étiquette']
        left, right = st.columns([2, 3], gap='large')
        with left:
            st.markdown(f'**Ensemble des six fausses publications ({who})**')
            hbars(pooled, 'r1_pooled')
            st.caption('n = nombre de jugements (personnes × publications), au survol.')
        with right:
            st.markdown('**Publication par publication**')
            colors = BANNER_COLORS if len(order) > 1 else {order[0]: NEUTRAL}
            gbars(post[post.series.isin(order)], order, colors, 'r1_post')
        b, n_ = lookup(pooled, 'Bandeau de vérification'), lookup(pooled, 'Sans étiquette')
        wide = post.pivot(index='row', columns='series', values='value')
        lower = int((wide['Bandeau de vérification'] < wide['Sans étiquette']).sum())
        if None not in (b, n_):
            lecture(f'Avec un bandeau, {pct(b)} jugent exactes les fausses publications, contre {pct(n_)} sans étiquette '
                    f'({fr(b - n_)} points) ; le bandeau fait mieux pour {lower} publication(s) sur {len(wide)}. '
                    'La note de la communauté ne fait pas reculer la croyance en moyenne.')
        st.caption(f'Public : {who}.')
    left, right = st.columns([3, 2], gap='large')
    with left, st.container(border=True):
        t = cat['R1age']['table']
        st.subheader('À titre de piste : l’effet du bandeau semble plus net chez les 25–34 ans, faible chez les 15–24 ans')
        badge('Piste, pas un résultat ferme', warn=True)
        gbars(t, ['Sans étiquette', 'Bandeau de vérification', 'Note de la communauté'], BANNER_COLORS, 'r1_age')
        g = lambda a: f'{a} ({pct(lookup(t, a, "Sans étiquette"))} → {pct(lookup(t, a, "Bandeau de vérification"))})'
        lecture(f'Sans étiquette → avec bandeau : l’effet semble plus net chez les {g("25–34 ans")}, les {g("35–44 ans")} '
                f'et les {g("60 ans et plus")} ; il est faible chez les {g("15–24 ans")} et nul chez les {g("45–59 ans")}.')
        nb = t[t.series == 'Bandeau de vérification'].n
        st.caption(f'Chaque groupe compte {nfr(nb.min())} à {nfr(nb.max())} jugements avec bandeau (n au survol). {NOFILTER}')
    with right:
        with st.container(border=True):
            ext = cat['R1ext']['table']
            st.subheader('Les études extérieures vont dans le même sens')
            st.markdown(f'- **{fr(ext.value[0], 0)} %** de croyance dans le faux et **{fr(ext.value[1], 0)} %** de partage en '
                        'moyenne avec une étiquette de vérification, sur 21 expériences américaines (14 133 participants) [10].\n'
                        f'- Sur X, les notes de la communauté réduisent les republications de **{fr(ext.value[2])} %** ou de '
                        f'**{fr(ext.value[3])} %** selon les études, mais une fois affichées seulement [11].')
            st.caption(EXTERNAL)
        with st.container(border=True):
            tp = cat['R1true']['table']
            st.subheader('Attention à ne pas étiqueter un contenu vrai')
            st.markdown(f'Sur la seule publication vraie étiquetée, le bandeau abaisse un peu la croyance : '
                        f'**{pct(lookup(tp, "Bandeau de vérification"))}** la jugent exacte avec un bandeau '
                        f'(n = {nfr(tp.n[0])} jugements), contre **{pct(lookup(tp, "Sans étiquette"))}** sans étiquette '
                        f'(n = {nfr(tp.n[2])}).')
            st.caption('Tous âges (une seule publication : groupes trop petits par âge).')
    limit('L’enquête est un test, pas une plateforme réelle, et la note de la communauté seule ne fait pas reculer la croyance '
          'en moyenne : un bandeau d’experts est préférable.')


def reco_r2(cat, age, who):
    action_box('Dans le suivi des cahiers des charges de l’audiovisuel public, encourager et mesurer une offre d’information '
               'en vidéo courte (jusqu’à 20 minutes) sur les plateformes où vont les jeunes.',
               'faible (associations descriptives ; effet sur la qualité de l’information non mesuré)')
    with st.container(border=True):
        st.subheader('Les jeunes privilégient la vidéo pour s’informer ; « court » veut dire quelques minutes')
        badge('Formats : terrain 2023 seulement', 'YouTube : terrain 2025')
        c1, c2, c3 = st.columns(3, gap='large')
        with c1:
            st.markdown(f'**Format privilégié pour s’informer · 2023 · {who}**')
            hbars(cat['R2fmt']['table'], 'r2_fmt')
        with c2:
            st.markdown(f'**Durée préférée d’une vidéo d’information · 2023 · {who}**')
            hbars(cat['R2len']['table'], 'r2_len', sort=False)
            st.caption('Parmi les personnes qui privilégient la vidéo.')
        with c3:
            st.markdown(f'**Durée préférée pour s’informer sur YouTube · 2025 · {who}**')
            hbars(cat['R2yt']['table'], 'r2_yt', sort=False)
        fmt, yt = cat['R2fmt']['table'], cat['R2yt']['table']
        lecture(f'{who.capitalize()} : la vidéo est privilégiée par {pct(lookup(fmt, "Vidéo"))} (2023) ; sur YouTube, '
                f'{pct(lookup(yt, "5 à 20 min"))} préfèrent des vidéos de 5 à 20 minutes (2025).')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['R2short']['table']
        st.subheader('Les 15–24 ans regardent bien plus de vidéos courtes que leurs aînés')
        badge('Échelle de réponse changée en 2026', warn=True)
        gbars(t, ['2025', '2026'], {'2025': WAVE['2023'], '2026': NEUTRAL}, 'r2_short')
        g = lambda a, y: pct(lookup(t, a, y))
        lecture(f'{g("15–24 ans", "2025")} des 15–24 ans regardent des vidéos courtes au moins chaque semaine, contre '
                f'{g("35 ans et plus", "2025")} des 35 ans et plus (vague 2025 ; {g("15–24 ans", "2026")} et '
                f'{g("35 ans et plus", "2026")} en 2026).')
        st.caption(f'Libellés 2025 supposés ; comparaison 2025/2026 prudente. {NOFILTER} Source : {cat["R2short"]["source"]}.')
    with right, st.container(border=True):
        t = cat['R2tv']['table']
        st.subheader('Les 18–24 ans font confiance à la télé publique, mais la regardent peu')
        gbars(t, ['France', 'Moyenne des 21 pays'], {'France': NEUTRAL, 'Moyenne des 21 pays': GREY}, 'r2_tv')
        g = lambda r, s='France': pct(lookup(t, r, s))
        lecture(f'{g(t.row[0])} des 18–24 ans font confiance à la télévision publique ({g(t.row[0], "Moyenne des 21 pays")} '
                f'en moyenne des 21 pays), mais {g(t.row[4])} seulement la regardent souvent, contre {g(t.row[2])} pour les '
                'réseaux sociaux.')
        st.caption(f'OCDE, 2024 ; 18–24 ans seulement. {EXTERNAL}')
    with st.container(border=True):
        t = cat['R2ref']['table']
        top = t[t.value.notna()].iloc[0]
        st.subheader(f'« Source de référence » : {top.row} en tête chez ceux qui la suivent ({who})')
        hbars(t, 'r2_ref')
        h, f2 = t[t.row == 'Hugo Décrypte'].iloc[0], t[t.row == 'France 2'].iloc[0]
        lecture(f'Parmi les personnes ({who}) qui le suivent, HugoDécrypte est une « source de référence » pour '
                f'{pct(h.value)} (n = {nfr(h.n)}), contre {pct(f2.value)} pour France 2 (n = {nfr(f2.n)}).')
        if age != '15–24 ans':
            y = at.reference_sources(long_data()['confiance_barometre_2023_2025'], '15–24 ans').set_index('row')
            st.markdown(f'Chez les 15–24 ans qui les suivent : HugoDécrypte {pct(y.value["Hugo Décrypte"])} '
                        f'(n = {nfr(y.n["Hugo Décrypte"])}), France 2 {pct(y.value["France 2"])} (n = {nfr(y.n["France 2"])}).')
        st.caption(f'Base : personnes qui suivent la marque (n au survol). Source : {cat["R2ref"]["source"]}.')
    with st.container(border=True):
        st.subheader('Podcasts : une preuve faible')
        badge('Preuve faible', warn=True)
        st.markdown('Nos données soutiennent peu les podcasts : la catégorie « radio / podcasts » ne les isole pas, et les repères '
                    'sont modestes (24,9 % des 15–24 ans écoutent via une application de podcasts chaque semaine en 2026 [5] ; '
                    '13 % des Français s’informent par podcast chaque jour [8]). Nous recommandons de privilégier la vidéo courte.')
    limit('Nous ne savons pas si ces formats améliorent la qualité de l’information reçue : cela se testerait avec une '
          'expérience comme la nôtre.')


def reco_r3(cat, age, who):
    action_box('Encourager, avec les plateformes et les opérateurs, des actions d’éducation à l’information tournées vers les '
               '25–44 ans et la connaissance des outils de vérification.',
               'faible (descriptif ; aucun effet de formation mesuré en France)')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['R3age']['table']
        low = t.iloc[-1]
        st.subheader(f'Les {low.row} jugent le moins bien les fausses publications')
        hbars(t, 'r3_age')
        lecture(f'Les {low.row} jugent correctement {pct(low.value)} des fausses publications, contre '
                f'{pct(lookup(t, "15–24 ans"))} pour les 15–24 ans et {pct(lookup(t, "60 ans et plus"))} pour les 60 ans et plus.')
        st.caption(f'n au survol. {NOFILTER}')
    with right, st.container(border=True):
        t = cat['R3actions']['table']
        g = at.coupe_group(age)
        st.subheader(f'Les actions jugées les plus efficaces : {t.row[0].lower()} en tête')
        hbars(t, 'r3_actions')
        edu = t[t.row == 'Éduquer aux médias'].iloc[0]
        lecture(f'{pct(edu.value)} citent l’éducation aux médias parmi les trois actions les plus efficaces '
                f'({"tous âges" if g in (None, "Ensemble") else who}).')
        if g is None:
            st.caption('Ce tableau déjà calculé n’a pas de groupe « 35 ans et plus » : il montre tous les âges.')
        st.caption(f'Plusieurs réponses possibles (trois au plus) · n = {nfr(edu.n)}.')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['R3unknown']['table']
        st.subheader('Les outils de vérification sont mal connus…')
        hbars(t, 'r3_unknown')
        lecture(f'{pct(lookup(t, "Fact-checking de journalistes"))} ne connaissent pas le fact-checking de journalistes et '
                f'{pct(lookup(t, "Community Notes"))} les Community Notes.')
        st.caption(f'Part qui ne connaît pas l’outil · n = {nfr(t.n.max())}. {NOFILTER}')
    with right, st.container(border=True):
        t = cat['R3useful']['table']
        st.subheader('… mais jugés efficaces par ceux qui les utilisent')
        hbars(t, 'r3_useful')
        lecture(f'Ceux qui les utilisent jugent efficaces le fact-checking de journalistes ({pct(lookup(t, "Fact-checking de journalistes"))}) '
                f'et les Community Notes ({pct(lookup(t, "Community Notes"))}).')
        st.caption(f'« Tout à fait » ou « plutôt » efficace, parmi les utilisateurs (n au survol). {NOFILTER}')
    s = long_data()['series_longues']
    trained = at.long_value(s, 'Reuters DNR', 'A reçu une formation à l’usage de l’info (éducation aux médias)', 'Ensemble')
    st.metric('des Français déclarent avoir reçu une formation à l’usage de l’information (2025, le plus bas des pays étudiés)',
              pct(trained, 0))
    st.caption('Source : Reuters Institute, Digital News Report 2025 [2]. ' + EXTERNAL)
    v = cat['R3vigil']['table']
    limit(f'Se dire vigilant ne suffit pas ({pct(lookup(v, "Vérifie systématiquement"))} de bons jugements chez ceux qui vérifient '
          f'« systématiquement », {pct(lookup(v, "Ne vérifie jamais"))} chez ceux qui ne vérifient « jamais »), et nous n’avons '
          'aucune mesure de l’effet d’une formation en France.')


def reco_r4(cat, age, who):
    action_box('Utiliser les rapports de transparence et les possibilités d’accès aux données prévus par le DSA pour demander : '
               'la part des contenus étiquetés, le délai d’affichage d’un bandeau, l’audience des contenus corrigés, et la '
               'qualité des réponses des IA conversationnelles à des questions d’actualité.',
               'faible (répond à un manque de données)')
    left, right = st.columns(2, gap='large')
    with left, st.container(border=True):
        t = cat['R4daily']['table']
        st.subheader('Les jeunes s’informent bien plus souvent via une IA conversationnelle')
        badge('Terrain 2025 seulement')
        hbars(t, 'r4_daily')
        lecture(f'{pct(lookup(t, "15–24 ans"))} des 15–24 ans utilisent une IA conversationnelle chaque jour pour s’informer, '
                f'contre {pct(lookup(t, "35 ans et plus"))} des 35 ans et plus.')
        st.caption(f'n au survol. {NOFILTER}')
    with right, st.container(border=True):
        t = cat['R4trust']['table']
        st.subheader('Et ils leur font bien plus confiance')
        badge('Terrain 2025 seulement')
        hbars(t, 'r4_trust')
        lecture(f'{pct(lookup(t, "15–24 ans"))} des 15–24 ans font confiance aux informations venant d’une IA '
                f'conversationnelle, contre {pct(lookup(t, "35 ans et plus"))} des 35 ans et plus.')
        st.caption(f'« Tout à fait » ou « plutôt » confiance (n au survol). {NOFILTER}')
    with st.container(border=True):
        st.subheader('Ce qu’on ne peut pas mesurer aujourd’hui')
        st.markdown('- la part de fausses informations réellement vue sur chaque canal : on ne peut pas dire si l’information '
                    'est de moindre qualité sur les plateformes ;\n'
                    '- la vitesse d’affichage des bandeaux et son effet (les études sur X suggèrent que les notes arrivent '
                    'souvent trop tard [11]) ;\n'
                    '- la part des contenus étiquetés et l’audience des contenus corrigés ;\n'
                    '- la qualité des réponses des IA conversationnelles à des questions d’actualité.')
    limit('Cette recommandation répond à un manque de données plus qu’à un résultat.')


def page_recos(age):
    cat = catalog(age)
    who = who_of(age)
    st.caption('Le DSA fait de l’ARCOM le coordinateur national pour la France, mais la Commission européenne est seule '
               'compétente pour contrôler les obligations de gestion des risques des très grandes plateformes : l’ARCOM peut '
               '**recommander, encourager, faire remonter et mesurer** [12].')
    reco = st.radio('Recommandation', RECOS, horizontal=True, key='reco')
    st.markdown(f'### {reco.split(" · ")[0]}. {CARDS[RECOS.index(reco)][0]}')
    [reco_r1, reco_r2, reco_r3, reco_r4][RECOS.index(reco)](cat, age, who)
    csv_button(cat, 'Recommandations', 'recommandations')


# ---------------------------------------------------------------- 4 · Sources et méthode
REFERENCES = [
    ('Médiamétrie / DEPS (ministère de la Culture), *Chiffres clés 2024 – Télévision*, tableau 2 (durée d’écoute individuelle, 2014–2023)',
     'https://www.culture.gouv.fr/fr/Media/medias-creation-rapide/chiffres-cles-2024_deps_television_fiche.pdf'),
    ('Reuters Institute, *Digital News Report 2025*, pages France (et éditions 2018, 2020, 2023, 2024 ; panel en ligne, environ 2 000 personnes)',
     'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2025-06/Digital_News-Report_2025.pdf'),
    ('ARCOM, baromètre *Les Français et l’information* : vague 2023 (terrain 22 novembre–20 décembre 2023, 3 346 personnes) et vague 2025 (16 juin–23 juillet 2025, 3 377 personnes) ; calculs pondérés par l’équipe',
     SOURCE_URL),
    ('Commission européenne, Eurobaromètre Flash « Media & News » 2022 et 2023, « Social Media » 2025 (France)',
     'https://data.europa.eu/data/datasets/s3592_fl014ep_eng'),
    ('ARCOM, *Tendances audio-vidéo*, vagues 2025 et 2026 (microdonnées, calculs pondérés par l’équipe)',
     'https://www.data.gouv.fr/datasets/tendances-audio-video-barometre'),
    ('ARCOM, enquête *Les Français et les fausses informations*, 14–26 novembre 2025, 2 001 personnes de 15 ans et plus, 10 publications ; calculs pondérés par l’équipe',
     jd.URL),
    ('OCDE, *Truth Quest Survey 2024* (21 pays)',
     'https://sdmx.oecd.org/public/rest/data/OECD.STI.DEP,DSD_TQ_SURVEY@DF_TRUTH_QUEST,1.0/all?format=csvfilewithlabels'),
    ('La Croix – Verian – La Poste, *La confiance des Français dans les médias*, 39e édition, janvier 2026 (1 500 personnes, en ligne)',
     'https://www.veriangroup.com/hubfs/C121003251%20-%20La%20Croix%20-%20Barom%C3%A8tre%20M%C3%A9dias%202025%20-%20Rapport%20final-2.pdf'),
    ('INJEP / Crédoc, *Le rapport des jeunes aux informations en 2024*', 'https://credoc.fr/download/pdf/Sou/Sou2024-5006.pdf'),
    ('Martel et Rand (2024), *Nature Human Behaviour* ; chiffres lus dans la synthèse du MIT Initiative on the Digital Economy',
     'https://doi.org/10.1038/s41562-024-01973-x'),
    ('Chuai et al. (2024), −62,0 % de republications ; Slaughter et al. (2025), −46,1 %', 'https://arxiv.org/abs/2409.08781'),
    ('Règlement (UE) 2022/2065 (DSA) ; Commission européenne, « Coordinateurs des services numériques »',
     'https://eur-lex.europa.eu/eli/reg/2022/2065/oj'),
]


def page_sources(age):
    cat = catalog(age)
    st.subheader('Sources')
    st.markdown('\n'.join(f'{i}. {text}. [Lien]({url})' for i, (text, url) in enumerate(REFERENCES, 1)))
    st.caption('Autres liens : synthèse MIT IDE (https://ide.mit.edu/wp-content/uploads/2024/10/10-21-24-research-brief-final.pdf) ; '
               'Slaughter et al. 2025 (https://arxiv.org/abs/2502.13322) ; coordinateurs des services numériques '
               '(https://digital-strategy.ec.europa.eu/fr/policies/dsa-dscs).')
    left, right = st.columns(2, gap='large')
    with left:
        st.subheader('Méthode')
        st.markdown(
            '- **Dates de terrain** : baromètre ARCOM 22 novembre–20 décembre 2023 et 16 juin–23 juillet 2025 ; enquête fausses '
            'informations 14–26 novembre 2025 ; Tendances audio-vidéo : vague 2025 (terrain novembre 2024) et 2026 ; '
            'OCDE Truth Quest 2024 ; La Croix – Verian janvier 2026.\n'
            '- **Pondération** : tous les pourcentages ARCOM sont pondérés (POIDS03 pour 2023, POIDS pour 2025 et pour l’enquête '
            'fausses informations). Le n affiché est le nombre de réponses (non pondéré).\n'
            '- **Règle n < 50** : un groupe de moins de 50 personnes (ou 50 jugements) n’affiche aucun pourcentage ; il est '
            'signalé sous le graphique.\n'
            '- **Filtre Âge** : appliqué aux graphiques calculés sur le baromètre et sur l’enquête. Dans l’enquête, « 35 ans et '
            'plus » regroupe les 35–44, 45–59 et 60 ans et plus, à partir des données individuelles pondérées. Les séries '
            'externes et les tableaux déjà calculés qui montrent tous les âges le signalent.\n'
            '- **Descriptif uniquement** : pourcentages et comparaisons simples ; les écarts sont des associations, pas des causes.')
        st.subheader('Ruptures de séries')
        st.markdown(
            '- Médiamétrie : depuis le 30 mars 2020, écoute hors domicile et sur les autres écrans comptée (15 ans et plus) ; '
            'les groupes 35–49 ans (2014–2018) et 15–49 ans (2019–2022) ne sont pas continus : non affichés.\n'
            '- Reuters : valeurs lues sur graphique ; changement d’échantillonnage et de pondération à partir de 2021.\n'
            '- Eurobaromètre : question reformulée en 2025.\n'
            '- Baromètre ARCOM : saisons différentes (hiver 2023, été 2025) ; 133 réponses manquantes sur les canaux en ligne '
            'en 2023 ; IA conversationnelle absente en 2023.\n'
            '- Tendances audio-vidéo : échelle de fréquence changée en 2026 (libellés 2025 supposés).\n'
            '- Crédoc 2008 et 2012 : codes probablement inversés, jamais affichés.')
    with right:
        st.subheader('Limites')
        st.markdown(
            'Les enquêtes ARCOM sont des panels en ligne à quotas, non aléatoires ; l’analyse est descriptive (pourcentages '
            'pondérés, groupes de moins de 50 personnes masqués). L’enquête sur les fausses informations ne teste que dix '
            'publications. Le texte des étiquettes n’est pas documenté ; sur la seule publication vraie étiquetée, le bandeau '
            'abaisse un peu la croyance (51,3 % contre 54,7 % sans étiquette) : il faut éviter d’étiqueter à tort un contenu vrai. '
            'Les deux vagues du baromètre diffèrent par la saison et par la base ; les valeurs Reuters sont lues sur graphique '
            '(méthode changée en 2021) ; la question d’Eurobaromètre est reformulée en 2025 ; l’échelle des vidéos courtes '
            'change entre 2025 et 2026 (libellés 2025 supposés). Les preuves externes sur les étiquettes viennent surtout '
            'd’expériences américaines. Les écarts entre groupes sont des associations, pas des causes.')
        with st.container(border=True):
            st.markdown('**Tous les chiffres affichés, en un seul fichier**')
            st.caption(f'Colonnes : page, graphique, groupe, valeur, n, source · filtre Âge : {who_of(age)}.')
            csv_button(cat, None, 'tous_les_chiffres', 'Télécharger tous les chiffres (CSV)')


# ---------------------------------------------------------------- page
st.title('Les jeunes s’informent surtout sur les réseaux sociaux : comment l’ARCOM peut agir')
st.caption('Tableau de bord de la note d’information à l’ARCOM · descriptif : pourcentages pondérés, comparaisons simples')
page = st.radio('Page', PAGES, horizontal=True, key='page', label_visibility='collapsed')
age = st.radio('Âge', at.AGE_FILTER, horizontal=True, key='age')
st.divider()
{PAGES[0]: page_home, PAGES[1]: page_constat, PAGES[2]: page_probleme,
 PAGES[3]: page_recos, PAGES[4]: page_sources}[page](age)
st.caption('Résultats pondérés · groupe de moins de 50 personnes : pourcentage masqué · n au survol ou sous le graphique.')
