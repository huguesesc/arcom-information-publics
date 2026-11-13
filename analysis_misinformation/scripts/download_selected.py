"""Resume large downloads instead of discarding interrupted transfers."""
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import quote
from concurrent.futures import ThreadPoolExecutor
import json,hashlib,time
from datetime import datetime,timezone
from acquire_sources import BASE

def download(item):
    url,path=item
    path=BASE/path
    path.parent.mkdir(parents=True,exist_ok=True)
    part=path.with_suffix(path.suffix+'.part')
    if not path.exists():
        for attempt in range(10):
            offset=part.stat().st_size if part.exists() else 0
            try:
                headers={'User-Agent':'AMSE-academic-research/1.0'}
                if offset: headers['Range']=f'bytes={offset}-'
                with urlopen(Request(url,headers=headers),timeout=60) as response:
                    append=offset>0 and response.status==206
                    expected=int(response.headers.get('Content-Length','0'))
                    written=0
                    with part.open('ab' if append else 'wb') as f:
                        while True:
                            block=response.read(256*1024)
                            if not block: break
                            f.write(block); written+=len(block)
                    if expected and written!=expected: raise RuntimeError(f'Incomplete: {written}/{expected}')
                part.replace(path)
                break
            except Exception as error:
                print(f'Attempt {attempt+1}: {path.name} at {part.stat().st_size if part.exists() else 0} bytes: {error}',flush=True)
                time.sleep(1)
        else: return {'url':url,'path':str(path.relative_to(BASE)),'error':'Download attempts exhausted'}
    data=path.read_bytes()
    result={'url':url,'path':str(path.relative_to(BASE)),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'retrieved_utc':datetime.now(timezone.utc).isoformat()}
    print(json.dumps(result,ensure_ascii=True),flush=True)
    return result

if __name__=='__main__':
    metadata=json.loads((BASE/'sources/arcom_misinformation_metadata.json').read_text(encoding='utf-8'))
    jobs=[]
    for resource in metadata['resources']:
        if 'Base anonymis' not in resource['title']: continue
        level='tradeoff' if 'trade-off' in resource['title'] else 'individual'
        jobs.append((resource['url'],Path(f'sources/arcom_misinformation_2026_{level}_data.xlsx')))
    jobs += [
      ('https://www.arcom.fr/sites/default/files/2026-03/Arcom_Etude_Fausses_Informations_0.pdf',Path('documentation/arcom_misinformation_2026_report.pdf')),
      ('https://www.arcom.fr/sites/default/files/2026-01/Arcom-les-francais-et-information-2eme-edition-2026.pdf',Path('documentation/arcom_barometer_2026_report.pdf')),
      ('https://www.insee.fr/fr/statistiques/fichier/8616815/NUM25-F8.xlsx',Path('sources/insee_false_information_2023.xlsx')),
      ('https://www.arcom.fr/sites/default/files/2026-03/Arcom_Bilan_Lutee_Manipulation_Information.pdf',Path('documentation/arcom_platforms_2026_report.pdf')),
    ]
    tree=json.loads((BASE/'sources/viginum_reports.json').read_text(encoding='utf-8'))
    for entry in tree.get('tree',[]):
        if entry['path'].endswith('.csv'):
            name='viginum_rrn_domains.csv' if 'NDD_RRN' in entry['path'] else 'viginum_portal_kombat_domains.csv'
            jobs.append(('https://raw.githubusercontent.com/VIGINUM-FR/Rapports-Techniques/main/'+quote(entry['path']),Path('sources')/name))
    with ThreadPoolExecutor(max_workers=4) as pool: result=list(pool.map(download,jobs))
    (BASE/'sources/selected_download_manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
