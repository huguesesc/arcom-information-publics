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

    full = AppTest.from_file(str(HERE / 'app.py'), default_timeout=120).run()
    assert not full.exception
    assert '5 · Formats' in list(full.radio[0].options)
    print(json.dumps({'status': 'passed', 'rubriques': seen}, ensure_ascii=False))


if __name__ == '__main__':
    main()
