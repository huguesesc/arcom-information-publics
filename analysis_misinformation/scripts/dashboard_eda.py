"""Focused dashboard exploration. Inputs: one ARCOM individual file + its dictionary.

Weights are respondent weights. Judgment metrics first average within respondent,
so seven/three item responses are never treated as independent respondents.
"""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,math,textwrap
from datetime import datetime,timezone
from openpyxl import load_workbook
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

BASE=Path(__file__).resolve().parents[1]
RAW=BASE/'sources/arcom_misinformation_2026_individual_data.xlsx'
DICT=BASE/'documentation/arcom_misinformation_2026_individual_dictionary.xlsx'
OUT=BASE/'outputs/dashboard_eda'
AGE={1:'15-24',2:'15-24',3:'25-34',4:'35-44',5:'45-59',6:'60+',7:'60+'}
SOURCE={1:'Radio / podcasts',2:'Television',3:'Press',4:'Online-only news media',5:'Search engines',6:'News aggregators',7:'Social networks',8:'Video platforms',9:'Conversational AI',None:'Not recorded'}
REACTION={1:'Ignore / move on',2:'Report it',3:'Discuss with others',4:'Try to verify',5:'Comment to contest',6:'Other',None:'Not asked: never exposed'}
EDUCATION={1:'Below baccalaureate',2:'Below baccalaureate',3:'Below baccalaureate',4:'Below baccalaureate',5:'Baccalaureate',6:'Higher education (BTS+)',7:'Higher education (BTS+)',8:'Higher education (BTS+)',9:'Higher education (BTS+)'}
METRICS=['weekly_exposure','false_acceptance','true_acceptance','confident_false_acceptance','always_checks','tries_to_verify','shared_false','self_rated_capable']

def write(name,rows):
    if not rows: return
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def load():
    book=load_workbook(RAW,read_only=True,data_only=True)
    it=book['RECORDS'].iter_rows(values_only=True); header=next(it)
    fields=['RECORD','UUID','POIDS','RS2C','RS5','NEWS1BIS','FAKE1','FAKE2','FAKE3','FAKE3B','EVAL2']+[f'NEWS1_{i}' for i in range(1,10)]+[f'CRED_{i}' for i in range(1,11)]+[f'DEG_{i}' for i in range(1,11)]
    locations={key:header.index(key) for key in fields}
    records=[]
    for raw in it:
        if not any(x is not None for x in raw): continue
        r={k:raw[i] for k,i in locations.items()}
        for k,v in r.items():
            if v is not None and k!='UUID': r[k]=float(str(v).replace(',','.')) if k=='POIDS' else int(float(v))
        assert r['POIDS']>0 and math.isfinite(r['POIDS'])
        for key,allowed in [('RS2C',range(1,8)),('RS5',range(1,10)),('FAKE1',range(1,7)),('FAKE3',range(1,5)),('FAKE3B',range(1,5)),('EVAL2',range(1,5))]: assert r[key] in allowed,(key,r[key])
        assert (r['FAKE2'] is None)==(r['FAKE1']==6),'Unexpected routing pattern'
        assert r['FAKE2'] is None or r['FAKE2'] in range(1,7)
        assert r['NEWS1BIS'] in SOURCE
        assert all(r[f'CRED_{i}'] in range(1,5) and r[f'DEG_{i}'] in range(1,5) for i in range(1,11))
        assert all(r[f'NEWS1_{i}'] in range(1,7) for i in range(1,10))
        row={'record_id':r['RECORD'],'weight':r['POIDS'],'age_group':AGE[r['RS2C']],'education':EDUCATION[r['RS5']],'preferred_source':SOURCE[r['NEWS1BIS']],
             'preferred_group':'TV' if r['NEWS1BIS']==2 else ('Social networks' if r['NEWS1BIS']==7 else ('Not recorded' if r['NEWS1BIS'] is None else 'Other sources')),
             'age_standardisation_group':'15-34' if r['RS2C']<=3 else ('35-59' if r['RS2C']<=5 else '60+'),
             'weekly_exposure':int(r['FAKE1']<=3),'false_acceptance':sum(r[f'CRED_{i}']<=2 for i in range(1,8))/7,
             'true_acceptance':sum(r[f'CRED_{i}']<=2 for i in range(8,11))/3,
             'confident_false_acceptance':sum(r[f'CRED_{i}']<=2 and r[f'DEG_{i}']<=2 for i in range(1,8))/7,
             'always_checks':int(r['FAKE3B']==1),'tries_to_verify':None if r['FAKE2'] is None else int(r['FAKE2']==4),
             'shared_false':int(r['FAKE3'] in (1,2)),'self_rated_capable':int(r['EVAL2']<=2),'reaction':REACTION[r['FAKE2']],
             'daily_tv':int(r['NEWS1_2']<=2),'daily_social':int(r['NEWS1_7']<=2),'daily_video':int(r['NEWS1_8']<=2),
             'check_frequency':{1:'Always',2:'Often',3:'Sometimes',4:'Never'}[r['FAKE3B']],
             'sharing_history':{1:'Shared knowingly false',2:'Shared believing true',3:'Never shared',4:'Other'}[r['FAKE3']],
             'false_accepted_count':sum(r[f'CRED_{i}']<=2 for i in range(1,8)),
             'true_accepted_count':sum(r[f'CRED_{i}']<=2 for i in range(8,11))}
        row['daily_tv_social_use']=('Both daily' if row['daily_tv'] and row['daily_social'] else 'TV daily only' if row['daily_tv'] else 'Social daily only' if row['daily_social'] else 'Neither daily')
        for i in range(1,11): row[f'item_{i}_judgment']=r[f'CRED_{i}']; row[f'item_{i}_certainty']=r[f'DEG_{i}']
        records.append(row)
    book.close()
    assert len({r['record_id'] for r in records})==len(records)
    return records

def mean(rows,key):
    valid=[r for r in rows if r[key] is not None]
    return sum(r['weight']*r[key] for r in valid)/sum(r['weight'] for r in valid) if valid else None

def summary(rows,dimension='All',value='All respondents'):
    weight=sum(r['weight'] for r in rows)
    result={'dimension':dimension,'group':value,'n_unweighted':len(rows),'weight_sum':weight,'effective_n':weight**2/sum(r['weight']**2 for r in rows),'small_base':len(rows)<50}
    for key in METRICS:
        valid=[r for r in rows if r[key] is not None]
        result[key+'_pct']=100*mean(rows,key) if valid else None
        result[key+'_n']=len(valid)
        result[key+'_weight_sum']=sum(r['weight'] for r in valid)
    return result

def breakdown(records,key,order=None):
    order=order or list(dict.fromkeys(r[key] for r in records))
    return [summary([r for r in records if r[key]==value],key,value) for value in order if any(r[key]==value for r in records)]

def categorical(records,key,dimension='All',group='All respondents'):
    denom=sum(r['weight'] for r in records)
    return [{'dimension':dimension,'group':group,'category':c,'n_unweighted':sum(r[key]==c for r in records),'denominator_n':len(records),'weighted_pct':100*sum(r['weight'] for r in records if r[key]==c)/denom} for c in dict.fromkeys(r[key] for r in records)]

def standardise(records,strata):
    subset=[r for r in records if r['preferred_group'] in ['TV','Social networks']]
    levels=list(dict.fromkeys(tuple(r[k] for k in strata) for r in subset))
    target={level:sum(r['weight'] for r in subset if tuple(r[k] for k in strata)==level)/sum(r['weight'] for r in subset) for level in levels}
    result=[]
    for metric in ['weekly_exposure','false_acceptance','true_acceptance','always_checks']:
        estimates={}; minima=[]; unsupported=[]
        for group in ['TV','Social networks']:
            value=0
            for level in levels:
                cell=[r for r in subset if r['preferred_group']==group and tuple(r[k] for k in strata)==level]
                if not cell: unsupported.append((group,level)); continue
                minima.append(len(cell)); value+=target[level]*mean(cell,metric)
            estimates[group]=value
        result.append({'strata':' + '.join(strata),'metric':metric,'tv_standardised_pct':None if unsupported else 100*estimates['TV'],'social_standardised_pct':None if unsupported else 100*estimates['Social networks'],'social_minus_tv_pp':None if unsupported else 100*(estimates['Social networks']-estimates['TV']),'min_cell_n':min(minima),'unsupported_cells':len(unsupported),'small_base':min(minima)<50,'target':'Pooled weighted composition of TV- and social-network-preferring respondents'})
    return result

def draw_groups(table,title,filename,metric_labels):
    colors=['#438AC4','#AB6950','#8263AE']
    fig,ax=plt.subplots(figsize=(11,5.8)); y=np.arange(len(table)); width=.7/len(metric_labels)
    for j,(key,label) in enumerate(metric_labels):
        vals=[r[key+'_pct'] for r in table]; positions=y-.35+width/2+j*width
        ax.barh(positions,vals,height=width*.9,label=label,color=colors[j])
        for yy,v in zip(positions,vals): ax.text(v+.8,yy,f'{v:.1f}%',va='center',fontsize=9)
    ax.set_yticks(y,[f"{r['group']}{' preferred' if r['dimension']=='preferred_group' else ''} (n={r['n_unweighted']:,})" for r in table]); ax.invert_yaxis(); ax.set_xlim(0,100)
    ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.grid(axis='x',alpha=.15); ax.set_axisbelow(True)
    ax.set_title(title,loc='left',pad=34,fontweight='bold'); ax.set_xlabel('Weighted percentage')
    ax.legend(loc='lower left',bbox_to_anchor=(0,1.01),ncols=2,frameon=False,fontsize=9)
    ax.spines[['top','right']].set_visible(False)
    fig.subplots_adjust(left=.29,right=.97,top=.78,bottom=.2)
    fig.text(.025,.045,'Source: ARCOM misinformation survey, November 2025 fieldwork. Supplied POIDS weights.\nExposure is reported anywhere. Judgment rates average within respondents over 7 false or 3 true posts.\nDescriptive estimates from a quota sample; no causal effect or statistical significance claimed.',fontsize=8.5)
    fig.savefig(OUT/(filename+'.png'),dpi=160); fig.savefig(OUT/(filename+'.pdf')); plt.close(fig)

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    records=load()
    overall=summary(records)
    preferred=breakdown(records,'preferred_group',['TV','Social networks','Other sources','Not recorded'])
    age=breakdown(records,'age_group',['15-24','25-34','35-44','45-59','60+'])
    education=breakdown(records,'education',['Below baccalaureate','Baccalaureate','Higher education (BTS+)'])
    source_composition=[]
    for p in ['TV','Social networks']:
        rows=[r for r in records if r['preferred_group']==p]
        source_composition+=categorical(rows,'age_group','preferred_group',p)
        source_composition+=categorical(rows,'education','preferred_group_education',p)
    standardised=standardise(records,['age_standardisation_group'])+standardise(records,['age_standardisation_group','education'])
    metric_defs=[
      {'metric':'weekly_exposure','definition':'FAKE1 in 1,2,3','denominator':'All respondents with a valid FAKE1 response','interpretation':'Reported exposure in media or on the Internet anywhere'},
      {'metric':'false_acceptance','definition':'Mean across the seven false posts of CRED_i in 1,2, then respondent-weighted mean','denominator':'Seven selected false post judgments per respondent','interpretation':'Test response; not platform prevalence or proportion of people fooled'},
      {'metric':'true_acceptance','definition':'Mean across the three true posts of CRED_i in 1,2, then respondent-weighted mean','denominator':'Three selected true post judgments per respondent','interpretation':'Counterpart to false acceptance to distinguish blanket distrust'},
      {'metric':'confident_false_acceptance','definition':'CRED_i in 1,2 AND DEG_i in 1,2, averaged over seven false posts','denominator':'Seven selected false post judgments per respondent','interpretation':'Acceptance with stated certainty, not a validated susceptibility scale'},
      {'metric':'always_checks','definition':'FAKE3B equals 1','denominator':'All respondents with valid FAKE3B','interpretation':'Declared habitual verification, not observed fact-checking'},
      {'metric':'tries_to_verify','definition':'FAKE2 equals 4','denominator':'Valid FAKE2 responses; excludes routed non-exposed respondents','interpretation':'Most frequent stated reaction, not any occasional verification'},
      {'metric':'shared_false','definition':'FAKE3 in 1,2','denominator':'All valid FAKE3 responses, with Other retained','interpretation':'Says they have knowingly or unknowingly shared false information'},
      {'metric':'self_rated_capable','definition':'EVAL2 in 1,2','denominator':'All valid EVAL2 responses','interpretation':'Self-rated ability; not measured accuracy'},
    ]
    write('analysis_sample.csv',records)
    for name,table in [('overall.csv',[overall]),('by_preferred_source.csv',preferred),('by_age.csv',age),('by_education.csv',education),('source_composition.csv',source_composition),('standardised_comparison.csv',standardised),('metric_definitions.csv',metric_defs),('preferred_sources.csv',categorical(records,'preferred_source')),('daily_tv_social_overlap.csv',categorical(records,'daily_tv_social_use')),('verification_frequency.csv',categorical(records,'check_frequency')),('sharing_history.csv',categorical(records,'sharing_history')),('reaction_among_exposed.csv',categorical([r for r in records if r['tries_to_verify'] is not None],'reaction'))]: write(name,table)
    cells=[]
    for source in ['TV','Social networks','Other sources','Not recorded']:
        for a in ['15-24','25-34','35-44','45-59','60+']:
            for edu in EDUCATION.values():
                if any(x.get('source')==source and x.get('age')==a and x.get('education')==edu for x in cells): continue
                selected=[r for r in records if r['preferred_group']==source and r['age_group']==a and r['education']==edu]
                if selected: cells.append({'source':source,'age':a,'education':edu,'n':len(selected),'weight_sum':sum(r['weight'] for r in selected),'small_base':len(selected)<50})
    write('filter_cell_sizes.csv',cells)
    # Check each dimension's disjoint groups reconcile without dropping unknowns.
    for table in [preferred,age,education]:
        assert sum(r['n_unweighted'] for r in table)==len(records)
        assert abs(sum(r['weight_sum'] for r in table)-overall['weight_sum'])<1e-8
        for key in ['weekly_exposure','false_acceptance','true_acceptance','always_checks']:
            reconstructed=sum(r['weight_sum']*r[key+'_pct'] for r in table)/overall['weight_sum']
            assert abs(reconstructed-overall[key+'_pct'])<1e-8
    # External benchmark: report PDF page 32, all ten items, and pages 18-20.
    published={1:48,2:44,3:46,4:19,5:65,6:34,7:41,8:83,9:65,10:54}
    benchmark=[]
    for item,expected in published.items():
        actual=100*sum(r['weight']*(r[f'item_{item}_judgment']<=2) for r in records)/overall['weight_sum']
        assert round(actual)==expected,(item,actual,expected)
        benchmark.append({'metric':f'item_{item}_accepted','computed_pct':actual,'published_rounded_pct':expected,'rounded_match':True})
    for metric,expected in [('always_checks',25),('shared_false',34),('tries_to_verify',34)]:
        actual=overall[metric+'_pct']; assert round(actual)==expected
        benchmark.append({'metric':metric,'computed_pct':actual,'published_rounded_pct':expected,'rounded_match':True})
    write('published_benchmark_reconciliation.csv',benchmark)
    quality={'run_utc':datetime.now(timezone.utc).isoformat(),'source_file':RAW.name,'source_sha256':hashlib.sha256(RAW.read_bytes()).hexdigest(),'dictionary_sha256':hashlib.sha256(DICT.read_bytes()).hexdigest(),'n':len(records),'missing_preference_n':sum(r['preferred_source']=='Not recorded' for r in records),'routed_reaction_missing_n':sum(r['tries_to_verify'] is None for r in records),'reconciliation_passed':True,'published_benchmarks_reproduced':len(benchmark),'all_selected_domains_valid':True,'filter_cells':len(cells),'filter_cells_below_50':sum(c['small_base'] for c in cells),'small_base_rule':'Proposed display guardrail n<50. Retain rows, flag as exploratory, avoid rankings; not an official ARCOM rule.','scope':'Only dedicated ARCOM misinformation individual file and dictionary used. No other data source or survey combined.','inference':'Weighted descriptions and transparent direct standardisation; no causal or significance claims.'}
    (OUT/'quality_checks.json').write_text(json.dumps(quality,indent=2),encoding='utf-8')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10})
    draw_groups(preferred[:3],'Judgments of false and true posts, by news preference','source_comparison',[('false_acceptance','False posts judged accurate'),('true_acceptance','True posts judged accurate')])
    draw_groups(age,'Judgments of false and true posts, by age','age_judgments',[('false_acceptance','False posts judged accurate'),('true_acceptance','True posts judged accurate')])
    draw_groups(education,'Judgments of false and true posts, by education','education_judgments',[('false_acceptance','False posts judged accurate'),('true_acceptance','True posts judged accurate')])
    draw_groups(preferred[:3],'Declared verification and sharing, by news preference','source_behaviour',[('always_checks','Always checks before sharing'),('shared_false','Has shared false information')])
    # Daily-use overlap, distinct from mutually exclusive preferred-source groups.
    fig,ax=plt.subplots(figsize=(8,5.8))
    matrix=np.zeros((2,2)); sizes=np.zeros((2,2),dtype=int)
    for tv in [0,1]:
        for social in [0,1]:
            selected=[r for r in records if r['daily_tv']==tv and r['daily_social']==social]
            sizes[tv,social]=len(selected)
            matrix[tv,social]=100*sum(r['weight'] for r in selected)/overall['weight_sum']
    assert abs(matrix.sum()-100)<1e-9 and sizes.sum()==len(records)
    ax.imshow(matrix,cmap='Blues',vmin=0,vmax=40)
    ax.set_xticks([0,1],['Social networks\nless than daily','Social networks\ndaily'],fontsize=10)
    ax.set_yticks([0,1],['TV less than daily','TV daily'],fontsize=10)
    for tv in [0,1]:
        for social in [0,1]: ax.text(social,tv,f'{matrix[tv,social]:.1f}%\nn={sizes[tv,social]:,}',ha='center',va='center',fontsize=15,color='white' if matrix[tv,social]>25 else '#273B36')
    ax.set_title('Overlap in daily news use',loc='left',pad=18,fontweight='bold')
    ax.spines[:].set_visible(False); ax.tick_params(length=0)
    fig.subplots_adjust(left=.25,right=.98,top=.86,bottom=.22)
    fig.text(.025,.045,'Source: ARCOM misinformation survey. N=2,001, weighted by POIDS.\nFour cells partition the full sample. Less than daily may include weekly use.\nOther news sources may also be used by all four groups.',fontsize=9)
    fig.savefig(OUT/'daily_use_overlap.png',dpi=160); fig.savefig(OUT/'daily_use_overlap.pdf'); plt.close(fig)
    (OUT/'recode_rules.json').write_text(json.dumps({'age_from_RS2C':AGE,'education_from_RS5':EDUCATION,'preference_from_NEWS1BIS':{str(k):v for k,v in SOURCE.items()},'reaction_from_FAKE2':{str(k):v for k,v in REACTION.items()},'daily_use':'NEWS1_2 or NEWS1_7 response codes 1-2; social excludes video platforms, which are NEWS1_8','weekly_exposure':'FAKE1 response codes 1-3','small_base':'Proposed dashboard display suppression when respondent n<50'},ensure_ascii=False,indent=2),encoding='utf-8')
    result={'overall':overall,'preferred':preferred,'age':age,'education':education,'standardised':standardised,'quality':quality}
    (OUT/'findings.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return result

if __name__=='__main__': run()
