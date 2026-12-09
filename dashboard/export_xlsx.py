"""Formatted XLSX prototype for the four panels.

The workbook repeats tables already built for the CSV. It does not recompute
rates, weights, bases or the n < 50 mask.
shortcut: no PDF and no chart images — kaleido is not installed; add them only
after the team settles D5 (see EXPORT_PROTOTYPE.md).
"""
import os
from datetime import datetime
from io import BytesIO
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

# D5 is open. Default: every view already present in the CSV, on its own sheet.
# The expander control can switch layout. Neither option changes the figures.
DEFAULT_LAYOUT = 'une_feuille_par_vue'
LAYOUTS = {
    'une_feuille_par_vue': 'Une feuille par vue',
    'une_seule_feuille': 'Une seule feuille (comme le CSV)',
}
NOTE = 'base insuffisante (n < 50)'
N50_RULE = (
    "Les pourcentages sont laissés vides lorsque l’effectif non pondéré valide n "
    "est inférieur à 50 (n = 50 reste affiché). Les effectifs n sont conservés. "
    "Il s’agit d’une règle du projet, pas une règle ARCOM, et non d’une garantie de précision."
)
RAW_DATA_LINE = (
    "Le lien officiel data.gouv est le jeu de données brut, pas cet export filtré. "
    "Les filtres, bases et masquages de ce classeur ne s’appliquent pas au fichier officiel."
)
PROTOTYPE_CAPTION = "Prototype — choix d'équipe en attente"
XLSX_LABEL = 'Télécharger le classeur formaté (XLSX · prototype)'
XLSX_LABEL_NOTE = 'Télécharger le classeur Excel (XLSX)'
XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
_FORBIDDEN = set(r':\/?*[]')
_HEADER_FILL = PatternFill('solid', fgColor='12796C')
_HEADER_FONT = Font(name='Arial', bold=True, color='FFFFFF', size=11)
_LABEL_FONT = Font(name='Arial', bold=True, color='233B35', size=11)
_BODY_FONT = Font(name='Arial', size=11, color='233B35')
_LINK_FONT = Font(name='Arial', size=11, color='0563C1', underline='single')
_TITLE_FONT = Font(name='Arial', bold=True, size=16, color='233B35')


def _missing(value):
    try:
        return value is None or pd.isna(value)
    except (TypeError, ValueError):
        return False


def _is_percent(name):
    text = str(name).lower()
    return 'percent' in text or '(%)' in text


def _is_n(name):
    text = str(name).lower()
    return text == 'n' or text.startswith('n_') or text.startswith('n ')


def _suppressed_mask(frame):
    mask = pd.Series(False, index=frame.index)
    for col in frame.columns:
        if col == 'suppressed' or str(col).startswith('suppressed_'):
            mask = mask | frame[col].map(lambda v: bool(v) if not _missing(v) else False)
    return mask


def _with_note(frame):
    out = frame.copy()
    out[NOTE] = pd.Series(pd.NA, index=out.index, dtype='object')
    out.loc[_suppressed_mask(out.drop(columns=[NOTE])), NOTE] = NOTE
    return out


def _append(grouped, order, name, frame):
    if name in grouped:
        grouped[name] = pd.concat([grouped[name], frame], ignore_index=True)
    else:
        order.append(name)
        grouped[name] = frame.reset_index(drop=True)


def _views(exports, layout):
    grouped, order = {}, []
    unnamed = 0
    for frame in exports:
        key_col = 'view' if 'view' in frame.columns else 'indicator' if 'indicator' in frame.columns else None
        if key_col is None or frame.empty:
            unnamed += 1
            _append(grouped, order, f'Vue {unnamed}', frame)
            continue
        for value, sub in frame.groupby(key_col, sort=False):
            _append(grouped, order, str(value), sub)
    views = [(name, grouped[name]) for name in order]
    if layout == 'une_seule_feuille' and views:
        return [('Résultats', pd.concat([frame for _, frame in views], ignore_index=True))]
    return views


def unique_sheet_name(label, used):
    cleaned = ''.join(ch if ch.isprintable() and ch not in _FORBIDDEN else ' ' for ch in str(label))
    cleaned = ' '.join(cleaned.split()).strip("'")
    cleaned = cleaned[:31].strip() or 'Vue'
    candidate = cleaned
    n = 2
    while candidate.lower() in used:
        suffix = f' {n}'
        candidate = cleaned[:31 - len(suffix)] + suffix
        n += 1
    used.add(candidate.lower())
    return candidate


def _set_cell(cell, name, value):
    cell.font = _BODY_FONT
    if _missing(value):
        cell.value = None
        return
    if _is_percent(name):
        cell.value = float(value)
        cell.number_format = '0.0'
        cell.alignment = Alignment(horizontal='right')
        return
    if _is_n(name):
        cell.value = int(value)
        cell.number_format = '0'
        cell.alignment = Alignment(horizontal='right')
        return
    if isinstance(value, (bool, np.bool_)):
        cell.value = bool(value)
        return
    if isinstance(value, (int, np.integer)):
        cell.value = int(value)
        return
    if isinstance(value, (float, np.floating)):
        cell.value = float(value)
        return
    cell.value = value if isinstance(value, str) else str(value)


def _write_table(ws, frame):
    noted = _with_note(frame)
    columns = list(noted.columns)
    for col_idx, name in enumerate(columns, 1):
        cell = ws.cell(1, col_idx, str(name))
        cell.font = _HEADER_FONT
        cell.fill = _HEADER_FILL
        cell.alignment = Alignment(vertical='center', wrap_text=True)
    for row_idx, record in enumerate(noted.to_numpy(dtype=object), 2):
        for col_idx, (name, value) in enumerate(zip(columns, record), 1):
            _set_cell(ws.cell(row_idx, col_idx), name, value)
    ws.freeze_panes = 'A2'
    ws.row_dimensions[1].height = 22
    for col_idx, name in enumerate(columns, 1):
        width = len(str(name))
        series = noted.iloc[:, col_idx - 1]
        for value in series.tolist()[:400]:
            if _missing(value):
                continue
            text = f'{float(value):.1f}' if _is_percent(name) else str(value)
            width = max(width, min(len(text), 60))
        ws.column_dimensions[get_column_letter(col_idx)].width = min(max(width + 2, 12), 48)


def _write_readme(ws, *, panel_title, filters, sources, fieldwork, weighting, prepared_utc, caveats, layout):
    generated = datetime.now(ZoneInfo('Europe/Paris')).strftime('%Y-%m-%d %H:%M:%S %Z')
    ws['A1'] = panel_title
    ws['A1'].font = _TITLE_FONT
    ws['A2'] = None if os.environ.get('NOTE_MODE') == '1' else PROTOTYPE_CAPTION
    ws['A2'].font = Font(name='Arial', italic=True, size=11, color='6C8579')
    rows = [
        ('Généré (Europe/Paris)', generated),
        ('Préparation des données (UTC)', prepared_utc),
        ('Terrain / enquête', fieldwork),
        ('Pondération', weighting),
        ('Présentation du classeur', LAYOUTS.get(layout, layout)),
    ]
    if filters:
        for key, value in filters.items():
            rows.append((f'Filtre · {key}', '' if value is None else str(value)))
    else:
        rows.append(('Filtres actifs', 'Aucun filtre transmis'))
    rows.append(('Règle n < 50', N50_RULE))
    for caveat in caveats or []:
        rows.append(('Réserve', caveat))
    for col in (1, 2):
        header = ws.cell(4, col, 'Champ' if col == 1 else 'Valeur')
        header.font = _HEADER_FONT
        header.fill = _HEADER_FILL
    for offset, (label, value) in enumerate(rows):
        label_cell = ws.cell(5 + offset, 1, label)
        label_cell.font = _LABEL_FONT
        value_cell = ws.cell(5 + offset, 2, value)
        value_cell.font = _BODY_FONT
        value_cell.alignment = Alignment(wrap_text=True, vertical='top')
    row = 5 + len(rows)
    for label, url in sources or []:
        ws.cell(row, 1, 'Source').font = _LABEL_FONT
        link = ws.cell(row, 2, f'{label} — {url}')
        link.hyperlink = url
        link.font = _LINK_FONT
        row += 1
    ws.cell(row, 1, 'Lien officiel').font = _LABEL_FONT
    raw = ws.cell(row, 2, RAW_DATA_LINE)
    raw.font = Font(name='Arial', bold=True, size=11, color='233B35')
    raw.alignment = Alignment(wrap_text=True, vertical='top')
    ws.column_dimensions['A'].width = 36
    ws.column_dimensions['B'].width = 88
    ws.row_dimensions[row].height = 48
    ws.freeze_panes = 'A5'
    ws.sheet_view.showGridLines = False


def build_workbook(exports, *, panel_title, filters, sources, fieldwork, weighting,
                   prepared_utc, caveats, layout=DEFAULT_LAYOUT):
    """Return XLSX bytes. `exports` is the same list of frames as the CSV."""
    if layout not in LAYOUTS:
        raise ValueError(f'Présentation inconnue : {layout}')
    wb = Workbook()
    readme = wb.active
    readme.title = 'Lisez-moi'
    _write_readme(readme, panel_title=panel_title, filters=filters, sources=sources,
                  fieldwork=fieldwork, weighting=weighting, prepared_utc=prepared_utc,
                  caveats=caveats, layout=layout)
    used = {'lisez-moi'}
    for name, frame in _views(exports, layout):
        _write_table(wb.create_sheet(unique_sheet_name(name, used)), frame)
    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


def prototype_layout(key):
    """Expander control. Default matches one sheet per view."""
    import os
    import streamlit as st
    if os.environ.get('NOTE_MODE') == '1':
        return DEFAULT_LAYOUT
    st.caption(PROTOTYPE_CAPTION)
    label = st.radio(
        'Présentation du classeur',
        [LAYOUTS[name] for name in LAYOUTS],
        horizontal=True,
        key=key,
        help="Ne change pas les chiffres, les filtres ni le masquage n < 50. "
             "Public, indicateurs retenus et PDF restent à décider.",
    )
    return next(name for name, text in LAYOUTS.items() if text == label)


def download_pair(csv_label, csv_data, csv_name, *, xlsx_key, xlsx_name, exports, layout, **meta):
    """CSV unchanged, formatted workbook beside it."""
    import os
    import streamlit as st
    left, right = st.columns(2)
    with left:
        st.download_button(csv_label, csv_data, csv_name, 'text/csv')
    with right:
        st.download_button(
            XLSX_LABEL_NOTE if os.environ.get('NOTE_MODE') == '1' else XLSX_LABEL,
            build_workbook(exports, layout=layout, **meta),
            xlsx_name,
            XLSX_MIME,
            key=xlsx_key,
        )
