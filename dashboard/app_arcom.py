"""Tableau de bord ARCOM : suit la note d'information (Constat → Problème → Recommandations).

Descriptif uniquement : pourcentages pondérés, groupes de moins de 50 personnes masqués,
aucune régression, aucun intervalle de confiance, aucun test.
Les calculs sont dans arcom_tables.py (testables sans Streamlit) ; ce fichier ne fait que l'affichage.
Vue principale légère (titre, graphique, une ligne de lecture) ; précisions de fiabilité repliées
sous chaque graphique (« Sources et précisions »). Couleurs et style de l'Arcom, locaux à ce fichier.
"""
import os
os.environ['NOTE_MODE'] = '1'

import base64
import json
from pathlib import Path
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
import streamlit as _streamlit
from i18n import TranslatedStreamlit, init_language, language_changed, language, t as tr, using_language, table as translated_table
init_language(_streamlit)
st = TranslatedStreamlit(_streamlit)
from palette import HOVERLABEL
from data import CACHE, SOURCE_URL, load_snapshot
import judgments_data as jd
import arcom_tables as at
from arcom_tables import fr, pct, hm, nfr, lookup

# Couleurs du site arcom.fr (locales à ce tableau de bord ; palette.py n'est pas modifié)
BLUE = '#005FE8'       # bleu vif : barres, grands chiffres, boutons
NAVY = '#141433'       # marine : texte, titres
DEEP = '#002152'       # marine profond
CYAN = '#00FFFF'       # accents
PALE = '#E5F0FF'       # bleu très clair : cartes, flèches
LIGHT = '#F3F3F5'      # gris clair
GREY = '#B7B7C1'       # gris des séries de comparaison
ASSETS = Path(__file__).resolve().parent / 'assets'
FOOTER = 'Outil réalisé dans le cadre du M2 DADEE, non officiel · données publiques Arcom'


def data_uri(name, mime):
    return f'data:{mime};base64,' + base64.b64encode((ASSETS / name).read_bytes()).decode()


st.set_page_config(page_title='Les jeunes et l’information · tableau de bord Arcom', page_icon=str(ASSETS / 'logo_arcom.png'),
                   layout='wide')
st.markdown(f'''<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');
html, body, .stApp, .stMarkdown, button, input, label, p, li {{font-family:'Plus Jakarta Sans',sans-serif}}
.stApp{{background:#FFFFFF;color:{NAVY}}}
.block-container{{padding-top:3.4rem;max-width:1320px}}
h1,h2,h3,h4{{font-family:'Plus Jakarta Sans',sans-serif!important;color:{NAVY}!important;font-weight:800!important;letter-spacing:-.02em}}
h3{{font-size:1.12rem!important;line-height:1.35!important;padding:.1rem 0 .3rem!important}}
.entete{{display:flex;align-items:center;gap:28px;padding:6px 0 14px;border-bottom:1px solid {PALE};margin-bottom:12px}}
.entete img{{height:64px}}
.entete .titre{{font-weight:800;font-size:1.65rem;line-height:1.2;color:{NAVY};letter-spacing:-.02em}}
.entete .sous{{font-size:.86rem;color:#55556A;margin-top:4px}}
/* menu : pilules bleues (radios restylés) */
.st-key-page [role=radiogroup], .st-key-age [role=radiogroup], .st-key-reco [role=radiogroup]{{gap:6px;flex-wrap:wrap}}
.st-key-page label[data-testid=stRadioOption], .st-key-age label[data-testid=stRadioOption],
.st-key-reco label[data-testid=stRadioOption]{{border:1px solid #CFE0FA;background:#fff;border-radius:999px;padding:5px 15px;margin:0}}
.st-key-page label[data-testid=stRadioOption] > div > div:first-child, .st-key-age label[data-testid=stRadioOption] > div > div:first-child,
.st-key-reco label[data-testid=stRadioOption] > div > div:first-child{{display:none}}
.st-key-page label[data-selected=true], .st-key-age label[data-selected=true], .st-key-reco label[data-selected=true]{{background:{BLUE};border-color:{BLUE}}}
.st-key-page label[data-selected=true] p, .st-key-age label[data-selected=true] p, .st-key-reco label[data-selected=true] p{{color:#fff!important;font-weight:700}}
.st-key-page label:hover, .st-key-age label:hover, .st-key-reco label:hover{{border-color:{BLUE}}}
.st-key-page label p{{font-weight:600;font-size:.95rem}}
.st-key-page{{border-bottom:1px solid {PALE};padding-bottom:12px;margin-bottom:4px}}
.st-key-infos_onglet [role=radiogroup]{{gap:6px;flex-wrap:wrap}}
.st-key-infos_onglet label[data-testid=stRadioOption]{{border:1px solid #CFE0FA;background:#fff;border-radius:999px;padding:5px 14px;margin:0}}
.st-key-infos_onglet label[data-testid=stRadioOption] > div > div:first-child{{display:none}}
.st-key-infos_onglet label[data-selected=true]{{background:{BLUE};border-color:{BLUE}}}
.st-key-infos_onglet label[data-selected=true] p{{color:#fff!important;font-weight:700}}
.st-key-infos_onglet label p{{font-weight:600}}
/* cartes */
div[data-testid="stVerticalBlockBorderWrapper"], div[data-testid="stVerticalBlock"].st-key-card,
.stVerticalBlock[class*="st-key-carte"]{{border-color:{PALE}!important;border-radius:6px}}
div[class*="st-key-carte"]{{border:1px solid #CFE0FA!important;border-radius:6px!important;padding:18px 20px!important}}
.chip{{display:inline-block;padding:2px 10px;border-radius:999px;font-size:.72rem;font-weight:600;margin-bottom:2px;cursor:help}}
.chip.age{{background:{PALE};color:{BLUE};border:1px solid #C2DBFF}}
.chip.tous{{background:{LIGHT};color:#55556A;border:1px solid #E1E1E6}}
.lecture{{font-size:.92rem;color:#33334D;margin:.1rem 0 .3rem}}
/* chiffres-clés */
.heros{{display:grid;grid-template-columns:minmax(0,2.3fr) minmax(0,1fr);gap:28px;align-items:center;margin:8px 0 18px}}
.heros h2{{font-size:2.5rem!important;line-height:1.1;margin:0 0 6px;padding:0}}
.heros .intro{{font-size:1rem;color:#33334D;margin-bottom:18px;max-width:760px}}
.kpis{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}}
.kpi{{border:1px solid {PALE};border-radius:6px;display:flex;flex-direction:column;background:#fff}}
.kpi .corps{{padding:16px 16px 12px;flex:1}}
.kpi .nombre{{font-weight:800;color:{BLUE};font-size:2.6rem;line-height:1;letter-spacing:-.03em}}
.kpi .texte{{font-size:.9rem;color:{NAVY};margin:10px 0 8px;line-height:1.35}}
.kpi .pied{{background:{NAVY};color:#fff;font-weight:700;font-size:.78rem;padding:9px 14px;border-radius:0 0 6px 6px}}
.decor img{{width:100%;max-width:330px;display:block;margin:auto}}
.st-key-carte_r0 h4,.st-key-carte_r1 h4,.st-key-carte_r2 h4,.st-key-carte_r3 h4{{font-size:1rem!important}}
.etiquette{{font-weight:800;color:{NAVY};font-size:.95rem}}
.etiquette span{{font-weight:500;color:#55556A;font-size:.8rem;margin-left:10px}}
/* bouton flèche des cartes et boutons bleus */
div[class*="st-key-go_"] button{{background:{PALE};border:none;color:{BLUE};width:46px;height:46px;font-size:1.3rem;border-radius:3px;float:right}}
div[class*="st-key-go_"] button:hover{{background:#C2DBFF;color:{BLUE}}}
.stDownloadButton button, div[class*="st-key-pdf_make"] button{{background:{BLUE};color:#fff;border:none;border-radius:3px;font-weight:600}}
.stDownloadButton button:hover, div[class*="st-key-pdf_make"] button:hover{{background:{DEEP};color:#fff}}
div[data-testid="stExpander"] details{{border:none;border-top:1px solid {PALE};border-radius:0}}
div[data-testid="stExpander"] summary p{{font-size:.84rem;color:{BLUE};font-weight:600}}
div[data-testid="stAlert"]{{background:{PALE};color:{NAVY};border-radius:4px}}
h4{{font-size:1rem!important;line-height:1.35!important}}
span[data-baseweb=tag]{{background:{BLUE}!important}}
div[class*="st-key-go_"]{{width:100%}}
div[class*="st-key-go_"] .stButton{{display:flex;justify-content:flex-end;width:100%}}
div[class*="st-key-go_"] button p{{font-size:1.35rem!important;font-weight:700}}
div[class*="st-key-carte_r"] p{{font-size:.95rem}}
.pied-page{{margin-top:40px;padding-top:12px;border-top:1px solid {PALE};font-size:.75rem;color:#8A8A9A}}
@media (max-width:900px){{.heros{{grid-template-columns:1fr}}.decor{{display:none}}.kpis{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media (max-width:640px){{.block-container{{padding-left:.8rem;padding-right:.8rem}}.heros h2{{font-size:1.8rem!important}}
  .kpi .nombre{{font-size:2rem}}.entete img{{height:44px}}.entete .titre{{font-size:1.15rem}}.entete{{gap:14px}}}}
</style>''', unsafe_allow_html=True)


st.markdown("""<style>
.block-container{padding-top:4.6rem!important}
.st-key-entete_bloc{position:relative}
.st-key-lang{position:absolute;top:-42px;right:0;width:auto!important;min-width:0;z-index:5}
.st-key-lang [data-testid="stButtonGroup"]{width:auto!important;justify-content:flex-end}

.st-key-lang button{border:1px solid #005FE8!important;color:#141433!important;border-radius:20px!important;padding:4px 10px!important;white-space:nowrap}
.st-key-lang button[aria-checked=true]{background:#005FE8!important;color:white!important}
.st-key-lang button[aria-checked=true] p{color:white!important}
.st-key-lang button:focus-visible{outline:2px solid #141433}
div.st-key-publication_fr, div.st-key-publication_en{border:1px solid #DFDFE5;border-radius:5px;padding:14px 18px;margin:8px 0}
.publication-title{font-weight:700;color:#141433;margin-bottom:3px}
.publication-meta{font-size:.8rem;color:#656578;margin-top:5px}
.publication-icon{color:#005FE8;text-align:center;line-height:0}
.publication-icon svg{width:30px;height:36px}
</style>""", unsafe_allow_html=True)


DOC_ICON = ('<svg viewBox="0 0 30 36" xmlns="http://www.w3.org/2000/svg"><path d="M3 1h16l8 8v26H3z" fill="#005FE8"/>'
            '<path d="M19 1v8h8z" fill="#9CC3FF"/><rect x="7" y="15" width="16" height="2" fill="#fff"/>'
            '<rect x="7" y="20" width="16" height="2" fill="#fff"/><rect x="7" y="25" width="10" height="2" fill="#fff"/></svg>')


def publication_downloads():
    publications = Path(__file__).resolve().parent / 'publications'
    docs = [
        ('fr', 'note_information_ARCOM_FR.pdf', 'en français', 'version française',
         'Les jeunes s’informent surtout sur les réseaux sociaux : comment l’ARCOM peut agir sur la qualité de l’information'),
        ('en', 'information_note_ARCOM_EN.pdf', 'en anglais', 'version anglaise',
         'Young people mainly get their news from social media: how ARCOM can act on the quality of information'),
    ]
    for code, filename, doc_language, version, title in docs:
        path = publications / filename
        with st.container(key=f'publication_{code}'):
            icon, text, download = st.columns([.5, 8, 1.8], vertical_alignment='center')
            with icon:
                st.markdown('<div class="publication-icon" aria-hidden="true">' + DOC_ICON + '</div>', unsafe_allow_html=True)
            with text:
                size = fr(path.stat().st_size / 1_000_000, 2)
                unit = 'MB' if language() == 'en' else 'Mo'
                st.markdown(f'<div class="publication-title">Télécharger la note d’information · {version}</div>'
                            f'<div>{title}</div><div class="publication-meta">Note d’information · PDF · '
                            f'{size} {unit} · {doc_language} · Version provisoire</div>', unsafe_allow_html=True)
            with download:
                st.download_button('Télécharger ↓', path.read_bytes(), filename, 'application/pdf',
                                   key=f'publication_download_{code}', on_click='ignore')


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
def _catalog(age, _schema='v3'):
    return at.catalog(barometer(), survey()[0], long_data(), age)


def catalog(age):
    survey()  # contrôle des colonnes avant d'utiliser le résultat mis en cache
    return _catalog(age)


# ---------------------------------------------------------------- graphiques
LAYOUT = dict(hoverlabel=HOVERLABEL, margin=dict(l=0, r=60, t=10, b=20), paper_bgcolor='rgba(0,0,0,0)',
              plot_bgcolor='rgba(0,0,0,0)', font=dict(family='Plus Jakarta Sans, Arial, sans-serif', size=12, color=NAVY),
              separators=', ')
GRID = '#EEF1F6'
CONFIG = {'displayModeBar': False}
BANNER_COLORS = {'Sans étiquette': GREY, 'Bandeau de vérification': BLUE, 'Note de la communauté': NAVY}
YEAR_COLORS = {'2023': GREY, '2025': BLUE}
REUTERS_BREAK_TEXT = 'méthode changée en 2021'
TV_BREAK_TEXT = 'mesure changée en 2020'


def recording():
    return isinstance(st.target, Recorder)


def label(text, width=34):
    return '<br>'.join(wrap(str(tr(text)), width)) or str(tr(text))


def t_unit(unit):
    return tr(unit).replace(' %', '%') if language() == 'en' else unit


def n_text(n):
    return '—' if pd.isna(n) else nfr(n)


def show(fig, key, height, top=10):
    fig.update_layout(**LAYOUT, height=height)
    if language() == 'en':
        fig.update_layout(separators='.,')
    fig.update_layout(margin=dict(t=top))
    st.plotly_chart(fig, width='stretch', key=key, config=CONFIG)


def masked_note(t):
    masked = t[t.value.isna()]
    if len(masked):
        st.caption('Masqué (moins de 50 personnes) : '
                   + ', '.join(f'{tr(r.row)} (n = {n_text(r.n)})' for r in masked.itertuples()))


def hbars(t, key, unit=' %', xmax=100, digits=1, sort=True):
    """Barres horizontales d'une seule couleur, la plus grande en haut ; n au survol."""
    unit = t_unit(unit)
    if sort:
        t = t.sort_values('value', ascending=False, na_position='last', kind='stable')
    shown = t[t.value.notna()]
    if recording():
        st.chart('hbars', shown, unit=unit, xmax=xmax, digits=digits)
    else:
        fig = go.Figure(go.Bar(
            x=shown.value, y=[label(r) for r in shown.row], orientation='h', marker_color=BLUE, showlegend=False,
            text=[fr(v, digits) + unit for v in shown.value], textposition='outside', cliponaxis=False,
            textfont=dict(color=NAVY), customdata=[n_text(n) for n in shown.n],
            hovertemplate='%{y}<br><b>%{text}</b><br>n = %{customdata}<extra></extra>'))
        fig.update_layout(bargap=0.38, xaxis=dict(range=[0, xmax], ticksuffix=unit, showgrid=True, gridcolor=GRID),
                          yaxis=dict(autorange='reversed', automargin=True))
        show(fig, key, max(170, 34 * len(shown) + 60))
    masked_note(t)


def gbars(t, order, colors, key, unit=' %', xmax=100, digits=1, overlay=False):
    """Barres horizontales groupées : la couleur porte le sens (année, étiquette, groupe comparé)."""
    unit = t_unit(unit)
    if recording():
        st.chart('gbars', t, order=order, colors=colors, unit=unit, xmax=xmax, digits=digits)
        masked_note(t)
        return
    fig = go.Figure()
    rows = [label(r) for r in dict.fromkeys(t.row)]
    for s in order:
        sub = t[(t.series == s) & t.value.notna()]
        fig.add_trace(go.Bar(
            x=sub.value, y=[label(r) for r in sub.row], orientation='h', name=tr(s), marker_color=colors[s],
            text=[fr(v, digits) + unit for v in sub.value], textposition='outside', cliponaxis=False,
            textfont=dict(color=NAVY), customdata=[n_text(n) for n in sub.n],
            hovertemplate='%{y}<br>%{fullData.name} : <b>%{text}</b><br>n = %{customdata}<extra></extra>'))
    fig.update_layout(barmode='overlay' if overlay else 'group', bargap=0.35 if overlay else 0.28, bargroupgap=0.06,
                      showlegend=len(order) > 1, legend=dict(orientation='h', y=1.0, yanchor='bottom', x=0, xanchor='left'),
                      xaxis=dict(range=[0, xmax], ticksuffix=unit, showgrid=True, gridcolor=GRID),
                      yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=rows, automargin=True))
    per_row = 34 if overlay else 21 * len(order) + 20
    show(fig, key, max(220, per_row * len(rows) + 80), top=40 if len(order) > 1 else 10)
    masked_note(t)


def ends(t, brk):
    """Années étiquetées : début et fin de chaque période."""
    return {y for segs in at.periods(t, brk).values() for seg in segs for y, _ in seg}


def lines(t, colors, key, unit, ymax, brk, brk_text, text=None, height=310, ytitle=None):
    """Courbes (séries dans le temps) : deux segments séparés, sans trait entre eux, à la rupture `brk`."""
    unit = t_unit(unit)
    text = text or (lambda v: fr(v, 0) + unit)
    labelled = ends(t, brk)
    if recording():
        st.chart('lines', t, colors=colors, unit=unit, ymax=ymax, brk=brk, brk_text=brk_text, text=text,
                 labelled=labelled, ytitle=ytitle)
        return
    fig = go.Figure()
    for s, color in colors.items():
        sub = t[t.series == s].sort_values('row')
        # un point vide entre les deux périodes : la courbe s'interrompt
        x = list(sub.row[sub.row < brk]) + [brk - 0.5] + list(sub.row[sub.row >= brk])
        y = list(sub.value[sub.row < brk]) + [None] + list(sub.value[sub.row >= brk])
        shown = ['' if v is None or r not in labelled else text(v) for r, v in zip(x, y)]
        fig.add_trace(go.Scatter(
            x=x, y=y, name=tr(s), mode='lines+markers+text', line=dict(color=color, width=3), connectgaps=False,
            marker=dict(size=6, color=color), text=shown, textposition='top center', textfont=dict(color=NAVY, size=11),
            customdata=['' if v is None else text(v) for v in y],
            hovertemplate='%{x} · %{fullData.name}<br><b>%{customdata}</b><extra></extra>'))
    fig.add_vline(x=brk - 0.5, line_dash='dot', line_color='#8A8A9A')
    fig.add_annotation(x=brk - 0.5, y=ymax * 0.01, yanchor='bottom', text=tr(brk_text), showarrow=False, xanchor='left',
                       xshift=4, font=dict(size=10, color='#55556A'), bgcolor='rgba(255,255,255,.85)')
    fig.update_layout(showlegend=len(colors) > 1, legend=dict(orientation='h', y=1.0, yanchor='bottom', x=0),
                      xaxis=dict(tickmode='array', tickvals=sorted(t.row.unique()), showgrid=False),
                      yaxis=dict(range=[0, ymax], ticksuffix=unit if unit.strip() == '%' else '', showgrid=True,
                                 gridcolor=GRID, title=tr(ytitle)))
    show(fig, key, height, top=30)


def chip(filtre):
    """Petite puce discrète : « Filtre Âge » (bleu clair) ou « Tous âges » (gris) ; l'explication au survol."""
    text, applied = filtre
    name = ('Filtre Âge (en partie)' if 'sauf' in text else 'Filtre Âge') if applied else 'Tous âges'
    return f'<span class="chip {"age" if applied else "tous"}" title="{tr(text)}">{name}</span>'


def head(title, filtre, level=3):
    """Haut de carte : puce filtre puis titre court."""
    if recording():
        st.subheader(title)
        st.badges([], False, filtre)
        return
    st.markdown(chip(filtre), unsafe_allow_html=True)
    st.markdown(f'{"#" * level} {title}')


def fb(cat, key, age):
    return at.age_badge(cat[key]['filtre'], age)


def lecture(text):
    if recording():
        st.markdown(f'**Lecture.** {text}')
    else:
        st.markdown(f'<div class="lecture">{text}</div>', unsafe_allow_html=True)


def details(*lines, source=None, filtre=None):
    """Précisions de fiabilité, repliées sous le graphique (une puce par ligne)."""
    bits = [l for l in lines if l]
    if filtre:
        bits.append(f'Filtre Âge : {filtre[0][0].lower() + filtre[0][1:]}.')
    if source:
        bits.append(f'Source : {source}.')
    with st.expander('Sources et précisions'):
        st.caption('\n'.join(f'- {b}' for b in bits))


def csv_button(cat, page, key, label='Télécharger les chiffres de cette page (CSV)'):
    if recording():
        return
    table = at.export(cat)
    if page:
        table = table[table.page == page]
    st.download_button(label, table.to_csv(index=False).encode('utf-8-sig'),
                       f'arcom_{key}.csv', 'text/csv', key=f'csv_{key}')


def who_of(age):
    return 'tous âges' if age == at.ALL_AGES else age


def span(seg, fmt):
    (y0, v0), (y1, v1) = seg
    return f'{fmt(v0)} → {fmt(v1)} ({y0}–{y1})'


def p0(v):
    return pct(v, 0)


# ---------------------------------------------------------------- enregistreur (export PDF)
class Recorder:
    """Remplace `st` le temps de rejouer une page : garde les textes, pastilles et tableaux, sans rien afficher.

    Les widgets renvoient les valeurs choisies (`state`) : le PDF suit les mêmes filtres que l'écran.
    """

    def __init__(self, state):
        self.state, self.items = state, []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def _add(self, kind, **data):
        self.items.append(dict(kind=kind, **data))

    def container(self, border=False, **_):
        return Card(self) if border else self

    def columns(self, spec, **_):
        return [self] * (spec if isinstance(spec, int) else len(spec))

    def radio(self, label, options, key=None, **_):
        return self.state.get(key, options[0])

    def selectbox(self, label, options, key=None, **_):
        return self.state.get(key, options[0])

    def multiselect(self, label, options, default=None, key=None, **_):
        return self.state.get(key, default or [])

    def button(self, *a, **k):
        return False

    def subheader(self, text, **_):
        self._add('title', text=text)

    def markdown(self, text, **_):
        self._add('text', text=text)

    def caption(self, text, **_):
        self._add('caption', text=text)

    def expander(self, label, **_):
        self._add('sub', text=label)
        return self

    def info(self, text, **_):
        self._add('info', text=text)

    def warning(self, text, **_):
        self._add('warning', text=text)

    def metric(self, label, value, **_):
        self._add('text', text=f'**{value}** {label}')

    def chart(self, kind, table, **params):
        params = {k: ([tr(v) for v in value] if k == 'order' else
                      {tr(a): b for a, b in value.items()} if k == 'colors' else tr(value))
                  for k, value in params.items()}
        self._add('chart', chart=kind, table=translated_table(table), **params)

    def badges(self, texts, warn, filtre):
        self._add('badges', texts=[tr(x) for x in texts], warn=warn, filtre=(tr(filtre[0]), filtre[1]))

    def html_figures(self, figures):
        self._add('figures', figures=[(v, tr(txt), (tr(f[0]), f[1])) for v, txt, f in figures])

    def __getattr__(self, name):  # plotly_chart, download_button, divider… : rien à garder
        return lambda *a, **k: None


class Card:
    def __init__(self, rec):
        self.rec = rec

    def __enter__(self):
        self.rec._add('card')
        return self.rec

    def __exit__(self, *exc):
        self.rec._add('end')
        return False


def record_page(name, state):
    """Rejoue la page `name` avec les filtres `state` ; renvoie la liste des éléments (texte, pastilles, tableaux)."""
    global st
    real, rec = st, Recorder(state)
    st = TranslatedStreamlit(rec)  # shortcut: échange le module global le temps du rendu ; sûr car un rendu Streamlit est séquentiel
    try:
        with using_language(state.get('lang', language())):
            PAGE_FUNCS[name](state['age'])
    finally:
        st = real
    return rec.items


# ---------------------------------------------------------------- navigation
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode',
         '5 · Infos complémentaires']
RECOS = ['R1 · Bandeau de vérification', 'R2 · Vidéo courte', 'R3 · Éducation aux médias', 'R4 · Transparence']
ALL_AGES_BADGE = at.age_badge('tous')


def open_reco(reco):
    st.session_state['page'] = PAGES[3]
    st.session_state['reco'] = reco


def open_infos():
    st.session_state['page'] = PAGES[5]


def card(key=None):
    return st.container(border=True, key=key)


# ---------------------------------------------------------------- 0 · L'essentiel
CARDS = [
    ('Défendre l’affichage rapide d’un bandeau de vérification sur les contenus signalés comme faux',
     'Avec un bandeau, 38,9 % jugent exacte une fausse publication, contre 43,2 % sans étiquette.', 'moyenne'),
    ('Encourager l’audiovisuel public à produire de l’information en vidéo courte pour les 15–34 ans',
     'Les 15–24 ans privilégient la vidéo ; les 18–24 ans font confiance à la télé publique mais la regardent peu.', 'faible'),
    ('Cibler l’éducation aux médias sur les 25–34 ans et sur les outils de vérification',
     'Les 25–34 ans jugent le moins bien (52,5 %) ; les outils de vérification sont mal connus.', 'faible'),
    ('Demander aux plateformes de la transparence, y compris pour les IA conversationnelles',
     'Aucune donnée publique ne mesure la part de faux vue sur chaque canal.', 'faible (manque de données)'),
]
HOME_TITLE = 'Les jeunes, l’information et les réseaux sociaux'


def page_home(age):
    cat = catalog(age)
    k = cat['K']['table']
    v = list(k.value)
    figures = [(pct(v[0]), 'des 15–24 ans s’informent chaque jour sur les réseaux sociaux', 'Baromètre Arcom 2025',
                at.age_badge('fixe')),
               (pct(v[1]), 'des Français voient de fausses informations au moins chaque semaine', 'Enquête Arcom, nov. 2025',
                ALL_AGES_BADGE),
               (pct(v[2]), 'acceptent en moyenne les fausses publications qu’on leur montre', 'Enquête Arcom, nov. 2025',
                ALL_AGES_BADGE),
               (f'{fr(v[4] - v[3])} pts', f'avec un bandeau de vérification ({pct(v[3])} → {pct(v[4])})',
                'Enquête Arcom, nov. 2025', ALL_AGES_BADGE)]
    intro = ('Les jeunes s’informent surtout sur les réseaux sociaux, où l’on croise souvent de fausses informations. '
             'Un bandeau de vérification aide un peu. Quatre actions pour l’Arcom.')
    if recording():
        st.subheader(HOME_TITLE)
        st.markdown(intro)
        st.html_figures([(f[0], f[1], f[3]) for f in figures])
    else:
        kpis = ''.join(f'<div class="kpi"><div class="corps">{chip(f[3])}<div class="nombre">{f[0]}</div>'
                       f'<div class="texte">{f[1]}</div></div><div class="pied">{f[2]} →</div></div>' for f in figures)
        st.markdown(f'<div class="heros"><div><h2>{HOME_TITLE}</h2><div class="intro">{intro}</div>'
                    f'<div class="kpis">{kpis}</div></div><div class="decor"><img alt="" '
                    f'src="{data_uri("chiffres-cles.svg", "image/svg+xml")}"></div></div>', unsafe_allow_html=True)
    if not recording():
        publication_downloads()
    details(f'15–24 ans : n = {nfr(k.n[0])} (baromètre Arcom 2025). Enquête fausses informations : n = {nfr(k.n[1])} ; '
            f'{nfr(k.n[4])} jugements avec bandeau, {nfr(k.n[3])} sans étiquette (étiquette tirée au hasard).',
            'Ces chiffres sont ceux de la note ; ils ne changent pas avec le filtre Âge.',
            source=f'{at.SRC_BARO25} ; {at.SRC_SURVEY}')
    st.markdown('#### Quatre actions réalistes pour l’Arcom')
    for i, (reco, (title, fact, force)) in enumerate(zip(RECOS, CARDS)):
        if i % 2 == 0:
            cols = st.columns(2)  # une rangée par paire : l'ordre R1 → R4 reste juste sur portable
        with cols[i % 2], card(f'carte_r{i}'):
            if recording():
                head(f'{reco.split(" · ")[0]}. {title}', ALL_AGES_BADGE)
            else:
                st.markdown(f'{chip(ALL_AGES_BADGE)} <span class="etiquette">{reco.split(" · ")[0]}'
                            f'<span>Force de la preuve : {force}</span></span>', unsafe_allow_html=True)
                st.markdown(f'#### {title}')
            st.markdown(fact)
            st.button('→', key=f'go_{i}', on_click=open_reco, args=(reco,), help=f'Voir {reco}')
    st.markdown('Les quatre actions ci-dessus portent sur ce que les personnes déclarent. '
                'La page **Infos complémentaires** porte sur ce que les chaînes diffusent : '
                'mésinformation climatique vérifiée, place des sujets, temps de parole.')
    st.button('Voir les infos complémentaires', key='open_infos', on_click=open_infos)


# ---------------------------------------------------------------- 1 · Constat
def page_constat(age):
    cat = catalog(age)
    who = who_of(age)
    left, right = st.columns(2, gap='medium')
    with left, card():
        t = cat['C1']['table']
        p = at.periods(t, at.TV_BREAK)
        young = p['15–34 ans']
        head('Les 15–34 ans regardent de moins en moins la télévision', fb(cat, 'C1', age))
        lines(t, {'15–34 ans': BLUE, '50 ans et plus': GREY, 'Ensemble (4 ans et plus)': NAVY}, 'c1', ' min', 380,
              at.TV_BREAK, TV_BREAK_TEXT, text=hm, ytitle='minutes par jour')
        lecture(f'15–34 ans : {span(young[0], hm)}, puis {span(young[1], hm)} par jour.')
        old = p['50 ans et plus']
        details('Minutes de télévision par jour et par personne.',
                'Depuis mars 2020, Médiamétrie compte aussi l’écoute hors du domicile et sur les autres écrans : les durées '
                'récentes sont plus élevées qu’avec l’ancienne mesure. La courbe est donc coupée en deux. De 2014 à 2023, '
                f'les 15–34 ans passent de {hm(young[0][0][1])} à {hm(young[1][1][1])} : la baisse réelle est sans doute plus forte.',
                f'50 ans et plus : {span(old[0], hm)}, puis {span(old[1], hm)}.',
                'La source ne publie pas les 35–49 ans et les 15–49 ans de façon comparable chaque année ; ils ne sont pas montrés.',
                source=cat['C1']['source'], filtre=fb(cat, 'C1', age))
    with right, card():
        t = cat['C2']['table']
        p = at.periods(t, at.REUTERS_BREAK)
        head('Les réseaux sociaux sont devenus une source d’information courante', fb(cat, 'C2', age))
        lines(t, {'Télévision': BLUE, 'Réseaux sociaux': NAVY, 'Presse papier': GREY}, 'c2', ' %', 100,
              at.REUTERS_BREAK, REUTERS_BREAK_TEXT, ytitle='% des personnes interrogées')
        lecture(f'Réseaux sociaux : {span(p["Réseaux sociaux"][0], p0)}, puis {span(p["Réseaux sociaux"][1], p0)}.')
        tv, pr = p['Télévision'], p['Presse papier']
        details('Part des personnes interrogées qui ont utilisé ce média pour s’informer la semaine passée.',
                f'Télévision : {span(tv[0], p0)}, puis {span(tv[1], p0)} ; presse papier : {span(pr[0], p0)}, puis {span(pr[1], p0)}.',
                'Depuis 2021, Reuters garde aussi les personnes qui n’ont suivi aucune information le mois passé (2 à 3 % de '
                'l’échantillon, retirées avant) : la courbe est coupée et les deux périodes ne se comparent pas.',
                'Valeurs exactes des graphiques des rapports. Enquête en ligne YouGov, environ 2 000 personnes de 18 ans et '
                'plus par an (973 en 2013).',
                source=cat['C2']['source'], filtre=fb(cat, 'C2', age))

    with card():
        now, before = cat['C3']['table'], cat['C3b']['table']
        s_, t_ = lookup(now, 'Réseaux sociaux', '2025'), lookup(now, 'Télévision', '2025')
        head('Les jeunes s’informent d’abord sur les réseaux sociaux, leurs aînés devant la télé', fb(cat, 'C3', age))
        hbars(now, 'c3')
        if None not in (s_, t_):
            lecture(f'{who.capitalize()} (2025) : réseaux sociaux {pct(s_)}, télévision {pct(t_)}, chaque jour.')
        bits = [f'{ch.lower()} {pct(a)} → {pct(b)}' for ch in now.row
                for a, b in [(lookup(before, ch, '2023'), lookup(now, ch, '2025'))] if None not in (a, b)]
        pref = cat['C4']['table']
        details(f'Plusieurs canaux possibles par personne ; n = {n_text(now.n.max())} personnes en 2025 ({who}) ; n de chaque '
                'barre au survol.',
                f'Canal préféré (un seul) : réseaux sociaux {pct(lookup(pref, "Réseaux sociaux"))}, télévision '
                f'{pct(lookup(pref, "Télévision"))} ({who}).',
                f'Évolution 2023 → 2025 ({who}), à lire avec prudence (enquêtes d’hiver 2023 et d’été 2025 ; 133 personnes sans '
                'réponse pour les canaux en ligne en 2023 ; IA absente en 2023) : ' + ' ; '.join(bits) + '.',
                source=cat['C3']['source'], filtre=fb(cat, 'C3', age))

    with card():
        t = cat['C5']['table']
        top = t[t.value.notna()].head(4)
        head(f'{top.row.iloc[0]}, {top.row.iloc[1]} et {top.row.iloc[2]} : les plateformes les plus utilisées chaque jour',
             fb(cat, 'C5', age))
        hbars(t, 'c5')
        lecture(f'{who.capitalize()} : ' + ', '.join(f'{r.row} {pct(r.value)}' for r in top.itertuples()) + '.')
        details('Usage quotidien en général, pour tous motifs (pas seulement l’information) ; n au survol.',
                source=cat['C5']['source'], filtre=fb(cat, 'C5', age))

    with st.expander('Autres graphiques : canal préféré, média le plus cité'):
        t = cat['C4']['table']
        head(f'Canal préféré pour s’informer ({who}, 2025)', fb(cat, 'C4', age), level=4)
        hbars(t, 'c4')
        st.caption(f'Un seul canal par personne, parmi celles qui s’informent régulièrement. Source : {cat["C4"]["source"]}.')
        t = cat['C6']['table']
        head('15–24 ans : le média le plus cité chaque année', fb(cat, 'C6', age), level=4)
        hbars(t, 'c6', sort=False, digits=0)
        st.caption('La question de 2025 n’est pas tout à fait celle de 2022 et 2023 : comparaison prudente. '
                   f'Source : {cat["C6"]["source"]}.')


# ---------------------------------------------------------------- 2 · Problème
def page_probleme(age):
    cat = catalog(age)
    who = who_of(age)
    full, _ = survey()
    with card():
        t = cat['P4']['table']
        head('Ceux qui s’informent chaque jour sur les réseaux voient plus de fausses informations', fb(cat, 'P4', age))
        gbars(t, ['Chaque jour', 'Rarement ou jamais'], {'Chaque jour': BLUE, 'Rarement ou jamais': GREY}, 'p4')
        g = lambda r, s: pct(lookup(t, r, s))
        lecture(f'Fausses informations vues chaque semaine : {g(t.row[0], "Chaque jour")} chez les usagers quotidiens des '
                f'réseaux, {g(t.row[0], "Rarement ou jamais")} chez les autres.')
        details(f'Usagers quotidiens n = {nfr(t.n[0])} ; rarement ou jamais n = {nfr(t.n[1])}.',
                'Lien observé entre deux groupes, pas une preuve de cause.',
                f'Enquête Arcom du 14 au 26 novembre 2025, n = {nfr(len(full))}, 10 publications testées (7 fausses, 3 vraies).',
                source=at.SRC_SURVEY, filtre=fb(cat, 'P4', age))

    with card():
        names = list(at.INDICATORS)
        ind = st.selectbox('Indicateur', names, key='indicator')
        overall = at.indicator(full, ind)['percent']
        left, right = st.columns(2, gap='large')
        with left:
            t = cat[f'P1:{ind}']['table']
            hi, lo = t.iloc[0], t[t.value.notna()].iloc[-1]
            head(f'Par âge : le plus chez les {hi.row}', fb(cat, f'P1:{ind}', age), level=4)
            hbars(t, 'p1')
            lecture(f'{pct(hi.value)} des {hi.row}, {pct(lo.value)} des {lo.row} ; {pct(overall)} pour l’ensemble.')
        with right:
            t = cat[f'P3:{ind}']['table']
            shown = t[t.value.notna()]
            head(f'Selon le canal préféré ({who})', fb(cat, f'P3:{ind}', age), level=4)
            hbars(t, 'p3')
            soc, tv = lookup(t, 'Réseaux sociaux'), lookup(t, 'Télévision')
            if None not in (soc, tv):
                lecture(f'Réseaux sociaux {pct(soc)}, télévision {pct(tv)}.')
        details('n de chaque groupe au survol. Comparaison simple de groupes : elle ne prouve pas que le canal est la cause.',
                'Juger correctement : une fausse publication dite « plutôt inexacte » ou « inexacte » ; une vraie dite « exacte » '
                'ou « plutôt exacte ».',
                'Le graphique par âge montre tous les âges ; celui par canal suit le filtre Âge.',
                source=at.SRC_SURVEY)

    with st.expander('Autres graphiques : jugement par publication, test de l’OCDE, confiance dans l’information'):
        t = cat['P2']['table']
        head('Les fausses publications sont moins bien jugées que les vraies', fb(cat, 'P2', age), level=4)
        gbars(t, ['Fausse', 'Vraie'], {'Fausse': GREY, 'Vraie': BLUE}, 'p2', overlay=True)
        sub = at.survey_age(full, age)
        f_ = at.indicator(sub, at.CORRECT_FALSE)['percent']
        v_ = at.indicator(sub, 'Juge correctement les vraies publications')['percent']
        lecture(f'En moyenne ({who}), {pct(f_)} jugent correctement les fausses publications et {pct(v_)} les vraies.')
        t = cat['P5']['table']
        head('La France un peu sous la moyenne des 21 pays au test vrai / faux de l’OCDE', fb(cat, 'P5', age), level=4)
        gbars(t, ['France', 'Moyenne des 21 pays'], {'France': BLUE, 'Moyenne des 21 pays': GREY}, 'p5', unit='', digits=1)
        st.caption(f'France {fr(lookup(t, t.row[0], "France"))} sur 100, moyenne des 21 pays '
                   f'{fr(lookup(t, t.row[0], "Moyenne des 21 pays"))}. '
                   'Score sur 100 (part de bonnes réponses), adultes de 18 ans et plus, 2024. '
                   f'Source : {cat["P5"]["source"]}.')
        t, lc = cat['P6']['table'], cat['P6b']['table']
        p = at.periods(t, at.REUTERS_BREAK)['Ensemble']
        head('Confiance dans l’information « la plupart du temps »', fb(cat, 'P6', age), level=4)
        lines(t, {'Ensemble': BLUE}, 'p6', ' %', 60, at.REUTERS_BREAK, REUTERS_BREAK_TEXT, height=260,
              ytitle='% des personnes interrogées')
        lecture(f'{p0(lookup(t, 2025, "Ensemble"))} en 2025 ; avant le changement de méthode, {span(p[0], p0)}. En janvier 2026, '
                f'{p0(lookup(lc, "Réseaux sociaux"))} font confiance aux réseaux sociaux pour s’informer, '
                f'{p0(lookup(lc, "Journaux télévisés"))} aux journaux télévisés.')
        st.caption(f'Sources : {cat["P6"]["source"]} (valeurs exactes 2015–2025, page France 2026) ; {cat["P6b"]["source"]} '
                   '(enquête en ligne, 1 500 personnes).')


# ---------------------------------------------------------------- 3 · Recommandations
LABEL_CHOICES = ['Bandeau de vérification', 'Note de la communauté', 'Sans étiquette']


def action_box(action, force):
    st.info(f'**Ce que l’Arcom peut faire.** {action}  \nForce de la preuve : {force}.')


def reco_r1(cat, age, who):
    action_box('Porter cette recommandation auprès de la Commission et des plateformes (évaluations des risques, codes de '
               'conduite), avec des bandeaux établis par des vérificateurs ou des experts, et demander que leur efficacité '
               'soit évaluée.', 'moyenne')
    pooled, post = cat['R1']['table'], cat['R1post']['table']
    with card():
        head('Avec un bandeau de vérification, moins de personnes croient une fausse publication', fb(cat, 'R1', age))
        chosen = st.multiselect('Étiquettes comparées', LABEL_CHOICES,
                                default=['Bandeau de vérification', 'Sans étiquette'], key='r1_labels')
        order = [l for l in LABEL_CHOICES if l in chosen] or ['Sans étiquette']
        left, right = st.columns([2, 3], gap='large')
        with left:
            st.markdown(f'**Six fausses publications ensemble ({who})**')
            hbars(pooled, 'r1_pooled')
        with right:
            st.markdown('**Publication par publication**')
            colors = BANNER_COLORS if len(order) > 1 else {order[0]: BLUE}
            gbars(post[post.series.isin(order)], order, colors, 'r1_post')
        b, n_ = lookup(pooled, 'Bandeau de vérification'), lookup(pooled, 'Sans étiquette')
        wide = post.pivot(index='row', columns='series', values='value')
        lower = int((wide['Bandeau de vérification'] < wide['Sans étiquette']).sum())
        if None not in (b, n_):
            lecture(f'Avec un bandeau, {pct(b)} jugent exactes les fausses publications, contre {pct(n_)} sans étiquette ; '
                    f'mieux pour {lower} publications sur {len(wide)}.')
        t = cat['R1age']['table']
        g = lambda a: f'{a} {pct(lookup(t, a, "Sans étiquette"))} → {pct(lookup(t, a, "Bandeau de vérification"))}'
        nb = t[t.series == 'Bandeau de vérification'].n
        details('Chaque personne voyait chaque publication au hasard avec un bandeau, une note de la communauté ou sans '
                'étiquette : les groupes sont comparables. Part qui juge exactes les fausses publications 1 à 6 ; n = nombre '
                'de jugements (personnes × publications), au survol.',
                f'La note de la communauté ne fait pas reculer la croyance en moyenne ({pct(lookup(pooled, "Note de la communauté"))}).',
                f'Par âge (piste fragile, {nfr(nb.min())} à {nfr(nb.max())} jugements avec bandeau par groupe) : {g("15–24 ans")} ; '
                f'{g("25–34 ans")} ; {g("35–44 ans")} ; {g("45–59 ans")} ; {g("60 ans et plus")}.',
                'Limite : l’enquête est un test, pas une plateforme réelle.',
                source=at.SRC_SURVEY, filtre=fb(cat, 'R1', age))
    with card():
        ext, tp = cat['R1ext']['table'], cat['R1true']['table']
        head('À retenir aussi', fb(cat, 'R1ext', age), level=4)
        st.markdown(f'- Études extérieures : **{fr(ext.value[0], 0)} %** de croyance dans le faux et **{fr(ext.value[1], 0)} %** '
                    'de partage avec une étiquette de vérification (21 expériences américaines) [10] ; sur X, '
                    f'**{fr(-ext.value[2])} %** ou **{fr(-ext.value[3])} %** de republications après une note de la communauté [11].\n'
                    f'- Ne pas étiqueter le vrai : sur la seule publication vraie étiquetée, **{pct(lookup(tp, "Bandeau de vérification"))}** '
                    f'la jugent exacte avec un bandeau, contre **{pct(lookup(tp, "Sans étiquette"))}** sans étiquette.')
        details('Études extérieures : chiffres repris tels quels ; les études sur X suivent de vrais messages, sans tirage au hasard.',
                f'Publication vraie : tous âges (une seule publication) ; n = {nfr(tp.n[0])} jugements avec bandeau, '
                f'{nfr(tp.n[2])} sans étiquette.',
                source='Martel et Rand 2024 [10] ; Chuai et al. 2024, Slaughter et al. 2025 [11] ; ' + at.SRC_SURVEY)


def reco_r2(cat, age, who):
    action_box('Dans le suivi des cahiers des charges de l’audiovisuel public, encourager et mesurer une offre d’information '
               'en vidéo courte (jusqu’à 20 minutes) sur les plateformes où vont les jeunes.', 'faible')
    with card():
        head('Les jeunes privilégient la vidéo, de quelques minutes', fb(cat, 'R2fmt', age))
        c1, c2 = st.columns(2, gap='large')
        with c1:
            st.markdown(f'**Format privilégié pour s’informer ({who}, 2023)**')
            hbars(cat['R2fmt']['table'], 'r2_fmt')
        with c2:
            st.markdown(f'**Durée préférée sur YouTube ({who}, 2025)**')
            hbars(cat['R2yt']['table'], 'r2_yt', sort=False)
        fmt, yt, ln = cat['R2fmt']['table'], cat['R2yt']['table'], cat['R2len']['table']
        lecture(f'Vidéo privilégiée par {pct(lookup(fmt, "Vidéo"))} ; sur YouTube, {pct(lookup(yt, "5 à 20 min"))} préfèrent '
                '5 à 20 minutes.')
        details('Formats : enquête de 2023 ; YouTube : enquête de 2025 (n au survol).',
                'Durée préférée d’une vidéo d’information (2023, parmi ceux qui privilégient la vidéo) : '
                + ', '.join(f'{r.row} {pct(r.value)}' for r in ln[ln.value.notna()].itertuples()) + '.',
                'Podcasts : preuve faible (24,9 % des 15–24 ans écoutent via une application de podcasts chaque semaine en 2026 [5] ; '
                '13 % des Français s’informent par podcast chaque jour [8]).',
                'Limite : on ne sait pas si ces formats améliorent la qualité de l’information reçue.',
                source=at.SRC_BARO, filtre=fb(cat, 'R2fmt', age))
    left, right = st.columns(2, gap='medium')
    with left, card():
        t = cat['R2short']['table']
        head('Les 15–24 ans regardent bien plus de vidéos courtes', fb(cat, 'R2short', age))
        gbars(t, ['2025', '2026'], {'2025': GREY, '2026': BLUE}, 'r2_short')
        g = lambda a, y: pct(lookup(t, a, y))
        lecture(f'Au moins chaque semaine : {g("15–24 ans", "2025")} des 15–24 ans, {g("35 ans et plus", "2025")} des 35 ans '
                'et plus (2025).')
        details('Les réponses possibles ont changé en 2026 et les libellés de 2025 sont déduits : comparaison 2025/2026 prudente.',
                source=cat['R2short']['source'], filtre=fb(cat, 'R2short', age))
    with right, card():
        t = cat['R2tv']['table']
        head('Les 18–24 ans font confiance à la télé publique, mais la regardent peu', fb(cat, 'R2tv', age))
        gbars(t, ['France', 'Moyenne des 21 pays'], {'France': BLUE, 'Moyenne des 21 pays': GREY}, 'r2_tv')
        g = lambda r, s='France': pct(lookup(t, r, s))
        lecture(f'Confiance {g(t.row[0])} ; la regardent souvent {g(t.row[4])} ; réseaux sociaux souvent {g(t.row[2])}.')
        details('OCDE, 2024 ; 18–24 ans (et non 15–24 ans comme dans les enquêtes Arcom).',
                source=cat['R2tv']['source'], filtre=fb(cat, 'R2tv', age))
    with card():
        t = cat['R2ref']['table']
        top = t[t.value.notna()].iloc[0]
        head(f'« Source de référence » : {top.row} en tête chez ceux qui la suivent', fb(cat, 'R2ref', age))
        hbars(t, 'r2_ref')
        h, f2 = t[t.row == 'Hugo Décrypte'].iloc[0], t[t.row == 'France 2'].iloc[0]
        lecture(f'HugoDécrypte {pct(h.value)}, France 2 {pct(f2.value)} ({who}).')
        y = at.reference_sources(long_data()['confiance_barometre_2023_2025'], '15–24 ans').set_index('row')
        details(f'Calculé parmi les personnes qui suivent chaque marque ; n au survol (HugoDécrypte n = {nfr(h.n)}, '
                f'France 2 n = {nfr(f2.n)}).',
                f'Chez les 15–24 ans qui les suivent : HugoDécrypte {pct(y.value["Hugo Décrypte"])} '
                f'(n = {nfr(y.n["Hugo Décrypte"])}), France 2 {pct(y.value["France 2"])} (n = {nfr(y.n["France 2"])}).',
                source=cat['R2ref']['source'], filtre=fb(cat, 'R2ref', age))


def reco_r3(cat, age, who):
    action_box('Encourager, avec les plateformes et les opérateurs, des actions d’éducation à l’information tournées vers les '
               '25–34 ans et la connaissance des outils de vérification.', 'faible')
    left, right = st.columns(2, gap='medium')
    with left, card():
        t = cat['R3age']['table']
        low = t.iloc[-1]
        head(f'Les {low.row} jugent le moins bien les fausses publications', fb(cat, 'R3age', age))
        hbars(t, 'r3_age')
        lecture(f'{low.row} : {pct(low.value)} ; 35–44 ans : {pct(lookup(t, "35–44 ans"))} ; 15–24 ans : '
                f'{pct(lookup(t, "15–24 ans"))}.')
        s = long_data()['series_longues']
        trained = at.long_value(s, 'Reuters DNR', 'A reçu une formation à l’usage de l’info (éducation aux médias)', 'Ensemble')
        v = cat['R3vigil']['table']
        details('n au survol.',
                f'Formation : {p0(trained)} des personnes interrogées en France par Reuters (en ligne, 18 ans et plus, 2025) '
                'disent avoir été formées à l’usage de l’information, le plus bas des 48 pays [2].',
                f'Se dire vigilant ne va pas avec de meilleurs jugements ({pct(lookup(v, "Vérifie systématiquement"))} chez ceux '
                f'qui vérifient « systématiquement », {pct(lookup(v, "Ne vérifie jamais"))} chez ceux qui ne vérifient « jamais ») ; '
                'aucune mesure de l’effet d’une formation en France.',
                source=at.SRC_SURVEY, filtre=fb(cat, 'R3age', age))
    with right, card():
        t = cat['R3unknown']['table']
        head('Les outils de vérification sont mal connus', fb(cat, 'R3unknown', age))
        hbars(t, 'r3_unknown')
        lecture(f'Ne connaissent pas : fact-checking de journalistes {pct(lookup(t, "Fact-checking de journalistes"))}, '
                f'Community Notes {pct(lookup(t, "Community Notes"))}.')
        details(f'n = {nfr(t.n.max())}.', source=at.SRC_SURVEY, filtre=fb(cat, 'R3unknown', age))
    left, right = st.columns(2, gap='medium')
    with left, card():
        t = cat['R3useful']['table']
        head('… mais jugés efficaces par ceux qui les utilisent', fb(cat, 'R3useful', age))
        hbars(t, 'r3_useful')
        lecture(f'Fact-checking de journalistes {pct(lookup(t, "Fact-checking de journalistes"))}, Community Notes '
                f'{pct(lookup(t, "Community Notes"))}.')
        details('« Tout à fait » ou « plutôt » efficace, parmi les utilisateurs (n au survol).',
                source=at.SRC_SURVEY, filtre=fb(cat, 'R3useful', age))
    with right, card():
        t = cat['R3actions']['table']
        g = at.coupe_group(age)
        head('Le public cite l’éducation aux médias parmi les actions efficaces', fb(cat, 'R3actions', age))
        hbars(t, 'r3_actions')
        edu = t[t.row == 'Éduquer aux médias'].iloc[0]
        lecture(f'{pct(edu.value)} la citent parmi les trois actions les plus efficaces '
                f'({"tous âges" if g in (None, "Ensemble") else who}).')
        details(f'Trois réponses au plus · n = {nfr(edu.n)}.',
                'Tableau calculé à l’avance sans groupe « 35 ans et plus » : pour ce choix, il montre tous les âges.'
                if g is None else '', source=at.SRC_SURVEY, filtre=fb(cat, 'R3actions', age))


def reco_r4(cat, age, who):
    action_box('Utiliser les rapports de transparence et l’accès aux données prévus par le DSA pour demander : la part des '
               'contenus étiquetés, le délai d’affichage d’un bandeau, l’audience des contenus corrigés, et la qualité des '
               'réponses des IA conversationnelles à des questions d’actualité.', 'faible (manque de données)')
    left, right = st.columns(2, gap='medium')
    with left, card():
        t = cat['R4daily']['table']
        head('Les jeunes s’informent bien plus souvent via une IA conversationnelle', fb(cat, 'R4daily', age))
        hbars(t, 'r4_daily')
        lecture(f'Chaque jour : {pct(lookup(t, "15–24 ans"))} des 15–24 ans, {pct(lookup(t, "35 ans et plus"))} des 35 ans et plus.')
        details('Enquête de 2025 (question absente en 2023) ; n au survol.', source=cat['R4daily']['source'],
                filtre=fb(cat, 'R4daily', age))
    with right, card():
        t = cat['R4trust']['table']
        head('Et ils leur font bien plus confiance', fb(cat, 'R4trust', age))
        hbars(t, 'r4_trust')
        lecture(f'Confiance : {pct(lookup(t, "15–24 ans"))} des 15–24 ans, {pct(lookup(t, "35 ans et plus"))} des 35 ans et plus.')
        details('« Tout à fait » ou « plutôt » confiance ; n au survol.', source=cat['R4trust']['source'],
                filtre=fb(cat, 'R4trust', age))
    with card():
        head('Ce qu’on ne peut pas mesurer aujourd’hui', ALL_AGES_BADGE, level=4)
        st.markdown('- la part de fausses informations réellement vue sur chaque canal ;\n'
                    '- la vitesse d’affichage des bandeaux et son effet (les notes sur X arrivent souvent tard [11]) ;\n'
                    '- la part des contenus étiquetés et l’audience des contenus corrigés ;\n'
                    '- la qualité des réponses des IA conversationnelles à des questions d’actualité.')


LEGAL = ('L’Arcom est le coordinateur français du règlement européen sur les services numériques (DSA) ; les très grandes '
         'plateformes relèvent surtout de la Commission européenne. L’Arcom peut donc recommander, encourager, faire remonter '
         'et mesurer (détail en page Sources).')


def page_recos(age):
    cat = catalog(age)
    who = who_of(age)
    reco = st.radio('Recommandation', RECOS, horizontal=True, key='reco', label_visibility='collapsed')
    recos = RECOS if recording() and st.state.get('_toutes_recos') else [reco]
    for r in recos:
        st.markdown(f'### {r.split(" · ")[0]}. {CARDS[RECOS.index(r)][0]}')
        [reco_r1, reco_r2, reco_r3, reco_r4][RECOS.index(r)](cat, age, who)
    st.caption(LEGAL)


# ---------------------------------------------------------------- 4 · Sources et méthode
REFERENCES = [
    ('Médiamétrie / DEPS (ministère de la Culture), *Chiffres clés 2024 – Télévision*, tableau 2 (durée d’écoute individuelle, 2014–2023)',
     'https://www.culture.gouv.fr/fr/Media/medias-creation-rapide/chiffres-cles-2024_deps_television_fiche.pdf'),
    ('Reuters Institute, *Digital News Report*, pages France des éditions 2020, 2023, 2024 et 2025 (valeurs exactes des graphiques, 2013–2025 ; enquête en ligne YouGov, environ 2 000 personnes de 18 ans et plus par an)',
     'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2025-06/Digital_News-Report_2025.pdf'),
    ('ARCOM, baromètre *Les Français et l’information* : vague 2023 (enquête du 22 novembre au 20 décembre 2023, 3 346 personnes) et vague 2025 (16 juin–23 juillet 2025, 3 377 personnes) ; calculs pondérés par l’équipe',
     SOURCE_URL),
    ('Commission européenne, Eurobaromètre Flash « Media & News » 2022 et 2023, « Social Media » 2025 (France)',
     'https://data.europa.eu/data/datasets/s3592_fl014ep_eng'),
    ('ARCOM, *Tendances audio-vidéo*, vagues 2025 et 2026 (microdonnées, calculs pondérés par l’équipe)',
     'https://www.data.gouv.fr/datasets/tendances-audio-video-barometre'),
    ('ARCOM, enquête *Les Français et les fausses informations*, 14–26 novembre 2025, 2 001 personnes de 15 ans et plus, 10 publications ; calculs pondérés par l’équipe',
     jd.URL),
    ('OCDE, *Truth Quest Survey 2024* (21 pays, adultes de 18 ans et plus)',
     'https://sdmx.oecd.org/public/rest/data/OECD.STI.DEP,DSD_TQ_SURVEY@DF_TRUTH_QUEST,1.0/all?format=csvfilewithlabels'),
    ('La Croix – Verian – La Poste, *La confiance des Français dans les médias*, 39e édition, janvier 2026 (1 500 personnes, en ligne)',
     'https://www.veriangroup.com/hubfs/C121003251%20-%20La%20Croix%20-%20Barom%C3%A8tre%20M%C3%A9dias%202025%20-%20Rapport%20final-2.pdf'),
    ('INJEP / Crédoc, *Le rapport des jeunes aux informations en 2024*', 'https://credoc.fr/download/pdf/Sou/Sou2024-5006.pdf'),
    ('Martel et Rand (2024), *Nature Human Behaviour* ; chiffres lus dans la synthèse du MIT Initiative on the Digital Economy',
     'https://doi.org/10.1038/s41562-024-01973-x'),
    ('Chuai et al. (2024), −62,0 % de republications ; Slaughter et al. (2025), −46,1 %', 'https://arxiv.org/abs/2409.08781'),
    ('Règlement (UE) 2022/2065 (DSA), art. 49 et 56 ; loi n° 2024-449 du 21 mai 2024 (SREN) ; Commission européenne, « Coordinateurs des services numériques » (liste officielle : Arcom pour la France)',
     'https://eur-lex.europa.eu/eli/reg/2022/2065/oj'),
    ('Observatoire des médias sur l’écologie (OMÉ), temps d’antenne et mésinformation climatique (tableaux de bord publics, cartes relues le 10 décembre 2026)',
     'https://observatoiremediaecologie.fr/audiovisuel/donnees-generales/'),
    ('QuotaClimat et Fondation Jean-Jaurès, étude sur le traitement de l’environnement à la télévision, octobre 2026 (juillet 2025, quatre chaînes d’info)',
     'https://www.jean-jaures.org/wp-content/uploads/2026/10/Etude_pluralisme_CNews.pdf'),
    ('Reporters sans frontières, « Pluralisme en France : sur CNews, le grand contournement », programmation d’information de mars 2025',
     'https://rsf.org/fr/pluralisme-en-france-sur-cnews-le-grand-contournement'),
    ('INA, classement thématique des sujets de journaux télévisés, janvier 2000 – décembre 2020 (data.gouv.fr)',
     'https://www.data.gouv.fr/datasets/classement-thematique-des-sujets-de-journaux-televises-janvier-2000-decembre-2020'),
    ('tempsdeparole.org, part des thèmes sur les plateaux de débat, 27 octobre – 10 décembre 2026 (site tiers)',
     'https://tempsdeparole.org/themes/'),
    ('Arcom, recommandation du 4 novembre 2026 relative à l’élection présidentielle ; relevés de temps de parole hors élections',
     'https://www.arcom.fr/se-documenter/espace-juridique/decisions/recommandation-du-4-novembre-2026-de-larcom-aux-services-de-communication-audiovisuelle-en-vue-de-lelection-du-president-de-la-republique'),
    ('Médiamétrie, communiqué d’audience du 30 novembre 2026 (2–29 novembre), part d’audience des chaînes',
     'https://www.mediametrie.fr/fr/audience/39019/download-pdf'),
    ('Reuters Institute, Digital News Report 2026, page France (confiance par marque)',
     'https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/france'),
    ('Loi n° 2018-1202 du 22 décembre 2018 (texte du Journal officiel lu via archive.org le 10 décembre 2026 ; Légifrance renvoyait 403)',
     'https://web.archive.org/web/20250107040843/https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000037847559'),
]
METHOD = (
    '- **Dates des enquêtes** : baromètre ARCOM du 22 novembre au 20 décembre 2023 et du 16 juin au 23 juillet 2025 ; enquête '
    'fausses informations du 14 au 26 novembre 2025 ; Tendances audio-vidéo : vague 2025 (enquête de novembre 2024) et 2026 ; '
    'OCDE Truth Quest 2024 ; La Croix – Verian janvier 2026.\n'
    '- **Pourcentages pondérés** : chaque réponse compte selon un poids fourni par l’ARCOM, pour que l’échantillon ressemble '
    'à la population (âge, sexe, région…). Poids POIDS03 pour 2023, POIDS pour 2025 et pour l’enquête fausses informations. '
    'Le n affiché est le nombre de réponses (non pondéré).\n'
    '- **Règle n < 50** : un groupe de moins de 50 personnes (ou 50 jugements) n’affiche aucun pourcentage ; il est '
    'signalé sous le graphique.\n'
    '- **Filtre Âge** : chaque carte porte une petite puce. « Filtre Âge » : calculé sur le baromètre ou '
    'l’enquête pour l’âge choisi. Dans l’enquête, « 35 ans et plus » regroupe les 35–44, 45–59 et 60 ans et plus, à partir '
    'des réponses individuelles pondérées. « Tous âges » (source externe ou comparaison par âge) : le filtre ne change rien ; l’explication s’affiche au survol de la puce.\n'
    '- **Descriptif uniquement** : pourcentages et comparaisons simples ; les écarts entre groupes observés ne prouvent pas '
    'une cause. Seule l’étiquette des publications a été tirée au hasard : là, parler d’effet est possible.')
CHANGES = (
    '- Médiamétrie : depuis le 30 mars 2020, l’écoute hors du domicile et sur les autres écrans est comptée (15 ans et plus) : '
    'les durées après 2020 sont plus élevées qu’avec l’ancienne mesure ; les courbes sont coupées en deux. Les groupes '
    '35–49 ans (2014–2018) et 15–49 ans (2019–2022) ne sont pas publiés de façon comparable : non montrés.\n'
    '- Reuters : valeurs exactes des graphiques des rapports. Depuis 2021, les personnes qui n’ont suivi aucune information '
    'le mois passé restent dans l’échantillon (2 à 3 %, retirées avant) ; les courbes sont coupées en deux.\n'
    '- Eurobaromètre : question formulée autrement en 2025.\n'
    '- Baromètre ARCOM : saisons différentes (hiver 2023, été 2025) ; 133 réponses manquantes sur les canaux en ligne '
    'en 2023 ; IA conversationnelle absente en 2023.\n'
    '- Tendances audio-vidéo : réponses possibles changées en 2026 (libellés 2025 déduits).\n'
    '- Crédoc 2008 et 2012 : codes probablement inversés, jamais affichés.')
LIMITS = (
    'Les enquêtes ARCOM, Reuters et La Croix – Verian sont faites en ligne auprès de personnes choisies pour ressembler à la '
    'population (quotas), pas tirées au hasard ; l’analyse est descriptive (pourcentages pondérés, groupes de moins de 50 '
    'personnes masqués). L’enquête sur les fausses informations ne teste que dix publications. Le texte des étiquettes n’est '
    'pas connu ; sur la seule publication vraie étiquetée, le bandeau abaisse un peu la croyance (51,3 % contre 54,7 % sans '
    'étiquette) : il faut éviter d’étiqueter à tort un contenu vrai. Les deux vagues du baromètre diffèrent par la saison et '
    'par les personnes qui ont répondu aux questions en ligne ; Reuters a changé sa méthode en 2021 et Médiamétrie sa mesure '
    'en 2020 (courbes coupées) ; la question d’Eurobaromètre change en 2025 ; l’échelle des vidéos courtes change entre 2025 '
    'et 2026. Les âges diffèrent selon les sources (15 ans et plus pour l’ARCOM, 18 ans et plus pour Reuters et l’OCDE, '
    '4 ans et plus pour Médiamétrie avant 2020). Les preuves externes sur les étiquettes viennent surtout d’expériences '
    'américaines. Les écarts entre groupes observés ne prouvent pas une cause.')


LEGAL_FULL = ('Le DSA demande à chaque État de désigner un coordinateur pour les services numériques (art. 49) ; la loi du 21 mai '
              '2024 (SREN) a désigné l’Arcom pour la France. La Commission européenne est seule compétente pour contrôler les '
              'obligations des très grandes plateformes face aux risques systémiques (DSA, art. 56, § 2) ; l’Arcom contrôle surtout '
              'les services établis en France (art. 56, § 1) et coopère avec la Commission [12].')


def page_sources(age):
    cat = catalog(age)
    left, right = st.columns([3, 2], gap='large')
    with left:
        st.markdown('### Sources')
        st.markdown('\n'.join(f'{i}. {text}. [Lien]({url})' for i, (text, url) in enumerate(REFERENCES, 1)))
        st.caption('Les références ajoutées en fin de liste alimentent la page Infos complémentaires (contenus diffusés, pas l’enquête). '
                   'Le détail de chaque graphique est dans ses « Sources et précisions ».')
        st.caption('Autres liens : synthèse MIT IDE (https://ide.mit.edu/wp-content/uploads/2024/10/10-21-24-research-brief-final.pdf) ; '
                   'Slaughter et al. 2025 (https://arxiv.org/abs/2502.13322) ; coordinateurs des services numériques '
                   '(https://digital-strategy.ec.europa.eu/fr/policies/dsa-dscs) ; loi SREN '
                   '(https://www.senat.fr/dossier-legislatif/pjl22-593.html).')
        st.markdown('### Rôle de l’Arcom')
        st.markdown(LEGAL_FULL)
    with right:
        st.markdown('### Méthode')
        st.markdown(METHOD)
        with st.expander('Changements de méthode dans les séries'):
            st.markdown(CHANGES)
        with st.expander('Limites'):
            st.markdown(LIMITS)
        if not recording():
            st.markdown('**Tous les chiffres affichés, en un seul fichier**')
            st.caption(f'Colonnes : page, graphique, groupe, valeur, n, source · filtre Âge : {who_of(age)}.')
            csv_button(cat, None, 'tous_les_chiffres', 'Télécharger tous les chiffres (CSV)')


def page_infos(age):
    import infos_ui
    infos_ui.page(st, age, hbars, head, card, lecture, details, recording, catalog, long_data, ALL_AGES_BADGE)


PAGE_FUNCS = {PAGES[0]: page_home, PAGES[1]: page_constat, PAGES[2]: page_probleme,
              PAGES[3]: page_recos, PAGES[4]: page_sources, PAGES[5]: page_infos}


# ---------------------------------------------------------------- export PDF
PDF_SCOPES = ['Page en cours', 'Tableau de bord complet (6 pages)']
STATE_KEYS = ['lang', 'age', 'indicator', 'reco', 'r1_labels', 'infos_onglet', 'fi_source', 'fi_mode', 'fi_periode',
              'fi_support', 'couv_source', 'couv_annee', 'couv_support', 'tp_periode', 'tp_support', 'tp_vue',
              'tp_famille', 'dec_chaine', 'dec_annee', 'dec_type', 'p22_support']


def pdf_state(page):
    return {k: st.session_state[k] for k in STATE_KEYS if k in st.session_state} | {'page': page}


def pdf_bytes(scope, state):
    """PDF des pages choisies, rejouées avec les filtres de l'écran (mémorisé par filtres dans la session)."""
    import arcom_pdf
    sign = json.dumps([scope, state], sort_keys=True, ensure_ascii=False)
    cache = st.session_state.setdefault('_pdf', {})
    if sign not in cache:
        full = scope != PDF_SCOPES[0]
        # page en cours : suivie de « Sources et méthode » (sources, méthode, limites)
        names = PAGES if full else list(dict.fromkeys([state['page'], PAGES[4]]))
        pages = [(n, record_page(n, state | {'_toutes_recos': full})) for n in names]
        cache.clear()  # un seul PDF gardé : la session reste légère
        cache[sign] = arcom_pdf.build(pages, state, scope, logo=ASSETS / 'logo_arcom.png', footer=FOOTER)
    return cache[sign]


def pdf_export(page):
    with st.expander('Exporter en PDF'):
        scope = st.radio('Contenu', PDF_SCOPES, horizontal=True, key='pdf_scope')
        state = pdf_state(page)
        if st.button('Préparer le PDF', key='pdf_make'):
            with st.spinner('Préparation du PDF…'):
                pdf_bytes(scope, state)
        sign = json.dumps([scope, state], sort_keys=True, ensure_ascii=False)
        data = st.session_state.get('_pdf', {}).get(sign)
        if data:
            name = ('arcom_full_dashboard.pdf' if scope != PDF_SCOPES[0] else 'arcom_current_page.pdf') if language() == 'en' else \
               ('arcom_tableau_de_bord_complet.pdf' if scope != PDF_SCOPES[0] else 'arcom_page_en_cours.pdf')
            st.download_button('Télécharger le PDF', data, name, 'application/pdf', key='pdf_download')
        else:
            st.caption('Le PDF reprend les filtres choisis (âge, indicateur, recommandation, étiquettes) et les précisions.')


# ---------------------------------------------------------------- page
# sélecteur FR | EN en haut à droite, au-dessus de l'en-tête (comme la barre d'outils d'arcom.fr), visible sur toutes les pages
with st.container(key='entete_bloc'):
    st.segmented_control('Langue / Language', ['fr', 'en'], key='lang', required=True,
             format_func=str.upper, label_visibility='collapsed', on_change=language_changed,
             translate=False)
    st.markdown(f'<div class="entete"><img src="{data_uri("logo_arcom.png", "image/png")}" alt="Arcom">'
                '<div><div class="titre">Les jeunes s’informent surtout sur les réseaux sociaux : comment l’Arcom peut agir</div>'
                '<div class="sous">Tableau de bord de la note d’information · pourcentages pondérés, comparaisons simples</div>'
                '</div></div>', unsafe_allow_html=True)
page = st.radio('Page', PAGES, horizontal=True, key='page', label_visibility='collapsed')
top_left, top_right = st.columns([3, 1], vertical_alignment='center')
with top_left:
    age = st.radio('Âge', at.AGE_FILTER, horizontal=True, key='age')
    st.caption('Le filtre Âge s’applique aux graphiques marqués « Filtre Âge » ; les autres restent tous âges.')
with top_right:
    pdf_export(page)
PAGE_FUNCS[page](age)
st.markdown(f'<div class="pied-page">{FOOTER}</div>', unsafe_allow_html=True)
