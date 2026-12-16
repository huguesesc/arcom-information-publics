"""Tableaux du tableau de bord ARCOM (app_arcom.py) : fonctions pures, testables sans Streamlit.

Toutes les tables ont la même forme : `row` (libellé), `series` (vide si une seule série),
`value` (pourcentage pondéré, minutes ou score ; vide si masqué), `n` (personnes ou jugements).
Descriptif uniquement : aucune régression, aucun intervalle de confiance, aucun test.
Un groupe de moins de 50 personnes (ou jugements) n'a pas de valeur.
"""
from pathlib import Path
import pandas as pd
from i18n import language
from data import CHANNELS, estimate
import judgments_data as jd
import note_tables as nt

HERE = Path(__file__).resolve().parent
LONG = HERE / 'data_longues'
FILES = ['series_longues.csv', 'oecd_truthquest_france.csv', 'coupes_enquete_fausses_infos.csv',
         'confiance_barometre_2023_2025.csv', 'reuters_france_exact.csv']
TV_BREAK = 2020  # Médiamétrie : nouvelle mesure depuis mars 2020 (écoute hors domicile et autres écrans)
REUTERS_BREAK = 2021  # Reuters : depuis 2021, les personnes sans info le mois passé restent dans l'échantillon
ALL_AGES = nt.ALL_AGES
AGE_FILTER = [ALL_AGES, '15–24 ans', '25–34 ans', '35 ans et plus']
OLDER = ['35–44 ans', '45–59 ans', '60 ans et plus']  # enquête : « 35 ans et plus » = ces trois groupes
CSV_AGE = {ALL_AGES: 'Ensemble', '15–24 ans': '15-24 ans', '25–34 ans': '25-34 ans', '35 ans et plus': '35 ans et +'}
SURVEY_CSV_AGE = {'15-24 ans': '15–24 ans', '25-34 ans': '25–34 ans', '35-44 ans': '35–44 ans',
                  '45-59 ans': '45–59 ans', '60 ans et +': '60 ans et plus'}
COLUMNS = ['row', 'series', 'value', 'n']

SRC_BARO25 = 'ARCOM, baromètre « Les Français et l’information », 2025 [3]'
SRC_BARO = 'ARCOM, baromètre « Les Français et l’information », 2023 et 2025 [3]'
SRC_BARO23 = 'ARCOM, baromètre « Les Français et l’information », 2023 [3]'
SRC_SURVEY = 'ARCOM, enquête « Les Français et les fausses informations », nov. 2025 [6]'
SRC_DEPS = 'Médiamétrie / DEPS, Chiffres clés 2024 – Télévision, tableau 2 [1]'
SRC_REUTERS = 'Reuters Institute, Digital News Report, pages France [2]'
SRC_EURO = 'Commission européenne, Eurobaromètre Flash 2022, 2023, 2025 [4]'
SRC_TAV = 'ARCOM, Tendances audio-vidéo 2025 et 2026 [5]'
SRC_OECD = 'OCDE, Truth Quest Survey 2024 [7]'
SRC_LACROIX = 'La Croix – Verian – La Poste, janvier 2026 [8]'


# ---------------------------------------------------------------- format français
def fr(x, digits=1):
    return (f'{x:,.{digits}f}' if language() == 'en' else f'{x:.{digits}f}'.replace('.', ',')).replace('-', '−')


def pct(x, digits=1):
    return fr(x, digits) + ('%' if language() == 'en' else ' %')


def hm(minutes):
    h, m = divmod(int(round(minutes)), 60)
    return f'{h} h {m:02d}'


def nfr(n):
    return f'{int(n):,}' if language() == 'en' else f'{int(n):,}'.replace(',', ' ')


# ---------------------------------------------------------------- outils
def read(name, folder=LONG):
    return pd.read_csv(Path(folder) / name)


def load_long(folder=LONG):
    return {name.split('.')[0]: read(name, folder) for name in FILES}


def table(rows, sort=True):
    t = pd.DataFrame(rows).reindex(columns=COLUMNS)
    t['series'] = t.series.fillna('')
    t['value'] = pd.to_numeric(t.value, errors='coerce')
    if sort:
        t = t.sort_values('value', ascending=False, na_position='last', kind='stable')
    return t.reset_index(drop=True)


def from_nt(t, series=''):
    """Table de note_tables (row, percent, n) → forme commune."""
    return table([dict(row=r.row, series=series, value=r.percent, n=r.n) for r in t.itertuples()], sort=False)


def lookup(t, row, series=''):
    sub = t[(t.row == row) & (t.series == series)]
    return None if sub.empty or pd.isna(sub.value.iloc[0]) else float(sub.value.iloc[0])


def survey_age(full, age):
    if age == ALL_AGES:
        return full
    if age == '35 ans et plus':
        return full[full.age.isin(OLDER)]
    return full[full.age == age]


# ---------------------------------------------------------------- baromètre ARCOM
def daily(frames, year, age):
    return from_nt(nt.daily_channels(nt.select_age(frames[year], age), year), year)


def daily_evolution(frames, age):
    return daily_evolution_from(daily(frames, '2023', age), daily(frames, '2025', age))


def daily_evolution_from(before, now):
    """Deux barres par canal (2023, 2025), dans l'ordre 2025 (plus utilisé en haut)."""
    order = list(now.row)
    t = pd.concat([before, now], ignore_index=True)
    t['row'] = pd.Categorical(t.row, categories=order, ordered=True)
    t = t.sort_values(['row', 'series'], kind='stable')
    t['row'] = t.row.astype(str)
    return t.reset_index(drop=True)


def preferred(frames, age):
    return from_nt(nt.preferred_channels(nt.select_age(frames['2025'], age)))


def platforms(frames, age):
    return from_nt(nt.platforms_daily(nt.select_age(frames['2025'], age)))


def formats(frames, age):
    return from_nt(nt.formats_preferred(nt.select_age(frames['2023'], age)))


def durations(t):
    return table([dict(row=r.response, value=r.percent, n=r.n) for r in t.itertuples()], sort=False)


def video_length(frames, age):
    return durations(nt.video_length(nt.select_age(frames['2023'], age)))


def youtube_length(frames, age):
    return durations(nt.youtube_length_one(nt.select_age(frames['2025'], age)))


def ia_daily(frames):
    i = CHANNELS.index('IA conversationnelle') + 1
    rows = [dict(row=a, **_res(estimate(nt.select_age(frames['2025'], a), f'channel_{i}', [1, 2]))) for a in AGE_FILTER]
    return table(rows, sort=False)


def _res(r):
    return dict(value=r['percent'], n=r['n'])


# ---------------------------------------------------------------- enquête fausses informations
INDICATORS = {
    'Voit de fausses informations au moins chaque semaine': ('FAKE1', [1, 2, 3]),
    'A déjà partagé une fausse information': ('FAKE3', [1, 2]),
    'Vérifie systématiquement avant de partager': ('FAKE3B', [1]),
    'Juge correctement les fausses publications': 'false',
    'Juge correctement les vraies publications': 'true',
}
CORRECT_FALSE = 'Juge correctement les fausses publications'


def indicator(frame, name):
    spec = INDICATORS[name]
    if spec == 'false':  # fausse jugée « plutôt inexacte » ou « inexacte » ; moyenne par personne
        return jd.mean_result(frame, frame[[f'CRED_{i}' for i in range(1, 8)]].isin([3, 4]).mean(axis=1))
    if spec == 'true':
        return jd.mean_result(frame, frame[[f'CRED_{i}' for i in range(8, 11)]].le(2).mean(axis=1))
    return estimate(frame, *spec)


def indicator_by_age(full, name):
    return table([dict(row=a, **_res(indicator(full[full.age == a], name))) for a in jd.AGES])


def indicator_by_channel(full, name, age=ALL_AGES):
    sub = survey_age(full, age)
    groups = [c for c in CHANNELS + ['Non renseigné'] if (sub.preferred == c).any()]
    return table([dict(row=c, **_res(indicator(sub[sub.preferred == c], name))) for c in groups])


def correct_by_post(full, age=ALL_AGES):
    sub = survey_age(full, age)
    rows = [dict(row=jd.SHORT_ITEMS[i - 1], series='Fausse' if i <= 7 else 'Vraie',
                 **_res(estimate(sub, f'CRED_{i}', [3, 4] if i <= 7 else [1, 2]))) for i in range(1, 11)]
    return table(rows)


def banner_pooled(full, age=ALL_AGES):
    return from_nt(nt.banner_pooled(survey_age(full, age)))


def banner_by_post(full, age=ALL_AGES):
    t = nt.banner_by_post(survey_age(full, age))
    return table([dict(row=r.row, series=r.series, value=r.percent, n=r.n) for r in t.itertuples()], sort=False)


def banner_by_age(full):
    rows = []
    for a in jd.AGES:
        for r in nt.banner_pooled(full[full.age == a]).itertuples():
            rows.append(dict(row=a, series=r.row, value=r.percent, n=r.n))
    return table(rows, sort=False)


def banner_true_post(full):
    """Seule publication vraie étiquetée (n° 10) : part qui la juge exacte selon l'étiquette."""
    rows = []
    for code, label in nt.BANNER.items():
        sub = full[full.FC_10 == code]
        rows.append(dict(row=label, **_res(estimate(sub, 'CRED_10', [1, 2]))))
    return table(rows, sort=False)


# ---------------------------------------------------------------- coupes déjà calculées (enquête)
def coupe(c, theme, indicateur=None, type_groupe=None, groupe=None):
    sub = c[c.theme.str.startswith(theme)]
    if indicateur is not None:
        sub = sub[sub.indicateur == indicateur]
    if type_groupe is not None:
        sub = sub[sub.type_groupe == type_groupe]
    if groupe is not None:
        sub = sub[sub.groupe == groupe]
    return sub


def coupe_group(age):
    """Groupe d'âge disponible dans le tableau déjà calculé, sinon None (pas de « 35 ans et plus »)."""
    return {ALL_AGES: 'Ensemble', '15–24 ans': '15-24 ans', '25–34 ans': '25-34 ans'}.get(age)


def usage_groups(c):
    """Figure 3 de la note : usagers quotidiens des réseaux sociaux vs rares."""
    rows_ = [('Voient de fausses infos chaque semaine', 'Voit des fausses infos au moins chaque semaine'),
             ('Ont déjà partagé une fausse info', 'A déjà partagé une fausse info (sciemment ou non)'),
             ('Jugent correctement les fausses publications', 'Fausses publications jugées fausses (part moyenne des 7)')]
    groups = [('Réseaux sociaux : chaque jour', 'Chaque jour'),
              ('Réseaux sociaux : moins souvent / jamais', 'Rarement ou jamais')]
    rows = []
    for label, ind in rows_:
        for g, name in groups:
            x = coupe(c, '1.', ind, groupe=g).iloc[0]
            rows.append(dict(row=label, series=name, value=x.valeur_pct, n=x.n))
    return table(rows, sort=False)


def vigilance(c):
    sub = coupe(c, '1.', 'Fausses publications jugées fausses (part moyenne des 7)', 'Vérification avant partage')
    return table([dict(row=r.groupe, value=r.valeur_pct, n=r.n) for r in sub.itertuples()])


def tools(c, theme):
    sub = coupe(c, theme, groupe='Ensemble')
    return table([dict(row=r.indicateur, value=r.valeur_pct, n=r.n) for r in sub.itertuples()])


def actions(c, age=ALL_AGES):
    g = coupe_group(age) or 'Ensemble'
    sub = coupe(c, '8.', groupe=g)
    return table([dict(row=r.indicateur, value=r.valeur_pct, n=r.n) for r in sub.itertuples()])


# ---------------------------------------------------------------- séries longues et sources externes
def series(s):
    """Séries longues affichables : jamais les lignes Crédoc 2008/2012 marquées « NE PAS UTILISER »."""
    bad = s.rupture.fillna('').str.contains('NE PAS UTILISER') | s.statut.fillna('').str.contains('douteux')
    return s[~bad]


TV_GROUPS = {'15-34 ans': '15–34 ans', '50 ans et +': '50 ans et plus', 'Ensemble': 'Ensemble (4 ans et plus)'}


def tv_duration(s):
    # 35-49 ans (2014-2018) et 15-49 ans (2019-2022) : groupes changés par la source, séries non continues.
    d = series(s)
    d = d[(d.source == 'Médiamétrie / DEPS') & d.groupe.isin(list(TV_GROUPS))]
    return table([dict(row=int(r.annee), series=TV_GROUPS[r.groupe], value=r.valeur) for r in d.itertuples()], sort=False)


REUTERS_GROUPS = ['Télévision', 'Réseaux sociaux', 'Presse papier']


def reuters_exact(r, indicateur):
    """Valeurs exactes retenues (graphiques vectoriels des pages France, voir data_longues/README.md)."""
    return r[(r.retenue == 'oui') & (r.indicateur == indicateur)]


def reuters_sources(r):
    d = reuters_exact(r, 'Source d’info utilisée la semaine passée')
    d = d[d.groupe.isin(REUTERS_GROUPS)]
    return table([dict(row=int(x.annee), series=x.groupe, value=x.valeur) for x in d.itertuples()], sort=False)


def reuters_trust(r, s):
    """2015–2025 : valeurs exactes ; 2026 : page web France 2026 (séries longues)."""
    d = reuters_exact(r, 'Confiance dans l’info « la plupart du temps »')
    rows = [dict(row=int(x.annee), series='Ensemble', value=x.valeur) for x in d.itertuples()]
    late = series(s)
    late = late[(late.source == 'Reuters DNR') & (late.indicateur == 'Confiance dans l’info « la plupart du temps »')
                & (late.annee > d.annee.max())]
    rows += [dict(row=int(x.annee), series='Ensemble', value=x.valeur) for x in late.itertuples()]
    return table(rows, sort=False)


def periods(t, brk):
    """Pour chaque série : (début, fin) avant la rupture et (début, fin) après, en (année, valeur)."""
    out = {}
    for s_, sub in t.sort_values('row').groupby('series', sort=False):
        before, after = sub[sub.row < brk], sub[sub.row >= brk]
        out[s_] = [((int(p.row.iloc[0]), float(p.value.iloc[0])), (int(p.row.iloc[-1]), float(p.value.iloc[-1])))
                   for p in (before, after) if len(p)]
    return out


# ---------------------------------------------------------------- repère « filtre Âge » (affichage et PDF)
AGE_BADGES = {
    'oui': 'Filtre Âge appliqué',
    'externe': 'Source externe — le filtre Âge ne s’applique pas',
    'tous': 'Tous âges — le filtre Âge ne s’applique pas',
    'par_age': 'Comparaison par âge — le filtre Âge ne s’applique pas',
    'fixe': '15–24 ans seulement — le filtre Âge ne s’applique pas',
}


def age_badge(kind, age=ALL_AGES):
    """(texte, filtre appliqué ?) ; « partiel » : tableau déjà calculé sans groupe « 35 ans et plus »."""
    if kind == 'partiel':
        if age == '35 ans et plus':
            return 'Tous âges ici (pas de groupe « 35 ans et plus » dans ce tableau) — le filtre Âge ne s’applique pas', False
        return 'Filtre Âge appliqué, sauf pour « 35 ans et plus » (tous âges alors)', True
    return AGE_BADGES[kind], kind == 'oui'


def long_value(s, source, indicateur, groupe, annee=None):
    d = series(s)
    d = d[(d.source == source) & (d.indicateur == indicateur) & (d.groupe == groupe)]
    if annee is not None:
        d = d[d.annee == annee]
    return float(d.valeur.iloc[0])


def eurobarometer(s):
    d = series(s)
    d = d[(d.source == 'Eurobaromètre Flash') & (d.groupe == '15-24 ans · France')].sort_values('annee')
    rows = [dict(row=f'{r.annee} · {r.indicateur.split(" : ")[1]}', value=r.valeur) for r in d.itertuples()]
    return table(rows, sort=False)


def short_videos(s):
    d = series(s)
    d = d[d.indicateur == 'Vidéos courtes : au moins 1 fois/semaine']
    names = {'15-24 ans': '15–24 ans', '25-34 ans': '25–34 ans', '35 ans et +': '35 ans et plus', 'Ensemble 15+': 'Ensemble'}
    rows = [dict(row=names[r.groupe], series=str(r.annee), value=r.valeur,
                 n=int(r.note_methode.split(';')[0].replace('n=', ''))) for r in d.itertuples()]
    return table(rows, sort=False)


def lacroix(s):
    d = series(s)
    d = d[(d.source == 'La Croix – Verian') & (d.indicateur == 'Fait confiance pour s’informer')]
    return table([dict(row=r.groupe, value=r.valeur) for r in d.itertuples()])


OECD_AGES = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+']
OECD_SERIES = {'France': 'France', 'Moyenne OCDE': 'Moyenne des 21 pays'}


def _age_label(a):
    return {'Ensemble': 'Tous âges (18 ans et plus)', '65+': '65 ans et plus'}.get(a, a.replace('-', '–') + ' ans')


def truthquest(o):
    d = o[o.indicateur == 'Overall Truth Quest score']
    rows = []
    for a in ['Ensemble'] + OECD_AGES:
        for key, name in OECD_SERIES.items():
            x = d[d.groupe == f'{key} · {a}']
            rows.append(dict(row=_age_label(a), series=name, value=float(x.valeur.iloc[0])))
    return table(rows, sort=False)


def public_tv(o):
    """18–24 ans : confiance dans la télévision publique et fréquence d'usage (OCDE)."""
    spec = [('Font confiance à la télévision publique', 'Trust in information by media source', 'Public television · A lot or some'),
            ('Utilisent souvent les réseaux sociaux', 'Media consumption by source and frequency', 'Social media sites or apps · Often'),
            ('Regardent souvent la télévision publique', 'Media consumption by source and frequency', 'Public television · Often')]
    rows = []
    for label, ind, detail in spec:
        for key, name in OECD_SERIES.items():
            x = o[(o.indicateur == ind) & (o.detail == detail) & (o.groupe == f'{key} · 18-24')]
            rows.append(dict(row=label, series=name, value=float(x.valeur.iloc[0])))
    return table(rows, sort=False)


def reference_sources(cf, age=ALL_AGES):
    d = cf[cf.indicateur.str.startswith('« Source de référence »') & (cf.groupe == CSV_AGE[age])]
    return table([dict(row=r.indicateur.split(' : ')[1], value=r.valeur_pct, n=r.n) for r in d.itertuples()])


def ia_trust(cf):
    d = cf[cf.indicateur == 'Confiance dans les infos venant de : IA conversationnelle']
    by = {r.groupe: r for r in d.itertuples()}
    return table([dict(row=a, value=by[CSV_AGE[a]].valeur_pct, n=by[CSV_AGE[a]].n) for a in AGE_FILTER], sort=False)


# Études extérieures citées dans la note (références [10] et [11]) : chiffres repris tels quels.
EXTERNAL = table([
    dict(row='Croyance dans le faux, étiquette de vérification (21 expériences, 14 133 participants)', value=-28),
    dict(row='Partage du faux, étiquette de vérification (mêmes expériences)', value=-25),
    dict(row='Republications sur X après une note de la communauté (Chuai et al. 2024)', value=-62.0),
    dict(row='Republications sur X après une note de la communauté (Slaughter et al. 2025)', value=-46.1),
], sort=False)


def key_figures(frames, full):
    """Les quatre chiffres clés de la page d'accueil (tous calculés sur les données)."""
    young = nt.daily_channels(nt.select_age(frames['2025'], '15–24 ans'), '2025').set_index('row')
    fake = jd.acceptance(full).set_index('channel')
    banner = nt.banner_pooled(full).set_index('row')
    expo = indicator(full, 'Voit de fausses informations au moins chaque semaine')
    rows = [dict(row='15–24 ans qui s’informent chaque jour sur les réseaux sociaux (2025)',
                 value=young.percent['Réseaux sociaux'], n=young.n['Réseaux sociaux']),
            dict(row='Voient de fausses informations au moins chaque semaine', value=expo['percent'], n=expo['n']),
            dict(row='Acceptent en moyenne les fausses publications', value=fake.percent['Publications fausses'],
                 n=fake.n['Publications fausses'])]
    rows += [dict(row=f'Fausses publications jugées exactes · {label}', value=banner.percent[label], n=banner.n[label])
             for label in ['Sans étiquette', 'Bandeau de vérification']]
    return table(rows, sort=False)


# ---------------------------------------------------------------- catalogue : un seul calcul pour l'affichage et l'export
def catalog(frames, full, long, age):
    """Toutes les tables affichées, pour le filtre d'âge choisi : clé → (page, graphique, source, table)."""
    s, o, c, cf = long['series_longues'], long['oecd_truthquest_france'], long['coupes_enquete_fausses_infos'], long['confiance_barometre_2023_2025']
    rx = long['reuters_france_exact']
    out = {}

    def add(key, page, title, source, t, filtre):
        out[key] = dict(page=page, graphique=title, source=source, table=t, filtre=filtre)

    P0, P1, P2, P3 = 'Constat', 'Problème', 'Recommandations', 'L’essentiel'
    add('K', P3, 'Chiffres clés (tous âges, sauf le premier : 15–24 ans)', f'{SRC_BARO25} ; {SRC_SURVEY}', key_figures(frames, full), 'tous')
    add('C1', P0, 'C1 Durée de télévision par jour (minutes)', SRC_DEPS, tv_duration(s), 'externe')
    add('C2', P0, 'C2 Sources utilisées la semaine passée (%)', SRC_REUTERS, reuters_sources(rx), 'externe')
    add('C3', P0, f'C3 Canaux utilisés chaque jour, 2025 · {age}', SRC_BARO25, daily(frames, '2025', age), 'oui')
    add('C3b', P0, f'C3 Canaux utilisés chaque jour, 2023 · {age}', SRC_BARO23, daily(frames, '2023', age), 'oui')
    add('C4', P0, f'C4 Canal préféré, 2025 · {age}', SRC_BARO25, preferred(frames, age), 'oui')
    add('C5', P0, f'C5 Plateformes utilisées chaque jour, 2025 · {age}', SRC_BARO25, platforms(frames, age), 'oui')
    add('C6', P0, 'C6 Média le plus cité par les 15–24 ans, France (%)', SRC_EURO, eurobarometer(s), 'externe')
    for name in INDICATORS:
        add(f'P1:{name}', P1, f'P1 {name}, par âge', SRC_SURVEY, indicator_by_age(full, name), 'par_age')
        add(f'P3:{name}', P1, f'P3 {name}, selon le canal préféré · {age}', SRC_SURVEY, indicator_by_channel(full, name, age), 'oui')
    add('P2', P1, f'P2 Part qui juge correctement chaque publication · {age}', SRC_SURVEY, correct_by_post(full, age), 'oui')
    add('P4', P1, 'P4 Usagers quotidiens des réseaux sociaux vs rares', SRC_SURVEY, usage_groups(c), 'tous')
    add('P5', P1, 'P5 Score Truth Quest (sur 100), par âge', SRC_OECD, truthquest(o), 'externe')
    add('P6', P1, 'P6 Confiance dans l’information « la plupart du temps » (%)', SRC_REUTERS, reuters_trust(rx, s), 'externe')
    add('P6b', P1, 'P6 Fait confiance pour s’informer, janvier 2026 (%)', SRC_LACROIX, lacroix(s), 'externe')
    add('R1', P2, f'R1 Fausses publications jugées exactes selon l’étiquette · {age}', SRC_SURVEY, banner_pooled(full, age), 'oui')
    add('R1post', P2, f'R1 Par publication · {age}', SRC_SURVEY, banner_by_post(full, age), 'oui')
    add('R1age', P2, 'R1 Effet du bandeau par âge', SRC_SURVEY, banner_by_age(full), 'par_age')
    add('R1true', P2, 'R1 Publication vraie n° 10 jugée exacte selon l’étiquette', SRC_SURVEY, banner_true_post(full), 'tous')
    add('R1ext', P2, 'R1 Études extérieures (variation en %)', 'Martel et Rand 2024 [10] ; Chuai et al. 2024, Slaughter et al. 2025 [11]', EXTERNAL, 'externe')
    add('R2fmt', P2, f'R2 Format privilégié, 2023 · {age}', SRC_BARO23, formats(frames, age), 'oui')
    add('R2len', P2, f'R2 Durée préférée d’une vidéo d’information, 2023 · {age}', SRC_BARO23, video_length(frames, age), 'oui')
    add('R2yt', P2, f'R2 Durée préférée sur YouTube, 2025 · {age}', SRC_BARO25, youtube_length(frames, age), 'oui')
    add('R2short', P2, 'R2 Vidéos courtes au moins chaque semaine (%)', SRC_TAV, short_videos(s), 'par_age')
    add('R2tv', P2, 'R2 18–24 ans : télévision publique et réseaux sociaux (%)', SRC_OECD, public_tv(o), 'externe')
    add('R2ref', P2, f'R2 « Source de référence » parmi ceux qui la suivent · {age}', SRC_BARO25, reference_sources(cf, age), 'oui')
    add('R3age', P2, 'R3 Juge correctement les fausses publications, par âge', SRC_SURVEY, indicator_by_age(full, CORRECT_FALSE), 'par_age')
    add('R3unknown', P2, 'R3 Ne connaît pas l’outil de vérification (tous âges)', SRC_SURVEY, tools(c, '9b.'), 'tous')
    add('R3useful', P2, 'R3 Outil jugé efficace par ceux qui l’utilisent (tous âges)', SRC_SURVEY, tools(c, '10.'), 'tous')
    g = coupe_group(age) or 'Ensemble'
    add('R3actions', P2, f'R3 Actions citées parmi les trois plus efficaces · {g}', SRC_SURVEY, actions(c, age), 'partiel')
    add('R3vigil', P2, 'R3 Jugement correct des fausses publications selon la vérification déclarée', SRC_SURVEY, vigilance(c), 'tous')
    add('R4daily', P2, 'R4 S’informe chaque jour via une IA conversationnelle, 2025', SRC_BARO25, ia_daily(frames), 'par_age')
    add('R4trust', P2, 'R4 Fait confiance aux informations venant d’une IA conversationnelle, 2025', SRC_BARO25, ia_trust(cf), 'par_age')
    return out


def export(cat):
    parts = []
    for key, item in cat.items():
        t = item['table']
        groupe = t.row.astype(str) + t.series.map(lambda x: f' · {x}' if x else '')
        parts.append(pd.DataFrame(dict(page=item['page'], graphique=item['graphique'], groupe=groupe,
                                       valeur=t.value.round(2), n=t.n, source=item['source'])))
    return pd.concat(parts, ignore_index=True)
