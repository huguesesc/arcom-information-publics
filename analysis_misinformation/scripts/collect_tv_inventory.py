"""Inspect the deliberately public OME dashboard; retain evidence of export availability."""
import json,csv,sys,hashlib
from urllib.parse import urlencode
from datetime import datetime,timezone
from acquire_sources import BASE,fetch
token='0d0d5f7d-6c27-4749-89bd-ad07fd437b5b'
host='https://barometre7kfudatm-metabase-barometre.functions.fnc.fr-par.scw.cloud'
url=f'{host}/api/public/dashboard/{token}'
try:
    data=json.loads(fetch(url,BASE/'sources/ome_public_dashboard_metadata.json'))
    cards=[]
    for item in data.get('dashcards',data.get('ordered_cards',[])):
        card=item.get('card') or {}
        if card: cards.append({'id':card.get('id'),'name':card.get('name'),'display':card.get('display'),'description':card.get('description')})
    (BASE/'outputs/ome_public_cards.json').write_text(json.dumps({'metadata_url':url,'cards':cards},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(cards,ensure_ascii=True))
    if '--cases' in sys.argv:
        query=urlencode({'parameters':json.dumps([{'id':'a2619a3e','type':'date/all-options','value':'2025-01-01~2025-12-31'}])})
        cases_url=f'{host}/api/public/dashboard/{token}/dashcard/3005/card/2252?{query}'
        path=BASE/'sources/ome_broadcast_cases_2025_snapshot.json'
        raw=fetch(cases_url,path)
        payload=json.loads(raw)
        records=payload.get('data',{}).get('rows')
        columns=payload.get('data',{}).get('cols')
        if records is None: raise RuntimeError(str(payload)[:700])
        names=[c['name'] for c in columns]
        visible=['start','channel_title','channel_program','clusters']
        keep=[(names.index(name),name) for name in visible if name in names]
        dates=[]
        with (BASE/'outputs/ome_broadcast_cases_2025_snapshot.csv').open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f); writer.writerow([name for _,name in keep])
            for row in records:
                writer.writerow([row[i] for i,_ in keep])
                if 'start' in names and row[names.index('start')]: dates.append(str(row[names.index('start')]))
        result={'source_url':cases_url,'retrieved_utc':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(raw).hexdigest(),'rows':len(records),'date_min':min(dates) if dates else None,'date_max':max(dates) if dates else None,'columns_exported':[name for _,name in keep],'rows_truncated':payload.get('data',{}).get('rows_truncated'),'warning':'Non-government public-dashboard snapshot. Rows may repeat a broadcast case across narratives. Not a census or prevalence denominator.'}
        (BASE/'outputs/ome_broadcast_cases_2025_metadata.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(result,ensure_ascii=True))
except Exception as error:
    (BASE/'outputs/ome_public_cards.json').write_text(json.dumps({'metadata_url':url,'error':str(error)},indent=2),encoding='utf-8')
    print(str(error))
