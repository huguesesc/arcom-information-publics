"""Validated adapters for two differently encoded ARCOM cross-sections.

No respondent identifiers are exported. Subtotal codes in the 2026 MULT
export are never interpreted as additional answers.
"""
from pathlib import Path
import hashlib
import json
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
CACHE = HERE / 'data' / 'snapshot.json'
SCHEMA_VERSION = 2
FILES = {
    '2023': ROOT / 'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx',
    '2025': ROOT / '2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv',
}
CHANNELS = ['Radio / podcasts', 'Télévision', 'Presse', 'Médias uniquement en ligne',
            'Moteurs de recherche', "Portails d’actualité", 'Réseaux sociaux',
            'Plateformes vidéo', 'IA conversationnelle']
PLATFORMS = ['Facebook', 'Instagram', 'X', 'TikTok', 'Snapchat', 'LinkedIn',
             'WhatsApp', 'Telegram', 'YouTube', 'Reddit', 'Discord', 'Twitch',
             'Threads', 'Bluesky', 'Autres plateformes']
AGES = ['15–24 ans', '25–34 ans', '35 ans et plus']
EDUCATION = ['Sous le bac', 'Bac', 'Supérieur (BTS/DUT inclus)']
SOURCE_URL = 'https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre'
# Online NEWS1 items have 133 routed/missing records in the 2023 release.
# Do not compare valid-only 2023 Internet bases with all-person 2025 bases.
HISTORY_CHANNELS = CHANNELS[:3]


def signature():
    return {k: [p.stat().st_mtime_ns, p.stat().st_size] for k, p in FILES.items()}


def numeric(series):
    return pd.to_numeric(series.astype('string').str.replace(',', '.', regex=False), errors='coerce')


def decode_mult(raw, prefix, valid_codes, required=True):
    cols = [c for c in raw if c.startswith(prefix + '_')]
    if not cols:
        raise ValueError(f'Colonnes absentes : {prefix}')
    a = raw[cols].apply(numeric)
    selected = a.where(a.isin(valid_codes))
    count = selected.notna().sum(axis=1)
    if (count > 1).any() or (required and (count != 1).any()):
        raise ValueError(f'{prefix} : réponse détaillée absente ou multiple ({count.value_counts().to_dict()})')
    return selected.bfill(axis=1).iloc[:, 0]


def prepare_wave(year):
    path = FILES[year]
    raw = (pd.read_excel(path, engine='openpyxl') if year == '2023' else
           pd.read_csv(path, sep=';', encoding='utf-8-sig', low_memory=False))
    required = ['RS1_R', 'POIDS03', 'RS2C_RECODE_AG_R', 'RS5_R'] if year == '2023' else [
        'RS1_R', 'POIDS', 'RS2C_RECODE_AGE']
    missing = set(required) - set(raw)
    if missing:
        raise ValueError(f'{year} : schéma incompatible, champs absents {missing}')
    out = pd.DataFrame(index=raw.index)
    out['weight'] = numeric(raw['POIDS03' if year == '2023' else 'POIDS'])
    if not (out.weight.notna().all() and np.isfinite(out.weight).all() and (out.weight > 0).all()):
        raise ValueError(f'{year} : poids absents, non finis ou non positifs')
    age = numeric(raw['RS2C_RECODE_AG_R' if year == '2023' else 'RS2C_RECODE_AGE'])
    if not age.isin(range(1, 8 if year == '2023' else 7)).all():
        raise ValueError(f'{year} : codes âge inconnus')
    out['age'] = age.map({1: AGES[0], 2: AGES[0], 3: AGES[1],
                          **{i: AGES[2] for i in range(4, 8)}})
    sex = numeric(raw.RS1_R)
    if not sex.isin([1, 2, 3]).all():
        raise ValueError(f'{year} : codes genre inconnus')
    out['gender'] = sex.map({1: 'Homme', 2: 'Femme', 3: 'Non binaire'})
    if year == '2023':
        edu = numeric(raw.RS5_R)
        mapping = {**{i: EDUCATION[0] for i in range(1, 5)}, 5: EDUCATION[1],
                   **{i: EDUCATION[2] for i in range(6, 10)}}
    else:
        edu = decode_mult(raw, 'RS5_R', [1, 3, 4, 5, 6, 7, 9, 10, 11])
        mapping = {**{i: EDUCATION[0] for i in [1, 3, 4, 5]}, 6: EDUCATION[1],
                   **{i: EDUCATION[2] for i in [7, 9, 10, 11]}}
    out['education'] = edu.map(mapping).fillna('Non renseigné')
    if (out.education == 'Non renseigné').any():
        raise ValueError(f'{year} : études absentes ou non reconnues')
    for i in range(1, 9 if year == '2023' else 10):
        f = (numeric(raw[f'NEWS1_R_{i}']) if year == '2023' else
             decode_mult(raw, f'NEWS1_R5_{i}', range(5, 11)) - 4)
        if not f.dropna().isin(range(1, 7)).all():
            raise ValueError(f'{year} : fréquence inattendue, canal {i}')
        out[f'channel_{i}'] = f
    if year == '2023':
        selected = raw[[f'FORMAT_R_{i}' for i in range(1, 5)]].apply(numeric)
        if not selected.notna().any(axis=1).all() or not selected.stack().dropna().isin([1, 2, 3, 4]).all():
            raise ValueError('FORMAT_R : réponse absente ou code inconnu')
        for i in range(1, 5):
            out[f'format_{i}'] = selected.eq(i).any(axis=1).astype(int)
        for i in [1, 2, 3]:
            field = f'FORMAT3_LR{i}_FORMAT3_{i}_R'
            out[f'length_{i}'] = numeric(raw[field])
            if not out[f'length_{i}'].dropna().isin([1, 2, 3]).all():
                raise ValueError(f'{field} : code inconnu')
            if not out[f'length_{i}'].notna().eq(out[f'format_{i}'].eq(1)).all():
                raise ValueError(f'{field} : routage inattendu')
        for i in [1, 3]:
            field = f'FORMAT2_LR{i}_FORMAT2_{i}_R'
            out[f'live_{i}'] = numeric(raw[field])
            if not out[f'live_{i}'].dropna().isin([1, 2]).all():
                raise ValueError(f'{field} : code inconnu')
            if not out[f'live_{i}'].notna().eq(out[f'format_{i}'].eq(1)).all():
                raise ValueError(f'{field} : routage inattendu')
    if year == '2025':
        out['preferred'] = decode_mult(raw, 'NEWS1BIS_R1', range(4, 13), required=False) - 3
        for i in range(1, 16):
            out[f'platform_{i}'] = decode_mult(raw, f'RSINFO_1_LR_R6_{i}', range(5, 13))
        for dest, origin, codes in [('youtube_discovery', 'YT2_R1', range(1, 7)),
                                    ('youtube_length', 'YT4_R', [1, 2, 3])]:
            out[dest] = numeric(raw[origin])
            if not out[dest].dropna().isin(codes).all():
                raise ValueError(f'{origin} : code inconnu')
        if not out.youtube_length.notna().eq(out.youtube_discovery.notna()).all():
            raise ValueError('Bases YouTube incohérentes')
    return out


def rebuild(cache=CACHE):
    before = signature()
    frames = {year: prepare_wave(year) for year in FILES}
    after = signature()
    if before != after:
        raise ValueError('Un fichier source a changé pendant la préparation. Réessayer.')
    payload = {
        'schema_version': SCHEMA_VERSION,
        'prepared_utc': datetime.now(timezone.utc).isoformat(),
        'signature': after,
        'source_url': SOURCE_URL,
        'files': {year: {'name': p.name, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(),
                         'n': len(frames[year])} for year, p in FILES.items()},
        'waves': {year: json.loads(frame.to_json(orient='records')) for year, frame in frames.items()},
    }
    cache.parent.mkdir(parents=True, exist_ok=True)
    temp = cache.with_suffix('.tmp')
    temp.write_text(json.dumps(payload, ensure_ascii=False), encoding='utf-8')
    os.replace(temp, cache)  # failed validation never replaces the last valid snapshot
    return payload


def load_snapshot(force=False):
    if not force and CACHE.exists():
        payload = json.loads(CACHE.read_text(encoding='utf-8'))
        if payload.get('schema_version') == SCHEMA_VERSION and payload['signature'] == signature():
            return payload
    return rebuild()


def filter_rows(frame, age='Tous', education='Tous', gender='Tous'):
    result = frame
    for field, value in [('age', age), ('education', education), ('gender', gender)]:
        if value != 'Tous':
            result = result[result[field] == value]
    return result


def estimate(frame, field, accepted, min_n=50):
    valid = frame[field].notna()
    n = int(valid.sum())
    denominator = float(frame.loc[valid, 'weight'].sum())
    numerator = float(frame.loc[valid & frame[field].isin(accepted), 'weight'].sum())
    rate = 100 * numerator / denominator if denominator else None
    return dict(n=n, weight_base=denominator, weight_numerator=numerator,
                percent=rate if n >= min_n else None, suppressed=n < min_n)


def channel_table(frame, weekly=False):
    return pd.DataFrame([dict(channel=label, **estimate(frame, f'channel_{i}',
        [1, 2, 3] if weekly else [1, 2])) for i, label in enumerate(CHANNELS, 1)
        if f'channel_{i}' in frame])


if __name__ == '__main__':
    p = rebuild()
    print(json.dumps({k: v for k, v in p.items() if k != 'waves'}, ensure_ascii=False, indent=2))
