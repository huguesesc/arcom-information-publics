"""Independent respondent-weighted adapter for the November 2025 study."""
from pathlib import Path
from datetime import datetime, timezone
import csv
import hashlib
import json
import os
import numpy as np
import pandas as pd
from openpyxl import load_workbook
from data import ROOT, HERE, EDUCATION, CHANNELS, estimate

RAW = ROOT / 'analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx'
CACHE = HERE / 'data/judgments.json'
DICTIONARY = ROOT / 'analysis_misinformation/documentation/arcom_misinformation_2026_individual_dictionary.xlsx'
LABELS = ROOT / 'analysis_misinformation/outputs/decoded_dictionary.csv'
URL = 'https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations'
AGES = ['15–24 ans', '25–34 ans', '35–44 ans', '45–59 ans', '60 ans et plus']
CRITERIA = ['La source', 'Présentation / titre / photo', 'Images / vidéo', 'Élément de fact-checking',
            'Sujet de l’information', 'Qualité de rédaction', 'Connaissances personnelles', 'Autre']
SHORT_ITEMS = ['Soignants et vaccination', 'Cartes météo de TF1', 'Éoliennes et microfibres',
               'Prêt de véhicule', 'Manifestation à Londres', 'Zelensky et aide internationale',
               'Publicités dans WhatsApp', 'Australie et réseaux sociaux',
               'Tests dans la boxe', 'Achat de voix en Moldavie']


def signature():
    return {p.name: [p.stat().st_mtime_ns, p.stat().st_size] for p in [RAW, DICTIONARY, LABELS]}


def rebuild(cache=CACHE):
    before = signature()
    fields = ['RECORD', 'POIDS', 'RS1', 'RS2C', 'RS5', 'NEWS1BIS','FAKE1','FAKE2','FAKE3','FAKE3B'] + [
        f'{prefix}_{i}' for prefix in ['CRED', 'DEG'] for i in range(1, 11)] + [
        f'{prefix}_{i}' for prefix in ['CRITEVAL', 'CRITEVAL_BASETOTALE'] for i in range(1, 9)] + [
        f'FACTCHECKING_{i}' for i in range(1, 11)]
    book = load_workbook(RAW, read_only=True, data_only=True)
    try:
        it = book['RECORDS'].values
        header = next(it)
        pos = {f: header.index(f) for f in fields}
        records = [{f: row[i] for f, i in pos.items()} for row in it if row[pos['RECORD']] is not None]
    finally:
        book.close()
    raw = pd.DataFrame(records)
    for c in raw:
        raw[c] = pd.to_numeric(raw[c].astype('string').str.replace(',', '.', regex=False), errors='raise')
    if raw.RECORD.duplicated().any() or raw.RECORD.isna().any():
        raise ValueError('Identifiants manquants ou dupliqués')
    if not (raw.POIDS.notna().all() and np.isfinite(raw.POIDS).all() and raw.POIDS.gt(0).all()):
        raise ValueError('Poids manquants ou invalides')
    for c, allowed in [('RS1',[1,2,3]), ('RS2C',range(1,8)), ('RS5',range(1,10))]:
        if not raw[c].isin(allowed).all():
            raise ValueError(f'{c} : code inconnu')
    if not raw.NEWS1BIS.dropna().isin(range(1,10)).all():
        raise ValueError('Canal préféré inconnu')
    out = pd.DataFrame({'weight':raw.POIDS,
        'age':raw.RS2C.map({1:AGES[0],2:AGES[0],3:AGES[1],4:AGES[2],5:AGES[3],6:AGES[4],7:AGES[4]}),
        'education':raw.RS5.map({**{i:EDUCATION[0] for i in range(1,5)},5:EDUCATION[1],
                                **{i:EDUCATION[2] for i in range(6,10)}}),
        'gender':raw.RS1.map({1:'Homme',2:'Femme',3:'Non binaire'}),
        'preferred':raw.NEWS1BIS.map(dict(enumerate(CHANNELS,1))).fillna('Non renseigné')})
    for field,codes in [('FAKE1',range(1,7)),('FAKE2',range(1,7)),('FAKE3',range(1,5)),('FAKE3B',range(1,5))]:
        if not raw[field].dropna().isin(codes).all() or (field!='FAKE2' and raw[field].isna().any()):
            raise ValueError(f'{field}: invalid responses')
        out[field]=raw[field]
    if not raw.FAKE2.isna().eq(raw.FAKE1.eq(6)).all():
        raise ValueError('Unexpected FAKE2 routing')
    # Randomised presentation: 1 = fact-check banner, 2 = community note, 3 = no label.
    for i in range(1,11):
        col = f'FACTCHECKING_{i}'
        if not raw[col].isin([1,2,3]).all():
            raise ValueError(f'{col} : code inconnu')
        out[f'FC_{i}'] = raw[col]
    for prefix in ['CRED','DEG']:
        for i in range(1,11):
            col = f'{prefix}_{i}'
            if not raw[col].isin([1,2,3,4]).all():
                raise ValueError(f'{col} : jugement absent ou code inconnu')
            out[col] = raw[col]
    for i in range(1,9):
        detailed, total = raw[f'CRITEVAL_{i}'], raw[f'CRITEVAL_BASETOTALE_{i}']
        if not detailed.dropna().isin([1,2,3]).all() or not total.isin([1,2,3,4]).all():
            raise ValueError('Critères : code inconnu')
        if not detailed.fillna(4).eq(total).all():
            raise ValueError('Critères : le non-cité fourni ne réconcilie pas les absences brutes')
        out[f'criterion_{i}'] = total
    ranks = out[[f'criterion_{i}' for i in range(1,9)]]
    if not ranks.eq(1).sum(axis=1).eq(1).all():
        raise ValueError('Critères : rang 1 non unique ou absent')
    labels = {}
    with LABELS.open(encoding='utf-8-sig') as handle:
        for row in csv.DictReader(handle):
            if (row['source_file'] == DICTIONARY.name and row['variable_or_label_set']=='C_DDATE'
                    and row['kind']=='LABEL' and row['code'].isdigit() and 1 <= int(row['code']) <= 10):
                labels[row['code']] = row['text']
    if len(labels) != 10:
        raise ValueError('Libellés des dix publications incomplets')
    if signature() != before:
        raise ValueError('Les sources ont changé pendant la préparation')
    payload = {'schema_version':1,'signature':before,'prepared_utc':datetime.now(timezone.utc).isoformat(),
               'source_url':URL,'source_sha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),
               'dictionary_sha256':hashlib.sha256(DICTIONARY.read_bytes()).hexdigest(),
               'labels':labels,'records':json.loads(out.to_json(orient='records'))}
    cache.parent.mkdir(exist_ok=True, parents=True)
    tmp = cache.with_suffix('.tmp')
    tmp.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
    os.replace(tmp,cache)
    return payload


# Colonnes que le cache doit contenir. Un cache écrit par une ancienne version du code
# (ou incomplet) est reconstruit depuis le fichier officiel, même si sa signature correspond.
REQUIRED_COLUMNS = (['FAKE3B'] + [f'CRED_{i}' for i in range(1, 11)] + [f'DEG_{i}' for i in range(1, 11)]
                    + [f'FC_{i}' for i in range(1, 11)])


def missing_columns(payload):
    records = payload.get('records') or []
    if not records:
        return list(REQUIRED_COLUMNS)
    first = records[0]
    return [c for c in REQUIRED_COLUMNS if c not in first]


def load_snapshot(force=False):
    if not force and CACHE.exists():
        try:
            payload=json.loads(CACHE.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            payload=None
        if (isinstance(payload, dict) and payload.get('schema_version')==1 and payload.get('signature')==signature()
                and not missing_columns(payload)):
            return payload
    return rebuild()


def mean_result(frame, values):
    # One mean per respondent, then weights across respondents. n is people.
    f=frame[['weight']].copy()
    f['value']=values
    valid=f.value.notna()
    n=int(valid.sum())
    base=float(f.loc[valid,'weight'].sum())
    numerator=float((f.loc[valid,'weight']*f.loc[valid,'value']).sum())
    return dict(n=n,weight_base=base,weight_numerator=numerator,
                percent=100*numerator/base if n>=50 and base else None,suppressed=n<50)


def acceptance(frame):
    return pd.DataFrame([dict(channel=label, **mean_result(frame,
        frame[[f'CRED_{i}' for i in items]].le(2).mean(axis=1)))
        for label,items in [('Publications fausses',range(1,8)),('Publications vraies',range(8,11))]])


def correctness(frame, items):
    states={name:[] for name in ['Correct / certain','Correct / incertain','Incorrect / certain','Incorrect / incertain']}
    for i in items:
        correct=frame[f'CRED_{i}'].ge(3) if i<=7 else frame[f'CRED_{i}'].le(2)
        certain=frame[f'DEG_{i}'].le(2)
        for name,mask in [('Correct / certain',correct & certain),('Correct / incertain',correct & ~certain),
                          ('Incorrect / certain',~correct & certain),('Incorrect / incertain',~correct & ~certain)]:
            states[name].append(mask.astype(float))
    return pd.DataFrame([dict(channel=name,**mean_result(frame,pd.concat(parts,axis=1).mean(axis=1)))
                         for name,parts in states.items()])


if __name__=='__main__':
    snapshot=rebuild()
    print('Prepared judgments:',len(snapshot['records']),'respondents')
