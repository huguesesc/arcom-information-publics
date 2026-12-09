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
    for needle in ['65,8 %', '42,6 %', '70,3 %', '42,5 %', '65,9 % → 63,2 %', '45,7 % → 42,6 %', '133 personnes']:
        assert needle in t1, ('rubrique 1', needle)
    for needle in ['70,2 %', '25,0 %', '34,3 %', '57,5 %', '67,4 %', '34,8 % à 81,4 %', '82,5 %', '66,5 %', 'n=2001']:
        assert needle in t2, ('rubrique 2', needle)
    for needle in ['38,9 %', '43,2 %', '6 publication(s) sur 6', '31,5 %', '17,4 %', '23,3 %', '29,2 %', '58,9 %', '38,6 %', '42,7 %', '56,7 %', 'podcasts']:
        assert needle in t3, ('rubrique 3', needle)

    # Le tableau de bord complet reste intact
    full_app = AppTest.from_file(str(HERE / 'app.py'), default_timeout=180).run()
    assert not full_app.exception, str(full_app.exception)
    assert '5 · Formats' in list(full_app.radio[0].options), list(full_app.radio[0].options)
    print('test_app_note OK')


if __name__ == '__main__':
    main()
