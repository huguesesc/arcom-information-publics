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
            assert '<br>n valide non pondéré : %{customdata[1]}' in hover
            assert '<br>Question : %{customdata[3]}<br>%{customdata[4]}' in hover
            assert '<br>%{customdata[5]}<br>Terrain : %{customdata[6]}' in hover
            assert '<br>Base : %{customdata[7]}<br>' in hover
            assert '<br>Pondération : %{customdata[8]}' in hover
            rows = trace['customdata']
            xs = array(trace['x'])
            assert len(rows) == len(xs)
            for row, x in zip(rows, xs):
                rate, n, unit, question, label, survey, fieldwork, base, weighting = row
                assert unit == '% pondéré' and question and label and survey and base
                assert fieldwork in ['22 novembre–20 décembre 2023',
                                    '16 juin–23 juillet 2025', '14–26 novembre 2025']
                assert weighting in ['POIDS', 'POIDS03']
                assert all(len(line) <= 45 for line in ('Base : ' + base).split('<br>'))
                assert all(len(line) <= 45 for line in label.split('<br>'))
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
