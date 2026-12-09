"""Factual metadata shared by plotted aggregates and their CSV exports.

Labels come from panel headings/definitions; codes refer to the raw adapters.
Wildcards denote response slots in the multiple-response files.
"""
from textwrap import wrap

WRAP = 68


WAVES = {
    '2023': ('Baromètre · édition 2024', '22 novembre–20 décembre 2023', 'POIDS03'),
    '2025': ('Baromètre · édition 2026', '16 juin–23 juillet 2025', 'POIDS'),
    'misinformation': ('Enquête fausses informations', '14–26 novembre 2025', 'POIDS'),
}
ALL = 'Répondants du filtre ; réponses valides à la question'
FAMILIES = {
    'channels': ('Canaux utilisés pour s’informer', ALL),
    'preferred': ('Canal préféré pour s’informer', 'Personnes s’informant régulièrement dans le filtre ; réponses valides'),
    'platforms': ('Réseaux et plateformes utilisés · usage général', ALL),
    'overlap': ('TV et réseaux : des usages qui se croisent', 'Répondants du filtre ; réponses valides TV et réseaux'),
    'formats': ('Formats privilégiés pour s’informer', ALL),
    'length': ('Longueur préférée selon le format', 'Personnes du filtre privilégiant ce format ; réponses valides'),
    'live': ('En direct ou à la demande ?', 'Personnes du filtre privilégiant ce format ; réponses valides'),
    'youtube_discovery': ('Premier mode cité', 'Répondants du filtre à la question sur l’information via YouTube'),
    'youtube_length': ('Quelle durée est privilégiée ?', 'Répondants du filtre à la question sur l’information via YouTube'),
    'acceptance': ('Acceptation moyenne des publications', 'Répondants du filtre / groupe ; moyenne par personne puis pondération'),
    'items': ('Jugements publication par publication', ALL),
    'certainty': ('Exactitude du jugement et certitude', 'Répondants du filtre ; moyenne par personne puis pondération'),
    'criteria': ('Critères de jugement déclarés', ALL),
    'banner': ('Fausses publications jugées exactes selon l’étiquette affichée', 'Jugements des fausses publications 1 à 6 ; présentation tirée au hasard'),
    'FAKE1': ('Exposition déclarée', ALL),
    'FAKE2': ('Réaction la plus fréquente', 'Personnes exposées dans le filtre ; réponses valides (FAKE1 ≠ 6)'),
    'FAKE3': ('Partage antérieur de fausses informations', ALL),
    'FAKE3B': ('Vérification avant partage', ALL),
}
COLUMNS = ['percent', 'n', 'unit', 'question_code', 'question_label',
           'survey', 'fieldwork', 'eligible_base', 'weighting']


def metadata(table, family, wave, codes):
    """Add columns without changing any estimate, row order or suppression."""
    survey, fieldwork, weighting = WAVES[wave]
    label, base = FAMILIES[family]
    return table.assign(unit='% pondéré', question_code=codes, question_label=label,
                        survey=survey, fieldwork=fieldwork, eligible_base=base,
                        weighting=weighting)


def customdata(table):
    """Wrap display text on a copy; exported metadata stays plain text."""
    display = table[COLUMNS].copy()
    for column in ['question_label', 'eligible_base']:
        display[column] = display[column].map(
            lambda value: '<br>'.join(wrap(value, width=WRAP, break_long_words=False,
                                          break_on_hyphens=False)))
    return display


def template(title='%{y}'):
    # Bold value first, then compact metadata lines; no early wrap.
    return ('<b>%{customdata[0]:.1f} %{customdata[2]}</b><br>' + title
            + '<br>Question : %{customdata[3]}'
            + '<br>%{customdata[4]}'
            + '<br>%{customdata[5]} · Terrain : %{customdata[6]}'
            + '<br>Base : %{customdata[7]}'
            + '<br>n valide non pondéré : %{customdata[1]} · Pondération : %{customdata[8]}'
            + '<extra></extra>')


def channel_metadata(table, wave):
    from data import CHANNELS
    codes = [f'NEWS1_R_{CHANNELS.index(c)+1}' if wave == '2023'
             else f'NEWS1_R5_{CHANNELS.index(c)+1}_*' for c in table.channel]
    return metadata(table, 'channels', wave, codes)


def acceptance_metadata(table):
    codes = ['CRED_1–7' if c == 'Publications fausses' else 'CRED_8–10'
             for c in table.channel]
    return metadata(table, 'acceptance', 'misinformation', codes)
