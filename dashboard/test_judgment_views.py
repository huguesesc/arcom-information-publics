"""Sums, masking, correct-share identity and trace counts for prototype judgment charts."""
import json
import pandas as pd
from data import estimate
import judgments
import judgments_data as jd
import judgment_views as jv

CODES = [(4, 'Inexacte'), (3, 'Plutôt inexacte'), (2, 'Plutôt exacte'), (1, 'Exacte')]


def rows(item, claim, n, shares):
    built = []
    for code, label in CODES:
        percent = None if shares is None else shares[code]
        built.append(dict(
            item=item, claim=claim, response=label, code=code, n=n,
            weight_base=float(n), weight_numerator=0.0, percent=percent, suppressed=n < 50,
        ))
    return built


def table_of(specs):
    built = []
    for spec in specs:
        built.extend(rows(spec['item'], spec['claim'], spec['n'], spec['shares']))
    return pd.DataFrame(built)


def estimate_table(frame, items):
    built = []
    for i in items:
        for code, label in CODES:
            built.append(dict(item=i, claim=jd.SHORT_ITEMS[i - 1], response=label, code=code,
                              **estimate(frame, f'CRED_{i}', [code])))
    return pd.DataFrame(built)


def texts(fig):
    found = []
    for trace in fig.data:
        raw = trace.text
        if raw is None:
            continue
        if isinstance(raw, str):
            found.append(raw)
        else:
            found.extend(t for t in raw if isinstance(t, str) and t)
    return found


def paired(trace):
    return dict(zip(list(trace.y), list(trace.x)))


def assert_masked_figure(fig):
    assert any('base insuffisante' in t for t in texts(fig))
    for trace in fig.data:
        if trace.text and any(isinstance(t, str) and 'base insuffisante' in t for t in
                              (trace.text if not isinstance(trace.text, str) else [trace.text])):
            continue
        assert all(pd.isna(v) for v in list(trace.x)), (trace.name, list(trace.x))


def manual_correct(table, item):
    sub = table[table.item == item]
    codes = [3, 4] if item <= 7 else [1, 2]
    return float(sub[sub.code.isin(codes)].percent.sum())


def main():
    guide = jv.reading(jv.DIVERGING)
    assert guide.startswith('**Comment lire ce graphique.**')
    assert 'À gauche : jugée inexacte' in guide
    assert 'À droite : jugée exacte' in guide
    assert 'La couleur représente le jugement, pas la vérité du post' in guide
    assert 'pas un pourcentage négatif' in guide
    assert 'base insuffisante' in guide and 'règle du projet' in guide
    assert 'ordre fixe' in jv.reading(jv.STACKED) and f'{jv.LABEL_MIN} %' in jv.reading(jv.STACKED)
    assert 'codes 3–4' in jv.reading(jv.ACCURACY) and 'codes 1–2' in jv.reading(jv.ACCURACY)
    assert 'bloc 3' in jv.reading(jv.ACCURACY)
    assert 'codes 1 et 2' in jv.reading(jv.ACCEPTED) and 'bloc 1' in jv.reading(jv.ACCEPTED)
    assert 'sélecteur' not in jv.reading(jv.ACCEPTED)
    assert jv.statement_ids(jv.ACCEPTED, 'Fausses') == list(range(1, 11))
    assert jv.statement_ids(jv.ACCEPTED, 'Vraies') == list(range(1, 11))
    assert jv.statement_ids(jv.DIVERGING, 'Fausses') == list(range(1, 8))
    assert jv.statement_ids(jv.STACKED, 'Vraies') == list(range(8, 11))
    assert jv.statement_ids(jv.ACCURACY, 'Vraies') == list(range(8, 11))
    for view in jv.OPTIONS:
        assert 'Comment lire ce graphique' in jv.reading(view)
    try:
        jv.figure(pd.DataFrame(), 'nope')
        raise AssertionError('unknown view should fail')
    except ValueError:
        pass

    shares_false = {1: 10.0, 2: 15.0, 3: 25.0, 4: 50.0}
    shares_true = {1: 40.0, 2: 30.0, 3: 20.0, 4: 10.0}
    shown = table_of([
        dict(item=7, claim='Sept', n=100, shares=shares_false),
        dict(item=8, claim='Huit', n=100, shares=shares_true),
    ])
    before = shown.copy()
    sums = jv.response_sums(shown).set_index('item')
    assert abs(sums.loc[7, 'total'] - 100) < 1e-8 and abs(sums.loc[8, 'total'] - 100) < 1e-8
    assert not sums.masked.any()
    correct = jv.correct_shares(shown).set_index('item')
    assert abs(correct.loc[7, 'correct'] - manual_correct(shown, 7)) < 1e-8
    assert abs(correct.loc[8, 'correct'] - manual_correct(shown, 8)) < 1e-8
    assert abs(correct.loc[7, 'correct'] - 75) < 1e-8
    assert abs(correct.loc[8, 'correct'] - 70) < 1e-8
    assert abs(correct.loc[7, 'correct'] + correct.loc[7, 'incorrect'] - 100) < 1e-8
    assert abs(correct.loc[8, 'correct'] + correct.loc[8, 'incorrect'] - 100) < 1e-8
    assert correct.loc[7, 'status'] == 'FAUSSE' and correct.loc[8, 'status'] == 'VRAIE'
    assert 'FAUSSE' in correct.loc[7, 'y'] and 'VRAIE' in correct.loc[8, 'y']
    accepted = jv.accepted_shares(shown).set_index('item')
    assert abs(accepted.loc[7, 'accepted'] - 25) < 1e-8
    assert abs(accepted.loc[8, 'accepted'] - 70) < 1e-8

    counts = {
        jv.DIVERGING: 4, jv.STACKED: 4, jv.ACCURACY: 2, jv.ACCEPTED: 2,
    }
    figures = {view: jv.figure(shown, view) for view in jv.OPTIONS}
    pd.testing.assert_frame_equal(shown, before)
    for view, expected in counts.items():
        assert len(figures[view].data) == expected, (view, len(figures[view].data))
    assert [t.name for t in figures[jv.DIVERGING].data] == [
        'Plutôt inexacte', 'Inexacte', 'Plutôt exacte', 'Exacte']
    assert [t.name for t in figures[jv.STACKED].data] == [
        'Inexacte', 'Plutôt inexacte', 'Plutôt exacte', 'Exacte']
    assert list(figures[jv.DIVERGING].layout.xaxis.ticktext) == ['100 %', '50 %', '0', '50 %', '100 %']
    assert list(figures[jv.DIVERGING].layout.xaxis.range) == [-100, 100]
    assert figures[jv.DIVERGING].layout.barmode == 'relative'
    by_name = {t.name: t for t in figures[jv.DIVERGING].data}
    assert by_name['Inexacte'].x[0] < 0 and by_name['Exacte'].x[0] > 0
    assert abs(by_name['Inexacte'].x[0] + by_name['Inexacte'].customdata[0][0]) < 1e-8
    assert abs(by_name['Exacte'].x[0] - by_name['Exacte'].customdata[0][0]) < 1e-8
    assert abs(sum(t.customdata[0][0] for t in figures[jv.DIVERGING].data) - 100) < 1e-8
    assert abs(sum(t.x[0] for t in figures[jv.STACKED].data) - 100) < 1e-8
    assert figures[jv.STACKED].data[0].marker.color == '#A96348'
    assert figures[jv.STACKED].layout.barmode == 'overlay'
    assert figures[jv.STACKED].layout.legend.traceorder == 'normal'
    assert all(t.textangle == 0 for t in figures[jv.STACKED].data if t.type == 'bar')
    assert figures[jv.STACKED].layout.uniformtext.mode == 'hide'
    inexacte = next(t for t in figures[jv.STACKED].data if t.name == 'Inexacte')
    exacte = next(t for t in figures[jv.STACKED].data if t.name == 'Exacte')
    assert abs(inexacte.base[0] - 0) < 1e-8 and abs(inexacte.x[0] - 50) < 1e-8
    assert abs(exacte.base[0] + exacte.x[0] - 100) < 1e-8
    for view in (jv.STACKED, jv.ACCURACY):
        axis = figures[view].layout.xaxis
        assert list(axis.tickvals) == [0, 25, 50, 75, 100]
        assert list(axis.ticktext)[-1] == '100 %'
    for axis_name in ('xaxis', 'xaxis2'):
        axis = figures[jv.ACCEPTED].layout[axis_name]
        assert list(axis.tickvals) == [0, 25, 50, 75, 100]
        assert list(axis.ticktext)[-1] == '100 %'
    assert list(figures[jv.DIVERGING].layout.xaxis.ticktext) == ['100 %', '50 %', '0', '50 %', '100 %']
    assert [t.name for t in figures[jv.ACCURACY].data] == ['Correct', 'Incorrect']
    assert abs(figures[jv.ACCURACY].data[0].x[0] - 75) < 1e-8
    assert abs(figures[jv.ACCURACY].data[0].x[1] - 70) < 1e-8
    assert 'FAUSSE' in figures[jv.ACCURACY].data[0].y[0]
    assert 'VRAIE' in figures[jv.ACCURACY].data[0].y[1]
    titles = [a.text for a in figures[jv.ACCEPTED].layout.annotations]
    assert titles == ['Publications fausses', 'Publications vraies']
    assert list(figures[jv.ACCEPTED].data[0].y) == ['Sept']
    assert abs(figures[jv.ACCEPTED].data[0].x[0] - 25) < 1e-8
    assert list(figures[jv.ACCEPTED].data[1].y) == ['Huit']
    assert abs(figures[jv.ACCEPTED].data[1].x[0] - 70) < 1e-8
    assert not any('base insuffisante' in t for t in texts(figures[jv.DIVERGING]))

    labelled = table_of([
        dict(item=1, claim='Bas', n=80, shares={1: 20.0, 2: 30.0, 3: 42.1, 4: 7.9}),
        dict(item=2, claim='Haut', n=80, shares={1: 20.0, 2: 30.0, 3: 42.0, 4: 8.0}),
    ])
    stacked = jv.figure(labelled, jv.STACKED)
    inexacte = stacked.data[0]
    assert inexacte.name == 'Inexacte'
    assert abs(paired(inexacte)['Bas'] - 7.9) < 1e-8
    assert list(inexacte.text) == ['', '8 %']
    assert '42 %' in list(stacked.data[1].text)
    assert 'base insuffisante' not in ''.join(texts(stacked))

    zero = table_of([dict(item=3, claim='Zero', n=80, shares={1: 0.0, 2: 40.0, 3: 40.0, 4: 20.0})])
    zero_fig = jv.figure(zero, jv.DIVERGING)
    exacte = next(t for t in zero_fig.data if t.name == 'Exacte')
    assert list(exacte.x) == [0] or list(exacte.x) == [0.0]
    assert not any('base insuffisante' in t for t in texts(zero_fig))
    assert abs(jv.response_sums(zero).total.iloc[0] - 100) < 1e-8

    at_50 = table_of([dict(item=4, claim='Seuil', n=50, shares={1: 25.0, 2: 25.0, 3: 25.0, 4: 25.0})])
    under = table_of([dict(item=4, claim='Seuil', n=49, shares={1: 25.0, 2: 25.0, 3: 25.0, 4: 25.0})])
    assert not jv.response_sums(at_50).masked.any()
    assert abs(jv.response_sums(at_50).total.iloc[0] - 100) < 1e-8
    assert jv.response_sums(under).masked.all()
    assert pd.isna(jv.response_sums(under).total.iloc[0])
    assert pd.isna(jv.correct_shares(under).correct.iloc[0])
    assert len(jv.figure(at_50, jv.DIVERGING).data) == 4

    masked_counts = {jv.DIVERGING: 5, jv.STACKED: 5, jv.ACCURACY: 3, jv.ACCEPTED: 4}
    hidden = table_of([
        dict(item=i, claim=f'P{i}', n=12, shares=None) for i in range(1, 11)
    ])
    for view, expected in masked_counts.items():
        fig = jv.figure(hidden, view)
        assert len(fig.data) == expected, (view, len(fig.data), [t.type for t in fig.data])
        assert_masked_figure(fig)
    assert [t.mode for t in jv.figure(hidden, jv.ACCEPTED).data] == ['markers', 'text', 'markers', 'text']

    mixed = table_of([
        dict(item=1, claim='Visible', n=100, shares={1: 10.0, 2: 20.0, 3: 30.0, 4: 40.0}),
        dict(item=2, claim='Masque', n=10, shares=None),
    ])
    mixed_fig = jv.figure(mixed, jv.STACKED)
    assert len(mixed_fig.data) == 5
    assert paired(mixed_fig.data[0])['Visible'] == 40
    assert pd.isna(paired(mixed_fig.data[0])['Masque'])
    assert any('base insuffisante' in t and 'n=10' in t for t in texts(mixed_fig))
    mixed_sums = jv.response_sums(mixed).set_index('item')
    assert abs(mixed_sums.loc[1, 'total'] - 100) < 1e-8 and pd.isna(mixed_sums.loc[2, 'total'])
    mixed_correct = jv.correct_shares(mixed).set_index('item')
    assert abs(mixed_correct.loc[1, 'correct'] - 70) < 1e-8
    assert pd.isna(mixed_correct.loc[2, 'correct'])

    snapshot = jd.load_snapshot()
    frame = pd.DataFrame(snapshot['records'])
    shown_ids = jv.statement_ids(jv.ACCEPTED, 'Vraies')
    exported = judgments.publication_table(frame, shown_ids).assign(view='Jugements par publication')
    assert list(exported.item.drop_duplicates()) == list(range(1, 11))
    assert len(exported) == 40 and set(exported.code) == {1, 2, 3, 4}
    for kind, ids in [('Fausses', range(1, 8)), ('Vraies', range(8, 11))]:
        for view in (jv.DIVERGING, jv.STACKED, jv.ACCURACY):
            block = judgments.publication_table(frame, jv.statement_ids(view, kind))
            assert list(block.item.drop_duplicates()) == list(ids)
    real = estimate_table(frame, range(1, 11))
    real_sums = jv.response_sums(real)
    assert len(real_sums) == 10 and (real_sums.total - 100).abs().max() < 1e-8
    real_correct = jv.correct_shares(real)
    for item, row in real_correct.set_index('item').iterrows():
        assert abs(row.correct - manual_correct(real, item)) < 1e-8
        assert abs(row.correct + row.incorrect - 100) < 1e-8
        assert (row.status == 'FAUSSE') == (item <= 7)
    for view, expected in counts.items():
        assert len(jv.figure(real, view).data) == expected
    small = estimate_table(frame.iloc[:12], range(1, 11))
    assert jv.response_sums(small).masked.all()
    assert jv.correct_shares(small).correct.isna().all()
    small_fig = jv.figure(small, jv.DIVERGING)
    assert len(small_fig.data) == 5
    assert_masked_figure(small_fig)

    result = {
        'status': 'passed',
        'views': list(jv.OPTIONS),
        'unmasked_traces': counts,
        'masked_traces': masked_counts,
        'checks': [
            'Four response shares sum to 100 when n >= 50, including n = 50',
            'n < 50 and missing percents become NaN, not 0, with a base insuffisante label',
            'Correct share equals the sum of codes 3–4 (false) or 1–2 (true), on synthetic and all 10 posts',
            'Trace counts for diverging, stacked, accuracy and accepted-share views',
        ],
    }
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
