"""Annexe rubrique: CSV numbers shown unchanged, masking respected, renders in AppTest, rubrique order."""
import json
import pandas as pd
from streamlit.testing.v1 import AppTest
import annexe
from data import HERE

PAGE = '4 · Annexe : qui croit ?'


def main():
    d1, d2, d5 = annexe.load(1), annexe.load(2), annexe.load(5)
    # Reference figures from the analysis (also asserted by analysis/R/09_check_findings.R).
    f = d1[d1.statut == 'Fausse']
    assert f.part_jugee_exacte_pct.min() == 18.6 and f.part_jugee_exacte_pct.max() == 65.2
    ban = d2[(d2.publications == 'Fausses (7)') & (d2.caracteristique == 'Bandeau fact-checking (vs aucun)')].iloc[0]
    assert ban.effet_points == -3.7 and ban.p == 0.004
    for num in range(1, 6):
        d = annexe.load(num)
        assert len(d) > 0
        if 'n_repondants' in d:
            small = d[d.n_repondants < 50]
            for col in ['ecart_points', 'valeur', 'part_jugee_exacte_pct']:
                if col in small:
                    assert small[col].isna().all(), (num, col)
    app = AppTest.from_file(str(HERE / 'app.py'), default_timeout=90).run()
    assert not app.exception, str(app.exception)
    options = list(app.radio[0].options)
    assert options == ['1 · Canaux et plateformes', '2 · Vérification et partage', '3 · Jugements', PAGE, '5 · Formats'], options
    app.radio[0].set_value(PAGE).run()
    assert not app.exception, str(app.exception)
    titles = [s.value for s in app.subheader]
    assert any(x.startswith('Annexe') for x in titles), titles
    assert len([x for x in titles if x[0] in '12345' and x[1] == '.']) == 5, titles
    labels = [b.label for b in app.download_button]
    assert len(labels) == 5 and all('(CSV)' in x for x in labels), labels
    text = ' '.join(m.value for m in app.markdown)
    assert '18,6 %' in text and '65,2 %' in text and '3,7 points' in text, 'reading notes'
    assert any('panel en ligne par quotas' in c.value for c in app.caption)
    app.selectbox(key='an_3_measure').select('Discernement (vraies moins fausses)').run()
    assert not app.exception, str(app.exception)
    app.radio(key='an_3_model').set_value('Habitudes d’info : démographie seule').run()
    assert not app.exception, str(app.exception)
    app.selectbox(key='an_4_comp').select('Droite vs gauche').run()
    assert not app.exception, str(app.exception)
    print(json.dumps({'status': 'passed', 'checks': ['reference numbers', 'n<50 masked', 'order of rubriques',
                                                       'AppTest annexe, selectors, 5 downloads']}))


if __name__ == '__main__':
    main()
