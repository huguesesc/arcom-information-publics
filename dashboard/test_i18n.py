"""Bilingual display regression checks. Run: PYTHONPATH=. python test_i18n.py."""
import json
from pathlib import Path
from streamlit.testing.v1 import AppTest
from i18n import TRANSLATIONS, t, using_language
from arcom_tables import fr, pct, nfr

HERE = Path(__file__).resolve().parent
PAGES = ['0 · L’essentiel', '1 · Constat', '2 · Problème', '3 · Recommandations',
         '4 · Sources et méthode', '5 · Infos complémentaires']
RECOS = ['R1 · Bandeau de vérification', 'R2 · Vidéo courte', 'R3 · Éducation aux médias', 'R4 · Transparence']


def healthy(app):
    assert not app.exception, str(app.exception)


def main():
    pairs = json.loads((HERE / 'translations_en.json').read_text(), object_pairs_hook=list)
    assert len({k for k, _ in pairs}) == len(pairs), 'Duplicate French keys'
    assert all(isinstance(k, str) and k and isinstance(v, str) and v for k, v in pairs)
    with using_language('fr'):
        assert all(t(k) == k for k in TRANSLATIONS)
        assert (fr(65.8), pct(65.8), nfr(1234)) == ('65,8', '65,8 %', '1 234')
    with using_language('en'):
        assert all(t(k) == v for k, v in pairs), 'Exact catalogue mismatch'
        assert all(t(v) == v for _, v in pairs), 'Translation must be idempotent'
        assert (fr(65.8), pct(65.8), nfr(1234)) == ('65.8', '65.8%', '1,234')
        assert t('n = 1,234; 65.8%') == 'n = 1,234; 65.8%'
        assert t('Chuai et al. 2024') == 'Chuai et al. 2024'
        assert t('Social media') == 'Social media'
        assert t('Plateformes vidéo') == 'Video platforms'
        assert t('Les Patriotes') == 'The Patriots'
        assert t('Formation : 11% des personnes interrogées en France par Reuters (en ligne, 18 ans et plus, 2025) '
                 'disent avoir été formées à l’usage de l’information, le plus bas des 48 pays [2].').startswith(
                     'Training: 11% of Reuters respondents in France')
    for lang in ('fr', 'en'):
        app = AppTest.from_file(str(HERE / 'app_arcom.py'), default_timeout=300)
        app.query_params['lang'] = lang
        app.run()
        healthy(app)
        downloads = app.get('download_button')
        assert {x.key for x in downloads} >= {'publication_download_fr', 'publication_download_en'}
        for page in PAGES:
            app.radio(key='page').set_value(page).run()
            healthy(app)
            assert app.session_state['lang'] == lang
            assert app.session_state['page'] == page
            if page == PAGES[3]:
                for reco in RECOS:
                    app.radio(key='reco').set_value(reco).run()
                    healthy(app)
                app.radio(key='reco').set_value(RECOS[0]).run()
                app.multiselect(key='r1_labels').set_value(['Note de la communauté']).run()
                app.query_params['lang'] = 'en' if lang == 'fr' else 'fr'
                app.run()
                healthy(app)
                assert app.multiselect(key='r1_labels').value == ['Note de la communauté']
                assert app.multiselect(key='r1_labels').proto.set_value
                assert not app.warning
                app.query_params['lang'] = lang
                app.run()
            if page == PAGES[5]:
                for tab in ['Fausses informations', 'Couverture des sujets', 'Présidentielle 2027']:
                    app.radio(key='infos_onglet').set_value(tab).run()
                    healthy(app)
        # External URL change, preserving internal French page/age/filter values.
        app.radio(key='age').set_value('25–34 ans').run()
        app.selectbox(key='tp_famille').set_value('Parti socialiste').run()
        other = 'en' if lang == 'fr' else 'fr'
        app.query_params['lang'] = other
        app.run()
        healthy(app)
        assert app.session_state['lang'] == other
        assert app.session_state['page'] == PAGES[5]
        assert app.session_state['age'] == '25–34 ans'
        assert app.session_state['tp_famille'] == 'Parti socialiste'
        assert app.radio(key='age').proto.set_value
        assert app.selectbox(key='tp_famille').proto.set_value
        app.query_params['lang'] = lang
        app.run()
        assert app.session_state['lang'] == lang
        # All six pages, all recommendations and all Infos sections in each PDF.
        app.radio(key='pdf_scope').set_value('Tableau de bord complet (6 pages)').run()
        app.button(key='pdf_make').click().run(timeout=300)
        healthy(app)
        pdf = next(iter(app.session_state['_pdf'].values()))
        assert pdf.startswith(b'%PDF-') and len(pdf) > 50000
        print(lang.upper(), '6 pages, R1–R4, 3 Infos sections, downloads, state and PDF OK')
    print('i18n OK')


if __name__ == '__main__':
    main()
