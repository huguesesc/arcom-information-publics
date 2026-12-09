"""Calculation, routing and live Streamlit execution checks for panel 3."""
import json
from hover_checks import check_hovers
from base_checks import check_base_notes
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from data import HERE, estimate, filter_rows
import judgments_data as jd
import judgment_views as jv


def check_judgment_bases(app, full, selected, compare=False):
    def spec(n):
        return (len(full), len(selected), n, 'POIDS', 'sans condition supplémentaire', None)
    # Adapter validation guarantees complete CRED/DEG responses; n counts people.
    expected = [spec(int(selected.CRED_1.notna().sum()))]
    if compare:
        groups = {age: len(group)
                  for age, group in selected.groupby('age', sort=False)}
        if groups:
            expected.append(spec(groups))
    expected.extend([spec(int(selected.CRED_8.notna().sum())),
                     spec(int((selected.CRED_8.notna() & selected.DEG_8.notna()).sum())),
                     spec(int(selected.criterion_1.notna().sum()))])
    check_base_notes(app, expected)


def main():
    snapshot=jd.load_snapshot()
    f=pd.DataFrame(snapshot['records'])
    assert len(f)==2001 and len(snapshot['labels'])==10
    assert f.preferred.eq('Non renseigné').sum()==41
    acceptance=jd.acceptance(f)
    assert np.allclose(acceptance.percent,[42.4742,67.3923],atol=.0001)
    baseline=pd.read_excel(jd.RAW, sheet_name='RECORDS', usecols=['POIDS']+[f'CRED_{i}' for i in range(1,11)])
    baseline['weight']=pd.to_numeric(baseline.POIDS.astype(str).str.replace(',', '.', regex=False))
    baseline['false_acceptance']=baseline[[f'CRED_{i}' for i in range(1,8)]].le(2).mean(axis=1)
    baseline['true_acceptance']=baseline[[f'CRED_{i}' for i in range(8,11)]].le(2).mean(axis=1)
    # Independent pandas raw-file decoding; no private respondent-level derived CSV required.
    assert abs(acceptance.percent.iloc[0]-100*np.average(baseline.false_acceptance,weights=baseline.weight))<1e-7
    assert abs(acceptance.percent.iloc[1]-100*np.average(baseline.true_acceptance,weights=baseline.weight))<1e-7
    for i in range(1,11):
        independent=100*np.average(baseline[f'CRED_{i}'].le(2),weights=baseline.weight)
        assert abs(estimate(f,f'CRED_{i}',[1,2])['percent']-independent)<1e-7
        assert abs(sum(estimate(f,f'CRED_{i}',[code])['percent'] for code in [1,2,3,4])-100)<1e-8
    for items in [range(1,8),range(8,11)]:
        states=jd.correctness(f,items)
        assert abs(states.percent.sum()-100)<1e-8
        # Incorrect judgments are false acceptance or true rejection, respectively.
        incorrect=states.loc[states.channel.str.startswith('Incorrect'),'percent'].sum()
        target=acceptance.percent.iloc[0] if list(items)[0]==1 else 100-acceptance.percent.iloc[1]
        assert abs(incorrect-target)<1e-8
    ranks=f[[f'criterion_{i}' for i in range(1,9)]]
    assert ranks.isin([1,2,3,4]).all().all()
    assert abs(sum(estimate(f,f'criterion_{i}',[1])['percent'] for i in range(1,9))-100)<1e-8
    small=f.iloc[:12]
    assert jd.acceptance(small).percent.isna().all()
    assert jd.correctness(f.iloc[:0],range(1,8)).percent.isna().all()
    app=AppTest.from_file(str(HERE/'app.py'),default_timeout=30).run()
    app.radio[0].set_value('3 · Jugements').run()
    assert not app.exception,str(app.exception)
    assert app.metric[0].value=='2 001'
    assert any(jv.PROTOTYPE_NOTE in x.value for x in app.caption)
    assert any('Comment lire ce graphique' in x.value and 'À gauche' in x.value for x in app.markdown)
    check_judgment_bases(app, f, f)
    check_hovers(app)
    app.selectbox(key='j_compare').select('Âge').run()
    check_judgment_bases(app, f, f, compare=True)
    check_hovers(app)
    assert not app.exception,str(app.exception)
    app.radio(key='j_items_kind').set_value('Vraies').run()
    assert not app.exception
    assert any('Statut dans l’étude : VRAIE' in x.value for x in app.caption)
    for view in jv.OPTIONS:
        app.selectbox(key='j_representation').select(view).run()
        assert not app.exception, (view, str(app.exception))
        assert any('Comment lire ce graphique' in x.value for x in app.markdown)
        shows_kind = any(r.key == 'j_items_kind' for r in app.radio)
        if view == jv.ACCEPTED:
            assert not shows_kind
            assert len(app.selectbox(key='j_read_item').options) == 10
        else:
            assert shows_kind
            assert len(app.selectbox(key='j_read_item').options) == 3
    app.selectbox(key='j_representation').select(jv.STACKED).run()
    assert any('ordre fixe' in x.value for x in app.markdown)
    assert not any('À gauche' in x.value for x in app.markdown)
    app.selectbox(key='j_representation').select(jv.DIVERGING).run()
    assert not app.exception
    app.radio(key='j_certainty_kind').set_value('Vraies').run()
    app.toggle(key='j_first_criterion').set_value(True).run()
    assert not app.exception
    check_hovers(app)
    app.selectbox(key='j_source').select('Télévision').run()
    check_hovers(app)
    assert not app.exception and app.metric[0].value=='801'
    app.selectbox(key='j_age').select('15–24 ans').run()
    assert not app.exception
    check_hovers(app)
    app.selectbox(key='j_gender').select('Non binaire').run()
    check_hovers(app)
    assert not app.exception
    assert any('Base insuffisante' in x.value for x in app.warning)
    selected = filter_rows(f, age='15–24 ans', gender='Non binaire')
    selected = selected[selected.preferred.eq('Télévision')]
    check_judgment_bases(app, f, selected, compare=True)
    app.selectbox(key='j_compare').select('Aucune comparaison').run()
    check_judgment_bases(app, f, selected)
    app.button(key='j_reset').click().run()
    assert not app.exception and app.metric[0].value=='2 001'
    app.radio[0].set_value('1 · Canaux et plateformes').run()
    assert not app.exception and app.metric[0].value=='3 377'
    result={'status':'passed','n':len(f),'false_acceptance':acceptance.percent.iloc[0],
            'true_acceptance':acceptance.percent.iloc[1],
            'checks':['Independent pandas raw decoding reconciled for all 10 posts',
                      'Four judgment categories and four correctness/certainty states reconcile',
                      'Rank 1 criteria sum to 100%; raw/total criteria routing verified in preparation',
                      'Small/empty groups suppress percentages',
                      'Rendered total, filtered, valid and group bases match counts under default and restrictive filters',
                      'AppTest panel navigation, age comparison, true/false selectors, criterion toggle, source filter, small group, reset',
                      'Prototype representation control switches diverging, stacked, accuracy and accepted-share views'],
            'browser_visual_review':'Not performed; prior Windows Computer Use URL restriction remains unverified.'}
    (HERE/'test_judgments_results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
