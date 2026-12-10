"""Agrège les CSV déjà vérifiés (dossier de recherche) vers dashboard/data_longues/.

Ne télécharge rien. Chaque valeur recopiée garde source, url, page, période, périmètre et statut.
Lancer : python analysis/vague2/build_infos_complementaires.py [DOSSIER_RECHERCHE]
Dossier par défaut : /workspace/arcom-supervision/recherche_fake_news
"""
import re
import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'dashboard' / 'data_longues'
DEFAULT_SRC = Path('/workspace/arcom-supervision/recherche_fake_news')
OME_RADIO = {'Sud Radio', 'Europe 1', 'RMC', 'France Inter', 'RTL', 'FranceinfoRadio', 'France Culture', 'RFI'}
OME_NAMES = {
    'France Info TV': 'franceinfo (TV)', 'FranceinfoRadio': 'franceinfo (radio)',
    'BFM TV': 'BFMTV', 'France 3-idf': 'France 3 Île-de-France',
    'franceinfo (TV)': 'franceinfo (TV)', 'BFMTV': 'BFMTV', 'BFM-TV': 'BFMTV',
    'France Info': 'franceinfo (TV)',
}
RSF_NAMES = {'France Info': 'franceinfo (TV)', 'BFMTV': 'BFMTV', 'CNews': 'CNews', 'LCI': 'LCI'}
JJ_NAMES = {'BFM-TV': 'BFMTV', 'BFMTV': 'BFMTV', 'franceinfo (TV)': 'franceinfo (TV)', 'France Info': 'franceinfo (TV)'}
def support_ome(chaine):
    return 'radio' if chaine in OME_RADIO else 'tv'


def show_ome(chaine):
    return OME_NAMES.get(chaine, chaine)


def write(df, name):
    path = OUT / name
    df.to_csv(path, index=False)
    print(f'{name}: {len(df)} lignes')
    return path


def mesinfo(src):
    df = pd.read_csv(src / 'donnees_chaines_v2.csv')
    rate_m = "Cas de mésinformation climatique par heure d'information consacrée au climat"
    vol_m = "Cas de mésinformation climatique (séquences de 2 min avec ≥1 affirmation fausse non contredite)"
    rates = df[(df.mesure == rate_m) & df.source.str.contains('dashboard public Metabase')].copy()
    vols = df[df.mesure == vol_m].copy()
    rows = []
    for kind, block in (('taux', rates), ('volume', vols)):
        for r in block.itertuples(index=False):
            if str(r.chaine).startswith('Total'):
                continue
            rows.append(dict(
                jeu='OME', mesure=kind, chaine=show_ome(r.chaine), chaine_source=r.chaine,
                support=support_ome(r.chaine), periode=r.periode, valeur=float(r.valeur),
                unite='cas par heure de climat' if kind == 'taux' else 'cas',
                source=r.source, url=r.url, page=r.page_ou_section, perimetre=(
                    "Mésinformation climatique : séquence d'environ 2 min avec au moins une affirmation fausse non contredite. "
                    "Taux = cas par heure d'information climat. Dashboard OMÉ, carte 2250 (taux) et carte 2243 (volume), après l'erratum du 6 novembre 2025."),
                statut=r.statut_verification, notes=r.notes))
    # Jean-Jaurès : taux et cas, juillet 2025, quatre chaînes d'info
    jj = df[df.source.str.contains('Jean-Jaurès')]
    for r in jj.itertuples(index=False):
        if r.mesure == rate_m:
            kind, unite = 'taux', 'cas par heure de climat'
        elif 'données OMÉ' in r.mesure and r.unite == 'cas':
            kind, unite = 'volume', 'cas'
        else:
            continue
        rows.append(dict(
            jeu='JJ', mesure=kind, chaine=JJ_NAMES.get(r.chaine, r.chaine), chaine_source=r.chaine,
            support='tv', periode=r.periode, valeur=float(r.valeur), unite=unite,
            source=r.source, url=r.url, page=r.page_ou_section,
            perimetre="Juillet 2025, 6 h–23 h, quatre chaînes d'info. Cas et taux repris de l'OMÉ. Le mot de l'étude est « mésinformation ». CNews conteste la méthode (communiqué lu via ozap).",
            statut=r.statut_verification, notes=r.notes))
    out = pd.DataFrame(rows)
    # volumes absents (0 cas) : M6 et RFI sur certaines périodes, présents dans la synthèse
    have = set(zip(out[out.mesure == 'volume'].chaine_source, out[out.mesure == 'volume'].periode))
    extra = []
    for r in rates.itertuples(index=False):
        if (r.chaine, r.periode) in have or str(r.chaine).startswith('Total'):
            continue
        extra.append(dict(
            jeu='OME', mesure='volume', chaine=show_ome(r.chaine), chaine_source=r.chaine,
            support=support_ome(r.chaine), periode=r.periode, valeur=0.0, unite='cas',
            source=r.source, url=r.url, page=r.page_ou_section,
            perimetre="Chaîne du périmètre OMÉ sans ligne dans la carte des cas : 0 cas sur cette période (tableau de synthese_v2).",
            statut=r.statut_verification, notes='volume absent de la carte 2243, repris comme 0'))
    if extra:
        out = pd.concat([out, pd.DataFrame(extra)], ignore_index=True)
    cnews = out[(out.jeu == 'OME') & (out.mesure == 'taux') & (out.chaine == 'CNews')
                & out.periode.str.startswith('2025-01-01 au 2025-08')]
    assert abs(float(cnews.valeur.iloc[0]) - 2.069) < 1e-9, cnews.valeur.tolist()
    assert len(out[(out.jeu == 'JJ') & (out.mesure == 'taux')]) == 4
    return out


def decisions(src):
    dec = pd.read_csv(src / 'sources_telechargees' / 'decisions_arcom_classees.csv')
    text = (src / 'sources_telechargees' / 'raw_bloc1b' / 'arcom' / 'decpages_text.txt').read_text(encoding='utf-8')
    pages = {}
    for block in text.split('### ')[1:]:
        name, _, rest = block.partition('\n')
        pdf_line, _, body = rest.partition('\n')
        title = body[:body.find('Publié le')].strip()
        slug = name.strip().removesuffix('.html')
        url = 'https://www.arcom.fr/se-documenter/espace-juridique/decisions/' + slug
        pdf = pdf_line.replace('PDF:', '').strip()
        pdf_url = ('https://www.arcom.fr' + pdf) if pdf.startswith('/') else ''
        pages[title] = (url, pdf_url)
    rows = []
    for r in dec[dec.honnetete == 1].itertuples(index=False):
        ch = '' if pd.isna(r.chaines) else str(r.chaines)
        note = ''
        if 'La Chaîne Info' in r.titre and 'CNews' not in r.titre:
            ch, note = 'LCI', "Rattachée à CNews par le mot « chaîne info » dans le script d'origine. Le titre désigne LCI : reclassée avant affichage."
        elif ch == '':
            ch, note = 'Non rattachée', "Le titre ne nomme pas la chaîne (émission « 24h Pujadas »)."
        url, pdf_url = pages.get(r.titre, ('', ''))
        rows.append(dict(
            chaine=ch, annee=int(r.annee), type=r.type, titre=r.titre, publie=r.publie, url=url, pdf_url=pdf_url,
            source='Arcom, pages de décision arcom.fr (décompte maison)',
            page='3 500 premiers caractères de la page',
            periode=str(int(r.annee)),
            perimetre="Pages dont le texte cite « honnêteté ». Minimum : 227 pages lues sur 385 retenues. Ce n'est pas un nombre de fausses informations.",
            statut='décompte par nous', notes=note))
    out = pd.DataFrame(rows)
    assert out.titre.map(lambda t: t in pages).all(), 'titre sans page'
    assert ((out.chaine == 'CNews') & (out.annee == 2023)).sum() == 2
    assert ((out.chaine == 'LCI') & (out.annee == 2023)).sum() == 1
    assert (out.chaine == 'CNews').sum() == 21
    assert (out.chaine != 'Non rattachée').sum() == 73
    return out


def sanctions(src):
    u = pd.read_csv(src / 'donnees_chaines_utilisables.csv')
    keep = u[u.source.str.startswith('Arcom rapport annuel') & u.chaine.isin(['CNews', 'C8', 'BFMTV'])]
    rows = []
    for r in keep.itertuples(index=False):
        rows.append(dict(
            chaine='BFMTV' if r.chaine == 'BFMTV' else r.chaine, annee=int(r.periode), mesure=r.mesure,
            valeur=float(r.valeur), unite=r.unite, source=r.source, url=r.url, page='', periode=str(r.periode),
            perimetre="Sommes calculées à partir du rapport annuel, pas un tableau officiel par éditeur. Motifs hétérogènes : ne pas comparer ces montants comme une prévalence.",
            statut='somme calculée, rapport annuel cité', notes=r.notes))
    out = pd.DataFrame(rows)
    assert set(out.valeur) >= {330000, 100000, 4300000, 1}
    return out


def reuters(src):
    df = pd.read_csv(src / 'donnees_chaines_v2.csv')
    m_ok = {
        "Part des personnes connaissant la marque qui déclarent : confiance (notes 6-10 sur 10)": 'confiance',
        "Part des personnes connaissant la marque qui déclarent : défiance (notes 0-4 sur 10)": 'defiance',
    }
    sub = df[df.mesure.isin(m_ok) & df.source.str.contains('Reuters')].copy()
    rows = []
    for r in sub.itertuples(index=False):
        year = int(re.search(r'20\d\d', r.periode).group(0))
        rows.append(dict(
            chaine=r.chaine, annee=year, mesure=m_ok[r.mesure], valeur=float(r.valeur), unite='%',
            source=r.source, url=r.url, page=r.page_ou_section, periode=r.periode,
            perimetre="Part des personnes qui connaissent la marque. Confiance = notes 6 à 10 ; défiance = notes 0 à 4. Enquête YouGov, environ 2 000 personnes. Perception, pas exactitude.",
            statut=r.statut_verification, notes=r.notes))
    out = pd.DataFrame(rows)
    ftv = out[(out.chaine.str.contains('France Télévisions')) & (out.annee == 2026) & (out.mesure == 'confiance')]
    assert float(ftv.valeur.iloc[0]) == 58
    assert len(out) == 48
    return out


def couverture(src):
    c = pd.read_csv(src / 'sujets_v3' / 'climat_contenu' / 'donnees.csv')
    ina = pd.read_csv(src / 'sujets_v3' / 'ina' / 'donnees.csv')
    rows = []

    def add(frame):
        rows.extend(frame)

    ome = c[c.source.str.contains('Observatoire') & c.mesure.str.startswith("Part du temps d'antenne des programmes d'information")
            & ~c.mesure.str.contains('ensemble des médias') & (c.chaine != 'Ensemble des 18 médias')]
    sujets_ome = {
        'Crises environnementales (ensemble)': 'Environnement (ensemble)',
        'Crise climatique': 'Climat',
        'Crise de la biodiversité': 'Biodiversité',
        'Crises des ressources naturelles': 'Ressources naturelles',
    }
    add([dict(
        jeu='OME', sujet=sujets_ome[r.sujet], chaine=show_ome(r.chaine), support=support_ome(r.chaine),
        periode=r.periode, valeur=float(r.valeur), unite='%', source=r.source, url=r.url, page=r.page_ou_section,
        perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)
        for r in ome.itertuples(index=False)])
    # repère d'ensemble, hors barres
    ens = c[c.chaine == 'Ensemble des 18 médias']
    add([dict(
        jeu='OME_ensemble', sujet=sujets_ome.get(r.sujet, r.sujet), chaine='Ensemble des 18 médias', support='',
        periode=r.periode, valeur=float(r.valeur), unite='%', source=r.source, url=r.url, page=r.page_ou_section,
        perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)
        for r in ens.itertuples(index=False)])

    rsf = c[c.source.str.contains('Reporters sans frontières')]
    add([dict(
        jeu='RSF', sujet=r.sujet, chaine=RSF_NAMES.get(r.chaine, r.chaine), support='tv',
        periode=r.periode, valeur=float(r.valeur), unite='%', source=r.source, url=r.url, page=r.page_ou_section,
        perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)
        for r in rsf.itertuples(index=False)])

    jj = c[c.source.str.contains('Jean-Jaurès') & c.mesure.str.startswith('Durée des séquences')]
    add([dict(
        jeu='JJ', sujet='Séquences environnementales de plus de 4 minutes', chaine=JJ_NAMES.get(r.chaine, r.chaine),
        support='tv', periode=r.periode, valeur=float(r.valeur), unite='heures', source=r.source, url=r.url,
        page=r.page_ou_section, perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)
        for r in jj.itertuples(index=False)])

    tdp = c[c.source.str.contains('tempsdeparole') & c.mesure.str.startswith('Part') & (c.chaine != 'Toutes chaînes')]
    wanted_sub = {'Troubles civils', 'Criminalité', 'Conflit armé', 'Immigration', 'Retraite', 'Changement climatique'}
    for r in tdp.itertuples(index=False):
        parent = 'thème parent' in str(r.notes)
        if not parent and r.sujet not in wanted_sub:
            continue
        label = r.sujet if parent else f'{r.sujet} (sous-thème)'
        add([dict(
            jeu='TDP', sujet=label, chaine=r.chaine, support='tv' if r.chaine in {'CNews', 'BFMTV', 'LCI', 'franceinfo', 'France 2', 'France 5', 'TMC'} else 'radio',
            periode=r.periode, valeur=float(r.valeur), unite='%', source=r.source, url=r.url, page=r.page_ou_section,
            perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)])
    toutes = c[c.source.str.contains('tempsdeparole') & c.mesure.str.startswith('Part') & (c.chaine == 'Toutes chaînes')]
    for r in toutes.itertuples(index=False):
        parent = 'thème parent' in str(r.notes)
        if not parent and r.sujet not in wanted_sub:
            continue
        label = r.sujet if parent else f'{r.sujet} (sous-thème)'
        add([dict(
            jeu='TDP_ensemble', sujet=label, chaine='Toutes chaînes', support='', periode=r.periode,
            valeur=float(r.valeur), unite='%', source=r.source, url=r.url, page=r.page_ou_section,
            perimetre=r.perimetre, statut=r.statut_verification, notes=r.notes)])

    rub = ina[(ina.mesure == 'part des sujets du JT') & (ina.periode == '2016-2019')]
    for r in rub.itertuples(index=False):
        short = str(r.sujet).split(' (rubrique')[0]
        add([dict(
            jeu='INA', sujet=short, chaine=r.chaine, support='tv', periode='2016-2019', valeur=float(r.valeur),
            unite='%', source=r.source, url=r.url, page=r.page_ou_section, perimetre=r.perimetre,
            statut=r.statut_verification, notes=r.sujet)])
    gj = ina[ina.source.str.contains('n°55') & (ina.mesure == 'part des sujets du JT') & (ina.chaine != 'ensemble des 5 chaînes')]
    add([dict(
        jeu='INA', sujet='Gilets jaunes', chaine=r.chaine, support='tv', periode=r.periode, valeur=float(r.valeur),
        unite='%', source=r.source, url=r.url, page=r.page_ou_section,
        perimetre='Part du JT du soir, 3 novembre 2018 – fin mars 2019. Les heures de LCI et de BFMTV sont une autre unité : elles ne sont pas sur ce graphique.',
        statut=r.statut_verification, notes=r.notes)
        for r in gj.itertuples(index=False)])
    out = pd.DataFrame(rows)
    cnews = out[(out.jeu == 'OME') & (out.sujet == 'Environnement (ensemble)') & (out.chaine == 'CNews')
                & out.periode.str.startswith('2025-01-01 au 2025-12')]
    assert abs(float(cnews.valeur.iloc[0]) - 2.01) < 1e-9
    ins = out[(out.jeu == 'RSF') & (out.sujet == 'Insécurité') & (out.chaine == 'CNews')]
    assert float(ins.valeur.iloc[0]) == 16.9
    assert out[(out.jeu == 'JJ')].valeur.tolist()  # 4 heures
    assert len(out[out.jeu == 'JJ']) == 4
    return out


def parole(src):
    p = pd.read_csv(src / 'sujets_v3' / 'arcom_pres2027' / 'donnees.csv')
    periods = ['2026-07-01/2026-08-31', '2026-09-01/2026-09-30', '2026-07-01/2026-09-30', '2026-01-01/2026-09-30']
    sub = p[p.periode.isin(periods) & p.mesure.isin(['duree', 'part du temps de parole politique'])]
    rows = []
    for r in sub.itertuples(index=False):
        peri = str(r.perimetre)
        if peri.startswith('Radio'):
            sup = 'radio'
        elif "information" in peri:
            sup = 'info'
        else:
            sup = 'generaliste'
        rows.append(dict(
            chaine=r.chaine, famille=r.sujet, mesure='part' if r.mesure.startswith('part') else 'duree',
            valeur=float(r.valeur), unite=r.unite, support=sup, periode=r.periode, source=r.source, url=r.url,
            page=r.page_ou_section, perimetre=peri, statut=r.statut_verification, notes=r.notes))
    out = pd.DataFrame(rows)
    bfm = out[(out.chaine == 'BFMTV') & (out.famille.str.contains('toutes familles')) & (out.mesure == 'duree')
              & (out.periode == '2026-07-01/2026-08-31')]
    assert abs(float(bfm.valeur.iloc[0]) - 135.473056) < 1e-4
    m6 = out[(out.chaine == 'M6') & (out.famille == 'Gauche républicaine et socialiste') & (out.mesure == 'duree')
             & (out.periode == '2026-09-01/2026-09-30')]
    assert abs(float(m6.valeur.iloc[0]) - 23.648889) < 1e-4
    # France 2, juin 2026 : les trois colonnes du relevé mensuel sont « - »
    june = pd.read_csv(src / 'sujets_v3' / 'arcom_pres2027' / 'raw' / 'csv' / 'Export_web_1T2T_01-06-2026_30-06-2026.csv',
                       sep=None, engine='python')
    for col in ('France 2', 'France 2.1', 'France 2.2'):
        vals = set(june[col].astype(str))
        assert vals <= {'Chaîne généraliste', 'JTF', 'MAG', 'PROG', '-'}, vals
    return out


def pres2022(src):
    p = pd.read_csv(src / 'sujets_v3' / 'arcom_pres2027' / 'donnees.csv')
    sub = p[(p.mesure == "temps d'antenne (y compris parole)") & p.periode.str.contains(r'\+')]
    radios = {'BFMBusiness', 'Europe1', 'FranceCulture', 'FranceInfo', 'FranceInter', 'RFI', 'RMC', 'RTL',
              'RadioClassique', 'SudRadio'}
    rows = []
    for r in sub.itertuples(index=False):
        rows.append(dict(
            chaine=r.chaine, support='radio' if r.chaine in radios else 'tv', periode=r.periode,
            valeur=float(r.valeur), unite='heures', source=r.source, url=r.url, page=r.page_ou_section,
            perimetre="Circonscription nationale, somme des candidats, temps d'antenne (la parole est incluse), deux tours additionnés.",
            statut=r.statut_verification, notes=r.notes))
    out = pd.DataFrame(rows)
    lci = out[out.chaine == 'LCI']
    assert abs(float(lci.valeur.iloc[0]) - 239.053333) < 1e-3
    assert set(out.loc[out.chaine.isin(['RadioClassique', 'SudRadio']), 'support']) == {'radio'}
    return out


def audience(src):
    p = pd.read_csv(src / 'sujets_v3' / 'arcom_pres2027' / 'donnees.csv')
    sub = p[p.mesure.isin(["part d'audience", 'couverture mensuelle'])]
    rows = []
    for r in sub.itertuples(index=False):
        rows.append(dict(
            chaine=r.chaine, mesure=r.mesure, valeur=float(r.valeur), unite=r.unite, periode=r.periode,
            source=r.source, url=r.url, page=r.page_ou_section, perimetre=r.perimetre,
            statut=r.statut_verification, notes=r.notes))
    out = pd.DataFrame(rows)
    cnews = out[(out.chaine == 'CNews') & (out.mesure == "part d'audience")]
    assert float(cnews.valeur.iloc[0]) == 3.3
    return out


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SRC
    if not (src / 'donnees_chaines_v2.csv').exists():
        sys.exit(f'sources introuvables : {src}')
    OUT.mkdir(parents=True, exist_ok=True)
    write(mesinfo(src), 'infos_mesinfo_climat.csv')
    write(decisions(src), 'infos_decisions_honnetete.csv')
    write(sanctions(src), 'infos_sanctions.csv')
    write(reuters(src), 'infos_reuters_marques.csv')
    write(couverture(src), 'infos_couverture_sujets.csv')
    write(parole(src), 'infos_temps_parole.csv')
    write(pres2022(src), 'infos_pres2022_heures.csv')
    write(audience(src), 'infos_audience_mediametrie.csv')
    print('OK')


if __name__ == '__main__':
    main()
