"""Save selected official contextual sources and downloadable evidence."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import json,hashlib
from datetime import datetime,timezone
from acquire_sources import BASE,fetch

PAGES=[
 ('arcom_misinformation_page','https://www.arcom.fr/se-documenter/etudes-et-donnees/etudes-bilans-et-rapports-de-larcom/les-francais-et-les-fausses-informations'),
 ('insee_false_information_2023','https://www.insee.fr/fr/statistiques/8616815?sommaire=8616883'),
 ('arcom_platforms_2026','https://www.arcom.fr/se-documenter/etudes-et-donnees/etudes-bilans-et-rapports-de-larcom/lutte-contre-la-manipulation-de-linformation-sur-les-plateformes-en-ligne-bilan-2026'),
 ('viginum_reports','https://api.github.com/repos/VIGINUM-FR/Rapports-Techniques/git/trees/main?recursive=1'),
 ('science_feedback_datasets','https://science.feedback.org/tag/datasets/'),
]

def task(item):
    name,url=item
    path=BASE/'sources'/(name+('.json' if 'api.github' in url else '.html'))
    try:
        data=fetch(url,path)
        links=[]
        if path.suffix=='.html':
            soup=BeautifulSoup(data,'html.parser')
            for a in soup.select('a[href]'):
                href=urljoin(url,a['href'])
                if any(x in href.lower() for x in ['.pdf','.xlsx','.csv','github','observatoire']): links.append({'label':a.get_text(' ',strip=True),'url':href})
        result={'name':name,'url':url,'path':str(path.relative_to(BASE)),'retrieved_utc':datetime.now(timezone.utc).isoformat(),'sha256':hashlib.sha256(data).hexdigest(),'links':links}
        print(json.dumps(result,ensure_ascii=True),flush=True)
        return result
    except Exception as error: return {'name':name,'url':url,'error':str(error)}

with ThreadPoolExecutor(max_workers=4) as pool: result=list(pool.map(task,PAGES))
(BASE/'sources'/'context_manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
