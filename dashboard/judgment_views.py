"""Prototype chart forms for panel 3, block 2.

Each figure is built only from the percent / n / suppressed columns of an
estimate() table (one row per statement × CRED code 1–4). This module does
not call estimate(), reweight, or redefine acceptance.
"""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from hover import COLUMNS, WRAP, customdata, metadata, template
from palette import JUDGMENT, POST_STATUS, POST_SYMBOL, HOVERLABEL, TEXT
from textwrap import wrap

DIVERGING = 'Divergent (actuel)'
STACKED = 'Barres empilées 100 %'
ACCURACY = 'Exactitude du jugement'
ACCEPTED = 'Part acceptée · dix publications'
OPTIONS = (DIVERGING, STACKED, ACCURACY, ACCEPTED)

PROTOTYPE_NOTE = 'Prototype — choix d’équipe en attente'

# Codes and colours already used by the diverging chart in judgments.py.
LABELS = {1: 'Exacte', 2: 'Plutôt exacte', 3: 'Plutôt inexacte', 4: 'Inexacte'}
COLORS = {code: JUDGMENT[label] for code, label in LABELS.items()}
# Trace order of the current relative bars: nearer the centre first on each side.
DIVERGING_CODES = (3, 4, 2, 1)
# Fixed left-to-right stack. Same reading direction as the diverging axis.
STACK_CODES = (4, 3, 2, 1)
# Integer labels only. Hover keeps one decimal. Threshold is part of this prototype.
LABEL_MIN = 8
# Block 3 already paints correct in teal and incorrect in terracotta.
ACCURACY_COLORS = {'Correct': JUDGMENT['Exacte'], 'Incorrect': JUDGMENT['Inexacte']}
# Block 1 comparison scatter: false = circle / brown, true = diamond / teal.
FALSE_MARK = dict(color=POST_STATUS['Publications fausses'], size=11, symbol=POST_SYMBOL['Publications fausses'])
TRUE_MARK = dict(color=POST_STATUS['Publications vraies'], size=11, symbol=POST_SYMBOL['Publications vraies'])

READINGS = {
    DIVERGING: (
        'À gauche : jugée inexacte (« plutôt inexacte » près du centre, « inexacte » à l’extérieur). '
        'À droite : jugée exacte (« plutôt exacte » près du centre, « exacte » à l’extérieur). '
        'La longueur est la part pondérée de la base valide ; l’axe est symétrique, une barre à gauche '
        'n’est pas un pourcentage négatif. Les quatre réponses d’une publication totalisent 100 %. '
        'La couleur représente le jugement, pas la vérité du post. Le statut FAUSSE ou VRAIE est celui '
        'du sélecteur « Publications à afficher ». Le survol indique n, le nombre de répondants. '
        'Si n < 50, les taux sont masqués (« base insuffisante ») : règle du projet, pas une règle ARCOM.'
    ),
    STACKED: (
        'De gauche à droite, ordre fixe : Inexacte, Plutôt inexacte, Plutôt exacte, Exacte. '
        'Les quatre parts totalisent 100 % de la base valide. La couleur représente le jugement, '
        'pas la vérité du post (statut selon le sélecteur Fausses / Vraies). Une étiquette entière '
        f'apparaît si la part atteint {LABEL_MIN} % ; le survol donne la valeur à une décimale et n. '
        'Si n < 50 : « base insuffisante », pas un zéro.'
    ),
    ACCURACY: (
        'Pour chaque publication, part de jugements corrects et part de jugements incorrects. '
        'Correct = codes 3–4 (jugée inexacte) si la publication est fausse, codes 1–2 (jugée exacte) '
        'si elle est vraie. Incorrect = les deux autres codes. Ces parts sont la somme des quatre '
        'modalités déjà estimées ; elles totalisent 100 %. Ce n’est pas la moyenne par personne du '
        'bloc 3, et la certitude n’est pas séparée. Le statut FAUSSE ou VRAIE est dans le libellé. '
        'Si n < 50 : « base insuffisante ». Les quatre modalités restent dans le téléchargement.'
    ),
    ACCEPTED: (
        'Chaque point est la part acceptée de cette publication : codes 1 et 2 (« exacte » ou '
        '« plutôt exacte »), somme des deux parts déjà estimées. Ce n’est pas la moyenne par personne '
        'du bloc 1. Les dix publications sont affichées ensemble : fausses en haut, vraies en bas. '
        'Si n < 50 : « base insuffisante », le point n’est pas placé à 0 %.'
    ),
}


def statement_ids(view, kind=None):
    """Statements drawn in block 2. The block export uses this same list."""
    if view == ACCEPTED:
        return list(range(1, 11))
    if kind == 'Fausses':
        return list(range(1, 8))
    if kind == 'Vraies':
        return list(range(8, 11))
    raise ValueError(kind)


def percent_ticks():
    """0/25/50/75/100, with a short label on the last tick so 100 stays visible."""
    return dict(
        range=[0, 100], tickmode='array', tickvals=[0, 25, 50, 75, 100],
        ticktext=['0', '25', '50', '75', '100 %'], automargin=True,
    )


def reading(view):
    if view not in READINGS:
        raise ValueError(f'unknown view: {view}')
    return '**Comment lire ce graphique.** ' + READINGS[view]


def is_false_item(item):
    # Study design: CRED_1–7 are the false posts, CRED_8–10 the true posts.
    return int(item) <= 7


def prepare(table):
    """One row per code, with percent cleared when the project mask applies."""
    required = {'item', 'claim', 'code', 'n', 'percent', 'suppressed'}
    missing = required - set(table.columns)
    if missing:
        raise ValueError(f'missing columns: {sorted(missing)}')
    out = table.copy()
    out['item'] = out['item'].astype(int)
    if not set(COLUMNS[2:]) <= set(out.columns):
        out = metadata(out, 'items', 'misinformation', [f'CRED_{i}' for i in out['item']])
    out['code'] = out['code'].astype(int)
    out['percent'] = pd.to_numeric(out['percent'], errors='coerce')
    out['n'] = pd.to_numeric(out['n'], errors='coerce')
    out['suppressed'] = out['suppressed'].astype('boolean').fillna(True).astype(bool)
    for item, sub in out.groupby('item', sort=False):
        if set(sub['code']) != {1, 2, 3, 4} or sub['code'].duplicated().any():
            raise ValueError(f'item {item} must contain codes 1–4 once each')
    out['n_min'] = out.groupby('item')['n'].transform('min')
    # n = 50 stays visible. A missing percent is not drawn as 0.
    masked_items = set(out.loc[
        out['suppressed'] | out['percent'].isna() | out['n_min'].lt(50), 'item'])
    # If any of the four codes is masked, hide all four so the bar cannot sum past the base.
    out['masked'] = out['item'].isin(masked_items)
    out.loc[out['masked'], 'percent'] = float('nan')
    out['status'] = ['FAUSSE' if is_false_item(i) else 'VRAIE' for i in out['item']]
    out['y_status'] = out['claim'].astype(str) + ' · ' + out['status']
    return out.sort_values(['item', 'code']).reset_index(drop=True)


def response_sums(table):
    """Sum of the four response shares. NaN when the statement is masked."""
    prepared = prepare(table)
    rows = []
    for item, sub in prepared.groupby('item', sort=True):
        masked = bool(sub['masked'].iloc[0])
        rows.append(dict(item=int(item), n=int(sub['n_min'].iloc[0]), masked=masked,
                         total=float('nan') if masked else float(sub['percent'].sum())))
    return pd.DataFrame(rows)


def correct_shares(table):
    """Correct vs incorrect from the four shares. Correct = 3–4 if false, 1–2 if true."""
    prepared = prepare(table)
    rows = []
    for item, sub in prepared.groupby('item', sort=True):
        indexed = sub.set_index('code')
        false = is_false_item(item)
        correct_codes = (3, 4) if false else (1, 2)
        incorrect_codes = (1, 2) if false else (3, 4)
        masked = bool(sub['masked'].iloc[0])
        rows.append(dict(
            item=int(item), claim=sub['claim'].iloc[0], status=sub['status'].iloc[0],
            y=sub['y_status'].iloc[0], n=int(sub['n_min'].iloc[0]), masked=masked,
            correct=float('nan') if masked else float(indexed.loc[list(correct_codes), 'percent'].sum()),
            incorrect=float('nan') if masked else float(indexed.loc[list(incorrect_codes), 'percent'].sum()),
        ))
    return pd.DataFrame(rows)


def accepted_shares(table):
    """Share judged exacte or plutôt exacte (codes 1–2) on each statement."""
    prepared = prepare(table)
    rows = []
    for item, sub in prepared.groupby('item', sort=True):
        indexed = sub.set_index('code')
        masked = bool(sub['masked'].iloc[0])
        rows.append(dict(
            item=int(item), claim=sub['claim'].iloc[0], status=sub['status'].iloc[0],
            n=int(sub['n_min'].iloc[0]), masked=masked,
            accepted=float('nan') if masked else float(indexed.loc[[1, 2], 'percent'].sum()),
        ))
    return pd.DataFrame(rows)


SOURCE_LINE = 'Enquête fausses informations · Terrain : 14–26 novembre 2025 · Pondération : POIDS'


def derived_template(title, definition):
    # Derived share (sum of estimated shares): value first, then the definition, wrapped like the other hovers.
    lines = '<br>'.join(wrap(definition, width=WRAP, break_long_words=False, break_on_hyphens=False))
    return ('<b>%{x:.1f} %</b><br>' + title + '<br>' + lines + '<br>' + SOURCE_LINE
            + '<br>n valide non pondéré : %{customdata}<extra></extra>')


def _segment_text(values, digits=0):
    labels = []
    for value in values:
        if pd.notna(value) and value >= LABEL_MIN:
            labels.append(f'{value:.{digits}f} %')
        else:
            labels.append('')
    return labels


def _mask_trace(labels, ns, x):
    # Anchor is only where the words sit. It is not a rate.
    return go.Scatter(
        x=[x] * len(labels), y=list(labels), mode='text',
        text=[f'base insuffisante · n={int(n)}' for n in ns],
        textfont=dict(color=TEXT, size=12), textposition='middle center',
        name='base insuffisante', showlegend=False, cliponaxis=False,
        customdata=[int(n) for n in ns],
        hovertemplate='%{y}<br>base insuffisante · pourcentage masqué · n=%{customdata}<extra></extra>',
    )


def _add_mask(fig, labels, ns, x, row=None, col=None):
    if not len(labels):
        return
    trace = _mask_trace(labels, ns, x)
    if row is None:
        fig.add_trace(trace)
    else:
        fig.add_trace(trace, row=row, col=col)


def _diverging(table):
    prepared = prepare(table)
    fig = go.Figure()
    n_items = prepared['item'].nunique()
    for code in DIVERGING_CODES:
        sub = prepared[prepared.code == code].sort_values('item')
        percent = sub.percent.to_numpy(dtype=float)
        # Signed x is a display coordinate only. Hover keeps the positive share.
        signed = percent * (-1.0 if code >= 3 else 1.0)
        fig.add_trace(go.Bar(
            x=signed, y=sub.claim.tolist(), orientation='h', name=LABELS[code],
            marker_color=COLORS[code],
            customdata=customdata(sub).assign(status=sub.status.to_numpy()),
            hovertemplate=template('%{y} · %{customdata[9]}<br>%{fullData.name}'),
        ))
    masked = prepared.drop_duplicates('item').sort_values('item')
    masked = masked[masked.masked]
    _add_mask(fig, masked.claim.tolist(), masked.n_min.tolist(), 0)
    fig.update_layout(
        hoverlabel=HOVERLABEL, barmode='relative', height=max(280, n_items * 40 + 100),
        margin=dict(l=0, r=5, t=10, b=20),
        xaxis=dict(range=[-100, 100], tickvals=[-100, -50, 0, 50, 100],
                   ticktext=['100 %', '50 %', '0', '50 %', '100 %']),
        yaxis=dict(autorange='reversed'), legend=dict(orientation='h'), bargap=.35,
    )
    return fig


def _with_bases(prepared):
    # Manual offsets. barmode 'stack' would reverse the legend away from this order.
    prepared = prepared.copy()
    prepared['base'] = 0.0
    for _, sub in prepared.groupby('item', sort=False):
        running = 0.0
        for code in STACK_CODES:
            ix = sub.index[sub.code == code][0]
            prepared.loc[ix, 'base'] = running
            value = prepared.loc[ix, 'percent']
            if pd.notna(value):
                running += float(value)
    return prepared


def _stacked(table):
    prepared = _with_bases(prepare(table))
    fig = go.Figure()
    n_items = prepared['item'].nunique()
    for code in STACK_CODES:
        sub = prepared[prepared.code == code].sort_values('item')
        fig.add_trace(go.Bar(
            x=sub.percent.tolist(), base=sub.base.tolist(), y=sub.claim.tolist(),
            orientation='h', name=LABELS[code], marker_color=COLORS[code],
            text=_segment_text(sub.percent, digits=0), textposition='inside', textangle=0,
            constraintext='inside',
            insidetextfont=dict(color=TEXT if code in (2, 3) else 'white', size=12),
            customdata=customdata(sub).assign(status=sub.status.to_numpy()),
            hovertemplate=template('%{y} · %{customdata[9]}<br>%{fullData.name}'),
        ))
    masked = prepared.drop_duplicates('item').sort_values('item')
    masked = masked[masked.masked]
    _add_mask(fig, masked.claim.tolist(), masked.n_min.tolist(), 50)
    fig.update_layout(
        hoverlabel=HOVERLABEL, barmode='overlay', height=max(300, n_items * 42 + 120),
        margin=dict(l=0, r=36, t=10, b=20),
        xaxis=percent_ticks(), yaxis=dict(autorange='reversed', automargin=True),
        # Trace order is left-to-right. 'normal' keeps the legend in that order.
        legend=dict(orientation='h', traceorder='normal'), bargap=.35,
        uniformtext=dict(minsize=12, mode='hide'),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


def _accuracy(table):
    shares = correct_shares(table)
    fig = go.Figure()
    for key, name in (('correct', 'Correct'), ('incorrect', 'Incorrect')):
        fig.add_trace(go.Bar(
            x=shares[key].tolist(), y=shares['y'].tolist(), orientation='h', name=name,
            marker_color=ACCURACY_COLORS[name],
            text=_segment_text(shares[key], digits=1), textposition='inside',
            insidetextfont=dict(color='white'), customdata=shares['n'].astype(int).tolist(),
            hovertemplate=derived_template(
                '%{y}<br>%{fullData.name}',
                'Part de jugements corrects ou incorrects : somme des quatre parts pondérées déjà estimées. '
                'Correct = jugée inexacte si la publication est fausse, jugée exacte si elle est vraie.'),
        ))
    masked = shares[shares.masked]
    _add_mask(fig, masked.y.tolist(), masked.n.tolist(), 50)
    fig.update_layout(
        hoverlabel=HOVERLABEL, barmode='stack', height=max(280, len(shares) * 42 + 120),
        margin=dict(l=0, r=36, t=10, b=20),
        xaxis=percent_ticks(),
        yaxis=dict(autorange='reversed', automargin=True),
        legend=dict(orientation='h'), bargap=.35,
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


def _panel(fig, shares, row, marker, name):
    fig.add_trace(go.Scatter(
        x=shares.accepted.tolist(), y=shares.claim.tolist(), mode='markers', name=name,
        marker=marker, customdata=shares.n.astype(int).tolist(),
        hovertemplate=derived_template(
            '%{fullData.name}<br>%{y}',
            'Part acceptée : jugée « exacte » ou « plutôt exacte » (codes 1 et 2), somme des deux parts pondérées déjà estimées.'),
    ), row=row, col=1)
    masked = shares[shares.masked]
    _add_mask(fig, masked.claim.tolist(), masked.n.tolist(), 50, row=row, col=1)
    fig.update_yaxes(autorange='reversed', automargin=True, row=row, col=1)


def _accepted(table):
    shares = accepted_shares(table)
    false = shares[shares.item <= 7]
    true = shares[shares.item >= 8]
    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.16, row_heights=[0.68, 0.32],
        subplot_titles=('Publications fausses', 'Publications vraies'),
    )
    _panel(fig, false, 1, FALSE_MARK, 'Publications fausses')
    _panel(fig, true, 2, TRUE_MARK, 'Publications vraies')
    height = max(460, 36 * (len(false) + len(true)) + 180)
    fig.update_xaxes(**percent_ticks())
    fig.update_xaxes(title_text='Part acceptée (%)', row=2, col=1)
    fig.update_annotations(font_size=13)
    fig.update_layout(
        hoverlabel=HOVERLABEL, height=height, margin=dict(l=0, r=36, t=36, b=48),
        legend=dict(orientation='h'),
        paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
    )
    return fig


def figure(table, view):
    if view == DIVERGING:
        return _diverging(table)
    if view == STACKED:
        return _stacked(table)
    if view == ACCURACY:
        return _accuracy(table)
    if view == ACCEPTED:
        return _accepted(table)
    raise ValueError(f'unknown view: {view}')
