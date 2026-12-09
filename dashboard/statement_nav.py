"""Navigation helpers for the ten tested statements (issue T4).

Coverage, study truth status and which statement is selected live here.
Weighted percentages stay in ``data.estimate``; this module does not
recompute them and does not impute a missing rate as zero.
"""
import pandas as pd
import plotly.graph_objects as go
from data import estimate
from hover import customdata, metadata, template
from palette import JUDGMENT, HOVERLABEL, TEXT
import judgments_data as jd

# Study assignment: CRED_1–7 false, CRED_8–10 true. Not a sample of all posts.
FALSE_ITEMS = (1, 2, 3, 4, 5, 6, 7)
TRUE_ITEMS = (8, 9, 10)
ALL_ITEMS = FALSE_ITEMS + TRUE_ITEMS

KIND_FALSE = 'Fausses'
KIND_TRUE = 'Vraies'

NAV_CURRENT = 'Actuel'
NAV_ABOVE = 'Liste au-dessus'
NAV_CLICK = 'Clic sur le graphique'
NAV_ALL = 'Les dix ensemble'
NAV_OPTIONS = (NAV_CURRENT, NAV_ABOVE, NAV_CLICK, NAV_ALL)

PROTOTYPE_NOTE = 'Prototype — choix d\'équipe en attente'
COVERAGE_LINE = (
    '10 publications testées : 7 fausses (CRED_1–7) et 3 vraies (CRED_8–10) ; toutes affichées'
)
AXIS_CAPTION = (
    'À gauche : jugée inexacte. À droite : jugée exacte. '
    'La couleur représente le jugement, pas la vérité du post.'
)

# Same response order as the previous inline rows, so the CSV stays aligned.
ROW_CODES = (
    (4, 'Inexacte'),
    (3, 'Plutôt inexacte'),
    (2, 'Plutôt exacte'),
    (1, 'Exacte'),
)
# Legend order of the diverging chart (unchanged).
TRACE_CODES = (
    (3, 'Plutôt inexacte', JUDGMENT['Plutôt inexacte']),
    (4, 'Inexacte', JUDGMENT['Inexacte']),
    (2, 'Plutôt exacte', JUDGMENT['Plutôt exacte']),
    (1, 'Exacte', JUDGMENT['Exacte']),
)
HOVER = template('%{y}<br>%{fullData.name}')
DIM_OPACITY = 0.35
OUTLINE_COLOR = TEXT
OUTLINE_WIDTH = 2


def items_for_kind(kind):
    if kind == KIND_FALSE:
        return FALSE_ITEMS
    if kind == KIND_TRUE:
        return TRUE_ITEMS
    raise ValueError(f'jeu de publications inconnu : {kind}')


def status_for(item):
    item = int(item)
    if item in FALSE_ITEMS:
        return 'FAUSSE'
    if item in TRUE_ITEMS:
        return 'VRAIE'
    raise ValueError(f'publication hors des dix stimuli : {item}')


def wording_for(item, labels):
    key = str(int(item))
    try:
        text = labels[key]
    except KeyError as exc:
        raise KeyError(f'libellé manquant pour {key}') from exc
    if not isinstance(text, str) or not text.strip():
        raise ValueError(f'libellé vide pour {key}')
    return text


def wording_line(item, labels):
    return '**Affirmation présentée :** ' + wording_for(item, labels)


def status_line(item):
    return (
        'Statut dans l’étude : '
        + status_for(item)
        + '. Ces formulations décrivent le test de novembre 2025.'
    )


def axis_label(item, grouped=False):
    short = jd.SHORT_ITEMS[int(item) - 1]
    if not grouped:
        return short
    group = 'Fausses (7)' if int(item) <= 7 else 'Vraies (3)'
    return f'{group} · {short}'


def grouped_labels(items):
    return [axis_label(item, grouped=True) for item in items]


def _coerce_item(value):
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float) and value.is_integer():
        return int(value)
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def _item_from_id(raw):
    if not isinstance(raw, str) or not raw.startswith('CRED_'):
        return None
    head = raw[5:].split('_', 1)[0]
    if head.isdigit():
        return int(head)
    return None


def resolve_selection(kind, current, items=None):
    """Keep ``current`` when it belongs to this list; otherwise the first item.

    Switching Fausses/Vraies must not leave a statement from the other set
    selected. ``items`` overrides the kind list (the all-ten chart).
    """
    allowed = tuple(items) if items is not None else items_for_kind(kind)
    if not allowed:
        raise ValueError('aucune publication à sélectionner')
    parsed = _coerce_item(current)
    if parsed in allowed:
        return parsed
    return allowed[0]


def _get(point, key):
    if isinstance(point, dict):
        return point.get(key)
    return getattr(point, key, None)


def _plain(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return float(value)
    return value


def item_from_point(point, items):
    """Map one Plotly selection point to a statement id, or None.

    Trusts ``id`` (``CRED_<n>_…``) and, if present, customdata column 2.
    Does not use ``point_number`` or ``n``: a small base can have n equal to
    a statement id.
    """
    if point is None:
        return None
    allowed = set(items)
    parsed = _item_from_id(_get(point, 'id'))
    if parsed in allowed:
        return parsed
    custom = _get(point, 'customdata')
    if isinstance(custom, (list, tuple)) and len(custom) >= 3:
        parsed = _coerce_item(custom[-1])
        if parsed in allowed:
            return parsed
    return None


def item_from_selection(points, items):
    for point in points or []:
        found = item_from_point(point, items)
        if found is not None:
            return found
    return None


def click_identity(points):
    if not points:
        return None
    point = points[0]
    custom = _get(point, 'customdata')
    frozen = tuple(_plain(v) for v in custom) if isinstance(custom, (list, tuple)) else None
    raw_id = _get(point, 'id')
    return (
        _plain(_get(point, 'curve_number')),
        _plain(_get(point, 'point_number')),
        raw_id if isinstance(raw_id, str) else None,
        frozen,
    )


def points_from_state(state):
    """Read ``points`` from a Streamlit Plotly selection state, or []."""
    if not state:
        return []
    if hasattr(state, 'get'):
        selection = state.get('selection')
    else:
        selection = None
    if selection is None:
        selection = getattr(state, 'selection', None)
    if not selection:
        return []
    if hasattr(selection, 'get'):
        points = selection.get('points') or []
    else:
        points = getattr(selection, 'points', None) or []
    return list(points)


def apply_click(kind, current, points, last_identity, items=None):
    """Return ``(selected_item, click_memory)``.

    A new click on a bar in ``items`` wins. The same click identity does not
    overwrite a later choice made in the list. An empty selection forgets the
    memory so that bar can be chosen again.

    shortcut: re-clicking the bar Plotly still considers selected does not
    emit a new identity, so the list stays put until another bar is clicked
    or the selection clears; drop this if the team drops click-to-select.
    """
    allowed = tuple(items) if items is not None else items_for_kind(kind)
    if not points:
        return resolve_selection(kind, current, allowed), None
    clicked = item_from_selection(points, allowed)
    identity = click_identity(points)
    if clicked is not None and identity != last_identity:
        return clicked, identity
    return resolve_selection(kind, current, allowed), last_identity


def prepare_selection(nav, kind, items, current, points, last_identity):
    """Selection for one run of the publications block. No Streamlit calls."""
    if nav != NAV_CLICK:
        return resolve_selection(kind, current, items), None
    return apply_click(kind, current, points, last_identity, items)


def publication_table(frame, items):
    """One row per statement × judgment code, values taken from ``estimate``."""
    rows = []
    for item in items:
        for code, label in ROW_CODES:
            rows.append(dict(
                item=item,
                claim=jd.SHORT_ITEMS[item - 1],
                response=label,
                code=code,
                **estimate(frame, f'CRED_{item}', [code]),
            ))
    return metadata(pd.DataFrame(rows), 'items', 'misinformation',
                    [f'CRED_{r["item"]}' for r in rows])


def diverging_figure(table, selected=None, grouped=False, point_ids=False):
    """Diverging judgment chart. ``selected`` only changes opacity and outline.

    ``point_ids`` adds a statement id for click mapping. It is not a column
    of the exported table. Missing percents stay missing.
    """
    fig = go.Figure()
    for code, label, color in TRACE_CODES:
        sub = table[table.code == code]
        signed = sub.percent * (-1 if code >= 3 else 1)
        y = [axis_label(int(i), True) for i in sub.item] if grouped else sub.claim
        custom = customdata(sub)
        extra = {}
        if point_ids:
            custom = custom.copy()
            custom['item'] = [int(i) for i in sub.item]
            extra['ids'] = [f'CRED_{int(i)}_{code}' for i in sub.item]
        if selected is None:
            marker = {'marker_color': color}
        else:
            chosen = int(selected)
            marker = {'marker': dict(
                color=color,
                opacity=[1.0 if int(i) == chosen else DIM_OPACITY for i in sub.item],
                line=dict(
                    color=OUTLINE_COLOR,
                    width=[OUTLINE_WIDTH if int(i) == chosen else 0 for i in sub.item],
                ),
            )}
        fig.add_trace(go.Bar(
            x=signed, y=y, orientation='h', name=label,
            customdata=custom, hovertemplate=HOVER, **marker, **extra,
        ))
    n_items = int(table['item'].nunique()) if len(table) else 0
    yaxis = dict(autorange='reversed')
    # Half-width column: four horizontal entries wrap and were clipped under the bars.
    # Keep them above the plot, with room inside the figure for every row.
    legend_room = 120 if grouped else 0
    if grouped:
        yaxis['automargin'] = True
        legend = dict(orientation='h', yanchor='bottom', y=1, xanchor='left', x=0)
    else:
        legend = dict(orientation='h')
    fig.update_layout(
        hoverlabel=HOVERLABEL,
        barmode='relative',
        height=max(280, n_items * 40 + 100) + legend_room,
        margin=dict(l=0, r=5, t=10 + legend_room, b=20),
        xaxis=dict(
            range=[-100, 100],
            tickvals=[-100, -50, 0, 50, 100],
            ticktext=['100 %', '50 %', '0', '50 %', '100 %'],
        ),
        yaxis=yaxis,
        legend=legend,
        bargap=.35,
    )
    return fig
