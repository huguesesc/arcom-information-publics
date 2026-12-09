"""AppTest checks against the bytes actually passed to CSV download buttons."""
import base64
from io import BytesIO
import json
from unittest.mock import patch
import numpy as np
import pandas as pd
import streamlit as st
from hover import COLUMNS


def array(value):
    if isinstance(value, dict) and 'bdata' in value:
        return np.frombuffer(base64.b64decode(value['bdata']), dtype=value['dtype'])
    return value


def check_hovers(app):
    downloads = []
    original = st.download_button

    def capture(label, data, *args, **kwargs):
        mime = args[1] if len(args) > 1 else kwargs.get('mime')
        if mime == 'text/csv':  # skip the XLSX export (checked in test_export.py)
            downloads.append(pd.read_csv(BytesIO(data)))
        return original(label, data, *args, **kwargs)

    with patch.object(st, 'download_button', side_effect=capture):
        app.run()
    assert not app.exception, str(app.exception)
    # Historical exports keep their original wide layout and suffixed columns.
    tables = []
    for table in downloads:
        # Check the actual downloaded columns, including both historical waves.
        for column in table:
            if any(column == c or column.startswith(c + '_') for c in COLUMNS[2:]):
                assert not table[column].dropna().astype(str).str.contains('<', regex=False).any(), column
        if 'percent' in table:
            tables.append(table)
        else:
            for year in ['2023', '2025']:
                tables.append(table.rename(columns={f'{c}_{year}': c for c in COLUMNS}))
    exported = pd.concat(tables, ignore_index=True)
    figures = app.get('plotly_chart')
    assert figures and downloads
    points = 0
    for element in figures:
        figure = json.loads(element.proto.spec)
        assert figure['layout']['hoverlabel']['align'] == 'left'
        for trace in figure['data']:
            if trace.get('hoverinfo') == 'skip':
                continue  # Decorative history connectors have no hover.
            hover = trace['hovertemplate']
            assert all(f'customdata[{i}]' in hover for i in range(len(COLUMNS)))
            assert '<b>%{customdata[0]:.1f} %{customdata[2]}</b>' in hover
            assert 'n valide non pondéré : %{customdata[1]}' in hover
            assert 'Question : %{customdata[3]}' in hover
            assert '%{customdata[4]}' in hover
            assert '%{customdata[5]}' in hover
            assert 'Terrain : %{customdata[6]}' in hover
            assert 'Base : %{customdata[7]}' in hover
            assert 'Pondération : %{customdata[8]}' in hover
            rows = trace['customdata']
            xs = array(trace['x'])
            assert len(rows) == len(xs)
            for row, x in zip(rows, xs):
                rate, n, unit, question, label, survey, fieldwork, base, weighting = row
                assert unit == '% pondéré' and question and label and survey and base
                assert fieldwork in ['22 novembre–20 décembre 2023',
                                    '16 juin–23 juillet 2025', '14–26 novembre 2025']
                assert weighting in ['POIDS', 'POIDS03']
                # Wrapped at 68 characters; the 'Base : ' prefix only lengthens the first line.
                assert all(len(line) <= 80 for line in ('Base : ' + base).split('<br>'))
                assert all(len(line) <= 68 for line in label.split('<br>'))
                candidates = exported[exported.n.eq(n)]
                for column, value in zip(COLUMNS[2:], row[2:]):
                    plain = value.replace('<br>', ' ')
                    candidates = candidates[candidates[column].eq(plain)]
                if rate is None or pd.isna(rate):
                    assert x is None or pd.isna(x)
                    assert n < 50 and candidates.percent.isna().any()
                else:
                    assert n >= 50 and np.isclose(abs(x), rate)
                    assert np.isclose(candidates.percent, rate, equal_nan=False).any()
                points += 1
    return points
