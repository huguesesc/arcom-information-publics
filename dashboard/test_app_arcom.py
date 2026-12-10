"""Tableau de bord ARCOM (dashboard/app_arcom.py) : chiffres de la note, navigation, couleurs, masque n < 50, chargement cloud.

Lancer depuis dashboard/ : PYTHONPATH=. ../.venv/bin/python test_app_arcom.py
(lance aussi les tests existants du dossier ; ajouter --rapide pour ne pas les relancer).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
import pandas as pd
from streamlit.testing.v1 import AppTest
from data import HERE, load_snapshot
import judgments_data as jd
import arcom_tables as at
from hover_checks import array

APP = str(HERE / 'app_arcom.py')
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode',
         '5 · Infos complémentaires']
RECOS = ['R1 · Bandeau de vérification', 'R2 · Vidéo courte', 'R3 · Éducation aux médias', 'R4 · Transparence']
NEUTRAL = '#005FE8'  # bleu Arcom
FORBIDDEN = ['intervalle de confiance', 'p-value', 'valeur p', 'régression', 'économétr']
KEY_FIGURES = ['65,8 %', '70,2 %', '42,5 %', '43,2 %', '38,9 %', '2 h 26', '1 h 17', '58,0',
               '76,4 %', '52,5 %', '41,4 %', '36,4 %']
EXISTING = ['test_data.py', 'test_export.py', 'test_behaviour.py', 'test_judgments.py', 'test_judgment_views.py',
            'test_narrative.py', 'test_statement_nav.py', 'test_annexe.py', 'test_app_note.py',
            'base_checks.py', 'hover_checks.py']


def texts(app):
    out = []
    for coll in (app.title, app.subheader, app.caption, app.markdown, app.info, app.warning, app.metric):
        out += [str(getattr(x, 'value', '')) + ' ' + str(getattr(x, 'label', '')) for x in coll]
    return ' '.join(out)


def specs(app):
    return [json.loads(c.proto.spec) for c in app.get('plotly_chart')]


def colors(trace):
    c = trace.get('marker', {}).get('color') or trace.get('line', {}).get('color')
    return sorted(set(c)) if isinstance(c, list) else [c]


def fresh(page=None, age=None, reco=None, **widgets):
    app = AppTest.from_file(APP, default_timeout=300).run()
    assert not app.exception, str(app.exception)
    if age:
        app.radio(key='age').set_value(age)
    if page:
        app.radio(key='page').set_value(page)
    app.run()
    if reco:
        app.radio(key='reco').set_value(reco).run()
    for key, value in widgets.items():
        (app.selectbox(key=key) if key == 'indicator' else app.radio(key=key)).set_value(value).run()
    assert not app.exception, (page, age, reco, widgets, str(app.exception))
    return app


# ---------------------------------------------------------------- tables (sans Streamlit)
def tables():
    full = pd.DataFrame(jd.load_snapshot()['records'])
    frames = {y: pd.DataFrame(r) for y, r in load_snapshot()['waves'].items()}
    long = at.load_long()
    cat = at.catalog(frames, full, long, at.ALL_AGES)
    r = lambda t, row, series='': round(at.lookup(t, row, series), 1)
    k = cat['K']['table']
    assert [round(v, 1) for v in k.value] == [65.8, 70.2, 42.5, 43.2, 38.9], list(k.value)
    young = at.catalog(frames, full, long, '15–24 ans')
    assert r(young['C3']['table'], 'Télévision', '2025') == 42.6
    assert r(young['C3b']['table'], 'Réseaux sociaux', '2023') == 65.1
    assert r(young['C4']['table'], 'Réseaux sociaux') == 42.5 and r(young['C4']['table'], 'Télévision') == 18.9
    assert r(young['C5']['table'], 'Instagram') == 75.4
    older = at.catalog(frames, full, long, '35 ans et plus')
    assert r(older['C3']['table'], 'Télévision', '2025') == 70.3 and r(older['C3']['table'], 'Réseaux sociaux', '2025') == 35.2
    # C1 : 2 h 26 → 1 h 17 ; 5 h 02 → 5 h 16 ; seuls trois groupes continus
    tv = cat['C1']['table']
    assert at.hm(at.lookup(tv, 2014, '15–34 ans')) == '2 h 26' and at.hm(at.lookup(tv, 2023, '15–34 ans')) == '1 h 17'
    assert at.hm(at.lookup(tv, 2014, '50 ans et plus')) == '5 h 02' and at.hm(at.lookup(tv, 2023, '50 ans et plus')) == '5 h 16'
    assert set(tv.series) == {'15–34 ans', '50 ans et plus', 'Ensemble (4 ans et plus)'}
    assert len(tv) == 30
    # C2 et P6 : seules les années lues ; Crédoc « NE PAS UTILISER » jamais affiché
    assert sorted(cat['C2']['table'].row.unique()) == list(range(2013, 2026)), 'toutes les années exactes 2013–2025'
    assert r(cat['C2']['table'], 2013, 'Télévision') == 84 and r(cat['C2']['table'], 2025, 'Réseaux sociaux') == 37
    # valeurs déjà publiées dans la note : inchangées par le passage aux valeurs exactes
    old = {(2013, 'Télévision'): 84, (2018, 'Réseaux sociaux'): 36, (2020, 'Réseaux sociaux'): 39, (2023, 'Réseaux sociaux'): 34,
           (2025, 'Télévision'): 59, (2013, 'Presse papier'): 46, (2025, 'Presse papier'): 13, (2020, 'Télévision'): 64}
    for (y, g), v in old.items():
        assert r(cat['C2']['table'], y, g) == v, (y, g)
    assert at.periods(cat['C2']['table'], at.REUTERS_BREAK)['Réseaux sociaux'] == [((2013, 18), (2020, 39)), ((2021, 38), (2025, 37))]
    assert [[a[0] for a in seg] for seg in at.periods(tv, at.TV_BREAK)['15–34 ans']] == [[2014, 2019], [2020, 2023]]
    rx = long['reuters_france_exact']
    kept = rx[rx.retenue == 'oui']
    assert not kept.duplicated(['annee', 'indicateur', 'groupe']).any() and kept.exactitude.str.startswith('exacte').all()
    assert sorted(cat['P6']['table'].row) == list(range(2015, 2027))
    assert not at.series(long['series_longues']).rupture.fillna('').str.contains('NE PAS UTILISER').any()
    assert list(cat['C6']['table'].value) == [67, 59, 61]
    assert r(cat['P6']['table'], 2015, 'Ensemble') == 38 and r(cat['P6']['table'], 2025, 'Ensemble') == 29
    # Problème
    p1 = cat['P1:Voit de fausses informations au moins chaque semaine']['table']
    assert (r(p1, '15–24 ans'), r(p1, '25–34 ans'), r(p1, '60 ans et plus')) == (75.6, 80.8, 65.4)
    assert p1.value.is_monotonic_decreasing, 'barres triées, la plus grande en haut'
    assert r(cat[f'P1:{at.CORRECT_FALSE}']['table'], '25–34 ans') == 52.5
    assert round(at.indicator(full, at.CORRECT_FALSE)['percent'], 1) == 57.5
    assert round(at.indicator(full, 'Juge correctement les vraies publications')['percent'], 1) == 67.4
    assert round(at.indicator(full, 'A déjà partagé une fausse information')['percent'], 1) == 34.3
    assert round(at.indicator(full, 'Vérifie systématiquement avant de partager')['percent'], 1) == 25.0
    p3 = cat['P3:Voit de fausses informations au moins chaque semaine']['table']
    assert r(p3, 'Réseaux sociaux') == 82.5 and r(p3, 'Télévision') == 66.5
    ia = p3[p3.row == 'IA conversationnelle'].iloc[0]
    assert ia.n < 50 and pd.isna(ia.value), 'IA conversationnelle (n = 33) masquée'
    # « 35 ans et plus » de l'enquête = 35–44 + 45–59 + 60 et plus, sur les données individuelles
    assert len(at.survey_age(full, '35 ans et plus')) == 243 + 641 + 653
    p4 = cat['P4']['table']
    assert [r(p4, p4.row[0], 'Chaque jour'), r(p4, p4.row[2], 'Chaque jour'), r(p4, p4.row[4], 'Rarement ou jamais')] == [79.7, 41.1, 62.6]
    assert list(p4.n[:2]) == [921, 860]
    p5 = cat['P5']['table']
    assert r(p5, p5.row[0], 'France') == 58.0 and r(p5, p5.row[0], 'Moyenne des 21 pays') == 60.3
    # Recommandations
    age = cat['R1age']['table']
    assert (r(age, '60 ans et plus', 'Sans étiquette'), r(age, '60 ans et plus', 'Bandeau de vérification')) == (41.4, 36.4)
    assert (r(age, '25–34 ans', 'Sans étiquette'), r(age, '25–34 ans', 'Bandeau de vérification')) == (50.9, 38.6)
    nb = age[age.series == 'Bandeau de vérification'].n
    assert (nb.min(), nb.max()) == (183, 564)
    tp = cat['R1true']['table']
    assert (r(tp, 'Bandeau de vérification'), r(tp, 'Sans étiquette')) == (51.3, 54.7)
    short = cat['R2short']['table']
    assert (r(short, '15–24 ans', '2025'), r(short, '35 ans et plus', '2025'), r(short, '15–24 ans', '2026')) == (66.4, 28.2, 76.2)
    ptv = cat['R2tv']['table']
    assert [r(ptv, x, 'France') for x in ptv.row.unique()] == [76.4, 49.3, 30.9]
    ref = at.reference_sources(long['confiance_barometre_2023_2025'], '15–24 ans').set_index('row')
    assert (ref.value['Hugo Décrypte'], ref.n['Hugo Décrypte'], ref.value['France 2'], ref.n['France 2']) == (58.7, 212, 41.9, 135)
    assert (r(cat['R3unknown']['table'], 'Fact-checking de journalistes'), r(cat['R3unknown']['table'], 'Community Notes')) == (59.8, 71.8)
    assert (r(cat['R3useful']['table'], 'Fact-checking de journalistes'), r(cat['R3useful']['table'], 'Community Notes')) == (92.5, 85.3)
    assert cat['R3actions']['table'].value.is_monotonic_decreasing
    assert (r(cat['R4daily']['table'], '15–24 ans'), r(cat['R4daily']['table'], '35 ans et plus')) == (23.2, 7.0)
    assert (r(cat['R4trust']['table'], '15–24 ans'), r(cat['R4trust']['table'], '35 ans et plus')) == (57.4, 24.7)
    # Export : une ligne par chiffre, colonnes imposées
    e = at.export(cat)
    assert list(e.columns) == ['page', 'graphique', 'groupe', 'valeur', 'n', 'source'] and len(e) > 250
    for age_ in at.AGE_FILTER:
        at.catalog(frames, full, long, age_)
    print('tables OK')


# ---------------------------------------------------------------- application
def every_page_and_filter():
    seen = {}
    for age in at.AGE_FILTER:
        for page in PAGES:
            app = fresh(page, age)
            low = texts(app).lower()
            for word in FORBIDDEN:
                assert word not in low, (page, word)
            if page == PAGES[2]:
                for ind in at.INDICATORS:
                    app.selectbox(key='indicator').set_value(ind).run()
                    assert not app.exception, (age, ind, str(app.exception))
            if page == PAGES[3]:
                for reco in RECOS:
                    app.radio(key='reco').set_value(reco).run()
                    assert not app.exception, (age, reco, str(app.exception))
                    if age == at.ALL_AGES:
                        seen[reco] = texts(app)
            if age == at.ALL_AGES:
                seen[page] = texts(app)
    every = ' '.join(seen.values())
    for needle in KEY_FIGURES:
        assert needle in every, needle
    young = texts(fresh(PAGES[1], '15–24 ans'))
    assert '65,1 % → 65,8 %' in young and 'télévision 42,6 %' in young
    assert '133 personnes' in seen[PAGES[1]]
    assert '58,7 %' in seen[RECOS[1]] and '41,9 %' in seen[RECOS[1]]
    assert '51,3 %' in seen[RECOS[0]] and '54,7 %' in seen[RECOS[0]]
    assert 'le filtre Âge ne s’applique pas' in seen[PAGES[1]]
    print('pages OK')


def home_buttons():
    for i, reco in enumerate(RECOS):
        app = AppTest.from_file(APP, default_timeout=300).run()
        app.button(key=f'go_{i}').click().run()
        assert not app.exception, str(app.exception)
        assert app.radio(key='page').value == PAGES[3], app.radio(key='page').value
        assert app.radio(key='reco').value == reco, (reco, app.radio(key='reco').value)
        assert f'### {reco.split(" · ")[0]}.' in ' '.join(m.value for m in app.markdown)
    print('boutons OK')


def check_colours(app, where):
    for spec in specs(app):
        traces = spec['data']
        if len(traces) == 1:
            assert colors(traces[0]) == [NEUTRAL], (where, colors(traces[0]))
            assert not spec['layout'].get('showlegend'), (where, 'légende inutile')
        else:  # la couleur porte un sens : une couleur par série, légende visible
            cs = [colors(t) for t in traces]
            assert all(len(c) == 1 for c in cs) and len({c[0] for c in cs}) == len(cs), (where, cs)
            assert spec['layout'].get('showlegend') is not False, where
        for t in traces:
            if t['type'] == 'scatter':  # courbes : seulement des séries dans le temps
                assert all(1990 < int(x) < 2030 for x in array(t['x'])), where
            else:
                assert t['type'] == 'bar' and t.get('orientation') == 'h', (where, t['type'])


def colours():
    for page in PAGES:
        check_colours(fresh(page), page)
    for reco in RECOS:
        check_colours(fresh(PAGES[3], reco=reco), reco)
    # Graphiques non informatifs : une seule couleur, nommés explicitement
    app = fresh(PAGES[1])
    sp = specs(app)
    assert len(sp) == 6
    for i in [2, 3, 4, 5]:  # C3, C5, puis C4 et C6 (repliés)
        assert len(sp[i]['data']) == 1 and colors(sp[i]['data'][0]) == [NEUTRAL]
    sp = specs(fresh(PAGES[2]))
    assert [t['name'] for t in sp[0]['data']] == ['Chaque jour', 'Rarement ou jamais']  # P4
    assert colors(sp[1]['data'][0]) == [NEUTRAL] and colors(sp[2]['data'][0]) == [NEUTRAL]  # P1, P3
    assert {t['name'] for t in sp[3]['data']} == {'Fausse', 'Vraie'}  # P2 : vrai / faux
    # R1 : une seule étiquette choisie → une seule couleur, sans légende
    app = fresh(PAGES[3], reco=RECOS[0])
    app.multiselect(key='r1_labels').set_value(['Note de la communauté']).run()
    assert not app.exception
    post = specs(app)[1]
    assert colors(post['data'][0]) == [NEUTRAL] and post['layout'].get('showlegend') is False
    print('couleurs OK')


def masking():
    app = fresh(PAGES[2])
    p3 = specs(app)[2]['data'][0]
    assert not any('IA conversationnelle' in str(y) for y in p3['y']), p3['y']
    assert any('Masqué (moins de 50 personnes)' in c.value and 'IA conversationnelle (n = 33)' in c.value for c in app.caption)
    app = fresh(PAGES[2], '15–24 ans')
    assert any('Masqué (moins de 50 personnes)' in c.value for c in app.caption)
    print('masque n < 50 OK')


def boxes(node):
    """Cartes encadrées (st.container(border=True)) de l'arbre AppTest."""
    out = []
    for c in getattr(node, 'children', {}).values():
        if c.type == 'flex_container' and c.proto.flex_container.border:
            out.append(c)
        out += boxes(c)
    return out


def markdowns(node):
    out = [str(getattr(node, 'value', ''))] if node.type == 'markdown' else []
    for c in getattr(node, 'children', {}).values():
        out += markdowns(c)
    return out


def check_badges(app, where):
    cards = boxes(app.main)
    assert cards, where
    for card in cards:
        md = ' '.join(markdowns(card))
        assert 'class="chip age"' in md or 'class="chip tous"' in md, (where, md[:200])
    return cards


def age_badges():
    """Chaque carte (graphique ou chiffres) porte un repère encadré « filtre Âge » ; chaque chiffre clé aussi."""
    for age in [at.ALL_AGES, '35 ans et plus']:
        for page in PAGES[:3]:
            check_badges(fresh(page, age), (page, age))
        for reco in RECOS:
            check_badges(fresh(PAGES[3], age, reco=reco), (reco, age))
    app = fresh(PAGES[0])
    hero = ' '.join(m.value for m in app.markdown if 'class="kpi"' in m.value)
    assert hero.count('class="kpi"') == 4 and hero.count('class="chip') == 4, hero[:300]
    assert 'Filtre Âge appliqué' in texts(fresh(PAGES[1]))
    assert 'Le filtre Âge s’applique aux graphiques marqués « Filtre Âge »' in texts(app)
    assert 'Outil réalisé dans le cadre du M2 DADEE, non officiel' in texts(app)
    assert 'logo' not in ' '.join(str(m.value) for m in app.markdown if 'AMSE' in str(m.value))
    # partiel : R3 actions, « 35 ans et plus » → tous âges, dit explicitement
    t = texts(fresh(PAGES[3], '35 ans et plus', reco=RECOS[2]))
    assert 'pas de groupe « 35 ans et plus » dans ce tableau' in t
    assert 'sauf pour « 35 ans et plus »' in texts(fresh(PAGES[3], '15–24 ans', reco=RECOS[2]))
    print('repères filtre Âge OK')


def breaks():
    """Courbes C1, C2, P6 : un trou à chaque rupture, aucun trait entre avant et après ; mention visible."""
    sp = specs(fresh(PAGES[1]))
    for spec, brk in [(sp[0], 2020), (sp[1], 2021)]:
        for tr in spec['data']:
            x, y = array(tr['x']), array(tr['y'])
            gap = [i for i, v in enumerate(y) if v is None]
            assert len(gap) == 1 and x[gap[0]] == brk - 0.5, (tr['name'], x, y)
            assert tr.get('connectgaps') is False
    p6 = specs(fresh(PAGES[2]))[-1]['data'][0]
    assert None in array(p6['y'])
    notes = [a['text'] for spec in sp[:2] for a in spec['layout'].get('annotations', [])]
    assert notes == ['mesure changée en 2020', 'méthode changée en 2021'], notes
    t = texts(fresh(PAGES[1]))
    assert 'la courbe est coupée' in t and 'Depuis mars 2020' in t
    assert 'Réseaux sociaux : 18 % → 39 % (2013–2020), puis 38 % → 37 % (2021–2025)' in t
    assert 'deux fois moins' not in t and 'ont doublé' not in t and 'lues sur graphique' not in t
    assert 'ne publie pas les 35–49 ans et les 15–49 ans de façon comparable' in t
    print('ruptures OK')


def r3_decision():
    app = fresh(PAGES[3], reco=RECOS[2])
    t = texts(app)
    assert '25–44' not in t and 'tournées vers les 25–34 ans' in t
    assert 'art. 56, § 2' in texts(fresh(PAGES[4]))
    print('R3 et cadre juridique OK')


def pdf_text(data):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(data)
        f.flush()
        pages = int(next(l for l in subprocess.run(['pdfinfo', f.name], capture_output=True, text=True).stdout.splitlines()
                         if l.startswith('Pages:')).split()[1])
        return pages, subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True).stdout


def make_pdf(scope, page=None, age=None, reco=None, labels=None, **widgets):
    app = fresh(page, age, reco, **widgets)
    if labels:
        app.multiselect(key='r1_labels').set_value(labels).run()
    app.radio(key='pdf_scope').set_value(scope).run()
    app.button(key='pdf_make').click().run()
    assert not app.exception, str(app.exception)
    assert any(b.label == 'Télécharger le PDF' for b in app.get('download_button'))
    return list(app.session_state['_pdf'].values())[0]


def pdf_export():
    """PDF « page en cours » et « complet » : se génère, filtres écrits, bon découpage, taille raisonnable, aucun chemin local."""
    cases = [('Page en cours', dict(page=PAGES[0])),
             ('Page en cours', dict(page=PAGES[1], age='15–24 ans')),
             ('Page en cours', dict(page=PAGES[3], age='35 ans et plus', reco=RECOS[0],
                                    labels=['Bandeau de vérification', 'Note de la communauté'])),
             ('Tableau de bord complet (6 pages)', dict(page=PAGES[2], age='15–24 ans', indicator=at.CORRECT_FALSE)),
             ('Page en cours', dict(page=PAGES[5]))]
    for scope, kw in cases:
        data = make_pdf(scope, **kw)
        n, text = pdf_text(data)
        flat = ' '.join(text.split())
        assert data[:5] == b'%PDF-' and 20_000 < len(data) < 6_000_000, len(data)
        for bad in ['/workspace', '/home/', '/tmp/', '/Users/', 'site-packages']:
            assert bad.encode() not in data and bad not in text, bad
        assert f'Filtre Âge : {kw.get("age", at.ALL_AGES)}' in flat, flat[:600]
        assert 'Filtre Âge appliqué' in flat and 'le filtre Âge ne s’applique pas' in flat
        assert 'Sources et méthode' in flat and 'Limites' in flat and 'Reuters Institute' in flat
        if kw.get('page') != PAGES[5]:
            assert 'n = ' in flat
        if scope == 'Page en cours':
            assert 2 <= n <= (16 if kw['page'] == PAGES[5] else 9), n
            assert kw['page'] in flat
            if kw['page'] == PAGES[5]:
                assert 'Fausses informations' in flat and 'Couverture des sujets' in flat and 'Présidentielle 2027' in flat
                assert 'CNews 2,07 cas/h' in flat and 'CNews 2,01 %' in flat and 'CNews 16,9 %' in flat
        else:
            assert 12 <= n <= 48, n
            assert all(p in flat for p in PAGES), 'les six pages'
            assert 'CNews 2,07 cas/h' in flat and 'CNews 2,01 %' in flat and 'CNews 16,9 %' in flat
            assert all(f'{r.split(" · ")[0]}.' in flat for r in RECOS)
            assert f'indicateur des graphiques P1 et P3 : « {at.CORRECT_FALSE} »' in flat
        if kw.get('page') == PAGES[1]:
            assert '65,1 % → 65,8 %' in flat and 'Sources et précisions' in flat
        if kw.get('labels'):
            assert 'étiquettes comparées en R1 : Bandeau de vérification, Note de la communauté' in flat
            assert 'R1 · Bandeau de vérification' in flat
    print('export PDF OK')


def infos_complements():
    """Page 5 : trois volets, chiffres clés, bascules. Pas de taux antérieur à l'erratum, pas de 164."""
    app = fresh(PAGES[5])
    t = texts(app)
    assert 'CNews 2,07 cas/h' in t, 'taux OMÉ janvier-août 2025'
    assert 'factuellement inexacts' in t
    assert 'Aucune classification publiée' in t
    assert '1,02' not in t and '164 cas' not in t
    app.radio(key='fi_mode').set_value('Nombre de cas').run()
    assert 'CNews 150 cas' in texts(app)
    app.radio(key='fi_mode').set_value('Par heure de climat').run()
    app.radio(key='fi_source').set_value('Jean-Jaurès, juillet 2025').run()
    assert 'CNews 3,4 cas/h' in texts(app)
    app.radio(key='fi_support').set_value('TV seulement').run()
    assert not app.exception
    app.radio(key='infos_onglet').set_value('Couverture des sujets').run()
    assert 'CNews 2,01 %' in texts(app)
    for source, needle in [('RSF, mars 2025', 'CNews 16,9 %'),
                           ('INA, JT du soir', '5,4'),
                           ('Plateaux de débat', 'CNews 8,7 %'),
                           ('Jean-Jaurès, juillet 2025', 'CNews 7,7 h')]:
        app.radio(key='couv_source').set_value(source).run()
        assert not app.exception, (source, str(app.exception))
        assert needle in texts(app), (source, needle)
    app.radio(key='infos_onglet').set_value('Présidentielle 2027').run()
    t = texts(app)
    assert '18 avril' in t and '2 mai 2027' in t and 'archive.org' in t
    assert 'CNews 3,3 %' in t
    assert 'équité' in t
    print('infos complémentaires OK')


def downloads():
    app = fresh(PAGES[4])
    assert any(b.label == 'Télécharger tous les chiffres (CSV)' for b in app.get('download_button'))
    print('téléchargement OK')


# ---------------------------------------------------------------- chargement comme sur Streamlit Cloud
def cloud_style_load():
    """Clone propre + fichiers de travail, sans aucun cache ; bootstrap officiel ; AppTest de toutes les pages."""
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='arcom-cloud-') as tmp:
        clone = Path(tmp) / 'repo'
        subprocess.run(['git', 'clone', '-q', str(root), str(clone)], check=True)
        shutil.copytree(root, clone, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.git', '.venv', 'data', '__pycache__', '*.pyc'))
        assert not (clone / 'dashboard' / 'data').exists(), 'le clone ne doit contenir aucun cache'
        assert (clone / 'dashboard' / 'data_longues' / 'series_longues.csv').exists()
        code = r'''
import sys
from pathlib import Path
sys.path.insert(0, 'dashboard'); sys.path.insert(0, 'scripts')
from bootstrap import prepare_local_data
prepare_local_data()
import arcom_tables as at
here = Path('dashboard').resolve()
assert at.LONG.resolve() == here / 'data_longues', (at.LONG, here)
from streamlit.testing.v1 import AppTest
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode',
         '5 · Infos complémentaires']
for page in PAGES:
    app = AppTest.from_file(str(here / 'app_arcom.py'), default_timeout=600).run()
    app.radio(key='page').set_value(page).run()
    assert not app.exception, (page, str(app.exception))
    if page == PAGES[3]:
        for reco in app.radio(key='reco').options:
            app.radio(key='reco').set_value(reco).run()
            assert not app.exception, (reco, str(app.exception))
app.radio(key='pdf_scope').set_value('Tableau de bord complet (6 pages)').run()
app.button(key='pdf_make').click().run()
assert not app.exception, str(app.exception)
assert list(app.session_state['_pdf'].values())[0][:5] == b'%PDF-'
import arcom_tables
assert Path(arcom_tables.__file__).resolve().parent == here, arcom_tables.__file__
print('cloud-style arcom OK')
'''
        res = subprocess.run([sys.executable, '-c', code], cwd=clone, capture_output=True, text=True, timeout=1200)
        assert res.returncode == 0, res.stdout[-1500:] + res.stderr[-2500:]
        assert 'cloud-style arcom OK' in res.stdout
    print('chargement cloud OK')


def existing_tests():
    failed = []
    # app_arcom.py fixe NOTE_MODE=1 dans ce processus (AppTest) : les autres tests partent d'un environnement propre.
    env = {k: v for k, v in os.environ.items() if k != 'NOTE_MODE'}
    for name in EXISTING:
        res = subprocess.run([sys.executable, name], cwd=HERE, capture_output=True, text=True, timeout=3600, env=env)
        print(f'  {name} : {"OK" if res.returncode == 0 else "ÉCHEC"}', flush=True)
        if res.returncode:
            failed.append((name, res.stdout[-800:] + res.stderr[-1500:]))
    assert not failed, failed
    print('tests existants OK')


def main():
    tables()
    infos_complements()
    every_page_and_filter()
    home_buttons()
    colours()
    masking()
    downloads()
    age_badges()
    breaks()
    r3_decision()
    pdf_export()
    cloud_style_load()
    if '--rapide' not in sys.argv:
        existing_tests()
    print('test_app_arcom OK')


if __name__ == '__main__':
    main()
