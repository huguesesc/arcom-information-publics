"""Build an inspectable source inventory and data dictionary from downloaded sources."""
from pathlib import Path
from collections import Counter
import csv,json,hashlib
from openpyxl import load_workbook
from acquire_sources import BASE

rows=[
 {'source':'ARCOM misinformation survey','authority':'French independent public authority','type':'Weighted individual survey and selected-post experiment','period':'Fieldwork 14-26 November 2025; published March 2026','available':'2001 individuals, 2340 columns; 20010 person-item rows in a second file','status':'Downloaded and first descriptive analysis executed','use':'Reported exposure, sharing and verification; judgments of false/true posts; demographic and preferred-news-source comparisons','limit':'Exposure is not attributed to a medium. All test posts use social-media formats. No estimate of general content prevalence.','url':'https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations'},
 {'source':'ARCOM information barometer','authority':'French independent public authority','type':'Repeated cross-sectional surveys','period':'2023 and 2025 fieldwork; releases labelled 2024 and 2026','available':'3346 and 3377 observations; five documentation files recovered','status':'Existing data retained; dictionaries, guides and 2024 questionnaire downloaded','use':'News use, trust, media reliability perceptions and habits','limit':'Question wording, bases and schema require harmonisation. No panel link between waves.','url':'https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre'},
 {'source':'INSEE false information online','authority':'French national statistical institute','type':'Published aggregate tables from household ICT survey','period':'2023 observations, published October 2025; contextual comparison with 2021','available':'XLSX tables on reported exposure, checking methods and reasons for not checking','status':'Downloaded','use':'Official benchmark by age, qualification, sex and intensity of internet use','limit':'Internet users aged 15+, France excluding Mayotte. Subjective identification, not fact-checked content. No TV comparison.','url':'https://www.insee.fr/fr/statistiques/8616815?sommaire=8616883'},
 {'source':'VIGINUM technical reports and campaign domain lists','authority':'French government service, SGDSN','type':'Campaign/infrastructure indicators, CSV and structured technical reports','period':'RRN and Portal Kombat releases; snapshots retained','available':'Two domain CSVs and GitHub repository metadata','status':'Downloaded','use':'Concrete case studies of identified foreign digital interference','limit':'Identified campaigns and domains, not population exposure or all false information. No TV denominator.','url':'https://github.com/VIGINUM-FR/Rapports-Techniques'},
 {'source':'ARCOM platform manipulation report 2026','authority':'French independent public authority','type':'Regulatory and platform-transparency report','period':'Published March 2026','available':'79-page PDF','status':'Downloaded','use':'Regulatory context and platform measures for the information note','limit':'Moderation measures and platform disclosures do not establish misinformation prevalence.','url':'https://www.arcom.fr/se-documenter/etudes-et-donnees/etudes-bilans-et-rapports-de-larcom/lutte-contre-la-manipulation-de-linformation-sur-les-plateformes-en-ligne-bilan-2026'},
 {'source':'OME / Science Feedback / QuotaClimat / Data for Good','authority':'Non-government organisations','type':'Human-reviewed monitoring of climate misinformation on TV and radio','period':'Downloaded case snapshot covers January-August 2025','available':'Public dashboard case table, dates, channel, programme and narrative','status':'529 case-table rows downloaded from the public API','use':'Concrete TV/radio content examples, narratives and time patterns','limit':'Climate topic and monitored programmes only. This snapshot stops in August, despite full-year findings existing elsewhere. Not comparable to survey exposure percentages.','url':'https://observatoiremediaecologie.fr/desinformation-climatique/audiovisuel/'},
 {'source':'SIMODS / Science Feedback and partners','authority':'Non-government research consortium','type':'Fact-checker-annotated samples of public-interest social-media posts','period':'Second measurement October 2025, report March 2026','available':'Methods, platform results and country breakdowns including France','status':'Primary source reviewed; data not downloaded in this increment','use':'Potential measured social-media-content comparison, with topic/sample alignment','limit':'Reported headline values pool several countries. Verify France-only estimates and sampling before reuse. Does not provide a matched TV sample.','url':'https://science.feedback.org/second-measurement-mis-disinformation-major-platforms-europe/'},
]
with (BASE/'source_inventory.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)

dictionary=[]
for path in (BASE/'documentation').glob('*dictionary.xlsx'):
    wb=load_workbook(path,read_only=True,data_only=True)
    s=wb['TEXTS']; iterator=s.iter_rows(values_only=True); header=next(iterator)
    index={name:header.index(name) for name in ['NAME','TYPE','CODE','VALUE','FR:L']}
    for row in iterator:
        if not row[index['NAME']]: continue
        dictionary.append({'source_file':path.name,'variable_or_label_set':row[index['NAME']],'kind':row[index['TYPE']],'code':row[index['CODE']],'underlying_value':row[index['VALUE']],'text':row[index['FR:L']]})
    wb.close()
with (BASE/'outputs/decoded_dictionary.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.DictWriter(f,fieldnames=list(dictionary[0])); writer.writeheader(); writer.writerows(dictionary)

viginum={}
for path in (BASE/'sources').glob('viginum_*domains.csv'):
    with path.open(encoding='utf-8-sig',newline='') as f: table=list(csv.DictReader(f))
    viginum[path.name]={'rows':len(table),'columns':list(table[0]) if table else []}
(BASE/'outputs/viginum_structure.json').write_text(json.dumps(viginum,indent=2),encoding='utf-8')

path=BASE/'sources/ome_broadcast_cases_2025_snapshot.json'
if path.exists():
    payload=json.loads(path.read_text(encoding='utf-8')); data=payload['data']; names=[x['name'] for x in data['cols']]; records=data['rows']
    counts=Counter(row[names.index('channel_title')] for row in records)
    dates=[str(row[names.index('start')]) for row in records]
    ids=[row[names.index('id')] for row in records] if 'id' in names else []
    result={'rows':len(records),'distinct_case_ids':len(set(ids)) if ids else None,'first_date':min(dates),'last_date':max(dates),'months':dict(sorted(Counter(d[:7] for d in dates).items())),'by_channel':dict(counts.most_common()),'warning':'Coverage stops at August 2025. Counts have no matched airtime or audience denominator and must not be interpreted as a channel reliability ranking.'}
    assert all(d.startswith('2025-') for d in dates)
    (BASE/'outputs/ome_case_structure.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')

# Record every collected source independently of the acquisition script used.
manifest=[]
for folder in ['sources','documentation']:
    for path in sorted((BASE/folder).iterdir()):
        if not path.is_file() or path.suffix in ['.part','.txt']: continue
        manifest.append({'path':str(path.relative_to(BASE)),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
(BASE/'outputs/file_integrity.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
print(json.dumps({'sources':len(rows),'dictionary_rows':len(dictionary),'viginum':viginum,'tv_case_structure':result if path else None},ensure_ascii=True))
