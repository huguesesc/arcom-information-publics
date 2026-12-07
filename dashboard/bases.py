"""Lightweight base notes built from existing estimates; no rate calculations."""
import streamlit as st
from hover import FAMILIES, WAVES

CONDITIONAL = {'preferred', 'length', 'live', 'youtube_discovery', 'youtube_length', 'FAKE2'}
RULE = 'n < 50 : pourcentage masqué (règle du projet, pas une règle ARCOM)'


def base_note(table, total, filtered, family, wave, label='channel', *,
              per_row=False, missing=None):
    """Display unweighted counts, routing and the estimates' suppression flags.

    `total` is the released wave size, `filtered` the sidebar selection size.
    Grouped tables retain their own n; never sum repeated response categories.
    Missing counts are supplied only where the panel already computes them.
    """
    rows = table[[label, 'n', 'suppressed']].drop_duplicates()
    counts = rows.n.astype(int)
    if per_row or counts.nunique() > 1:
        valid = ' ; '.join(f'{r[label]} : n={int(r.n)}' for _, r in rows.iterrows())
    else:
        valid = f'n={int(counts.iloc[0])}' if len(counts) else 'aucune ligne'
    context = 'enquête fausses informations' if wave == 'misinformation' else f'terrain {wave}'
    first = (f'Échantillon total de l’enquête ({context}) : N={total} · '
             f'Public filtré : N={filtered} · Base valide de la question : {valid}')
    if missing is not None:
        first += f' · Non-réponses / hors base : {missing}'
    eligible = FAMILIES[family][1] if family in CONDITIONAL else 'sans condition supplémentaire'
    second = f'Base conditionnelle : {eligible} · Taux pondérés ({WAVES[wave][2]}) · {RULE}'
    masked = rows[rows.suppressed]
    if len(masked):
        second += ' · Lignes masquées : ' + ' ; '.join(
            f'{r[label]} (n={int(r.n)})' for _, r in masked.iterrows())
    st.caption(first + '  \n' + second)
