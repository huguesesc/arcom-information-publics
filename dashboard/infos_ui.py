"""Page « 5 · Infos complémentaires ».

`st` est celui d'app_arcom : le module Streamlit à l'écran, l'enregistreur pendant l'export PDF.
Les chiffres viennent des CSV de data_longues/, produits par analysis/vague2/build_infos_complementaires.py.
"""
import pandas as pd
from i18n import t, language
from arcom_tables import nfr
from arcom_tables import LONG, fr, pct

ONGLETS = ['Fausses informations', 'Couverture des sujets', 'Présidentielle 2027']
FI_SOURCES = ['OMÉ (après l’erratum du 6 novembre 2025)', 'Jean-Jaurès, juillet 2025']
FI_PERIODS = [
    ('Janvier–août 2025', '2025-01-01 au 2025-08-31'),
    ('Année 2025', '2025-01-01 au 2025-12-31'),
    ('1er semestre 2026', '2026-01-01 au 2026-06-30 (données disponibles)'),
]
COUV = [
    ('OMÉ, part d’antenne', 'OME'),
    ('RSF, mars 2025', 'RSF'),
    ('INA, JT du soir', 'INA'),
    ('Plateaux de débat', 'TDP'),
    ('Jean-Jaurès, juillet 2025', 'JJ'),
]
OME_YEARS = [
    ('2025', '2025-01-01 au 2025-12-31'),
    ('2024', '2024-01-01 au 2024-12-31'),
    ('2023 (avril–décembre)', '2023-04-01 au 2023-12-31'),
    ('2026 (jusqu’au 10 décembre)', '2026-01-01 au 2026-12-10'),
]
TP_PERIODS = [
    ('Juillet–août 2026', '2026-07-01/2026-08-31'),
    ('Septembre 2026', '2026-09-01/2026-09-30'),
    ('Juillet–septembre 2026', '2026-07-01/2026-09-30'),
    ('Janvier–septembre 2026', '2026-01-01/2026-09-30'),
]
PRETTY = {
    'franceinfo:': 'franceinfo (TV)', 'Cnews': 'CNews', 'FranceinfoTV': 'franceinfo (TV)',
    'France2': 'France 2', 'France3': 'France 3', 'France5': 'France 5', 'France24': 'France 24',
    'BFMBusiness': 'BFM Business', 'Europe1': 'Europe 1', 'FranceCulture': 'France Culture',
    'FranceInfo': 'France Info (radio)', 'FranceInter': 'France Inter', 'SudRadio': 'Sud Radio',
    'RadioClassique': 'Radio Classique', 'TV5Monde': 'TV5 Monde', 'RMCDecouverte': 'RMC Découverte',
}
REUTERS = {
    'France Télévisions News': 'France Télévisions', 'France Info': 'France Info', 'TF1 News': 'TF1',
    'M6 News': 'M6', 'BFM TV news': 'BFM TV', 'BFMTV': 'BFM TV', 'CNews': 'CNews',
}
FAMILLES = ['Pouvoir exécutif', 'Rassemblement national', 'Renaissance', 'La France insoumise',
            'Les Républicains', 'Parti socialiste']
REF_BRANDS = ['Arte', 'Franceinfo (TV)', 'CNews', 'France 3', 'TF1', 'France 2', 'BFM TV']


def _load():
    names = ['mesinfo_climat', 'decisions_honnetete', 'sanctions', 'reuters_marques',
             'couverture_sujets', 'temps_parole', 'pres2022_heures', 'audience_mediametrie']
    return {n: pd.read_csv(LONG / f'infos_{n}.csv') for n in names}


def _bars(labels, values):
    labels, values = list(labels), [float(v) for v in values]
    return pd.DataFrame({'row': labels, 'value': values, 'n': [float('nan')] * len(labels)})


def _xmax(values):
    return max(max(float(v) for v in values) * 1.45, 0.5)


def _cap(text):
    text = str(text)
    return text[:1].upper() + text[1:]


def _csv(st, recording, df, key):
    if recording():
        return
    st.download_button('Télécharger ces chiffres (CSV)', df.to_csv(index=False).encode('utf-8-sig'),
                       f'arcom_{key}.csv', 'text/csv', key=f'csv_{key}')


def _subjects(couv, jeu):
    found = couv[couv.jeu == jeu].sujet.drop_duplicates().tolist()
    prefer = {'OME': 'Environnement (ensemble)', 'RSF': 'Insécurité', 'INA': 'environnement',
              'TDP': 'Troubles civils (sous-thème)', 'JJ': found[0]}[jeu]
    rest = sorted((s for s in found if s != prefer), key=str.lower)
    return [prefer] + rest


def _cnews(sub, digits, unit):
    hit = sub[sub.chaine == 'CNews']
    if hit.empty:
        return ''
    return f"CNews {fr(float(hit.valeur.iloc[0]), digits)}{unit}"


def page(st, age, hbars, head, card, lecture, details, recording, catalog, long_data, badge):
    data = _load()
    onglet = st.radio('Volet', ONGLETS, horizontal=True, key='infos_onglet', label_visibility='collapsed')
    chosen = ONGLETS if recording() else [onglet]
    for name in chosen:
        if recording():
            st.markdown(f'### {name}')
        if name == ONGLETS[0]:
            _fausses(st, data, hbars, head, card, lecture, details, recording, long_data, badge)
        elif name == ONGLETS[1]:
            _sujets(st, data, hbars, head, card, lecture, details, recording, badge)
        else:
            _pres(st, age, data, hbars, head, card, lecture, details, recording, catalog, badge)


def _climat_block(st, df, jeu, mode, period_key, period_label, support, hbars, head, card, lecture, details, badge):
    mesure = 'taux' if mode.startswith('Par') else 'volume'
    sub = df[(df.jeu == jeu) & (df.mesure == mesure)]
    if jeu == 'OME':
        sub = sub[sub.periode == period_key]
    if support == 'TV seulement':
        sub = sub[sub.support == 'tv']
    if sub.empty:
        st.caption('Aucune chaîne pour ce filtre.')
        return
    when = 'juillet 2025, quatre chaînes d’info' if jeu == 'JJ' else period_label
    digits = 1 if jeu == 'JJ' or mesure == 'volume' else 2
    if mesure == 'volume':
        digits = 0
    unit = ' cas' if mesure == 'volume' else ' cas/h'
    top = sub.sort_values('valeur', ascending=False).iloc[0]
    what = 'cas' if mesure == 'volume' else 'cas par heure de climat'
    title = f"{top.chaine} : {fr(float(top.valeur), digits)} {what} de mésinformation climatique ({when})"
    if language() == 'en':
        measure = 'cases' if mesure == 'volume' else 'cases per hour of climate coverage'
        title = f"{top.chaine}: {fr(float(top.valeur), digits)} climate misinformation {measure} ({t(when)})"
    with card():
        head(title, badge)
        table = _bars(sub.chaine, sub.valeur)
        hbars(table, f'fi_{jeu}_{mesure}', unit=unit, xmax=_xmax(table.value), digits=digits)
        bit = _cnews(sub, digits, unit)
        lecture((bit + '. ' if bit else '') + f"Barre la plus haute : {top.chaine}.")
        lines = [
            "Un cas est une séquence d’environ deux minutes avec au moins une affirmation fausse non contredite. "
            "Ce n’est pas une part de l’antenne, tous sujets confondus.",
            "Les taux OMÉ sont ceux du tableau de bord après l’erratum du 6 novembre 2025. "
            "Les décomptes et les taux antérieurs à cette correction ne sont pas affichés. "
            "Une légende d’échelle du rapport d’octobre 2025 n’est pas un nombre de cas.",
            "TV seulement retire les radios. Le filtre Âge ne change pas ce graphique.",
        ]
        if jeu == 'JJ':
            lines.append("Étude d’associations, un mois, quatre chaînes. Les taux viennent de l’OMÉ. "
                         "CNews conteste la méthode (communiqué lu via ozap, le 5 octobre 2026).")
        details(*lines, source=sub.url.iloc[0])
    return sub


def _fausses(st, data, hbars, head, card, lecture, details, recording, long_data, badge):
    st.markdown('### De quoi parle-t-on')
    st.markdown(
        "L’Arcom écrit, dans l’enquête *Les Français et les fausses informations* (2026) : "
        "« Les fausses informations peuvent désigner des contenus factuellement inexacts, erronés ou trompeurs. "
        "Leur diffusion peut être intentionnelle — dans une logique de désinformation — ou involontaire, "
        "lorsqu’elles sont partagées par erreur, sans volonté de nuire. »")
    st.markdown(
        "- **Mésinformation** : information fausse, sans intention de nuire.\n"
        "- **Désinformation** : information fausse, créée pour nuire.\n"
        "- **Malinformation** : information vraie, utilisée pour nuire.\n\n"
        "Ces trois termes viennent de Wardle et Derakhshan (Conseil de l’Europe, 2017). "
        "L’Arcom appelle manipulation de l’information autre chose : des comportements coordonnés ou des usages inauthentiques, "
        "pas seulement un contenu faux.")
    st.markdown(
        "La loi du 22 décembre 2018 vise, dans les trois mois avant une élection, des allégations inexactes ou trompeuses "
        "diffusées « de manière délibérée, artificielle ou automatisée et massive » (article L. 163-2 du code électoral). "
        "À la télévision, l’Arcom contrôle l’honnêteté de l’information (délibération du CSA n° 2018-11 du 18 avril 2018) : "
        "l’éditeur vérifie le bien-fondé et les sources, et une information incertaine se dit au conditionnel.")
    st.markdown(
        "Ailleurs dans ce tableau de bord, les chiffres viennent de réponses à une enquête, ou de dix publications test. "
        "Ils ne comptent pas ce que les chaînes diffusent. Les graphiques ci-dessous comptent des contenus, sur le climat seulement, "
        "ou des décisions du régulateur.")
    details(
        "Citation lue dans le PDF de l’étude Arcom (encadré de définition). La synthèse de vérification la situe p. 6.",
        "Wardle et Derakhshan, Information Disorder, Conseil de l’Europe, DGI(2017)09, 2017.",
        "Bilan Arcom sur les plateformes, 2026, p. 7 (vie-publique.fr) : désinformation et manipulation de l’information.",
        "Loi n° 2018-1202 : texte du Journal officiel lu via archive.org. Légifrance renvoyait une erreur 403 le 10 décembre 2026.",
        "Aucune classification publiée de la ligne politique des chaînes n’a été trouvée. Ce tableau de bord n’en construit pas.",
        source='https://www.arcom.fr/sites/default/files/2026-03/Arcom_Etude_Fausses_Informations_0.pdf')

    st.markdown('### Contenus faux vérifiés par chaîne (climat)')
    st.info("Climat uniquement. Données d’associations (OMÉ, QuotaClimat, Science Feedback). "
            "CNews conteste la méthode de l’étude Jean-Jaurès.")
    source = st.radio('Source', FI_SOURCES, horizontal=True, key='fi_source')
    mode = st.radio('Mesure', ['Par heure de climat', 'Nombre de cas'], horizontal=True, key='fi_mode')
    if source.startswith('OMÉ') or recording():
        period_label = st.radio('Période', [p[0] for p in FI_PERIODS], horizontal=True, key='fi_periode')
    else:
        period_label = FI_PERIODS[0][0]
    support = st.radio('Type de chaîne', ['TV et radio', 'TV seulement'], horizontal=True, key='fi_support')
    period_key = dict(FI_PERIODS)[period_label]
    jeux = ['OME', 'JJ'] if recording() else ['OME' if source.startswith('OMÉ') else 'JJ']
    shown = []
    for jeu in jeux:
        block = _climat_block(st, data['mesinfo_climat'], jeu, mode, period_key, period_label, support,
                              hbars, head, card, lecture, details, badge)
        if block is not None:
            shown.append(block)
    if shown:
        _csv(st, recording, pd.concat(shown), 'mesinfo_climat')

    st.markdown('### Décisions de l’Arcom sur l’honnêteté de l’information')
    st.info("Décompte minimal et partiel. Il mesure l’activité publiée du régulateur, pas la fréquence des fausses informations.")
    dec = data['decisions_honnetete']
    chains = ['Toutes'] + sorted(c for c in dec.chaine.unique() if c != 'Non rattachée') + ['Non rattachée']
    years = ['Toutes'] + [str(y) for y in sorted(dec.annee.unique())]
    types = ['Tous'] + sorted(dec.type.unique())
    ch = st.selectbox('Chaîne', chains, key='dec_chaine')
    year = st.selectbox('Année de publication', years, key='dec_annee')
    typ = st.selectbox('Type de décision', types, key='dec_type')
    view = dec
    if ch != 'Toutes':
        view = view[view.chaine == ch]
    if year != 'Toutes':
        view = view[view.annee == int(year)]
    if typ != 'Tous':
        view = view[view.type == typ]
    lecture(f"{len(view)} décision(s) affichée(s). "
            "73 pages rattachées à une chaîne citent l’honnêteté, sur 74 pages lues qui la citent "
            "(227 pages examinées). La mise en demeure du 8 mars 2023 visant La Chaîne Info est comptée en LCI.")
    counts = view.groupby(['chaine', 'annee']).size()
    bullets = []
    if len(view):
        for chaine, n in view.groupby('chaine').size().sort_values(ascending=False).items():
            bits = [f"{int(y)} : {int(counts[(chaine, y)])}" for y in sorted(view.loc[view.chaine == chaine, 'annee'].unique())]
            bullets.append(f"- {chaine} : {int(n)} ({', '.join(bits)})")
    with st.expander('Décompte par chaîne et par année'):
        st.markdown('\n'.join(bullets) or '- Aucune décision pour ce filtre.')
        st.caption("Année = année de publication de la page. Une décision peut viser une seule émission. "
                   "L’année 2026 est en cours au 10 décembre 2026.")
    if view.empty:
        st.caption('Aucune décision pour ce filtre.')
    else:
        lines = []
        ordered = view.sort_values(['annee', 'publie'], ascending=[False, False])
        for r in ordered.itertuples(index=False):
            url = r.url if isinstance(r.url, str) and r.url.startswith('http') else ''
            title = f'[{r.titre}]({url})' if url else str(r.titre)
            when = t(f' — publié le {r.publie}') if isinstance(r.publie, str) and r.publie else ''
            lines.append(f'- **{t(r.chaine)}** · {int(r.annee)} · {t(r.type)} — {title}{when}')
        if not recording():
            with st.expander(f'Voir la liste des {len(view)} décisions (titres et liens)'):
                st.markdown('\n'.join(lines), translate=False)
    details(
        "Le script d’origine comptait « chaîne info » comme CNews. Le titre du 8 mars 2023 désigne LCI : c’est corrigé à l’affichage.",
        "La page « 24h Pujadas » (2024) ne nomme pas la chaîne : elle reste non rattachée.",
        "Les liens ouvrent la page de la décision sur arcom.fr quand le fichier local l’a identifiée.",
        source='https://www.arcom.fr/se-documenter/espace-juridique/decisions')
    _csv(st, recording, view, 'decisions_honnetete')

    st.markdown('### Sanctions chiffrées déjà établies')
    st.caption("Sommes calculées à partir des rapports annuels, pas un tableau officiel. "
               "Les motifs diffèrent : ces montants ne se comparent pas d’une chaîne à l’autre, et ne s’ajoutent pas au décompte des pages.")
    for r in data['sanctions'].sort_values(['annee', 'chaine']).itertuples(index=False):
        if r.unite == 'euros':
            amount = nfr(r.valeur) + ' €'
            st.markdown(f"- **{r.chaine}, {int(r.annee)} : {amount}.** {r.notes}")
        else:
            st.markdown(f"- **BFMTV, {int(r.annee)} : une mise en demeure** pour honnêteté ({r.notes}).")

    st.info("Hors climat, aucune base ouverte ne donne la part de fausses informations par chaîne, tous sujets confondus. "
            "Les fact-checkeurs ne classent pas leurs articles par chaîne : un décompte de leurs papiers n’est pas une prévalence. "
            "Il n’est pas montré en barres.")

    rx = data['reuters_marques']
    with st.expander('Contexte : confiance perçue (Reuters, 2023-2026)'):
        st.caption("Mesure de perception, pas d’exactitude. Confiance = notes 6 à 10, défiance = notes 0 à 4, "
                   "parmi les personnes qui connaissent la marque (YouGov, environ 2 000 personnes). "
                   "LCI, Arte et C8 ne sont pas dans cette série. Lecture : confiance / défiance.")
        lines = []
        for marque in ['France Télévisions', 'France Info', 'TF1', 'M6', 'BFM TV', 'CNews']:
            cells = []
            g = rx[rx.chaine.map(REUTERS) == marque]
            for year in (2023, 2024, 2025, 2026):
                conf = int(g[(g.annee == year) & (g.mesure == 'confiance')].valeur.iloc[0])
                defi = int(g[(g.annee == year) & (g.mesure == 'defiance')].valeur.iloc[0])
                cells.append(f"{year} : {conf} / {defi}")
            lines.append(f"- {marque} : {', '.join(cells)}")
        st.markdown('\n'.join(lines))
        st.markdown("**Baromètre Arcom 2025, « source de référence ».** "
                    "Chaque pourcentage est calculé parmi les personnes qui consomment cette chaîne, pas sur tout le public.")
        cf = long_data()['confiance_barometre_2023_2025']
        ref = cf[cf.indicateur.str.startswith('« Source de référence »') & (cf.groupe == 'Ensemble')].copy()
        ref['marque'] = ref.indicateur.str.split(' : ').str[-1]
        ref = ref[ref.marque.isin(REF_BRANDS) & ~ref.masque.astype(bool)]
        with card():
            head("Source de référence parmi les consommateurs de la chaîne (2025)", badge)
            table = _bars(ref.marque, ref.valeur_pct)
            hbars(table, 'fi_reference', xmax=_xmax(table.value), digits=1)
            lecture("Perception des téléspectateurs de chaque chaîne. Ce n’est pas une mesure d’exactitude.")
            details("Baromètre Arcom 2025, question « source de référence », ensemble des âges.",
                    source='https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre')


def _sujets(st, data, hbars, head, card, lecture, details, recording, badge):
    st.markdown("Chaque graphique utilise une seule source, une seule période et une seule unité. "
                "Un journal télévisé, une chaîne d’info, des bandeaux d’écran et des plateaux de débat ne se comparent pas entre eux.")
    couv = data['couverture_sujets']
    label = st.radio('Source', [c[0] for c in COUV], horizontal=True, key='couv_source')
    if label.startswith('OMÉ') or recording():
        year_label = st.radio('Année OMÉ', [y[0] for y in OME_YEARS], horizontal=True, key='couv_annee')
    else:
        year_label = OME_YEARS[0][0]
    if label.startswith('OMÉ') or label.startswith('Plateaux') or recording():
        support = st.radio('Type de chaîne', ['TV et radio', 'TV seulement'], horizontal=True, key='couv_support')
    else:
        support = 'TV et radio'
    jeux = [j for _, j in COUV] if recording() else [dict(COUV)[label]]
    year_key = dict(OME_YEARS)[year_label]
    shown = []
    for jeu in jeux:
        subjects = _subjects(couv, jeu)
        shown_labels = [_cap(s) if jeu == 'INA' else s for s in subjects]
        pick = st.selectbox('Sujet', shown_labels, key=f'couv_sujet_{jeu}')
        sujet = subjects[shown_labels.index(pick)]
        sub = couv[(couv.jeu == jeu) & (couv.sujet == sujet)].copy()
        if jeu == 'OME':
            sub = sub[sub.periode == year_key]
        if support == 'TV seulement':
            sub = sub[sub.support == 'tv']
        if sub.empty:
            st.caption('Aucune chaîne pour ce filtre.')
            continue
        digits = 2 if jeu == 'OME' else 1
        unit = ' h' if jeu == 'JJ' else ' %'
        top = sub.sort_values('valeur', ascending=False).iloc[0]
        title = f"{top.chaine} : {fr(float(top.valeur), digits)}{unit} — {_cap(sujet) if jeu == 'INA' else sujet}"
        with card():
            head(title, badge)
            table = _bars(sub.chaine, sub.valeur)
            hbars(table, f'couv_{jeu}', unit=unit, xmax=_xmax(table.value), digits=digits)
            bit = _cnews(sub, digits, unit)
            extra = ''
            ens_jeu = {'OME': 'OME_ensemble', 'TDP': 'TDP_ensemble'}.get(jeu)
            if ens_jeu:
                ens = couv[(couv.jeu == ens_jeu) & (couv.sujet == sujet)]
                if jeu == 'OME':
                    ens = ens[ens.periode == year_key]
                if len(ens):
                    who = 'Ensemble des 18 médias' if jeu == 'OME' else 'Toutes chaînes'
                    extra = f" {who} : {fr(float(ens.valeur.iloc[0]), digits)}{unit}."
            lecture((bit + '. ' if bit else '') + f"Barre la plus haute : {top.chaine}.{extra}")
            details(str(sub.perimetre.iloc[0]),
                    "Le filtre Âge ne change pas ce graphique.",
                    "Les sous-thèmes de tempsdeparole.org sont déjà une part du total : on ne les additionne pas aux thèmes parents.",
                    source=sub.url.iloc[0])
        shown.append(sub)
    if shown:
        _csv(st, recording, pd.concat(shown), 'couverture_sujets')
    with card():
        head("Ce qui n’existe pas en données ouvertes comparables par chaîne", badge, level=4)
        st.markdown(
            "- émeutes de 2023 (mort de Nahel) ;\n"
            "- mégabassines et Sainte-Soline ;\n"
            "- mobilisations agricoles de 2024 ;\n"
            "- grèves et réforme des retraites de 2023, chaîne par chaîne ;\n"
            "- inflation et pouvoir d’achat par chaîne, en dehors du mois RSF de mars 2025 ;\n"
            "- immigration par chaîne, en dehors de RSF (mars 2025) et des plateaux de débat de tempsdeparole.org.\n\n"
            "Ce qui s’en rapproche, sur un autre périmètre : RSF mesure en mars 2025 la « réforme des retraites », "
            "le « pouvoir d’achat » et l’« insécurité » ; tempsdeparole.org mesure les « troubles civils », "
            "l’« immigration » et la « retraite » sur les débats seulement, du 27 octobre au 10 décembre 2026. "
            "L’INA donne la part des gilets jaunes dans les JT du soir de cinq chaînes généralistes "
            "(novembre 2018 – mars 2019) ; les chaînes d’info en continu n’y figurent pas.")


def _pres(st, age, data, hbars, head, card, lecture, details, recording, catalog, badge):
    st.markdown('### Cadre pour 2027')
    st.markdown(
        "L’Arcom a adopté le 4 novembre 2026 une recommandation pour l’élection présidentielle. "
        "Le PDF dit, en note : « Les deux tours de l’élection présidentielle sont prévus le 18 avril et le 2 mai 2027. » "
        "La même date est sur une copie archive.org de la page info.gouv.fr (conseil des ministres du 1er juillet 2026). "
        "Le décret de convocation n’a pas été ouvert : le 10 décembre 2026, info.gouv.fr et Légifrance renvoyaient une erreur 403.")
    st.markdown(
        "- Du 4 janvier au 15 mars 2027 : équité du temps de parole.\n"
        "- Du 16 mars 2027 à la veille de la campagne officielle : équité du temps de parole et du temps d’antenne.\n"
        "- Campagne officielle : égalité. La page grand public de l’Arcom date cette égalité à partir du 5 avril 2027.\n"
        "- La loi du 22 décembre 2018 n’est pas la règle de temps de parole. Lue via archive.org : le juge des référés "
        "peut faire cesser une diffusion massive et délibérée d’allégations inexactes (article L. 163-2). "
        "L’Arcom peut suspendre un service contrôlé par un État étranger, ou placé sous son influence, "
        "qui diffuse délibérément de fausses informations de nature à altérer la sincérité du scrutin.")
    st.markdown(
        "[Recommandation du 4 novembre 2026](https://www.arcom.fr/se-documenter/espace-juridique/decisions/recommandation-du-4-novembre-2026-de-larcom-aux-services-de-communication-audiovisuelle-en-vue-de-lelection-du-president-de-la-republique) · "
        "[Temps de parole hors élections](https://www.arcom.fr/temps-parole/hors-elections) · "
        "[Loi de 2018, copie archive.org](https://web.archive.org/web/20250107040843/https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000037847559)")

    k = catalog('Tous âges')['K']['table']
    sans, avec = float(k.value.iloc[3]), float(k.value.iloc[4])
    jeunes = pct(float(k.value.iloc[0]))
    climat = data['mesinfo_climat']
    taux = climat[(climat.jeu == 'OME') & (climat.mesure == 'taux') & (climat.chaine == 'CNews')
                  & climat.periode.str.startswith('2025-01-01 au 2025-08')]
    parole = data['temps_parole']
    base = parole[(parole.periode == '2026-07-01/2026-08-31') & (parole.mesure == 'duree')
                  & parole.famille.str.contains('toutes familles')].set_index('chaine').valeur
    bfm_h, tf1_h = float(base['BFMTV']), float(base['TF1'])
    st.markdown('### Ce que nos constats permettent de dire')
    st.markdown(
        f"Les jeunes s’informent d’abord sur les réseaux sociaux : {jeunes} des 15–24 ans le font chaque jour. "
        f"Un bandeau de vérification fait passer l’acceptation d’une fausse publication de {pct(sans)} à {pct(avec)} : l’effet est modeste. "
        "Sur le climat, les cas vérifiés de mésinformation se concentrent sur quelques chaînes d’info et radios "
        f"(CNews {fr(float(taux.valeur.iloc[0]), 2)} cas/h de janvier à août 2025). "
        f"Le volume de parole politique n’a rien à voir avec celui des généralistes : BFMTV en diffuse {fr(bfm_h, 1)} h "
        f"en juillet-août 2026, TF1 {fr(tf1_h, 1)} h. "
        "La recommandation du 4 novembre 2026 fixe l’équité puis l’égalité à partir de janvier 2027. "
        "Ces phrases décrivent l’exposition et le contenu déjà mesurés. Elles ne disent pas ce que sera la campagne.")

    st.markdown('### Temps de parole politique')
    st.caption("Temps de parole des personnalités politiques, pas le temps d’antenne de la chaîne. "
               "Part = famille / (pouvoir exécutif + partis). Les trois colonnes du relevé (journaux, magazines, autres émissions) sont additionnées.")
    period_label = st.radio('Période', [p[0] for p in TP_PERIODS], horizontal=True, key='tp_periode')
    period = dict(TP_PERIODS)[period_label]
    support = st.radio('Chaînes', ['Chaînes d’information', 'Toute la télévision', 'Télévision et radio'],
                       horizontal=True, key='tp_support')
    vue = st.radio('Vue', ['Par chaîne, une famille', 'Par famille, une chaîne'], horizontal=True, key='tp_vue')
    block = parole[parole.periode == period]
    if support == 'Chaînes d’information':
        block = block[block.support == 'info']
    elif support == 'Toute la télévision':
        block = block[block.support != 'radio']
    hours = block[(block.mesure == 'duree') & block.famille.str.contains('toutes familles')].set_index('chaine').valeur
    names = {c: PRETTY.get(c, c) for c in hours.index}
    if vue.startswith('Par chaîne'):
        familles = FAMILLES + sorted(f for f in block.famille.unique()
                                     if f not in FAMILLES and 'toutes familles' not in f)
        famille = st.selectbox('Famille', familles, key='tp_famille')
        part = block[(block.mesure == 'part') & (block.famille == famille) & block.chaine.isin(hours.index)]
        kept = part[part.chaine.map(lambda c: float(hours.get(c, 0)) >= 3)]
        small = sorted(names[c] for c in hours.index if float(hours[c]) < 3)
        with card():
            head(f"{famille} dans le temps de parole politique ({period_label})", badge)
            if kept.empty:
                st.caption('Aucune chaîne pour ce filtre.')
            else:
                table = _bars(kept.chaine.map(names), kept.valeur)
                hbars(table, 'tp_part', xmax=_xmax(table.value), digits=1)
                top = kept.sort_values('valeur', ascending=False).iloc[0]
                lecture(f"{names[top.chaine]} {fr(float(top.valeur), 1)} %. "
                        + (f"Non tracées, moins de 3 h de parole politique : {', '.join(small)}." if small else
                           "Toutes les chaînes de ce filtre ont au moins 3 h."))
        with card():
            head(f"Heures de parole politique, toutes familles ({period_label})", badge)
            table = _bars([names[c] for c in hours.index], hours.values)
            hbars(table, 'tp_heures', unit=' h', xmax=_xmax(table.value), digits=1)
            lecture("Ce volume dit que la chaîne diffuse beaucoup de parole politique. "
                    "Ce n’est pas la part d’un sujet dans son journal.")
    else:
        chain_labels = [names[c] for c in hours.sort_values(ascending=False).index]
        raw_of = {names[c]: c for c in hours.index}
        choice = st.selectbox('Chaîne', chain_labels, key='tp_chaine')
        part = block[(block.mesure == 'part') & (block.chaine == raw_of[choice]) & ~block.famille.str.contains('toutes familles')]
        part = part[part.valeur >= 1]
        with card():
            head(f"Familles d’au moins 1 % du temps de parole sur {choice} ({period_label})", badge)
            if part.empty:
                st.caption('Aucune famille à 1 % ou plus pour cette chaîne.')
            else:
                table = _bars(part.famille, part.valeur)
                hbars(table, 'tp_familles', xmax=max(_xmax(table.value), 40), digits=1)
            lecture(f"{choice} : {fr(float(hours[raw_of[choice]]), 1)} h de parole politique sur la période. "
                    "Les familles sous 1 % restent dans le fichier CSV.")
    if period != '2026-07-01/2026-08-31':
        m6 = parole[(parole.chaine == 'M6') & (parole.famille == 'Gauche républicaine et socialiste')
                    & (parole.mesure == 'duree') & (parole.periode == '2026-09-01/2026-09-30')]
        st.warning(
            f"M6, septembre 2026 : {fr(float(m6.valeur.iloc[0]), 1)} h pour « Gauche républicaine et socialiste ». "
            "Cette cellule domine le mois et fait tomber la part de l’exécutif si on moyenne avec juillet-août. "
            "France 2, juin 2026 : les cellules du relevé sont vides (« - »). Janvier–septembre sous-compte France 2 d’un mois.")
    _csv(st, recording, block, 'temps_parole')

    st.markdown('### Présidentielle 2022, en heures')
    st.caption("Temps d’antenne des candidats (la parole est incluse), deux tours additionnés, circonscription nationale. "
               "Ce n’est pas la part de l’élection dans les journaux.")
    which = st.radio('Services 2022', ['Télévision', 'Télévision et radio'], horizontal=True, key='p22_support')
    p22 = data['pres2022_heures']
    if which == 'Télévision':
        p22 = p22[p22.support == 'tv']
    with card():
        head("Heures d’antenne consacrées aux candidats, présidentielle 2022", badge)
        table = _bars(p22.chaine.map(lambda c: PRETTY.get(c, c)), p22.valeur)
        hbars(table, 'p22', unit=' h', xmax=_xmax(table.value), digits=0)
        top = p22.sort_values('valeur', ascending=False).iloc[0]
        lecture(f"{PRETTY.get(top.chaine, top.chaine)} {fr(float(top.valeur), 0)} h sur les deux tours.")
    aud = data['audience_mediametrie']
    aud = aud[aud.mesure == "part d'audience"].set_index('chaine').valeur
    details(
        "La règle du tiers se juge sur un trimestre entier, pas sur juillet-août.",
        "Deux cellules à ne pas noyer dans une moyenne : M6, septembre 2026, « Gauche républicaine et socialiste » "
        "(une cellule de journaux) ; France 2, juin 2026, relevé vide.",
        "Arte, Canal+, C8 et LCP n’ont pas de colonne dans les relevés 2026.",
        f"Contexte d’audience, pas un contenu : en novembre 2026, Médiamétrie mesure "
        f"CNews {fr(float(aud['CNews']), 1)} %, BFM TV {fr(float(aud['BFM TV']), 1)} %, "
        f"LCI {fr(float(aud['LCI']), 1)} %, franceinfo {fr(float(aud['franceinfo:']), 1)} % de part d’audience.",
        "Le filtre Âge ne change pas ces graphiques.",
        source='https://www.arcom.fr/temps-parole/hors-elections/recherche/source/2026')
