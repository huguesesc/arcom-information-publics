import json
from pathlib import Path
"""Version note (dashboard/app_note.py) : 3 rubriques descriptives, aucune économétrie."""
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from data import HERE, load_snapshot
import judgments_data as jd
import note_tables as nt

PAGES = ['1 · Migration', '2 · Problème de qualité', '3 · Recommandations']
FORBIDDEN = ['annexe', 'intervalle de confiance', 'p-value', 'valeur p', 'régression', 'prototype', 'économétr']


def texts(app):
    out = []
    for coll in (app.title, app.subheader, app.caption, app.markdown, app.info, app.warning, app.metric):
        out += [str(getattr(x, 'value', '')) + ' ' + str(getattr(x, 'label', '')) for x in coll]
    out += [str(x.label) for x in list(app.selectbox) + list(app.radio) + list(app.download_button) + list(app.toggle)]
    return ' '.join(out)


def raw_banner():
    raw = pd.read_excel(jd.RAW, sheet_name='RECORDS',
                        usecols=['POIDS'] + [f'CRED_{i}' for i in range(1, 7)] + [f'FACTCHECKING_{i}' for i in range(1, 7)])
    out = {}
    for code, label in nt.BANNER.items():
        num = den = n = 0
        for i in range(1, 7):
            m = raw[f'FACTCHECKING_{i}'] == code
            den += raw.loc[m, 'POIDS'].sum()
            num += (raw.loc[m, 'POIDS'] * (raw.loc[m, f'CRED_{i}'] <= 2)).sum()
            n += int(m.sum())
        out[label] = (100 * num / den, n)
    return out


def main():
    # Tables : chiffres recalculés indépendamment depuis le fichier brut
    full = pd.DataFrame(jd.load_snapshot()['records'])
    expected = raw_banner()
    pooled = nt.banner_pooled(full).set_index('row')
    for label, (percent, n) in expected.items():
        assert np.isclose(pooled.percent[label], percent), (label, pooled.percent[label], percent)
        assert pooled.n[label] == n, (label, pooled.n[label], n)
    assert round(pooled.percent['Bandeau de vérification'], 1) == 38.9
    assert round(pooled.percent['Sans étiquette'], 1) == 43.2
    assert round(pooled.percent['Note de la communauté'], 1) == 44.6
    post = nt.banner_by_post(full)
    assert len(post) == 18 and post.n.min() >= 243 and not post.suppressed.any()
    wide = post.pivot(index='row', columns='series', values='percent')
    assert (wide['Bandeau de vérification'] < wide['Sans étiquette']).all()

    waves = {y: pd.DataFrame(r) for y, r in load_snapshot()['waves'].items()}
    daily = nt.age_table(waves['2025'], nt.DAILY_CHANNELS, 'daily')
    social = daily[(daily.row == 'Réseaux sociaux') & daily.series.str.startswith('15–24')].percent.iloc[0]
    tv = daily[(daily.row == 'Télévision') & daily.series.str.startswith('35')].percent.iloc[0]
    assert round(social, 1) == 65.8 and round(tv, 1) == 70.3
    pref = nt.age_table(waves['2025'], nt.PREFERRED_CHANNELS, 'preferred')
    assert round(pref[(pref.row == 'Réseaux sociaux') & pref.series.str.startswith('15–24')].percent.iloc[0], 1) == 42.5
    trend = nt.trend(waves)
    assert round(trend[(trend.wave == '2023') & (trend.row == 'Télévision · Tous âges')].percent.iloc[0], 1) == 65.9
    assert round(trend[(trend.wave == '2025') & (trend.row == 'Télévision · Tous âges')].percent.iloc[0], 1) == 63.2
    fmt = nt.formats_by_age(waves['2023'])
    assert round(fmt[(fmt.row == 'Vidéo') & fmt.series.str.startswith('15–24')].percent.iloc[0], 1) == 58.9
    expo = nt.exposure_by_age(full)
    assert not expo.percent.isna().any()
    byc = nt.by_preferred_channel(full)
    assert byc.n.min() >= 50 and not byc.percent.isna().any()
    # groupes de moins de 50 personnes : masqués
    tiny = waves['2025'][waves['2025'].age == '15–24 ans'].head(30)
    assert nt.age_table(tiny.assign(age='15–24 ans'), ['Télévision'], 'daily').percent.isna().all()

    # Application
    seen = {}
    for page in PAGES:
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
        assert list(app.radio[0].options) == PAGES, app.radio[0].options
        app.radio[0].set_value(page).run()
        assert not app.exception, (page, str(app.exception))
        t = texts(app)
        low = t.lower()
        for word in FORBIDDEN:
            assert word not in low, (page, word)
        assert len(app.sidebar.selectbox) == 0, 'aucun filtre latéral attendu'
        seen[page] = t
    t1, t2, t3 = (seen[p] for p in PAGES)
    for needle in ['70,2 %', '25,0 %', '34,3 %', '57,5 %', '67,4 %', '34,8 % à 81,4 %', '82,5 %', '66,5 %', 'n=2001']:
        assert needle in t2, ('rubrique 2', needle)
    for needle in ['38,9 %', '43,2 %', '6 publication(s) sur 6', '31,5 %', '17,4 %', '23,3 %', '29,2 %', '58,9 %', '38,6 %', '42,7 %', '56,7 %', 'podcasts']:
        assert needle in t3, ('rubrique 3', needle)

    # Le tableau de bord complet reste intact
    full_app = AppTest.from_file(str(HERE / 'app.py'), default_timeout=180).run()
    assert not full_app.exception, str(full_app.exception)
    assert '5 · Formats' in list(full_app.radio[0].options), list(full_app.radio[0].options)
    page1_and_page3_filters()
    stale_cache_is_rebuilt()
    cloud_style_load()
    single_colour_bars()
    print('test_app_note OK')


def charts(app):
    import json
    out = []
    for c in app.get('plotly_chart'):
        spec = json.loads(c.proto.spec)
        out.append([(t.get('type'), t.get('orientation')) for t in spec['data']])
    return out


def page1_and_page3_filters():
    # Rubrique 1 : barres horizontales simples + filtre âge + bouton Aujourd’hui / Évolution
    for mode in ['Aujourd’hui (2025)', 'Évolution 2023→2025']:
        for age in ['Tous âges', '15–24 ans', '25–34 ans', '35 ans et plus']:
            app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
            app.radio(key='m_mode').set_value(mode)
            app.selectbox(key='m_age').set_value(age)
            app.run()
            assert not app.exception, (mode, age, str(app.exception))
            kinds = charts(app)
            assert len(kinds) == 3, (mode, age, len(kinds))
            assert all(t == 'bar' and o == 'h' for chart in kinds for t, o in chart), (mode, age, kinds)
            specs = specs_of(app)
            if mode.startswith('Évolution'):
                names = [t.get('name') for t in specs[0]['data']]
                assert names == ['2023', '2025'], (age, names)
                assert len({trace_colors(t)[0] for t in specs[0]['data']}) == 2, 'une couleur par année'
                assert specs[0]['layout'].get('showlegend') is True
                assert '133 personnes' in texts(app)
            else:
                assert len(specs[0]['data']) == 1
    app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
    assert app.selectbox(key='m_age').value == '15–24 ans', 'âge par défaut : 15–24 ans'
    assert app.radio(key='m_mode').value == 'Aujourd’hui (2025)', 'mode par défaut : aujourd’hui'
    assert not [s for s in app.selectbox if s.key == 'm_year'], 'le filtre Année est remplacé par le bouton'
    t = texts(app)
    for needle in ['65,8 %', '42,6 %', '42,5 %', '75,4 %', '2025 seulement']:
        assert needle in t, ('rubrique 1 par défaut', needle)
    app.radio(key='m_mode').set_value('Évolution 2023→2025').run()
    assert '65,1 % → 65,8 %' in texts(app) and '45,7 % → 42,6 %' in texts(app)
    # les barres sont triées, la plus grande en haut
    daily = nt.daily_channels(pd.DataFrame(load_snapshot()['waves']['2025']), '2025')
    assert daily.percent.is_monotonic_decreasing

    # Rubrique 3 : filtres d’étiquette et d’âge, barres horizontales
    for labels in [['Bandeau de vérification', 'Sans étiquette'], ['Note de la communauté'], []]:
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
        app.radio[0].set_value(PAGES[2]).run()
        app.multiselect(key='r_labels').set_value(labels).run()
        assert not app.exception, (labels, str(app.exception))
    for age in ['Tous âges', '15–24 ans', '35 ans et plus']:
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
        app.radio[0].set_value(PAGES[2]).run()
        app.selectbox(key='r_age').set_value(age).run()
        assert not app.exception, (age, str(app.exception))
        kinds = charts(app)
        assert all(t == 'bar' and o == 'h' for chart in kinds for t, o in chart), (age, kinds)


def stale_cache_is_rebuilt():
    """Un cache local ancien (sans FC_1..6) ne doit pas faire planter la rubrique 3."""
    backup = jd.CACHE.read_bytes()
    try:
        payload = json.loads(backup)
        for r in payload['records']:
            for i in range(1, 11):
                r.pop(f'FC_{i}', None)
        jd.CACHE.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=300).run()
        app.radio[0].set_value(PAGES[2]).run()
        assert not app.exception, str(app.exception)
        t = texts(app)
        assert '38,9 %' in t and 'n’a pas pu être calculée' not in t, t[:300]
    finally:
        jd.CACHE.write_bytes(backup)


def cloud_style_load():
    """Charge les données comme Streamlit Cloud : clone propre, aucun cache, bootstrap officiel."""
    import shutil, subprocess, sys, tempfile
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory(prefix='arcom-cloud-') as tmp:
        clone = Path(tmp) / 'repo'
        subprocess.run(['git', 'clone', '-q', str(root), str(clone)], check=True)
        # Copier les fichiers de travail (modifications non encore validées comprises), sans les caches.
        shutil.copytree(root, clone, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns('.git', '.venv', 'data', '__pycache__', '*.pyc'))
        assert not (clone / 'dashboard' / 'data').exists(), 'le clone ne doit contenir aucun cache'
        code = r'''
import sys, json
sys.path.insert(0, 'dashboard'); sys.path.insert(0, 'scripts')
import pandas as pd
from bootstrap import prepare_local_data
prepare_local_data()
import judgments_data as jd
import note_tables as nt
snap = jd.load_snapshot()
missing = jd.missing_columns(snap)
assert not missing, ('colonnes absentes après le chargement cloud', missing)
full = pd.DataFrame(snap['records'])
pooled = nt.banner_pooled(full).set_index('row')
assert round(pooled.percent['Bandeau de vérification'], 1) == 38.9
assert round(pooled.percent['Sans étiquette'], 1) == 43.2
# Cache ancien / incomplet : jugements CRED_* absents mais FC_* présents et signature identique
payload = json.loads(jd.CACHE.read_text(encoding='utf-8'))
for r in payload['records']:
    for k in [k for k in r if k.startswith('CRED_')]:
        del r[k]
jd.CACHE.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
snap = jd.load_snapshot()
assert not jd.missing_columns(snap), ('cache incomplet non reconstruit', jd.missing_columns(snap))
print('cloud-style load OK')
'''
        res = subprocess.run([sys.executable, '-c', code], cwd=clone, capture_output=True, text=True, timeout=600)
        assert res.returncode == 0, res.stdout[-1500:] + res.stderr[-2500:]
        assert 'cloud-style load OK' in res.stdout


def specs_of(app):
    return [json.loads(c.proto.spec) for c in app.get('plotly_chart')]


def trace_colors(trace):
    """Couleurs de remplissage d’une trace (liste si une couleur par barre)."""
    c = trace.get('marker', {}).get('color')
    if isinstance(c, list):
        return sorted(set(c))
    return [c] if c else ['(défaut)']


def single_colour_bars():
    """Barres d’une seule couleur quand la couleur ne porte pas d’information ; exceptions documentées."""
    NEUTRAL = '#12796C'
    # Rubrique 1, mode aujourd’hui : 3 graphiques, une couleur
    app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
    for spec in specs_of(app):
        assert all(trace_colors(t) == [NEUTRAL] for t in spec['data']), [trace_colors(t) for t in spec['data']]
    # Rubrique 1, évolution : chart 0 = une couleur par année ; 1.2 et 1.3 une couleur
    app.radio(key='m_mode').set_value('Évolution 2023→2025').run()
    specs = specs_of(app)
    assert [t.get('name') for t in specs[0]['data']] == ['2023', '2025']
    for spec in specs[1:]:
        assert all(trace_colors(t) == [NEUTRAL] for t in spec['data'])
    # Rubrique 2 : le graphique des jugements corrects distingue vraies / fausses publications (2 couleurs, légende utile)
    app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
    app.radio[0].set_value(PAGES[1]).run()
    specs = specs_of(app)
    bar_charts = [sp for sp in specs if any(t.get('type') == 'bar' for t in sp['data'])]
    assert len(bar_charts) == 1
    cols = {c for t in bar_charts[0]['data'] for c in trace_colors(t)}
    assert len(cols) == 2, cols
    # Rubrique 3 : bandeaux côte à côte = couleurs par étiquette ; un seul choix = une couleur, sans légende
    app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
    app.radio[0].set_value(PAGES[2]).run()
    specs = specs_of(app)
    assert len({c for t in specs[1]['data'] for c in trace_colors(t)}) == 2
    for spec in [specs[0]] + specs[2:]:
        assert all(trace_colors(t) == [NEUTRAL] for t in spec['data']), [trace_colors(t) for t in spec['data']]
    for labels in [['Note de la communauté'], []]:
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=180).run()
        app.radio[0].set_value(PAGES[2]).run()
        app.multiselect(key='r_labels').set_value(labels).run()
        spec = specs_of(app)[1]
        assert all(trace_colors(t) == [NEUTRAL] for t in spec['data'])
        assert spec['layout'].get('showlegend') is False


if __name__ == '__main__':
    main()
