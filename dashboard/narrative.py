"""Factual chart sentences for team decision D2 (issue #6).

Pure functions restate a display table already computed for a chart.
They do not weight, recode, or decide what a pattern means.
"""
import pandas as pd

MIN_BASE = 50
# After the chart's 1-decimal rounding, equal labels are within 0.05 point.
TIE_PP = 0.05
MARKER = 'Texte généré automatiquement à partir des valeurs affichées.'
PROTOTYPE_LABEL = "Prototype — choix d'équipe en attente"
CONTROL_LABEL = 'Texte explicatif (prototype)'
COMPARISON_WORDING = 'écart descriptif, non testé statistiquement'

MODE_NONE = 'Aucun'
MODE_FACTUAL = 'Factuel minimal'
MODE_COMPARE = "Factuel + comparaison à l'ensemble"
MODES = (MODE_NONE, MODE_FACTUAL, MODE_COMPARE)

_LABEL_COLUMNS = ('channel', 'label', 'response')


def channel_subject(weekly=False):
    if weekly:
        return {
            'singular': 'le canal le plus cité pour un usage au moins hebdomadaire',
            'plural': 'les canaux les plus cités pour un usage au moins hebdomadaire',
        }
    return {
        'singular': 'le canal quotidien le plus cité',
        'plural': 'les canaux quotidiens les plus cités',
    }


def format_subject():
    return {
        'singular': 'le format privilégié le plus cité',
        'plural': 'les formats privilégiés les plus cités',
    }


def audience_phrase(age='Tous', education='Tous', gender='Tous', source='Tous'):
    """French audience fragment placed after « Parmi ». No filter → the whole sample."""
    bits = []
    if age not in (None, 'Tous'):
        bits.append(f'les {age}')
    genders = {
        'Homme': 'les hommes',
        'Femme': 'les femmes',
        'Non binaire': 'les personnes non binaires',
    }
    if gender not in (None, 'Tous'):
        bits.append(genders.get(gender, f'les répondants ({gender})'))
    educations = {
        'Sous le bac': 'les répondants de niveau sous le bac',
        'Bac': 'les répondants de niveau bac',
        'Supérieur (BTS/DUT inclus)': 'les répondants de niveau supérieur (BTS/DUT inclus)',
    }
    if education not in (None, 'Tous'):
        bits.append(educations.get(education, f'les répondants ({education})'))
    if source not in (None, 'Tous'):
        bits.append(f'les répondants ayant pour canal préféré « {source} »')
    if not bits:
        return 'l’ensemble des répondants'
    return ', '.join(bits)


def filters_active(*values):
    return any(value not in (None, 'Tous') for value in values)


def displayed_percent(value):
    """Same 1-decimal figure the chart prints with ``f'{v:.1f}'``."""
    if value is None or pd.isna(value):
        return None
    return float(format(float(value), '.1f'))


def format_percent(shown):
    return f'{format(float(shown), ".1f")} %'


def format_n(n):
    return f'{int(n):,}'.replace(',', ' ')


def explanatory_text(table, *, mode, audience, subject=None, reference=None, kind='ranking'):
    """Return a French sentence, or '' when ``mode`` is « Aucun ».

    ``table`` is the DataFrame already passed to the chart (``percent`` is NaN
    when masked, ``n`` is the unweighted base). ``reference`` is the same table
    for the unfiltered population, used only by the comparison mode.
    """
    if mode == MODE_NONE:
        return ''
    if mode not in (MODE_FACTUAL, MODE_COMPARE):
        raise ValueError(f'Mode inconnu : {mode}')
    rows = _as_rows(table)
    if not rows:
        return _finish('Aucune catégorie affichée pour ce graphique')
    if not any(_is_visible(row) for row in rows):
        if _base_under_minimum(rows):
            return _finish('Base insuffisante : les pourcentages de ce graphique ne sont pas décrits')
        return _finish('Aucune valeur affichée pour ce graphique')
    if kind == 'paired':
        body, cited = _paired_body(rows, audience)
    elif kind == 'headlines':
        body, cited = _headlines_body(rows, audience)
    elif kind == 'ranking':
        body, cited = _ranking_body(rows, audience, subject or _DEFAULT_SUBJECT)
    else:
        raise ValueError(f'Type de phrase inconnu : {kind}')
    if mode == MODE_COMPARE and cited:
        clause = _comparison_clause(cited, reference)
        if clause:
            body = f'{body} — {clause}'
    return _finish(body)


def note_mode():
    import os
    return os.environ.get('NOTE_MODE') == '1'


def sidebar_control():
    import streamlit as st
    if note_mode():
        return MODE_NONE
    mode = st.selectbox(CONTROL_LABEL, list(MODES), key='narrative_mode')
    st.caption(PROTOTYPE_LABEL)
    return mode


def render_sentence(text):
    import streamlit as st
    if text:
        st.caption(f'{PROTOTYPE_LABEL}. {text}')


_DEFAULT_SUBJECT = {
    'singular': 'la modalité la plus citée',
    'plural': 'les modalités les plus citées',
}


def _finish(body):
    body = body.strip()
    if not body.endswith('.'):
        body += '.'
    return f'{body} {MARKER}'


def _as_rows(table):
    if table is None or len(table) == 0:
        return []
    label_column = next((name for name in _LABEL_COLUMNS if name in table.columns), None)
    if label_column is None or 'percent' not in table.columns:
        raise ValueError('Tableau sans colonne de libellé (channel, label ou response) et percent')
    rows = []
    for _, record in table.iterrows():
        raw = record['percent']
        masked = pd.isna(raw)
        n_raw = record['n'] if 'n' in table.columns else None
        n = None if n_raw is None or pd.isna(n_raw) else int(n_raw)
        shown = None if masked else displayed_percent(raw)
        rows.append({
            'label': str(record[label_column]),
            'shown': shown,
            'n': n,
            'masked': masked,
        })
    return rows


def _is_visible(row):
    # A filled percent with n < 50 is still hidden: the project rule masks it.
    if row['masked'] or row['shown'] is None:
        return False
    if row['n'] is not None and row['n'] < MIN_BASE:
        return False
    return True


def _base_under_minimum(rows):
    ns = [row['n'] for row in rows if row['n'] is not None]
    return (not ns) or max(ns) < MIN_BASE


def _visible(rows):
    kept = [row for row in rows if _is_visible(row)]
    return sorted(kept, key=lambda row: -row['shown'])


def _masked_count(rows):
    return sum(1 for row in rows if not _is_visible(row))


def _masked_phrase(count):
    if count == 1:
        return '1 catégorie masquée (n < 50)'
    return f'{count} catégories masquées (n < 50)'


def _top_ties(sorted_visible):
    if not sorted_visible:
        return []
    lead = sorted_visible[0]['shown']
    return [row for row in sorted_visible if abs(row['shown'] - lead) <= TIE_PP]


def _shared_n(rows):
    if not rows:
        return None
    ns = []
    for row in rows:
        if row['n'] is None:
            return None
        ns.append(row['n'])
    if len(set(ns)) == 1:
        return ns[0]
    return None


def _join(parts):
    if len(parts) == 1:
        return parts[0]
    if len(parts) == 2:
        return f'{parts[0]} et {parts[1]}'
    return ', '.join(parts[:-1]) + ' et ' + parts[-1]


def _prefix(audience, n):
    if n is None:
        return f'Parmi {audience}'
    return f'Parmi {audience} (n = {format_n(n)})'


def _category_bits(rows, attach_n):
    same_shown = len({row['shown'] for row in rows}) == 1
    if same_shown and not attach_n:
        return f'{_join([row["label"] for row in rows])} ({format_percent(rows[0]["shown"])})'
    parts = []
    for row in rows:
        extra = f', n = {format_n(row["n"])}' if attach_n and row['n'] is not None else ''
        parts.append(f'{row["label"]} ({format_percent(row["shown"])}{extra})')
    return _join(parts)


def _ranking_body(rows, audience, subject):
    visible = _visible(rows)
    leaders = _top_ties(visible)
    rest = [row for row in visible if row not in leaders]
    seconds = _top_ties(rest)
    named = leaders + seconds
    shared = _shared_n(named)
    attach_n = shared is None
    if len(leaders) == 1:
        head = f"{subject['singular']} est {_category_bits(leaders, attach_n)}"
    else:
        head = f"{subject['plural']} sont {_category_bits(leaders, attach_n)}"
    if seconds:
        head += f', devant {_category_bits(seconds, attach_n)}'
    parts = [f'{_prefix(audience, shared)}, {head}']
    masked = _masked_count(rows)
    if masked:
        parts.append(_masked_phrase(masked))
    # shortcut: the comparison clause cites leaders only, add seconds if the team wants that gap too
    return '. '.join(parts), leaders


def _find_pair(rows):
    false_row = next((row for row in rows if 'fausse' in row['label'].lower()), None)
    true_row = next((row for row in rows if 'vraie' in row['label'].lower()), None)
    return false_row, true_row


def _paired_body(rows, audience):
    # True and false acceptance stay in one sentence; a single side is never quoted.
    false_row, true_row = _find_pair(rows)
    if false_row is None or true_row is None or not _is_visible(false_row) or not _is_visible(true_row):
        text = ('Les acceptations des publications fausses et des publications vraies se lisent ensemble : '
                'l’une des deux n’est pas affichée, donc aucune n’est citée seule')
        masked = _masked_count(rows)
        if masked:
            text += f'. {_masked_phrase(masked)}'
        return text, []
    named = [false_row, true_row]
    shared = _shared_n(named)
    false_pct = format_percent(false_row['shown'])
    true_pct = format_percent(true_row['shown'])
    if shared is None:
        false_pct += f' (n = {format_n(false_row["n"])})' if false_row['n'] is not None else ''
        true_pct += f' (n = {format_n(true_row["n"])})' if true_row['n'] is not None else ''
    text = (f'{_prefix(audience, shared)}, l’acceptation moyenne des publications fausses est de '
            f'{false_pct} et celle des publications vraies est de {true_pct}')
    return text, named


def _headlines_body(rows, audience):
    # Fixed card order, not a ranking of behaviours.
    visible = [row for row in rows if _is_visible(row)]
    shared = _shared_n(visible)
    bits = []
    for row in visible:
        bit = f'{row["label"]} : {format_percent(row["shown"])}'
        if shared is None and row['n'] is not None:
            bit += f' (n = {format_n(row["n"])})'
        bits.append(bit)
    parts = [f'{_prefix(audience, shared)}, ' + ' ; '.join(bits)]
    masked = _masked_count(rows)
    if masked:
        parts.append(_masked_phrase(masked))
    return '. '.join(parts), visible


def _points(delta):
    shown = float(format(delta, '.1f'))
    if shown == 0:
        shown = 0.0
    text = format(shown, '.1f')
    if shown > 0:
        text = f'+{text}'
    unit = 'point' if abs(shown) == 1 else 'points'
    return f'{text} {unit}'


def _comparison_clause(cited, reference):
    if reference is None or not cited:
        return None
    by_label = {}
    for row in _as_rows(reference):
        by_label.setdefault(row['label'], row)
    bits = []
    for row in cited:
        ref = by_label.get(row['label'])
        # Both bases must be quotable. One missing side suppresses the whole clause.
        if ref is None or not _is_visible(ref):
            return None
        if row['n'] is not None and row['n'] < MIN_BASE:
            return None
        delta = float(format(row['shown'] - ref['shown'], '.1f'))
        bits.append(f'{row["label"]} {_points(delta)} ({format_percent(ref["shown"])})')
    listed = ', '.join(bits)
    return f'{COMPARISON_WORDING} : {listed} par rapport à l’ensemble'
