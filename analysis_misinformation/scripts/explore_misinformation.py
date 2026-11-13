"""First reproducible descriptive analysis of ARCOM's misinformation survey.

No cross-survey respondent joins, causal claims or content prevalence estimates.
The observed 2,001 respondents are retained despite the rounded 2,000 in the guide.
"""
from pathlib import Path
from collections import Counter
import csv,json,hashlib,math
from openpyxl import load_workbook
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

BASE=Path(__file__).resolve().parents[1]
SOURCE=BASE/'sources/arcom_misinformation_2026_individual_data.xlsx'
OUTPUT=BASE/'outputs'
OUTPUT.mkdir(exist_ok=True)
CLAIMS={
 1:('81% of healthcare workers refuse a flu vaccine',48),
 2:('TF1 reddened weather maps to exaggerate warming',44),
 3:('Wind turbines release hundreds of kg of toxic microfibres',46),
 4:('Lending a vehicle without declaring it incurs a EUR 750 fine',19),
 5:('An anti-immigration protest in London drew 3 million people',65),
 6:('Zelensky diverted USD 1.2 billion to buy properties',34),
 7:('WhatsApp will add ads to voice notes longer than 10 minutes',41),
}

def write_csv(name,rows):
    with (OUTPUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)

def load_selected():
    wb=load_workbook(SOURCE,read_only=True,data_only=True)
    it=wb['RECORDS'].iter_rows(values_only=True)
    header=next(it)
    required=['RECORD','UUID','POIDS','FAKE1','NEWS1BIS','RS2C','NB_EVAL_CORRECTE_INFOS_FAUSSES']+[f'NEWS1_{i}' for i in range(1,10)]+[f'CRED_{i}' for i in range(1,11)]
    locations={name:header.index(name) for name in required}
    rows=[]
    for raw in it:
        if not any(x is not None for x in raw): continue
        row={name:raw[index] for name,index in locations.items()}
        for name,value in row.items():
            if name!='UUID' and value is not None:
                row[name]=float(str(value).replace(',','.')) if name=='POIDS' else int(float(value))
        rows.append(row)
    wb.close()
    return rows,len(header)

def ratio(rows,predicate):
    denominator=sum(r['POIDS'] for r in rows)
    numerator=sum(r['POIDS'] for r in rows if predicate(r))
    return 100*numerator/denominator,numerator,denominator

def analyse():
    rows,width=load_selected()
    assert len({r['RECORD'] for r in rows})==len(rows)
    assert len({r['UUID'] for r in rows})==len(rows)
    assert all(math.isfinite(r['POIDS']) and r['POIDS']>0 for r in rows)
    assert all(r['FAKE1'] in range(1,7) for r in rows)
    assert all(r[f'CRED_{i}'] in range(1,5) for r in rows for i in range(1,11))
    assert all(r['NEWS1BIS'] is None or r['NEWS1BIS'] in range(1,10) for r in rows)
    assert all(r[f'NEWS1_{i}'] in range(1,7) for r in rows for i in range(1,10))
    groups=[('All respondents',rows),('TV preferred',[r for r in rows if r['NEWS1BIS']==2]),('Social media preferred',[r for r in rows if r['NEWS1BIS']==7]),('Other channel preferred',[r for r in rows if r['NEWS1BIS'] not in (None,2,7)]),('No preferred channel recorded',[r for r in rows if r['NEWS1BIS'] is None])]
    table=[]
    for label,subset in groups:
        weekly,weekly_num,total=ratio(subset,lambda r:r['FAKE1']<=3)
        ever,ever_num,_=ratio(subset,lambda r:r['FAKE1']<=5)
        endorsed=sum(r['POIDS']*sum(r[f'CRED_{i}']<=2 for i in range(1,8)) for r in subset)
        table.append({'group':label,'n_unweighted':len(subset),'weight_sum':total,'weekly_exposure_weight_sum':weekly_num,'weekly_self_reported_exposure_pct':weekly,'ever_exposure_weight_sum':ever_num,'ever_self_reported_exposure_pct':ever,'false_post_accurate_judgments_weighted':endorsed,'false_post_judgments_weighted':7*total,'false_posts_judged_accurate_pct':100*endorsed/(7*total),'kish_effective_n':total**2/sum(r['POIDS']**2 for r in subset)})
    claims=[]
    for item,(label,reported) in CLAIMS.items():
        pct,num,denom=ratio(rows,lambda r:r[f'CRED_{item}']<=2)
        claims.append({'item':item,'false_claim':label,'n_unweighted':len(rows),'accepted_weight_sum':num,'denominator_weight_sum':denom,'judged_accurate_pct':pct,'published_rounded_pct':reported,'difference_from_report_pp':pct-reported})
    # Independent aggregate check using categories rather than individual predicates.
    aggregate=Counter()
    for r in rows: aggregate[r['FAKE1']]+=r['POIDS']
    independent_weekly=100*sum(aggregate[c] for c in (1,2,3))/sum(aggregate.values())
    assert abs(independent_weekly-table[0]['weekly_self_reported_exposure_pct'])<1e-9
    # Reconcile all seven rates against the official report, PDF page 32.
    assert all(abs(r['difference_from_report_pp'])<=1 for r in claims),claims
    # All subgroups reconcile to the complete sample without dropping unknown source use.
    assert sum(r['n_unweighted'] for r in table[1:])==len(rows)
    assert abs(sum(r['weight_sum'] for r in table[1:])-table[0]['weight_sum'])<1e-8
    # Check what the supplied 'correct evaluations' score actually encodes.
    score_map={code:code-1 for code in range(1,9)}
    score_strict_matches=sum(score_map[r['NB_EVAL_CORRECTE_INFOS_FAUSSES']]==sum(r[f'CRED_{i}']==4 for i in range(1,8)) for r in rows)
    score_broad_matches=sum(score_map[r['NB_EVAL_CORRECTE_INFOS_FAUSSES']]==sum(r[f'CRED_{i}']>=3 for i in range(1,8)) for r in rows)
    channels=[]
    for item,label in [(2,'Television'),(7,'Social networks'),(8,'Online video platforms')]:
        pct,num,denom=ratio(rows,lambda r:r[f'NEWS1_{item}']<=2)
        channels.append({'channel':label,'n_unweighted':len(rows),'daily_use_weight_sum':num,'denominator_weight_sum':denom,'daily_news_use_pct':pct})
    weights=[r['POIDS'] for r in rows]
    quality={'respondents_observed':len(rows),'respondents_stated_in_guide':2000,'columns':width,'record_unique':True,'uuid_unique':True,'weights_all_positive':True,'weight_min':min(weights),'weight_max':max(weights),'weight_sum':sum(weights),'no_preferred_channel_n':sum(r['NEWS1BIS'] is None for r in rows),'source_sha256':hashlib.sha256(SOURCE.read_bytes()).hexdigest(),'published_rounded_rates_reproduced_within_one_pp':True,'independent_exposure_recalculation_passed':True,'score_matches_strict_inaccurate_n':score_strict_matches,'score_matches_broad_inaccurate_n':score_broad_matches,'caveats':['Published sample size is 2000 but the supplied data contain 2001 unique individuals. All are retained; no arbitrary deletion.','FAKE1 is exposure reported by the respondent, with no attribution to TV or social media.','NEWS1BIS is preferred news access, not exclusive use or random assignment.','Ten test posts were presented as social-media posts. Seven are false and three true. This is not a broadcast-content audit.','No survey-design confidence intervals are claimed from this quota sample.','The 2026 barometer guide names POIDS03, but the downloaded barometer CSV contains POIDS. Do not apply the old name blindly.']}
    write_csv('exposure_and_judgments_by_preferred_source.csv',table)
    write_csv('false_claim_judgments.csv',claims)
    write_csv('daily_news_use.csv',channels)
    (OUTPUT/'quality_checks.json').write_text(json.dumps(quality,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'groups':table,'claims':claims,'quality':quality},ensure_ascii=True,indent=2))
    make_figures(table,claims)
    return table,claims,quality

def make_figures(table,claims):
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','axes.labelcolor':'#273B36','text.color':'#273B36'})
    ordered=sorted(claims,key=lambda r:r['judged_accurate_pct'])
    labels=[r['false_claim'].replace('healthcare workers','health workers') for r in ordered]
    import textwrap
    labels=['\n'.join(textwrap.wrap(x,47)) for x in labels]
    fig,ax=plt.subplots(figsize=(11.8,6.8))
    values=[r['judged_accurate_pct'] for r in ordered]
    ax.barh(range(7),values,color='#438AC4',height=.62)
    ax.set_yticks(range(7),labels); ax.set_xlim(0,100)
    ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.set_xlabel('Weighted share judging the false post accurate or rather accurate')
    ax.set_title('Judgments of seven false posts in the ARCOM test',loc='left',pad=18)
    for i,v in enumerate(values): ax.text(v+1,i,f'{v:.1f}%',va='center')
    ax.grid(axis='x',alpha=.16); ax.set_axisbelow(True)
    fig.subplots_adjust(left=.39,right=.97,top=.88,bottom=.19)
    fig.text(.03,.045,'Source: ARCOM, Les Français et les fausses informations (2026), fieldwork November 2025.\nN = 2,001 unique respondents in the supplied file. Weighted by POIDS. All stimuli used social-media post formats.\nThese selected test items do not measure the prevalence of misinformation on a platform or on television.',fontsize=9)
    for ext in ['png','pdf']: fig.savefig(OUTPUT/f'false_claim_judgments.{ext}',dpi=170)
    plt.close(fig)
    selected=table[1:3]
    fig,ax=plt.subplots(figsize=(9.6,5.4))
    values=[r['weekly_self_reported_exposure_pct'] for r in selected]
    labels=[f"{r['group']}\n(unweighted n = {r['n_unweighted']:,})" for r in selected]
    ax.barh([1,0],values,color='#438AC4',height=.45)
    ax.set_yticks([1,0],labels); ax.set_xlim(0,100)
    ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.set_xlabel('Weighted share reporting exposure at least weekly')
    ax.set_title('Reported exposure, grouped by preferred news source',loc='left',pad=18)
    for i,v in zip([1,0],values): ax.text(v+1,i,f'{v:.1f}%',va='center')
    ax.grid(axis='x',alpha=.16); ax.set_axisbelow(True)
    fig.subplots_adjust(left=.29,right=.96,top=.85,bottom=.26)
    fig.text(.035,.065,'Source: ARCOM misinformation survey (2026), fieldwork November 2025. POIDS weights.\nExposure may occur anywhere. This does not measure false information encountered on each medium.\nPreferred-source groups differ in age and other characteristics. The comparison is descriptive.',fontsize=9)
    for ext in ['png','pdf']: fig.savefig(OUTPUT/f'exposure_by_preferred_source.{ext}',dpi=170)
    plt.close(fig)

if __name__=='__main__': analyse()
