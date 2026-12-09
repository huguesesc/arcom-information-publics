"""Tableaux de la version « note » du tableau de bord : purement descriptifs.

Pourcentages pondérés (POIDS03 pour le terrain 2023, POIDS pour 2025 et pour l'enquête
fausses informations) ; un groupe de moins de 50 personnes n'affiche aucun pourcentage.
Aucune régression, aucun intervalle de confiance, aucun test statistique.
"""
import pandas as pd
from data import AGES, CHANNELS, PLATFORMS, estimate
from hover import metadata, channel_metadata
import judgments_data as jd
from formats import FORMATS, LENGTHS, preference_table, distribution

TREND_CHANNELS = ['Télévision', 'Radio / podcasts', 'Presse']
DAILY_CHANNELS = ['Télévision', 'Réseaux sociaux', 'Plateformes vidéo', 'Moteurs de recherche',
                  'Radio / podcasts', 'Presse']
PREFERRED_CHANNELS = ['Télévision', 'Réseaux sociaux', 'Radio / podcasts', 'Presse',
                      'Moteurs de recherche', 'Plateformes vidéo']
PLATFORMS_SHOWN = ['Instagram', 'Snapchat', 'TikTok', 'YouTube', 'WhatsApp', 'Facebook', 'X']
GROUP_CHANNELS = ['Télévision', 'Radio / podcasts', 'Presse', 'Réseaux sociaux', 'Plateformes vidéo']

MEASURES = {
    'Exposé à de fausses informations au moins chaque semaine': ('FAKE1', [1, 2, 3]),
    'A déjà partagé une fausse information (sciemment ou non)': ('FAKE3', [1, 2]),
    'Vérifie systématiquement avant de partager': ('FAKE3B', [1]),
}
CORRECT_FALSE_SHARE = 'Fausses publications jugées fausses'
BANNER = {1: 'Bandeau de vérification', 2: 'Note de la communauté', 3: 'Sans étiquette'}


ALL_AGES = 'Tous âges'


def select_age(frame, age):
    return frame if age == ALL_AGES else frame[frame.age == age]


def _sorted(table):
    """Plus grande barre en haut ; les pourcentages masqués (n < 50) en bas."""
    return table.sort_values('percent', ascending=False, na_position='last', kind='stable').reset_index(drop=True)


def daily_channels(frame, year):
    """Canaux utilisés chaque jour pour s’informer, pour le public choisi (barres simples)."""
    rows = [dict(row=channel, **estimate(frame, f'channel_{i}', [1, 2]))
            for i, channel in enumerate(CHANNELS, 1) if f'channel_{i}' in frame]
    return _sorted(channel_metadata(pd.DataFrame(rows).rename(columns={'row': 'channel'}), year)).rename(columns={'channel': 'row'})


def preferred_channels(frame):
    """Canal préféré pour s’informer (terrain 2025 seulement)."""
    rows = [dict(row=c, **estimate(frame, 'preferred', [i])) for i, c in enumerate(CHANNELS, 1)]
    return _sorted(metadata(pd.DataFrame(rows), 'preferred', '2025', 'NEWS1BIS_R1_*'))


def platforms_daily(frame):
    """Réseaux et plateformes utilisés chaque jour, usage général (terrain 2025 seulement)."""
    rows = [dict(row=p, **estimate(frame, f'platform_{i}', [5, 6])) for i, p in enumerate(PLATFORMS, 1)]
    return _sorted(metadata(pd.DataFrame(rows), 'platforms', '2025',
                            [f'RSINFO_1_LR_R6_{i}_*' for i in range(1, len(rows) + 1)]))


def formats_preferred(frame):
    """Format privilégié pour s’informer (terrain 2023 seulement), une barre par format."""
    t = preference_table(frame).rename(columns={'channel': 'row'})
    return _sorted(metadata(t, 'formats', '2023', 'FORMAT_R_1–4'))


def video_length(frame):
    """Durée préférée pour une vidéo d’information (terrain 2023), parmi ceux qui privilégient la vidéo."""
    return distribution(frame, 'length_3', LENGTHS, 'vidéo')


def youtube_length_one(frame):
    """Durée préférée pour s’informer sur YouTube (terrain 2025)."""
    return distribution(frame, 'youtube_length', LENGTHS, 'YouTube')


def trend(frames):
    """Usage quotidien 2023 et 2025 : télévision, radio, presse, tous âges et par âge."""
    parts = []
    for year in ['2023', '2025']:
        rows = []
        for group in ['Tous âges'] + AGES:
            frame = frames[year]
            sub = frame if group == 'Tous âges' else frame[frame.age == group]
            for channel in TREND_CHANNELS:
                i = CHANNELS.index(channel) + 1
                rows.append(dict(row=f'{channel} · {group}', channel=channel, group=group,
                                 n_group=len(sub), **estimate(sub, f'channel_{i}', [1, 2])))
        parts.append(channel_metadata(pd.DataFrame(rows), year).assign(wave=year))
    return pd.concat(parts, ignore_index=True)


def age_table(frame, items, kind):
    """Terrain 2025 par tranche d'âge : usage quotidien, canal préféré ou plateformes."""
    rows = []
    for age in AGES:
        sub = frame[frame.age == age]
        for item in items:
            if kind == 'daily':
                field, accepted = f'channel_{CHANNELS.index(item) + 1}', [1, 2]
            elif kind == 'preferred':
                field, accepted = 'preferred', [CHANNELS.index(item) + 1]
            else:
                field, accepted = f'platform_{PLATFORMS.index(item) + 1}', [5, 6]
            rows.append(dict(row=item, series=f'{age} · n={len(sub)}', age=age,
                             **estimate(sub, field, accepted)))
    table = pd.DataFrame(rows)
    if kind == 'daily':
        return metadata(table, 'channels', '2025', [f'NEWS1_R5_{CHANNELS.index(r) + 1}_*' for r in table.row])
    if kind == 'preferred':
        return metadata(table, 'preferred', '2025', 'NEWS1BIS_R1_*')
    return metadata(table, 'platforms', '2025', [f'RSINFO_1_LR_R6_{PLATFORMS.index(r) + 1}_*' for r in table.row])


def formats_by_age(frame):
    """Terrain 2023 : format privilégié (le premier cité) par tranche d'âge."""
    parts = []
    for age in AGES:
        sub = frame[frame.age == age]
        t = preference_table(sub).rename(columns={'channel': 'row'})
        parts.append(t.assign(series=f'{age} · n={len(sub)}', age=age))
    return metadata(pd.concat(parts, ignore_index=True), 'formats', '2023', 'FORMAT_R_1–4')


def video_length_by_age(frame):
    from formats import LENGTHS
    parts = [distribution(frame[frame.age == age], 'length_3', LENGTHS, f'{age} · vidéo') for age in AGES]
    return pd.concat(parts, ignore_index=True)


def youtube_length(frame):
    from formats import LENGTHS
    parts = [distribution(frame, 'youtube_length', LENGTHS, 'Tous âges · YouTube')]
    parts += [distribution(frame[frame.age == age], 'youtube_length', LENGTHS, f'{age} · YouTube')
              for age in ['15–24 ans', '35 ans et plus']]
    return pd.concat(parts, ignore_index=True)


def exposure_by_age(full):
    """Exposition, partage, vérification : enquête fausses informations, par âge."""
    parts = []
    for age in jd.AGES:
        sub = full[full.age == age]
        for label, (field, accepted) in MEASURES.items():
            t = pd.DataFrame([dict(row=age + f' · n={len(sub)}', series=label, **estimate(sub, field, accepted))])
            parts.append(metadata(t, field, 'misinformation', field))
    return pd.concat(parts, ignore_index=True)


def _correct_false_share(frame):
    return pd.concat([frame[f'CRED_{i}'].isin([3, 4]).astype(float) for i in range(1, 8)], axis=1).mean(axis=1)


def by_preferred_channel(full):
    """Par canal préféré : exposition hebdomadaire et part de fausses publications jugées fausses."""
    parts = []
    for channel in GROUP_CHANNELS:
        sub = full[full.preferred == channel]
        row = f'{channel} · n={len(sub)}'
        expo = pd.DataFrame([dict(row=row, series=list(MEASURES)[0], **estimate(sub, 'FAKE1', [1, 2, 3]))])
        parts.append(metadata(expo, 'FAKE1', 'misinformation', 'FAKE1'))
        ok = pd.DataFrame([dict(row=row, series=CORRECT_FALSE_SHARE,
                                **jd.mean_result(sub, _correct_false_share(sub)))])
        parts.append(metadata(ok, 'items', 'misinformation', 'CRED_1–7'))
    return pd.concat(parts, ignore_index=True)


def banner_long(full):
    """Une ligne par personne et par fausse publication 1 à 6 (étiquette tirée au hasard)."""
    parts = []
    for i in range(1, 7):
        valid = full[f'CRED_{i}'].notna() & full[f'FC_{i}'].isin(list(BANNER))
        parts.append(pd.DataFrame(dict(
            item=i, claim=jd.SHORT_ITEMS[i - 1], label=full.loc[valid, f'FC_{i}'].map(BANNER),
            weight=full.loc[valid, 'weight'], accepted=full.loc[valid, f'CRED_{i}'].le(2).astype(float))))
    return pd.concat(parts, ignore_index=True)


def _rate(sub):
    n = len(sub)
    base = float(sub.weight.sum())
    num = float((sub.weight * sub.accepted).sum())
    return dict(n=n, weight_base=base, weight_numerator=num,
                percent=100 * num / base if n >= 50 and base else None, suppressed=n < 50)


def banner_pooled(full):
    long = banner_long(full)
    t = pd.DataFrame([dict(row=label, **_rate(long[long.label == label])) for label in BANNER.values()])
    return metadata(t, 'banner', 'misinformation', 'CRED_1–6 × FACTCHECKING_1–6')


def banner_by_post(full, labels=tuple(BANNER.values())):
    long = banner_long(full)
    rows = [dict(row=claim, series=label, **_rate(long[(long.claim == claim) & (long.label == label)]))
            for claim in jd.SHORT_ITEMS[:6] for label in labels]
    return metadata(pd.DataFrame(rows), 'banner', 'misinformation', 'CRED_i × FACTCHECKING_i')
