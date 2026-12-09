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
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode']
RECOS = ['R1 · Bandeau de vérification', 'R2 · Vidéo courte', 'R3 · Éducation aux médias', 'R4 · Transparence']
NEUTRAL = '#12796C'
FORBIDDEN = ['intervalle de confiance', 'p-value', 'valeur p', 'régression', 'économétr']
KEY_FIGURES = ['65,8 %', '42,6 %', '70,2 %', '42,5 %', '43,2 %', '38,9 %', '2 h 26', '1 h 17', '58,0',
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
    assert sorted(cat['C2']['table'].row.unique()) == [2013, 2018, 2020, 2023, 2024, 2025]
    assert r(cat['C2']['table'], 2013, 'Télévision') == 84 and r(cat['C2']['table'], 2025, 'Réseaux sociaux') == 37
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
            if page == PAGES[1]:
                for mode in ['Évolution 2023→2025', 'Aujourd’hui (2025)']:
                    app.radio(key='c3_mode').set_value(mode).run()
                    assert not app.exception, (age, mode, str(app.exception))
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
    assert '65,1 % → 65,8 %' in texts(fresh(PAGES[1], '15–24 ans', c3_mode='Évolution 2023→2025'))
    assert '133 personnes' in texts(fresh(PAGES[1], c3_mode='Évolution 2023→2025'))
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
    check_colours(fresh(PAGES[1], c3_mode='Évolution 2023→2025'), 'évolution')
    for reco in RECOS:
        check_colours(fresh(PAGES[3], reco=reco), reco)
    # Graphiques non informatifs : une seule couleur, nommés explicitement
    app = fresh(PAGES[1])
    sp = specs(app)
    assert len(sp) == 6
    for i in [2, 3, 4, 5]:  # C3 aujourd'hui, C4, C5, C6
        assert len(sp[i]['data']) == 1 and colors(sp[i]['data'][0]) == [NEUTRAL]
    sp = specs(fresh(PAGES[1], c3_mode='Évolution 2023→2025'))
    assert [t['name'] for t in sp[2]['data']] == ['2023', '2025']
    sp = specs(fresh(PAGES[2]))
    assert colors(sp[0]['data'][0]) == [NEUTRAL] and colors(sp[1]['data'][0]) == [NEUTRAL]  # P1, P3
    assert {t['name'] for t in sp[2]['data']} == {'Fausse', 'Vraie'}  # P2 : vrai / faux
    # R1 : une seule étiquette choisie → une seule couleur, sans légende
    app = fresh(PAGES[3], reco=RECOS[0])
    app.multiselect(key='r1_labels').set_value(['Note de la communauté']).run()
    assert not app.exception
    post = specs(app)[1]
    assert colors(post['data'][0]) == [NEUTRAL] and post['layout'].get('showlegend') is False
    print('couleurs OK')


def masking():
    app = fresh(PAGES[2])
    p3 = specs(app)[1]['data'][0]
    assert not any('IA conversationnelle' in str(y) for y in p3['y']), p3['y']
    assert any('Masqué (moins de 50 personnes)' in c.value and 'IA conversationnelle (n = 33)' in c.value for c in app.caption)
    app = fresh(PAGES[2], '15–24 ans')
    assert any('Masqué (moins de 50 personnes)' in c.value for c in app.caption)
    print('masque n < 50 OK')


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
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations', '4 · Sources et méthode']
for page in PAGES:
    app = AppTest.from_file(str(here / 'app_arcom.py'), default_timeout=600).run()
    app.radio(key='page').set_value(page).run()
    assert not app.exception, (page, str(app.exception))
    if page == PAGES[3]:
        for reco in app.radio(key='reco').options:
            app.radio(key='reco').set_value(reco).run()
            assert not app.exception, (reco, str(app.exception))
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
    every_page_and_filter()
    home_buttons()
    colours()
    masking()
    downloads()
    cloud_style_load()
    if '--rapide' not in sys.argv:
        existing_tests()
    print('test_app_arcom OK')


if __name__ == '__main__':
    main()
