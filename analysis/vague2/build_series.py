# Construit les séries longues "tidy" (une ligne = une valeur) à partir des fichiers téléchargés.
# Usage : python build_series.py DOSSIER_DE_TRAVAIL [DOSSIER_BRUT]
#   DOSSIER_DE_TRAVAIL contient echantillons/ et scripts/arcom_tav_shares.py (fichiers téléchargés, hors dépôt) ;
#   DOSSIER_BRUT (par défaut DOSSIER_DE_TRAVAIL/brut) contient eurostat_*.json et pew_tiktok.html.
#   Sortie : dashboard/data_longues/ (dépôt).
# Valeurs « lues » (graphiques, fiches PDF) : saisies à la main ci-dessous, chacune vue par nous (page citée).
import json, re, subprocess, html, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SW = Path(sys.argv[1])
E = SW / 'echantillons'
BRUT = Path(sys.argv[2]) if len(sys.argv) > 2 else SW / 'brut'
OUT = ROOT / 'dashboard' / 'data_longues'
rows = []

def add(source, indicateur, annee, groupe, valeur, unite, url, note, rupture='', statut='vu'):
    rows.append(dict(source=source, indicateur=indicateur, annee=annee, groupe=groupe, valeur=valeur,
                     unite=unite, url=url, note_methode=note, rupture=rupture, statut=statut))

# 1. DEPS / Médiamétrie : durée TV par âge (tableau 2 de la fiche, extrait par pdftotext)
URL_DEPS = 'https://www.culture.gouv.fr/fr/Media/medias-creation-rapide/chiffres-cles-2024_deps_television_fiche.pdf'
txt = subprocess.run(['pdftotext', '-layout', str(E / 'france/deps_chiffres_cles_2024_television.pdf'), '-'],
                     capture_output=True, text=True).stdout
i = txt.index('Tableau 2')
years = [int(y) for y in re.findall(r'20\d\d', txt[i:i + 900])[2:12]]  # après « 2014-2023 » du titre
assert years == list(range(2014, 2024)), years
for line in txt[i:i + 3000].splitlines():
    m = re.match(r'\s*(Ensemble|4-14 ans|15-34 ans|35-49 ans|15-49 ans|50 ans et \+|CSP \+)\s+(.*)', line)
    if not m:
        continue
    vals = m.group(2).split()
    assert len(vals) == 10, line
    for y, v in zip(years, vals):
        if v == 'n.d.':
            continue
        h, mn = map(int, v.split(':'))
        add('Médiamétrie / DEPS', 'Durée d’écoute TV par jour (sur téléviseur)', y, m.group(1), h * 60 + mn,
            'minutes', URL_DEPS, 'Fiche TV, tableau 2 ; individus 4 ans et +, France métropolitaine',
            'Mars 2020 : ajout de l’écoute hors domicile et sur autres écrans (15 ans et +)' if y >= 2020 else '')
assert any(r['groupe'] == '15-34 ans' and r['annee'] == 2023 and r['valeur'] == 77 for r in rows)

# 2. Reuters DNR France : lu à l'œil sur les graphiques « Sources of news » et « Trust » (copies PNG archivées)
DNR = {2018: ('https://reutersinstitute.politics.ox.ac.uk/sites/default/files/digital-news-report-2018.pdf', 'p. 79'),
       # 2020/2023/2024 : page d'accueil du rapport (PDF lu en copie locale, lien direct du PDF non vérifié)
       2020: ('https://reutersinstitute.politics.ox.ac.uk/digital-news-report/archive/2020/index.html', 'p. 70'),
       2023: ('https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2023', 'p. 75'),
       2024: ('https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2024', 'p. 81'),
       2025: ('https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2025-06/Digital_News-Report_2025.pdf', 'p. 83')}
src = {  # année : (télé, tout en ligne, réseaux sociaux, presse papier)
    2013: (84, 68, 18, 46), 2018: (71, 68, 36, 20), 2020: (64, 66, 39, 15),
    2023: (64, 60, 34, 15), 2024: (63, 62, 35, 14), 2025: (59, 64, 37, 13)}
for y, vals in src.items():
    url, page = DNR[2025 if y == 2013 else y]
    for lab, v in zip(['Télévision', 'En ligne (tout, y c. réseaux sociaux)', 'Réseaux sociaux', 'Presse papier'], vals):
        add('Reuters DNR', 'Source d’info utilisée la semaine passée', y, lab, v, '%', url,
            f'Graphique « Sources of news », page France {page} ; panel en ligne YouGov ~2 000',
            'Changement d’échantillonnage et de pondération à partir de 2021 ; « en ligne » inclut podcasts et IA en 2025' if y >= 2021 else '')
for y, v, page in [(2015, 38, 'p. 83 (DNR 2025, début de courbe)'), (2018, 35, 'p. 79'), (2020, 23, 'p. 70'),
                   (2023, 30, 'p. 75'), (2024, 31, 'p. 81'), (2025, 29, 'p. 83')]:
    add('Reuters DNR', 'Confiance dans l’info « la plupart du temps »', y, 'Ensemble', v, '%',
        DNR[2025 if y == 2015 else y][0], f'Page France {page}', 'Changement d’échantillonnage à partir de 2021' if y >= 2021 else '')
add('Reuters DNR', 'Confiance dans l’info « la plupart du temps »', 2026, 'Ensemble', 29, '%',
    'https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/france', 'Page web France 2026')
add('Reuters DNR', 'Réseaux sociaux = source principale', 2025, 'Ensemble', 19, '%', DNR[2025][0], 'Texte p. 14 du rapport 2025')
for y, v, page in [(2023, 28, 'p. 75'), (2024, 28, 'p. 81')]:
    add('Reuters DNR', 'A écouté un podcast le mois passé', y, 'Ensemble', v, '%', DNR[y][0], f'Page France {page}')
add('Reuters DNR', 'Podcasts d’info utilisés la semaine passée', 2025, 'Ensemble', 9, '%', DNR[2025][0], 'Page France p. 83',
    'Indicateur différent du précédent (podcasts d’info, semaine)')
add('Reuters DNR', 'A vu HugoDécrypte commenter l’actu la semaine passée', 2025, 'Moins de 35 ans', 22, '%', DNR[2025][0], 'Graphique p. 14-15')
add('Reuters DNR', 'A reçu une formation à l’usage de l’info (éducation aux médias)', 2025, 'Ensemble', 11, '%',
    'https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2025/france', 'Texte page web France 2025 : « lowest level … in our survey »')

# 3. Eurobaromètre Flash (fiches France) : média le plus cité, par âge (lu dans les fiches PDF)
EB = {2022: 'https://data.europa.eu/data/datasets/s2832_fl011ep_eng', 2023: 'https://data.europa.eu/data/datasets/s3153_fl012ep_eng',
      2025: 'https://data.europa.eu/data/datasets/s3592_fl014ep_eng'}
eb = [(2022, '15-24 ans', 'Télévision', 67, 58), (2022, '25-39 ans', 'Télévision', 70, 64), (2022, '40-54 ans', 'Télévision', 80, 75),
      (2022, '55 ans et +', 'Télévision', 86, 85), (2023, '15-24 ans', 'Réseaux sociaux', 59, 59),
      (2023, '25-39 ans', 'Télévision', 64, 61), (2023, '40-54 ans', 'Télévision', 72, 72), (2023, '55 ans et +', 'Télévision', 88, 83),
      (2025, '15-24 ans', 'Réseaux sociaux', 61, 65), (2025, '25-39 ans', 'Télévision', 65, 60), (2025, '40-54 ans', 'Télévision', 73, 71),
      (2025, '55 ans et +', 'Télévision', 85, 82)]
for y, g, media, fr, ue in eb:
    for geo, v in [('France', fr), ('UE27', ue)]:
        add('Eurobaromètre Flash', f'Média le plus cité pour s’informer : {media}', y, f'{g} · {geo}', v, '%', EB[y],
            'Fiche pays France, bloc « Age – most-mentioned response » ; enquête en ligne',
            'Question reformulée en 2025 (« actualité sociale et politique »)' if y == 2025 else '')

# 4. OCDE Truth Quest 2024
URL_TQ = 'https://sdmx.oecd.org/public/rest/data/OECD.STI.DEP,DSD_TQ_SURVEY@DF_TRUTH_QUEST,1.0/all?format=csvfilewithlabels'
tq = pd.read_csv(E / 'europe/oecd/oecd_sdmx_DF_TRUTH_QUEST.csv', low_memory=False)
tq = tq[tq.REF_AREA.isin(['FRA', 'AVG']) & (tq.Population.eq('Total') | tq.Population.str.contains('aged'))]
keep = {'TQ11': None, 'TQ12': None, 'TQ13': None,
        'TQ10': ['A lot or some'], 'TQ9': ['Often'], 'TQ1': ['Not very confident or not at all confident']}
tq_rows = []
for r in tq.itertuples():
    if r.MEASURE not in keep or (keep[r.MEASURE] and r.Scope not in keep[r.MEASURE]):
        continue
    pop = r.Population.replace('Share of adults aged ', '').replace('Total', 'Ensemble')
    tq_rows.append(dict(source='OCDE Truth Quest', indicateur=r.Indicator, annee=2024,
                        groupe=f'{"France" if r.REF_AREA == "FRA" else "Moyenne OCDE"} · {pop}',
                        detail=f'{r.Breakdown} · {r.Scope}', valeur=round(r.OBS_VALUE, 2),
                        unite='score 0-100' if 'score' in r.Indicator.lower() else '%', url=URL_TQ,
                        note_methode='Vague unique 2024, 21 pays ; panel en ligne (méthode non vérifiée)', rupture='', statut='vu'))
pd.DataFrame(tq_rows).to_csv(OUT / 'oecd_truthquest_france.csv', index=False)

# 5. Crédoc Baromètre du numérique (microdonnées, pondération POND)
URL_CR = 'https://www.data.gouv.fr/datasets/barometre-du-numerique'
cr = pd.read_csv(E / 'france/credoc_barometre_numerique_2007-2025.csv',
                 usecols=['ANNEE', 'POND', 'AGE6FUZ', 'US_FACEB', 'RESOC', 'ACTUMED1', 'US_NEWS'], low_memory=False)
def wsh(g, mask):
    return round(100 * g.loc[mask, 'POND'].sum() / g.POND.sum(), 1)
for (y, a), g in cr[cr.ACTUMED1.notna()].groupby(['ANNEE', 'AGE6FUZ']):
    for lab in ['La télévision', 'Internet', 'Les réseaux sociaux', 'La radio', 'La presse écrite']:
        bad = y in (2008, 2012)
        add('Crédoc', f'Média qui permet le mieux de suivre l’actualité : {lab}', y, a, wsh(g, g.ACTUMED1.eq(lab)), '% (pondéré)', URL_CR,
            f'Variable ACTUMED1 ; n={len(g)}', 'Codes presse/réseaux sociaux probablement inversés : NE PAS UTILISER' if bad else '',
            'vu (douteux)' if bad else 'vu')
for (y, a), g in cr[cr.US_FACEB.notna()].groupby(['ANNEE', 'AGE6FUZ']):
    add('Crédoc', 'Utilise Facebook', y, a, wsh(g, g.US_FACEB.eq('Oui')), '% (pondéré)', URL_CR, f'US_FACEB ; n={len(g)}',
        'Effectif ×2 et dispositif modifié en 2020 (cause non vérifiée)' if y >= 2020 else '')
for (y, a), g in cr[cr.RESOC.notna()].groupby(['ANNEE', 'AGE6FUZ']):
    add('Crédoc', 'Réseaux sociaux ou plateformes vidéo tous les jours', y, a,
        wsh(g, g.RESOC.isin(['Plusieurs fois par jour', 'Tous les jours ou presque'])), '% (pondéré)', URL_CR, f'RESOC ; n={len(g)}')
for (y, a), g in cr[cr.US_NEWS.notna()].groupby(['ANNEE', 'AGE6FUZ']):
    add('Crédoc', 'A suivi l’actualité en ligne (12 derniers mois, internautes)', y, a, wsh(g, g.US_NEWS.eq('Oui')), '% (pondéré)',
        URL_CR, f'US_NEWS ; n={len(g)}', 'Base = répondants à la question (internautes), dispositif modifié en 2020' if y >= 2020 else '')

# 6. Arcom Tendances audio-vidéo : sortie du script sources_work/scripts/arcom_tav_shares.py (recalcul)
out = subprocess.run([sys.executable, '-I', str(SW / 'scripts/arcom_tav_shares.py'),
                      str(E / 'arcom_tav2025/base2025.xlsx'), str(E / 'france/2026-tendances-audio-video-arcom-base-anonymisee.xlsx')],
                     capture_output=True, text=True, check=True).stdout
cur = None
for line in out.splitlines()[3:]:
    m = re.match(r'(\S.*?)\s+(15-24 ans|25-34 ans|35 ans et \+|Ensemble 15\+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', line)
    m2 = re.match(r'\s+(15-24 ans|25-34 ans|35 ans et \+|Ensemble 15\+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)', line)
    if m:
        cur, g, p25, p26, n25, n26 = m.groups()
    elif m2 and cur:
        g, p25, p26, n25, n26 = m2.groups()
    else:
        continue
    for y, p, n in [(2025, p25, n25), (2026, p26, n26)]:
        add('Arcom Tendances audio-vidéo', cur, y, g, float(p), '% (pondéré)', 'https://www.data.gouv.fr/datasets/tendances-audio-video-barometre',
            f'n={int(float(n))} ; vague 2025 = terrain nov. 2024', 'Échelle de fréquence 6→7 modalités en 2026 ; libellés 2025 supposés'
            if 'Vidéos' in cur else '', 'vu' if 'AUDIO3' in cur else 'vu (échelle 2025 supposée)')
assert sum(r['source'] == 'Arcom Tendances audio-vidéo' for r in rows) == 40

# 7. Eurostat isoc_ci_ac_i (API, téléchargé dans donnees/brut)
for ind, lab in [('I_IUSNET', 'Utilise les réseaux sociaux (3 derniers mois)'), ('I_IUNW1', 'Lit des sites d’info en ligne (3 derniers mois)')]:
    j = json.loads((BRUT / f'eurostat_{ind}.json').read_text())
    dims, sizes = j['id'], j['size']
    cats = {d: {v: k for k, v in j['dimension'][d]['category']['index'].items()} for d in dims}
    for k, v in j['value'].items():
        k = int(k); idx = {}
        for d, s in zip(reversed(dims), reversed(sizes)):
            idx[d] = cats[d][k % s]; k //= s
        y = int(idx['time'])
        add('Eurostat', lab, y, f'{idx["ind_type"]} · {idx["geo"]}', v, '% des individus',
            f'https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_ci_ac_i?indic_is={ind}',
            'Enquête TIC ménages, 16-74 ans', 'Saut FR 2023→2025 (44 %→71 %) : rupture probable' if ind == 'I_IUSNET' and y >= 2025 else '')

# 8. Pew (États-Unis) : info régulière sur TikTok, tableau « Download data » de la page
URL_PEW = 'https://www.pewresearch.org/short-reads/2024/09/17/more-americans-regularly-get-news-on-tiktok-especially-young-adults/'
t = html.unescape(re.sub(r'<[^>]+>', ' ', (BRUT / 'pew_tiktok.html').read_text(errors='ignore')))
t = re.sub(r'\s+', ' ', t)
m = re.search(r'Ages 18-29 30-49 50-64 65\+ ((?:20\d\d(?: [<\d]+){5} ?)+)', t)
nums = m.group(1).split()
for k in range(0, len(nums), 6):
    y = int(nums[k])
    for g, v in zip(['Ensemble', '18-29 ans', '30-49 ans', '50-64 ans', '65 ans et +'], nums[k + 1:k + 6]):
        add('Pew Research (US)', 'S’informe régulièrement sur TikTok', y, g, 0.5 if v == '<1' else float(v), '%', URL_PEW,
            'Tableau « Download data » ; « <1 » codé 0,5', '')

# 9. La Croix – Verian : crédibilité (2022, 2023) et confiance (2026), lues dans les rapports PDF
LC = {2022: 'https://veriangroup.com/hubfs/FR/Barom%C3%A8tre-de-la-confiance-des-Fran%C3%A7ais-dans-les-media/2022-Jan-Rapport.pdf',
      2023: 'https://veriangroup.com/hubfs/FR/Barom%C3%A8tre-de-la-confiance-des-Fran%C3%A7ais-dans-les-media/2023-Jan-Rapport.pdf'}
for y, vals in {2022: (49, 49, 44, 24), 2023: (None, None, 49, 33)}.items():
    for lab, v in zip(['Radio', 'Journal', 'Télévision', 'Internet'], vals):
        if v is not None:
            add('La Croix – Verian', 'Crédibilité : « les choses se sont passées comme … le raconte »', y, lab, v, '%', LC[y],
                'Rapport, page « La crédibilité des médias »',
                '2022 : 1 016 pers. en face-à-face ; 2023 : 1 500 pers. surtout en ligne (changement de mode)')
U26 = 'https://www.veriangroup.com/hubfs/C121003251%20-%20La%20Croix%20-%20Barom%C3%A8tre%20M%C3%A9dias%202025%20-%20Rapport%20final-2.pdf'
for lab, v in [('Journaux télévisés', 65), ('Réseaux sociaux', 27), ('Influenceurs / créateurs', 20)]:
    add('La Croix – Verian', 'Fait confiance pour s’informer', 2026, lab, v, '%', U26, 'Rapport janv. 2026, p. 22 ; base 1 500',
        'Nouvelle question (confiance) : non comparable à la crédibilité')
for lab, v in [('Télévision', 72), ('Réseaux sociaux + influenceurs + IA', 45), ('Podcasts', 13)]:
    add('La Croix – Verian', 'Utilise chaque jour pour s’informer', 2026, lab, v, '%', U26, 'Rapport janv. 2026, p. 14 ; base 1 500')

df = pd.DataFrame(rows)
df.to_csv(OUT / 'series_longues.csv', index=False)
print(df.groupby('source').size().to_string()); print('OCDE :', len(tq_rows))
