"""Fetch official ARCOM documentation. Keep metadata, hashes and retrieval times."""
from pathlib import Path
import csv,hashlib,json,time,urllib.request,sys
from datetime import datetime,timezone
from concurrent.futures import ThreadPoolExecutor

BASE=Path(__file__).resolve().parents[1]
API='https://www.data.gouv.fr/api/1/datasets/les-francais-et-linformation-barometre/'
for folder in ['documentation','sources','outputs']: (BASE/folder).mkdir(parents=True,exist_ok=True)

def fetch(url,path):
    if path.exists():
        return path.read_bytes()
    last=None
    for attempt in range(3):
        try:
            request=urllib.request.Request(url,headers={'User-Agent':'AMSE-academic-research/1.0'})
            with urllib.request.urlopen(request,timeout=35) as response: data=response.read()
            path.write_bytes(data)
            return data
        except Exception as error:
            last=error
            print(f'Retry {attempt+1}: {url}: {error}',flush=True)
            time.sleep(1)
    raise RuntimeError(f'{url}: {last}')

def main():
    misinformation='--misinformation' in sys.argv
    api=API if not misinformation else 'https://www.data.gouv.fr/api/1/datasets/les-francais-et-les-fausses-informations/'
    metadata_path=BASE/'sources'/('arcom_dataset_metadata.json' if not misinformation else 'arcom_misinformation_metadata.json')
    metadata=json.loads(fetch(api,metadata_path))
    print(metadata['description'].encode('ascii','replace').decode(),flush=True)
    resources=[r for r in metadata['resources'] if misinformation or r.get('type')=='documentation']
    def download(resource):
        title=resource['title']; fmt=resource.get('format','').lower()
        year='2026' if '2026' in title else '2024'
        role='dictionary' if fmt=='xlsx' else ('questionnaire' if 'questionnaire' in title.lower() else 'guide')
        if misinformation:
            level='tradeoff' if 'trade-off' in title.lower() else 'individual'
            role='dictionary' if 'datamap' in title.lower() else ('guide' if fmt=='pdf' else 'data')
            name=f'arcom_misinformation_2026_{level}_{role}.{fmt}'
        else: name=f'arcom_{year}_{role}.{fmt}'
        path=BASE/('documentation' if role!='data' else 'sources')/name
        data=fetch(resource['url'],path)
        entry={'resource_id':resource['id'],'title':title,'url':resource['url'],'resource_last_modified':resource.get('last_modified'),'retrieved_utc':datetime.now(timezone.utc).isoformat(),'path':str(path.relative_to(BASE)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}
        print(json.dumps(entry,ensure_ascii=True),flush=True)
        return entry
    with ThreadPoolExecutor(max_workers=3) as pool: entries=list(pool.map(download,resources))
    manifest='documentation_manifest.json' if not misinformation else 'misinformation_manifest.json'
    (BASE/'sources'/manifest).write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Documentation files:',len(entries),flush=True)

if __name__=='__main__': main()
