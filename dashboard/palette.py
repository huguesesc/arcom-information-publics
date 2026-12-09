"""Shared colours: one neutral default, distinct colours only when they encode something."""

NEUTRAL = '#12796C'
TEXT = '#233B35'
CONNECTOR = '#BCCAC4'

# 2023–2025 history chart: colour and symbol both identify the wave.
WAVE = {'2023': '#8A7562', '2025': '#12796C'}

# True vs false posts, used when several groups are compared on the same chart.
TRUE = '#12796C'
FALSE = '#B06F54'
POST_STATUS = {
    'Publications vraies': TRUE,
    'Publications fausses': FALSE,
}
POST_SYMBOL = {
    'Publications vraies': 'diamond',
    'Publications fausses': 'circle',
}

# Ordered judgment scale, reused in the diverging items chart.
JUDGMENT = {
    'Exacte': '#12796C',
    'Plutôt exacte': '#83B5A8',
    'Plutôt inexacte': '#CF9E88',
    'Inexacte': '#A96348',
}

# Same polarity for the certainty stacked bar.
CERTAINTY = {
    'Correct / certain': '#12796C',
    'Correct / incertain': '#83B5A8',
    'Incorrect / certain': '#A96348',
    'Incorrect / incertain': '#CF9E88',
}

# Age groups in the formats comparison: colour and symbol are stable, not positional.
AGE = {
    '15–24 ans': ('#12796C', 'circle'),
    '25–34 ans': ('#477EB2', 'diamond'),
    '35 ans et plus': ('#B08B50', 'square'),
}

# Ordered duration palette (long → short).
LENGTH = {
    'Plus de 20 min': '#12796C',
    '5 à 20 min': '#477EB2',
    'Moins de 5 min': '#B08B50',
}

LIVE = {
    'En direct': '#12796C',
    'Replay / différé': '#477EB2',
}

HOVERLABEL = dict(align='left', font=dict(family='Arial', size=12), namelength=-1)
