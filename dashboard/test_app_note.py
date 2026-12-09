"""Note version (dashboard/app_note.py): 4 story rubriques, no Formats, no prototype widgets, analysis built in."""
import json
from streamlit.testing.v1 import AppTest
from data import HERE

PAGES = ['1 · Canaux d’information', '2 · Exposition et vigilance', '3 · Jugements', '4 · Annexe : qui croit ?']


def texts(app):
    out = []
    for coll in (app.subheader, app.caption, app.markdown, app.info, app.warning):
        out += [str(x.value) for x in coll]
    out += [str(x.label) for x in list(app.selectbox) + list(app.radio) + list(app.download_button) + list(app.toggle)]
    return ' '.join(out)


def main():
    seen = {}
    for page in PAGES:
        app = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=120).run()
        assert list(app.radio[0].options) == PAGES, app.radio[0].options
        app.radio[0].set_value(page).run()
        assert not app.exception, (page, str(app.exception))
        t = texts(app)
        assert 'prototype' not in t.lower(), (page, 'prototype label visible')
        seen[page] = [s.value for s in app.subheader]
    assert any('par âge' in s for s in seen[PAGES[0]])
    assert any('2023 → 2025' in s for s in seen[PAGES[0]])
    assert any('Auto' in s or 'vigilant' in s for s in seen[PAGES[1]]), seen[PAGES[1]]
    assert not any('Réaction la plus fréquente' in s for s in seen[PAGES[1]])
    assert not any(s.startswith('3. Exactitude') or s.startswith('4. Critères') for s in seen[PAGES[2]])
    assert len([s for s in seen[PAGES[3]] if s[:2] in ('1.', '2.', '3.', '4.', '5.')]) == 5

    # Rubrique 3, chart 1: share of respondents who judged each post correctly (note version only).
    import os
    os.environ['NOTE_MODE'] = '1'
    import pandas as pd
    import judgments as J
    import judgments_data as jd
    full_frame = pd.DataFrame(jd.load_snapshot()['records'])
    items = J.correct_items(full_frame, {})
    overall = J.correct_overall(full_frame).set_index('channel').percent
    assert abs(overall[J.CORRECT_FALSE] - 57.5) < 0.05, overall
    assert abs(overall[J.CORRECT_TRUE] - 67.4) < 0.05, overall
    false_items = items[items.statut == 'Fausse'].percent
    assert abs(false_items.min() - 34.8) < 0.05 and abs(false_items.max() - 81.4) < 0.05
    assert len(items) == 10 and (items.n == 2001).all()
    app3 = AppTest.from_file(str(HERE / 'app_note.py'), default_timeout=120).run()
    app3.radio[0].set_value(PAGES[2]).run()
    assert not app3.exception, str(app3.exception)
    assert any(s.value.startswith('1. Part des répondants ayant correctement jugé') for s in app3.subheader)
    assert not any('Acceptation des publications vraies et fausses' in s.value for s in app3.subheader)
    os.environ.pop('NOTE_MODE', None)
    fullapp = AppTest.from_file(str(HERE / 'app.py'), default_timeout=120).run()
    fullapp.radio[0].set_value('3 · Jugements').run()
    assert any(s.value == '1. Acceptation des publications vraies et fausses' for s in fullapp.subheader), 'full app unchanged'

    full = AppTest.from_file(str(HERE / 'app.py'), default_timeout=120).run()
    assert not full.exception
    assert '5 · Formats' in list(full.radio[0].options)
    print(json.dumps({'status': 'passed', 'rubriques': seen}, ensure_ascii=False))


if __name__ == '__main__':
    main()
