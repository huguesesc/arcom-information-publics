"""Rubrique 4 : annexe d'analyse (qui croit aux fausses informations ?).

Lit les cinq CSV produits par analysis/R (déjà dans le dépôt) ; aucun calcul R à l'exécution.
Les groupes de moins de 50 répondants sont déjà masqués dans les CSV (cellules vides).
"""
from pathlib import Path
from textwrap import wrap
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from palette import NEUTRAL, TEXT, CONNECTOR, POST_STATUS, HOVERLABEL

APPENDIX = Path(__file__).resolve().parents[1] / 'analysis/output/appendix'
FILES = {
    1: 'annexe1_acceptation_par_publication.csv',
    2: 'annexe2_experience_presentation.csv',
    3: 'annexe3_ecarts_ajustes_par_profil.csv',
    4: 'annexe4_ecarts_par_publication.csv',
    5: 'annexe5_auto_evaluation.csv',
}
WRAP = 68
GREY = '#8A8F8C'
FALSE_LABEL, TRUE_LABEL = 'Publications fausses', 'Publications vraies'
LIMITS = ('Enquête ARCOM « Les Français et les fausses informations » · terrain 14–26 novembre 2025 · 2 001 répondants, '
          'panel en ligne par quotas, résultats pondérés (POIDS) · Dix publications choisies par l’enquête, pas un échantillon de '
          'contenus réels · Hors expérience de présentation (tirée au sort), ce sont des associations, pas des causes · '
          'Intervalles de confiance à 95 % ; groupes de moins de 50 personnes masqués.')


def load(num):
    return pd.read_csv(APPENDIX / FILES[num], encoding='utf-8-sig')


def hover(text):
    return '<br>'.join(wrap(text, width=WRAP, break_long_words=False, break_on_hyphens=False))


def fmt(x, digits=1):
    return f'{x:.{digits}f}'.replace('.', ',')


def signed(x):
    return ('+' if x > 0 else '−' if x < 0 else '') + fmt(abs(x))


def pvalue(p):
    return 'p < 0,001' if p < 0.001 else 'p = ' + fmt(p, 3 if p < 0.01 else 2)


def layout(fig, height, xtitle=None, zero_line=False, ticksuffix=None):
    fig.update_layout(hoverlabel=HOVERLABEL, height=height, margin=dict(l=0, r=15, t=8, b=30),
                      legend=dict(orientation='h', y=1.0, yanchor='bottom'),
                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                      font=dict(family='Arial', size=12, color=TEXT),
                      xaxis=dict(title=xtitle, ticksuffix=ticksuffix, zeroline=zero_line, zerolinecolor=CONNECTOR,
                                 gridcolor='#E8EEEB'),
                      yaxis=dict(title=None, automargin=True, autorange='reversed'))
    return fig


def interval_trace(fig, x, y, lo, hi, color, name, text, symbol='circle', showlegend=True):
    fig.add_trace(go.Scatter(
        x=x, y=y, mode='markers', name=name, showlegend=showlegend,
        marker=dict(color=color, size=9, symbol=symbol),
        error_x=dict(type='data', symmetric=False, array=(hi - x).tolist(), arrayminus=(x - lo).tolist(),
                     color=color, thickness=1.4, width=4),
        customdata=[hover(t) for t in text], hovertemplate='%{customdata}<extra></extra>'))


def download(label, num, key):
    st.download_button(label, (APPENDIX / FILES[num]).read_bytes(), file_name=FILES[num],
                       mime='text/csv', key=key)


def chart(fig, key):
    st.plotly_chart(fig, key=key, width='stretch', config={'displayModeBar': False})


def read_note(text):
    st.markdown('**Lecture.** ' + text)


def panel_1():
    d = load(1).sort_values(['statut', 'part_jugee_exacte_pct'], ascending=[True, False])
    d['label'] = d.publication
    fig = go.Figure()
    for statut, name in [('Fausse', FALSE_LABEL), ('Vraie', TRUE_LABEL)]:
        s = d[d.statut == statut]
        text = [f'<b>{fmt(r.part_jugee_exacte_pct)} %</b> jugent la publication exacte (IC {fmt(r.ic_bas)}–{fmt(r.ic_haut)} %). '
                f'{r.publication} · {r.theme} · {statut.lower()}. « {r.enonce} ». n = {r.n_repondants} · pondéré.'
                for r in s.itertuples()]
        interval_trace(fig, s.part_jugee_exacte_pct, s.label, s.ic_bas, s.ic_haut, POST_STATUS[name], name, text,
                       symbol='circle' if statut == 'Fausse' else 'diamond')
    layout(fig, 400, ticksuffix=' %')
    fig.update_layout(xaxis_range=[0, 100], yaxis_categoryorder='array', yaxis_categoryarray=list(d.label))
    chart(fig, 'an_1')
    f = d[d.statut == 'Fausse']
    lo, hi = f.loc[f.part_jugee_exacte_pct.idxmin()], f.loc[f.part_jugee_exacte_pct.idxmax()]
    read_note(f'Selon la publication fausse, entre {fmt(lo.part_jugee_exacte_pct)} % (« {lo.publication} ») et '
              f'{fmt(hi.part_jugee_exacte_pct)} % (« {hi.publication} ») des répondants la jugent exacte : l’affirmation elle-même pèse lourd.')
    download('Télécharger · Acceptation par publication (CSV)', 1, 'an_dl_1')


def panel_2():
    d = load(2)
    order = ['Bandeau fact-checking (vs aucun)', 'Note de la communauté (vs aucune)', 'Titre sensationnel (vs neutre)',
             '1 000 à 9 999 réactions (vs < 500)', 'Plus de 10 000 réactions (vs < 500)', 'Influenceur (vs compte inconnu)',
             'Média peu connu (vs compte inconnu)', 'Média connu (vs compte inconnu)',
             'Image et texte (vs texte seul)', 'Vidéo et texte (vs texte seul)']
    groups = [('Fausses (7)', FALSE_LABEL), ('Vraies (3)', TRUE_LABEL), ('Vraie n°10 (Moldavie)', TRUE_LABEL + ' · n°10 seulement')]
    fig = go.Figure()
    labels = [o for o in order if o in set(d.caracteristique)]
    pos = {l: i for i, l in enumerate(labels)}
    shown = set()
    for g, (key, name) in zip([0, 1, 2], groups):
        s = d[d.publications == key]
        s = s[s.caracteristique.isin(pos)]
        if s.empty:
            continue
        color = POST_STATUS[FALSE_LABEL] if False else (POST_STATUS[FALSE_LABEL] if key.startswith('Fausses') else POST_STATUS[TRUE_LABEL])
        offset = {0: -0.18, 1: 0.0, 2: 0.18}[g] if len(d.publications.unique()) > 2 else 0
        y = [pos[c] + offset for c in s.caracteristique]
        text = [f'<b>{signed(r.effet_points)} points</b> (IC {signed(r.ic_bas)} à {signed(r.ic_haut)} ; {pvalue(r.p)}). '
                f'{r.caracteristique} · {name}. Effet causal (présentation tirée au sort) sur la part jugeant la publication exacte. '
                f'{r.n_jugements} jugements.' for r in s.itertuples()]
        interval_trace(fig, s.effet_points, y, s.ic_bas, s.ic_haut, color, name, text,
                       symbol='circle' if key.startswith('Fausses') else 'diamond')
    layout(fig, 430, xtitle='Effet en points de pourcentage (0 = aucun effet)', zero_line=True)
    fig.update_layout(yaxis=dict(tickmode='array', tickvals=list(pos.values()), ticktext=labels, autorange='reversed',
                                 automargin=True, title=None))
    chart(fig, 'an_2')
    f = d[d.publications == 'Fausses (7)'].set_index('caracteristique')
    ban = f.loc['Bandeau fact-checking (vs aucun)']
    none = [c for c in f.index if c != 'Bandeau fact-checking (vs aucun)' and f.loc[c, 'p'] >= 0.05]
    note = (f'Un bandeau de fact-checking fait baisser de {fmt(abs(ban.effet_points))} points la part de répondants qui jugent '
            f'une publication fausse exacte (IC {signed(ban.ic_bas)} à {signed(ban.ic_haut)} ; {pvalue(ban.p)}) : un effet réel mais modeste. ')
    if len(none) == len(f) - 1:
        note += (f'Aucune autre caractéristique testée (note de la communauté, titre, réactions, source, format) n’a d’effet détectable '
                 f'sur les publications fausses ; le plus petit effet détectable est de {fmt(f.effet_minimal_detectable_points.min())} à '
                 f'{fmt(f.effet_minimal_detectable_points.max())} points.')
    read_note(note)
    st.caption('Le texte exact des bandeaux et des notes n’est pas connu : sur la publication « Prêt de véhicule », la note de la communauté '
               'a même augmenté la croyance. Étiquettes sur publication vraie : n°10 seulement, estimation très imprécise.')
    download('Télécharger · Expérience de présentation (CSV)', 2, 'an_dl_2')


def panel_3():
    d = load(3)
    c1, c2 = st.columns(2)
    measure = c1.selectbox('Mesure', list(d.mesure.unique()), key='an_3_measure')
    model_key = c2.radio('Comparaison', ['Avec tous les contrôles', 'Habitudes d’info : démographie seule'],
                         key='an_3_model', help='« Tous les contrôles » compare des personnes de même profil social, de mêmes habitudes '
                         'et d’attitudes proches. « Démographie seule » ne retient que l’âge, le sexe, les études, la catégorie '
                         'sociale et la taille d’agglomération, sans les attitudes.')
    prefix = 'S4' if model_key.startswith('Avec') else 'S2'
    s = d[(d.mesure == measure) & d.modele.str.startswith(prefix)].copy()
    s['label'] = s.famille.str.replace(r' \(réf\..*\)', '', regex=True) + ' · ' + s.modalite
    s['ref'] = s.famille.str.extract(r'\((réf\..*)\)')[0].fillna('')
    s = s.dropna(subset=['ecart_points'])
    sig = (s.ic_bas > 0) | (s.ic_haut < 0)
    fig = go.Figure()
    for flag, name, color in [(True, 'Écart établi (l’intervalle exclut 0)', NEUTRAL), (False, 'Écart non établi', GREY)]:
        t, m = s[sig == flag], sig == flag
        text = [f'<b>{signed(r.ecart_points)} points</b> (IC {signed(r.ic_bas)} à {signed(r.ic_haut)} ; {pvalue(r.p)}). '
                f'{r.label} {r.ref}. {measure}. n = {r.n_repondants} · à profil comparable.' for r in t.itertuples()]
        if len(t):
            interval_trace(fig, t.ecart_points, t.label, t.ic_bas, t.ic_haut, color, name, text)
    layout(fig, max(300, 24 * len(s) + 70), xtitle='Écart avec le groupe de référence, en points', zero_line=True)
    fig.update_layout(yaxis_categoryorder='array', yaxis_categoryarray=list(s.label))
    chart(fig, 'an_3')
    cx = d[(d.famille.str.startswith('Théories')) & (d.modalite == 'Deux ou plus') & d.modele.str.startswith('S4')
           & d.mesure.str.contains('fausses')]
    if len(cx):
        r = cx.iloc[0]
        read_note(f'À profil comparable, les personnes qui approuvent au moins deux théories du complot jugent exactes '
                  f'{fmt(r.ecart_points)} points de plus de publications fausses que celles qui n’en approuvent aucune '
                  f'(IC {signed(r.ic_bas)} à {signed(r.ic_haut)}) : c’est l’écart le plus net, bien plus que l’âge.')
    st.caption('Chaque point compare un groupe à son groupe de référence (indiqué dans la ligne de survol). Le discernement est la part de '
               'publications vraies jugées exactes moins celle des fausses : plus il est haut, mieux on distingue le vrai du faux.')
    download('Télécharger · Écarts par profil (CSV)', 3, 'an_dl_3')


def panel_4():
    d = load(4)
    comp = st.selectbox('Comparaison', list(d.comparaison.unique()), key='an_4_comp')
    s = d[d.comparaison == comp].sort_values('publication_num')
    fig = go.Figure()
    for statut, name in [('Fausse', FALSE_LABEL), ('Vraie', TRUE_LABEL)]:
        t = s[s.statut == statut]
        text = [f'<b>{signed(r.ecart_points)} points</b> (IC {signed(r.ic_bas)} à {signed(r.ic_haut)} ; {pvalue(r.p)}). '
                f'{comp} · {r.publication} ({statut.lower()}). Écart de part jugeant la publication exacte, à âge, sexe, études, '
                f'catégorie sociale et agglomération comparables. n = {r.n_groupe} contre {r.n_reference}.' for r in t.itertuples()]
        if len(t):
            interval_trace(fig, t.ecart_points, t.publication, t.ic_bas, t.ic_haut, POST_STATUS[name], name, text,
                           symbol='circle' if statut == 'Fausse' else 'diamond')
    layout(fig, 400, xtitle='Écart en points (premier groupe moins second)', zero_line=True)
    fig.update_layout(yaxis_categoryorder='array', yaxis_categoryarray=list(s.publication))
    chart(fig, 'an_4')
    ns = int(((s.ic_bas > 0) | (s.ic_haut < 0)).sum())
    read_note(f'« {comp} » : l’écart est établi pour {ns} publication{"s" if ns > 1 else ""} sur {len(s)} ; '
              'un intervalle qui touche 0 signifie qu’aucun écart n’est établi pour cette publication.')
    download('Télécharger · Écarts par publication (CSV)', 4, 'an_dl_4')


def panel_5():
    d = load(5)
    order = ['Non, pas du tout', 'Non, plutôt pas', 'Oui, plutôt', 'Oui, tout à fait']
    mapping = [('Acceptation des publications fausses (%)', FALSE_LABEL), ('Acceptation des publications vraies (%)', TRUE_LABEL)]
    fig = go.Figure()
    for m, name in mapping:
        s = d[d.mesure == m].dropna(subset=['valeur']).set_index('reponse_capable_de_detecter').loc[order].reset_index()
        text = [f'<b>{fmt(r.valeur)} %</b> (IC {fmt(r.ic_bas)}–{fmt(r.ic_haut)} %). {name} jugées exactes par les personnes répondant '
                f'« {r.reponse_capable_de_detecter} » à « Pensez-vous être capable de détecter les fausses informations ? ». '
                f'n = {r.n_repondants} · {fmt(r.part_population_pct)} % de la population.' for r in s.itertuples()]
        interval_trace(fig, s.valeur, s.reponse_capable_de_detecter, s.ic_bas, s.ic_haut, POST_STATUS[name], name, text,
                       symbol='circle' if 'fausses' in name else 'diamond')
    layout(fig, 300, ticksuffix=' %')
    fig.update_layout(xaxis_range=[0, 100], yaxis_categoryorder='array', yaxis_categoryarray=order)
    chart(fig, 'an_5')
    f = d[d.mesure == mapping[0][0]].set_index('reponse_capable_de_detecter')
    a, b = f.loc['Oui, tout à fait'], f.loc['Non, pas du tout']
    read_note(f'Les personnes qui se disent « tout à fait » capables de détecter les fausses informations en jugent exactes {fmt(a.valeur)} % '
              f'(IC {fmt(a.ic_bas)}–{fmt(a.ic_haut)}), contre {fmt(b.valeur)} % pour celles qui s’en disent « pas du tout » capables : '
              'se croire vigilant ne protège pas, mais les premières jugent aussi plus souvent exactes les publications vraies.')
    download('Télécharger · Auto-évaluation (CSV)', 5, 'an_dl_5')


SECTIONS = [
    ('1. L’affirmation compte : acceptation publication par publication', panel_1),
    ('2. Ce qui change vraiment la croyance : l’expérience de présentation', panel_2),
    ('3. Qui croit : écarts entre profils', panel_3),
    ('4. Les mêmes écarts, publication par publication', panel_4),
    ('5. Se croire vigilant protège-t-il ?', panel_5),
]


def missing_files():
    return [f for f in FILES.values() if not (APPENDIX / f).exists()]


def show_section(num):
    """One annexe section on its own (used by the note version, rubrique 2)."""
    if missing_files():
        st.error('Fichiers d’annexe introuvables : ' + ', '.join(missing_files()))
        return
    title, fn = SECTIONS[num - 1]
    with st.container(border=True):
        st.subheader(title.replace(f'{num}. ', '', 1))
        fn()


def show():
    st.subheader('Annexe : qui croit aux fausses informations, et qu’est-ce qui aide ?')
    st.caption('Ré-analyse de l’enquête ARCOM sur les fausses informations · résultats pondérés · scripts R dans le dossier analysis/')
    st.info('Dix publications (7 fausses, 3 vraies) ont été jugées par 2 001 personnes. Ici, « accepter » une publication, c’est la juger '
            '« exacte » ou « plutôt exacte ». Les écarts « à profil comparable » viennent de régressions ; seule l’expérience de présentation '
            '(bandeaux, titres, réactions, source, format) est tirée au sort et donc causale.')
    if missing_files():
        st.error('Fichiers d’annexe introuvables : ' + ', '.join(missing_files()))
        return
    for title, fn in SECTIONS:
        with st.container(border=True):
            st.subheader(title)
            fn()
    st.caption(LIMITS)
