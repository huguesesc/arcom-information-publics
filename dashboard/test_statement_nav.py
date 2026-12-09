"""Coverage, selection and chart values for the ten-statement prototypes."""
import base64
import csv
import io
import json
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from data import HERE, estimate
import judgments_data as jd
import statement_nav as sn


def _as_list(value):
    """Plotly's JSON spec stores arrays as base64 bdata."""
    if isinstance(value, dict) and 'bdata' in value:
        arr = np.frombuffer(base64.b64decode(value['bdata']), dtype=value.get('dtype', 'f8'))
        shape = value.get('shape')
        if shape:
            arr = arr.reshape(tuple(int(part) for part in str(shape).split(',')))
        return arr.tolist()
    return value


def _close(left, right):
    assert len(list(left)) == len(list(right))
    for a, b in zip(left, right):
        a_missing = a is None or (isinstance(a, float) and pd.isna(a))
        b_missing = b is None or (isinstance(b, float) and pd.isna(b))
        if a_missing or b_missing:
            assert a_missing and b_missing
        else:
            assert abs(float(a) - float(b)) < 1e-8


def _dictionary_labels():
    labels = {}
    with jd.LABELS.open(encoding='utf-8-sig') as handle:
        for row in csv.DictReader(handle):
            if (row['source_file'] == jd.DICTIONARY.name
                    and row['variable_or_label_set'] == 'C_DDATE'
                    and row['kind'] == 'LABEL' and row['code'].isdigit()
                    and 1 <= int(row['code']) <= 10):
                labels[int(row['code'])] = row['text']
    assert len(labels) == 10
    return labels


def _historical_rows(frame, items):
    rows = []
    for item in items:
        for code, label in [(4, 'Inexacte'), (3, 'Plutôt inexacte'),
                            (2, 'Plutôt exacte'), (1, 'Exacte')]:
            rows.append(dict(
                item=item, claim=jd.SHORT_ITEMS[item - 1], response=label, code=code,
                **estimate(frame, f'CRED_{item}', [code])))
    return pd.DataFrame(rows)


def _point(item, code=4, curve=0, point_number=0):
    return {
        'curve_number': curve,
        'point_number': point_number,
        'id': f'CRED_{item}_{code}',
        'customdata': [12.5, 2001, item],
    }


def _logic():
    assert sn.ALL_ITEMS == tuple(range(1, 11))
    assert sn.items_for_kind('Fausses') == sn.FALSE_ITEMS
    assert sn.items_for_kind('Vraies') == sn.TRUE_ITEMS
    assert sn.NAV_OPTIONS[0] == 'Actuel'
    assert sn.COVERAGE_LINE == (
        '10 publications testées : 7 fausses (CRED_1–7) et 3 vraies '
        '(CRED_8–10) ; toutes affichées'
    )
    assert sn.PROTOTYPE_NOTE == 'Prototype — choix d\'équipe en attente'
    assert len(jd.SHORT_ITEMS) == 10
    labels = _dictionary_labels()
    keyed = {str(i): text for i, text in labels.items()}
    for item in sn.ALL_ITEMS:
        kind = 'Fausses' if item <= 7 else 'Vraies'
        assert item in sn.items_for_kind(kind)
        assert sn.resolve_selection(kind, item) == item
        assert sn.status_for(item) == ('FAUSSE' if item <= 7 else 'VRAIE')
        assert sn.wording_for(item, keyed) == labels[item]
        assert labels[item].strip()
        line = sn.status_line(item)
        assert line.startswith('Statut dans l’étude : ')
        assert sn.status_for(item) in line
        chosen, memory = sn.apply_click(kind, 1, [_point(item)], None, sn.items_for_kind(kind))
        assert chosen == item and memory is not None
    grouped = sn.grouped_labels(sn.ALL_ITEMS)
    assert len(grouped) == 10
    assert grouped == [sn.axis_label(i, True) for i in sn.ALL_ITEMS]
    assert all(label.startswith('Fausses (7) · ') for label in grouped[:7])
    assert all(label.startswith('Vraies (3) · ') for label in grouped[7:])
    assert [label.split(' · ', 1)[1] for label in grouped] == list(jd.SHORT_ITEMS)
    # Kind switch drops a statement that is not in the new set.
    assert sn.resolve_selection('Vraies', 3) == 8
    assert sn.resolve_selection('Fausses', 10) == 1
    assert sn.resolve_selection('Fausses', 4) == 4
    assert sn.resolve_selection('Vraies', 9) == 9
    assert sn.resolve_selection('Fausses', None) == 1
    assert sn.resolve_selection('Vraies', '8') == 8
    assert sn.resolve_selection('Vraies', 'nope') == 8
    # Stale click from the other set does not select that statement.
    chosen, memory = sn.apply_click('Vraies', 3, [_point(3)], None, sn.TRUE_ITEMS)
    assert chosen == 8 and memory is None
    # A new click wins; the same identity does not overwrite the list.
    first, ident = sn.apply_click('Fausses', 1, [_point(5)], None, sn.FALSE_ITEMS)
    assert first == 5
    kept, ident2 = sn.apply_click('Fausses', 2, [_point(5)], ident, sn.FALSE_ITEMS)
    assert kept == 2 and ident2 == ident
    moved, ident3 = sn.apply_click('Fausses', 2, [_point(6, point_number=5)], ident, sn.FALSE_ITEMS)
    assert moved == 6 and ident3 != ident
    # Empty selection forgets the click so the same bar can be chosen again.
    kept, cleared = sn.apply_click('Fausses', 2, [], ident3, sn.FALSE_ITEMS)
    assert kept == 2 and cleared is None
    again, _ident = sn.apply_click('Fausses', 2, [_point(6, point_number=5)], cleared, sn.FALSE_ITEMS)
    assert again == 6
    # n sitting in customdata must not be read as a statement id.
    assert sn.item_from_point({'point_number': 0, 'customdata': [12.5, 8]}, sn.FALSE_ITEMS) is None
    assert sn.item_from_point({'id': 'CRED_11_1', 'customdata': [1, 2, 11]}, sn.ALL_ITEMS) is None
    assert sn.points_from_state(None) == []
    assert sn.points_from_state({'selection': {'points': [_point(2)]}})[0]['id'] == 'CRED_2_4'
    outside_nav, memory = sn.prepare_selection('Actuel', 'Vraies', sn.TRUE_ITEMS, 2, [_point(2)], ('old',))
    assert outside_nav == 8 and memory is None
    # All ten stay reachable together: a false id is not stale on that chart.
    kept_all = sn.resolve_selection('Vraies', 4, sn.ALL_ITEMS)
    assert kept_all == 4
    try:
        sn.items_for_kind('Autre')
    except ValueError:
        pass
    else:
        raise AssertionError('unknown kind was accepted')
    try:
        sn.status_for(11)
    except ValueError:
        pass
    else:
        raise AssertionError('item 11 was accepted')


def _numbers(frame):
    for items in (sn.FALSE_ITEMS, sn.TRUE_ITEMS, sn.ALL_ITEMS):
        built = sn.publication_table(frame, items)
        historical = _historical_rows(frame, items)
        pd.testing.assert_frame_equal(built[list(historical.columns)], historical)
        assert list(built.columns)[:9] == [
            'item', 'claim', 'response', 'code', 'n', 'weight_base',
            'weight_numerator', 'percent', 'suppressed']
        assert {'unit', 'question_code', 'question_label', 'survey', 'fieldwork',
                'eligible_base', 'weighting'} <= set(built.columns)
        assert list(built.item.unique()) == list(items)
        assert list(built.loc[built.item == items[0], 'response']) == [
            'Inexacte', 'Plutôt inexacte', 'Plutôt exacte', 'Exacte']
        for item in items:
            for code in (1, 2, 3, 4):
                row = built[(built.item == item) & (built.code == code)].iloc[0]
                direct = estimate(frame, f'CRED_{item}', [code])
                assert row.n == direct['n']
                assert row.suppressed == direct['suppressed']
                assert row.weight_base == direct['weight_base']
                if direct['percent'] is None:
                    assert pd.isna(row.percent)
                else:
                    assert abs(row.percent - direct['percent']) < 1e-12
    both = pd.concat([
        sn.publication_table(frame, sn.FALSE_ITEMS),
        sn.publication_table(frame, sn.TRUE_ITEMS),
    ], ignore_index=True)
    pd.testing.assert_frame_equal(sn.publication_table(frame, sn.ALL_ITEMS), both)
    table = sn.publication_table(frame, sn.FALSE_ITEMS)
    plain = sn.diverging_figure(table)
    highlighted = sn.diverging_figure(table, selected=4)
    assert len(plain.data) == 4
    for trace, (code, label, color) in zip(plain.data, sn.TRACE_CODES):
        assert trace.name == label
        assert trace.hovertemplate == sn.HOVER
        sub = table[table.code == code]
        signed = sub.percent * (-1 if code >= 3 else 1)
        _close(trace.x, signed)
        assert list(trace.y) == list(sub.claim)
        assert trace.marker.color == color
        assert trace.marker.opacity is None or trace.marker.opacity == 1
        custom = trace.customdata
        assert len(custom[0]) == 9
    for plain_trace, high_trace in zip(plain.data, highlighted.data):
        _close(plain_trace.x, high_trace.x)
        assert list(plain_trace.y) == list(high_trace.y)
        opacities = list(high_trace.marker.opacity)
        assert opacities[3] == 1
        assert all(value == sn.DIM_OPACITY for i, value in enumerate(opacities) if i != 3)
        widths = list(high_trace.marker.line.width)
        assert widths[3] == sn.OUTLINE_WIDTH
        assert all(value == 0 for i, value in enumerate(widths) if i != 3)
    clickable = sn.diverging_figure(table, selected=2, point_ids=True)
    assert list(clickable.data[0].ids)[1] == 'CRED_2_3'
    assert clickable.data[0].customdata[1][-1] == 2
    grouped = sn.diverging_figure(sn.publication_table(frame, sn.ALL_ITEMS), selected=8, grouped=True)
    y = list(grouped.data[0].y)
    assert len(y) == 10
    assert y[0].startswith('Fausses (7)')
    assert y[7].startswith('Vraies (3)')
    assert list(grouped.data[0].marker.opacity)[7] == 1
    # Legend sits above the bars, with room for wrapped entries in the half column.
    assert grouped.layout.legend.orientation == 'h'
    assert grouped.layout.legend.yanchor == 'bottom'
    assert grouped.layout.legend.y >= 1
    assert grouped.layout.margin.t >= 100
    assert grouped.layout.height >= plain.layout.height + 100
    assert plain.layout.margin.t < 40
    small = sn.publication_table(frame.iloc[:12], (1,))
    assert small.percent.isna().all() and bool(small.suppressed.all())
    sn.diverging_figure(small, selected=1)
    exported = table.assign(view='Jugements par publication')
    assert len(exported) == 28
    assert list(exported.item.unique()) == list(sn.FALSE_ITEMS)


def _flatten(node):
    children = getattr(node, 'children', None)
    if isinstance(children, dict):
        out = []
        for idx in sorted(children):
            out.extend(_flatten(children[idx]))
        return out
    return [node]


def _find(nodes, pred):
    for i, node in enumerate(nodes):
        if pred(node):
            return i
    raise AssertionError('element not found')


def _chart_node(nodes):
    return _find(nodes, lambda n: getattr(n, 'type', None) == 'plotly_chart'
                 and getattr(n, 'key', None) in ('j_items', 'j_items_click'))


def _selected_item(app):
    value = app.selectbox(key='j_read_item').value
    if isinstance(value, int):
        return value
    return jd.SHORT_ITEMS.index(value) + 1


_CSV = {}


def _install_csv_capture():
    """AppTest drops the media runtime after each run; keep the judgments CSV bytes."""
    from streamlit.runtime.media_file_manager import MediaFileManager
    if getattr(MediaFileManager, '_sn_csv', False):
        return
    original = MediaFileManager.add

    def add(self, path_or_data, *args, **kwargs):
        if isinstance(path_or_data, (bytes, bytearray)) and b'Jugements par publication' in path_or_data:
            _CSV['bytes'] = bytes(path_or_data)
        return original(self, path_or_data, *args, **kwargs)

    MediaFileManager.add = add
    MediaFileManager._sn_csv = True


def _judgments_csv(app):
    buttons = [b for b in app.download_button if 'Jugements' in b.label]
    assert len(buttons) == 1, [b.label for b in app.download_button]
    assert buttons[0].label == 'Télécharger les résultats filtrés · Jugements'
    assert 'bytes' in _CSV, 'judgments CSV was not registered'
    return _CSV['bytes'].decode('utf-8-sig')


def _publication_rows(app, items):
    frame = pd.read_csv(io.StringIO(_judgments_csv(app)))
    pub = frame[frame.view == 'Jugements par publication'].reset_index(drop=True)
    assert [int(v) for v in pub['item']] == [item for item in items for _code in range(4)]
    return pub


def _assert_csv_matches(app, frame, items):
    pub = _publication_rows(app, items)
    expected = sn.publication_table(frame, items).reset_index(drop=True)
    assert len(pub) == len(expected)
    assert list(pub['claim']) == list(expected['claim'])
    assert list(pub['response']) == list(expected['response'])
    assert list(pub['code']) == list(expected['code'])
    _close(pub['percent'], expected['percent'])
    _close(pub['n'], expected['n'])
    _close(pub['weight_base'], expected['weight_base'])


def _assert_chart_matches(app, table, selected=None, grouped=False, point_ids=False):
    nodes = _flatten(app.main)
    node = nodes[_chart_node(nodes)]
    spec = json.loads(node.proto.spec)
    expected = sn.diverging_figure(table, selected=selected, grouped=grouped, point_ids=point_ids)
    assert [trace['name'] for trace in spec['data']] == [trace.name for trace in expected.data]
    item_order = list(dict.fromkeys(int(i) for i in table.item))
    for got, exp in zip(spec['data'], expected.data):
        _close(_as_list(got['x']), list(exp.x))
        assert got['y'] == list(exp.y)
        assert got['hovertemplate'] == sn.HOVER
        custom = _as_list(got['customdata'])
        marker = got.get('marker') or {}
        if selected is None:
            assert marker.get('opacity') in (None, 1, 1.0)
            assert len(custom[0]) == 9
        else:
            index = item_order.index(int(selected))
            opacities = _as_list(marker['opacity'])
            assert abs(opacities[index] - 1) < 1e-9
            assert all(abs(value - sn.DIM_OPACITY) < 1e-9 for i, value in enumerate(opacities) if i != index)
            assert len(custom[0]) == (10 if point_ids else 9)


def _assert_order(app, wording_above):
    nodes = _flatten(app.main)
    chart_i = _chart_node(nodes)
    box_i = _find(nodes, lambda n: getattr(n, 'label', None) == 'Lire une affirmation testée')
    wording_i = _find(nodes, lambda n: getattr(n, 'type', None) == 'markdown'
                      and 'Affirmation présentée' in (getattr(n, 'value', '') or ''))
    status_i = _find(nodes, lambda n: getattr(n, 'type', None) == 'caption'
                     and (getattr(n, 'value', '') or '').startswith('Statut dans l’étude'))
    if wording_above:
        assert box_i < wording_i < status_i < chart_i
    else:
        assert chart_i < box_i < wording_i < status_i


def _app(frame, labels):
    labels = {int(key): text for key, text in labels.items()}
    _install_csv_capture()
    app = AppTest.from_file(str(HERE / 'app.py'), default_timeout=30).run()
    app.radio[0].set_value('3 · Jugements').run()
    assert not app.exception, str(app.exception)
    nav = app.radio(key='j_statement_nav')
    assert list(nav.options) == list(sn.NAV_OPTIONS)
    assert nav.value == 'Actuel'
    assert any(c.value == sn.PROTOTYPE_NOTE for c in app.caption)
    assert not any(sn.COVERAGE_LINE in (c.value or '') for c in app.caption)
    _assert_order(app, wording_above=True)
    false_table = sn.publication_table(frame, sn.FALSE_ITEMS)
    _assert_chart_matches(app, false_table)
    _assert_csv_matches(app, frame, sn.FALSE_ITEMS)
    assert _selected_item(app) == 1
    assert any('Statut dans l’étude : FAUSSE' in c.value for c in app.caption)

    app.radio(key='j_statement_nav').set_value('Liste au-dessus').run()
    assert not app.exception, str(app.exception)
    assert any(c.value == sn.COVERAGE_LINE for c in app.caption)
    _assert_order(app, wording_above=True)
    _assert_chart_matches(app, false_table, selected=1)
    _assert_csv_matches(app, frame, sn.FALSE_ITEMS)
    app.selectbox(key='j_read_item').set_value(4).run()
    assert not app.exception, str(app.exception)
    assert _selected_item(app) == 4
    _assert_chart_matches(app, false_table, selected=4)
    assert labels[4] in ''.join(m.value for m in app.markdown)
    app.radio(key='j_items_kind').set_value('Vraies').run()
    assert not app.exception, str(app.exception)
    assert _selected_item(app) == 8
    assert any('Statut dans l’étude : VRAIE' in c.value for c in app.caption)
    assert labels[8] in ''.join(m.value for m in app.markdown)
    true_table = sn.publication_table(frame, sn.TRUE_ITEMS)
    _assert_chart_matches(app, true_table, selected=8)
    _assert_csv_matches(app, frame, sn.TRUE_ITEMS)
    app.radio(key='j_items_kind').set_value('Fausses').run()
    assert _selected_item(app) == 1
    assert not any('Statut dans l’étude : VRAIE' in c.value for c in app.caption)

    app.radio(key='j_statement_nav').set_value('Clic sur le graphique').run()
    assert not app.exception, str(app.exception)
    _assert_order(app, wording_above=True)
    nodes = _flatten(app.main)
    assert nodes[_chart_node(nodes)].key == 'j_items_click'
    assert any('cliquez une barre' in (c.value or '') for c in app.caption)
    _assert_chart_matches(app, false_table, selected=1, point_ids=True)
    _assert_csv_matches(app, frame, sn.FALSE_ITEMS)
    # Same click rules the chart callback would apply, against the live options.
    options = [jd.SHORT_ITEMS.index(label) + 1
               for label in app.selectbox(key='j_read_item').options]
    assert options == list(sn.FALSE_ITEMS)

    app.radio(key='j_statement_nav').set_value('Les dix ensemble').run()
    assert not app.exception, str(app.exception)
    try:
        app.radio(key='j_items_kind')
    except KeyError:
        pass
    else:
        raise AssertionError('Fausses/Vraies radio is still shown with all ten')
    assert not any('CSV suit encore' in (c.value or '') for c in app.caption)
    _assert_order(app, wording_above=True)
    all_table = sn.publication_table(frame, sn.ALL_ITEMS)
    _assert_chart_matches(app, all_table, selected=1, grouped=True)
    _assert_csv_matches(app, frame, sn.ALL_ITEMS)
    spec = json.loads(_flatten(app.main)[_chart_node(_flatten(app.main))].proto.spec)
    assert spec['layout']['legend']['orientation'] == 'h'
    assert spec['layout']['legend']['yanchor'] == 'bottom'
    assert spec['layout']['margin']['t'] >= 100
    app.selectbox(key='j_read_item').set_value(9).run()
    assert _selected_item(app) == 9
    assert labels[9] in ''.join(m.value for m in app.markdown)
    assert any('Statut dans l’étude : VRAIE' in c.value for c in app.caption)
    _assert_csv_matches(app, frame, sn.ALL_ITEMS)
    _assert_chart_matches(app, all_table, selected=9, grouped=True)

    app.radio(key='j_statement_nav').set_value('Actuel').run()
    assert not app.exception, str(app.exception)
    assert app.radio(key='j_items_kind').value == 'Fausses'
    assert not any(sn.COVERAGE_LINE in (c.value or '') for c in app.caption)
    _assert_order(app, wording_above=True)
    # Stored kind is still Fausses, so a true statement selected on the all-ten chart is dropped.
    assert _selected_item(app) == 1
    _assert_chart_matches(app, false_table)
    _assert_csv_matches(app, frame, sn.FALSE_ITEMS)


def main():
    _logic()
    snapshot = jd.load_snapshot()
    frame = pd.DataFrame(snapshot['records'])
    assert list(snapshot['labels']) == [str(i) for i in sn.ALL_ITEMS]
    _numbers(frame)
    _app(frame, snapshot['labels'])
    result = {
        'status': 'passed',
        'checks': [
            'All ten statements reachable, ordered, with dictionary wording and FAUSSE/VRAIE status',
            'Kind switch resets a stale selection; the same click does not overwrite the list',
            'Chart values match estimate(); n<50 stays missing',
            'AppTest: every option keeps the statement theme, wording and status above the chart; all-ten hides the kind radio and exports all ten rows',
        ],
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
