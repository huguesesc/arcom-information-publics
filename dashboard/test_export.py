"""XLSX prototype: same figures as the CSV, empty masked rates, AppTest on four panels."""
import io
import json
from io import BytesIO

import pandas as pd
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

import data
from export_xlsx import LAYOUTS, NOTE, XLSX_LABEL, build_workbook


def _meta(**extra):
    base = dict(
        panel_title='Canaux et plateformes',
        filters={'Âge': '15–24 ans', 'Genre': 'Tous'},
        sources=[('ARCOM — baromètre', data.SOURCE_URL)],
        fieldwork='16 juin–23 juillet 2025 (édition 2026)',
        weighting='POIDS',
        prepared_utc='2026-12-05T09:00:00+00:00',
        caveats=['Comparaison indicative : enquêtes indépendantes.'],
    )
    base.update(extra)
    return base


def _blank(value):
    return value is None or (not isinstance(value, str) and pd.isna(value))


def _sheet(wb, title):
    rows = list(wb[title].iter_rows(values_only=True))
    return pd.DataFrame(rows[1:], columns=list(rows[0]))


def _text(ws):
    return '\n'.join('' if value is None else str(value)
                     for row in ws.iter_rows(values_only=True) for value in row)


def _assert_percents_match_csv(exports, blob):
    csv_df = pd.read_csv(io.StringIO(pd.concat(exports, ignore_index=True).to_csv(index=False)))
    wb = load_workbook(BytesIO(blob))
    assert wb.sheetnames[0] == 'Lisez-moi'
    assert all(len(name) <= 31 and not any(ch in name for ch in ':\\/?*[]') for name in wb.sheetnames)
    percent_cols = [col for col in csv_df.columns if 'percent' in str(col).lower()]
    if 'view' in csv_df.columns:
        groups = list(csv_df.groupby('view', sort=False))
    elif 'indicator' in csv_df.columns:
        groups = list(csv_df.groupby('indicator', sort=False))
    else:
        groups = [('Résultats', csv_df)]
    for view, sub in groups:
        title = view if view in wb.sheetnames else 'Résultats'
        got = _sheet(wb, title)
        assert len(got) == len(sub)
        for col in percent_cols:
            for csv_value, xlsx_value in zip(sub[col].tolist(), got[col].tolist()):
                if _blank(csv_value):
                    assert _blank(xlsx_value)
                else:
                    assert isinstance(xlsx_value, (int, float)) and not isinstance(xlsx_value, bool)
                    assert abs(float(csv_value) - float(xlsx_value)) < 1e-6
        ws = wb[title]
        header = [cell.value for cell in ws[1]]
        for col_idx, name in enumerate(header):
            if name == 'n' or str(name).startswith('n_') or str(name).startswith('n '):
                for cell in ws.iter_rows(min_row=2, min_col=col_idx + 1, max_col=col_idx + 1):
                    if cell[0].value is not None:
                        assert type(cell[0].value) is int


def _synthetic():
    exports = [pd.DataFrame([
        {'view': 'Canaux', 'channel': 'Télévision', 'percent': 42.5741, 'n': 419, 'suppressed': False},
        {'view': 'Canaux', 'channel': 'Presse', 'percent': None, 'n': 49, 'suppressed': True},
        {'view': 'Canaux', 'channel': 'Radio / podcasts', 'percent': None, 'n': 12, 'suppressed': True},
        {'view': 'Canaux', 'channel': 'Au seuil', 'percent': 10.0, 'n': 50, 'suppressed': False},
    ])]
    blob = build_workbook(exports, **_meta())
    wb = load_workbook(BytesIO(blob))
    assert wb.sheetnames == ['Lisez-moi', 'Canaux']
    readme = _text(wb['Lisez-moi'])
    assert '15–24 ans' in readme and 'Genre' in readme
    assert 'règle du projet, pas une règle ARCOM' in readme
    assert 'Europe/Paris' in readme
    assert 'pas cet export filtré' in readme
    assert 'POIDS' in readme
    assert any(cell.hyperlink is not None and 'data.gouv.fr' in (cell.hyperlink.target or '')
               for row in wb['Lisez-moi'].iter_rows() for cell in row)
    ws = wb['Canaux']
    assert ws.freeze_panes == 'A2'
    assert ws.cell(1, 1).font.bold
    assert ws.column_dimensions['A'].width
    headers = [cell.value for cell in ws[1]]
    assert NOTE in headers
    percent_col = headers.index('percent') + 1
    note_col = headers.index(NOTE) + 1
    n_col = headers.index('n') + 1
    # Row 2 is the unmasked 42.5741 rate: stored number, displayed with one decimal.
    shown = ws.cell(2, percent_col)
    assert shown.number_format == '0.0'
    assert isinstance(shown.value, float) and abs(shown.value - 42.5741) < 1e-9
    assert ws.cell(2, note_col).value is None
    assert ws.cell(2, n_col).value == 419 and ws.cell(2, n_col).number_format == '0'
    # n = 49 and n = 12 stay empty. n = 50 is kept. Never written as 0.
    for row, expected_n in ((3, 49), (4, 12)):
        assert ws.cell(row, percent_col).value is None
        assert ws.cell(row, note_col).value == NOTE
        assert ws.cell(row, n_col).value == expected_n
    kept = ws.cell(5, percent_col)
    assert kept.value == 10 and kept.number_format == '0.0'
    assert ws.cell(5, note_col).value is None
    assert ws.cell(5, n_col).value == 50
    _assert_percents_match_csv(exports, blob)
    single = build_workbook(exports, layout='une_seule_feuille', **_meta())
    single_wb = load_workbook(BytesIO(single))
    assert single_wb.sheetnames == ['Lisez-moi', 'Résultats']
    _assert_percents_match_csv(exports, single)
    try:
        build_workbook(exports, layout='pdf', **_meta())
    except ValueError:
        pass
    else:
        raise AssertionError('Unknown layout was accepted')


def _partial_mask_and_sheet_names():
    compare = pd.DataFrame([{
        'view': 'Comparaison indicative',
        'channel': 'Télévision',
        'percent_2023': None, 'n_2023': 12, 'suppressed_2023': True,
        'percent_2025': 63.2467, 'n_2025': 3377, 'suppressed_2025': False,
    }])
    blob = build_workbook([compare], **_meta())
    wb = load_workbook(BytesIO(blob))
    table = _sheet(wb, 'Comparaison indicative')
    assert _blank(table.percent_2023.iloc[0])
    assert abs(float(table.percent_2025.iloc[0]) - 63.2467) < 1e-9
    assert table.n_2023.iloc[0] == 12 and table.n_2025.iloc[0] == 3377
    assert table[NOTE].iloc[0] == NOTE
    _assert_percents_match_csv([compare], blob)
    long = 'A' * 40
    dirty = pd.DataFrame([
        {'view': long + '/?', 'percent': 1.5, 'n': 80, 'suppressed': False},
    ])
    other = pd.DataFrame([
        {'view': long, 'percent': 2.5, 'n': 81, 'suppressed': False},
    ])
    named = build_workbook([dirty, other], **_meta())
    book = load_workbook(BytesIO(named))
    data_sheets = book.sheetnames[1:]
    assert len(data_sheets) == 2
    assert len({name.lower() for name in data_sheets}) == 2
    found = sorted(float(book[name].cell(2, 2).value) for name in data_sheets)
    # Column order is view, percent, so percent is column 2.
    assert found == [1.5, 2.5]


def _real_filters_match_csv():
    snapshot = data.load_snapshot()
    frames = {year: pd.DataFrame(rows) for year, rows in snapshot['waves'].items()}
    selected = data.filter_rows(frames['2025'], age='15–24 ans')
    exports = [data.channel_table(selected).assign(view='Canaux', wave='2025')]
    masked = data.channel_table(frames['2025'].iloc[:12]).assign(view='Petit effectif', wave='2025')
    assert masked.suppressed.all() and masked.percent.isna().all()
    exports.append(masked)
    blob = build_workbook(exports, **_meta(prepared_utc=snapshot['prepared_utc']))
    _assert_percents_match_csv(exports, blob)
    wb = load_workbook(BytesIO(blob))
    small = _sheet(wb, 'Petit effectif')
    assert small.percent.isna().all() or small.percent.map(lambda value: value is None).all()
    assert (small[NOTE] == NOTE).all()
    # Same construction as the panel-1 comparison CSV, one active age filter.
    left = data.channel_table(data.filter_rows(frames['2023'], age='15–24 ans'))
    right = data.channel_table(selected)
    compare = left.merge(right, on='channel', suffixes=('_2023', '_2025'))
    compare = compare[compare.channel.isin(data.HISTORY_CHANNELS)].copy()
    compare['Écart 2025−2023 (points)'] = compare.percent_2025 - compare.percent_2023
    tagged = compare.assign(view='Comparaison indicative')
    compared = build_workbook([tagged], **_meta(
        weighting='POIDS03 (édition 2024, terrain 2023) ; POIDS (édition 2026, terrain 2025).'))
    _assert_percents_match_csv([tagged], compared)
    # The CSV the button still builds has no view column; the rates are the same cells.
    csv_plain = pd.read_csv(io.StringIO(compare.to_csv(index=False)))
    got = _sheet(load_workbook(BytesIO(compared)), 'Comparaison indicative')
    for col in ('percent_2023', 'percent_2025'):
        for csv_value, xlsx_value in zip(csv_plain[col], got[col]):
            if _blank(csv_value):
                assert _blank(xlsx_value)
            else:
                assert isinstance(xlsx_value, (int, float)) and not isinstance(xlsx_value, bool)
                assert abs(float(csv_value) - float(xlsx_value)) < 1e-6


def _panels():
    app = AppTest.from_file(str(data.HERE / 'app.py'), default_timeout=60).run()
    assert not app.exception, str(app.exception)
    expected = {
        '1 · Canaux et plateformes': ('Télécharger les résultats filtrés · 2025', 2),
        '2 · Formats': ('Télécharger les résultats filtrés · Formats', 1),
        '3 · Jugements': ('Télécharger les résultats filtrés · Jugements', 1),
        '4 · Vérification et partage': ('Télécharger les résultats filtrés', 1),
    }
    for page, (csv_label, xlsx_count) in expected.items():
        app.radio[0].set_value(page).run()
        assert not app.exception, (page, str(app.exception))
        labels = [button.label for button in app.download_button]
        assert csv_label in labels, (page, labels)
        assert labels.count(XLSX_LABEL) == xlsx_count, (page, labels)
        assert any('Prototype' in caption.value for caption in app.caption), page
    app.radio[0].set_value('1 · Canaux et plateformes').run()
    app.radio(key='p1_layout').set_value(LAYOUTS['une_seule_feuille']).run()
    assert not app.exception, str(app.exception)
    app.selectbox(key='age').select(data.AGES[0]).run()
    assert not app.exception, str(app.exception)
    assert any(button.label == XLSX_LABEL for button in app.download_button)
    app.radio[0].set_value('2 · Formats').run()
    app.toggle(key='format_age_comparison').set_value(True).run()
    assert not app.exception, str(app.exception)
    app.radio[0].set_value('3 · Jugements').run()
    app.selectbox(key='j_compare').select('Âge').run()
    app.radio(key='j_items_kind').set_value('Vraies').run()
    assert not app.exception, str(app.exception)
    app.radio[0].set_value('4 · Vérification et partage').run()
    app.selectbox(key='b_age').select(data.AGES[0]).run()
    assert not app.exception, str(app.exception)
    assert any(button.label == XLSX_LABEL for button in app.download_button)


def main():
    _synthetic()
    _partial_mask_and_sheet_names()
    _real_filters_match_csv()
    _panels()
    report = {
        'status': 'passed',
        'checks': [
            'Workbook opens; Lisez-moi has filters, Europe/Paris, n<50 project rule, raw-data line',
            'Percent cells are numbers equal to the CSV; masked cells empty; n is int',
            'n=50 kept, n<50 noted, sheet names <= 31',
            'AppTest: four panels, both layouts, age filter, CSV buttons kept',
        ],
    }
    (data.HERE / 'test_export_results.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
