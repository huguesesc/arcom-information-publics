"""Raw weighted reconciliation, routing and Streamlit interactions for panel 4."""
import json
from hover_checks import check_hovers
from base_checks import check_base_notes
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from data import HERE, estimate, filter_rows
import judgments_data as jd


def check_behaviour_bases(app, full, selected):
    def spec(field, missing=None):
        condition = ('Personnes exposées dans le filtre ; réponses valides (FAKE1 ≠ 6)'
                     if field == 'FAKE2' else 'sans condition supplémentaire')
        return (len(full), len(selected), int(selected[field].notna().sum()),
                'POIDS', condition, missing)
    check_base_notes(app, [spec('FAKE1'), *[
        spec(field, int(selected[field].isna().sum()))
        for field in ['FAKE3B', 'FAKE3', 'FAKE2', 'FAKE1']]])


def main():
    f = pd.DataFrame(jd.load_snapshot()['records'])
    raw = pd.read_excel(jd.RAW, sheet_name='RECORDS', usecols=['POIDS','FAKE1','FAKE2','FAKE3','FAKE3B'])
    w = pd.to_numeric(raw.POIDS.astype(str).str.replace(',', '.', regex=False))
    assert len(f) == 2001
    assert raw.FAKE2.isna().eq(raw.FAKE1.eq(6)).all()
    assert f.FAKE2.notna().sum() == 1931
    for field, codes in [('FAKE1', range(1,7)), ('FAKE2', range(1,7)), ('FAKE3', range(1,5)), ('FAKE3B', range(1,5))]:
        valid = raw[field].notna()
        total = 0
        for code in codes:
            independent = 100 * w[valid & raw[field].eq(code)].sum() / w[valid].sum()
            result = estimate(f, field, [code])
            assert abs(result['percent'] - independent) < 1e-8
            assert result['n'] == int(valid.sum())
            total += result['percent']
        assert abs(total - 100) < 1e-8
        assert estimate(f.iloc[:12], field, [1])['percent'] is None
        assert estimate(f.iloc[:0], field, [1])['percent'] is None
    assert np.isclose(estimate(f, 'FAKE3B', [1])['percent'], 24.9892756375)
    app = AppTest.from_file(str(HERE/'app.py'), default_timeout=60).run()
    label = app.radio[0].options[1]
    app.radio[0].set_value(label).run()
    assert not app.exception, str(app.exception)
    assert [m.value for m in app.metric] == ['70.2 %', '25.0 %', '34.3 %']
    check_behaviour_bases(app, f, f)
    assert any('1 931' in x.value or '1931' in x.value for x in app.caption)
    check_hovers(app)
    app.selectbox(key='b_age').select(jd.AGES[0]).run()
    check_hovers(app)
    assert not app.exception, str(app.exception)
    app.selectbox(key='b_gender').select(app.selectbox(key='b_gender').options[-1]).run()
    assert not app.exception
    check_hovers(app)
    assert all(m.value == 'Base insuffisante' for m in app.metric)
    selected = filter_rows(f, age=jd.AGES[0], gender='Non binaire')
    check_behaviour_bases(app, f, selected)
    app.button(key='b_reset').click().run()
    assert not app.exception and app.metric[1].value == '25.0 %'
    app.radio[0].set_value(app.radio[0].options[0]).run()
    assert not app.exception and app.metric[0].value == '3 377'
    result = dict(status='passed', respondents=2001, reaction_base=1931,
        checks=['Independent pandas weighted raw reconciliation for all four distributions',
                'FAKE2 routing, category totals, empty/small suppression',
                'Rendered total, filtered, valid and missing bases match counts under default and restrictive filters',
                'AppTest panel 4, age filter, small group, reset and navigation'],
        browser_visual_review='Not performed by AppTest')
    (HERE/'test_behaviour_results.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
