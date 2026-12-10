"""Valeurs exactes Reuters Institute (Digital News Report, page France) → dashboard/data_longues/reuters_france_exact.csv.

Les graphiques en courbes des pages France sont vectoriels : chaque point est un sommet de trait.
On lit sa hauteur entre l'axe 0 % et l'axe 100 % du graphique ; Reuters publie des entiers, donc
la valeur retrouvée est exacte quand elle tombe sur un entier (écart < 0,15 point ; sinon « à vérifier »).
Les couleurs des séries sont reconnues par les étiquettes imprimées de la première année
(2013 : TV 84 %, en ligne 68 %, presse 46 %, réseaux sociaux 18 %).

Usage (pdfplumber requis, hors du tableau de bord) :
    python reuters_exact.py DOSSIER_DES_PDF [FICHIER_CSV_DE_SORTIE]
DOSSIER_DES_PDF contient DNR_2013.pdf, DNR_2020.pdf, DNR_2023.pdf, DNR_2024.pdf, DNR_2025.pdf (URL ci-dessous).
"""
import sys
from collections import defaultdict
from pathlib import Path
import pandas as pd
import pdfplumber

OUT = Path(__file__).resolve().parents[2] / 'dashboard' / 'data_longues' / 'reuters_france_exact.csv'
URL = {
    2013: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/research/files/Digital%2520News%2520Report%25202013.pdf',
    2018: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/digital-news-report-2018.pdf',
    2020: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2020-06/DNR_2020_FINAL.pdf',
    2023: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2023-06/Digital_News_Report_2023.pdf',
    2024: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2024-06/RISJ_DNR_2024_Digital_v10%20lr.pdf',
    2025: 'https://reutersinstitute.politics.ox.ac.uk/sites/default/files/2025-06/Digital_News-Report_2025.pdf',
}
SOURCES = 'Source d’info utilisée la semaine passée'
TRUST = 'Confiance dans l’info « la plupart du temps »'
FIRST = {'84%': 'Télévision', '68%': 'En ligne (tout, y c. réseaux sociaux)', '46%': 'Presse papier', '18%': 'Réseaux sociaux'}
# édition → (page, cadre x0, x1, haut, bas) du graphique « Sources of news » et du graphique « Overall trust »
CHARTS = {
    2020: (70, (185, 355, 330, 440), None),
    2023: (75, (275, 540, 262, 395), (40, 250, 530, 620)),
    2024: (81, (58, 300, 310, 402), (40, 250, 525, 625)),
    2025: (83, (40, 305, 312, 410), (40, 250, 535, 625)),
}
RETAINED = 2024  # série la plus récente cohérente avec 2020 et 2023 ; 2025 pour l'année 2025 (voir README)


def colour(c):
    return tuple(round(v, 2) for v in c)


def read_chart(page, box, first_year):
    """{couleur: {année: valeur}} pour un graphique en courbes vectoriel."""
    x0, x1, top, bottom = box
    inside = [l for l in page.lines if l['x0'] >= x0 and l['x1'] <= x1 and l['top'] >= top and l['bottom'] <= bottom]
    axis = max((l for l in inside if abs(l['x0'] - l['x1']) < .01 and l['bottom'] - l['top'] > 50),
               key=lambda l: l['bottom'] - l['top'])
    zero, hundred = axis['bottom'], axis['top']
    ticks = sorted({round(l['x0'], 1) for l in inside if abs(l['x0'] - l['x1']) < .01
                    and l['bottom'] - l['top'] < 5 and abs(l['bottom'] - zero) < 1})
    out = defaultdict(dict)
    for l in inside:
        if l['linewidth'] <= 1.2:
            continue
        for x, y in l['pts']:
            i = min(range(len(ticks)), key=lambda k: abs(ticks[k] - x))
            if abs(ticks[i] - x) <= 0.6:  # sinon : trait de légende
                out[colour(l['stroking_color'])][first_year + i] = (zero - y) / (zero - hundred) * 100
    return out


def label_colours(page, box):
    x0, x1, top, bottom = box
    words = page.within_bbox((x0 - 30, top - 5, x1, bottom)).extract_words(extra_attrs=['non_stroking_color'])
    return {colour(w['non_stroking_color']): FIRST[w['text']] for w in words if w['text'] in FIRST}


def rows(folder):
    out = []
    for edition, (p, sources_box, trust_box) in CHARTS.items():
        with pdfplumber.open(Path(folder) / f'DNR_{edition}.pdf') as pdf:
            page = pdf.pages[p - 1]
            names = label_colours(page, sources_box)
            charts = [(SOURCES, read_chart(page, sources_box, 2013), names)]
            if trust_box:
                charts.append((TRUST, read_chart(page, trust_box, 2015), None))
            for indicator, chart, names_ in charts:
                for c, values in chart.items():
                    group = 'Ensemble' if names_ is None else names_.get(c)
                    if group is None:
                        continue
                    for year, v in sorted(values.items()):
                        exact = abs(v - round(v)) < 0.15
                        out.append(dict(annee=year, indicateur=indicator, groupe=group,
                                        valeur=round(v) if exact else round(v, 1),
                                        exactitude='exacte (coordonnées du graphique vectoriel)' if exact
                                        else 'à vérifier (point hors entier sur le graphique)',
                                        document='Reuters Institute, Digital News Report', edition=edition, page=p, url=URL[edition]))
    t = pd.DataFrame(out)
    keep = (t.edition == RETAINED) | ((t.edition == 2025) & (t.annee == 2025))
    t['retenue'] = keep.map({True: 'oui', False: 'non'})
    return t


# Étiquettes imprimées dans le texte ou sur le graphique (contrôle, recopiées à la main).
PRINTED = [
    (2013, 'Télévision', 84, 2013, 'Figure 1.3a, p. 27'), (2013, 'Presse papier', 46, 2013, 'Figure 1.3a, p. 27'),
    (2013, 'En ligne (tout, y c. réseaux sociaux)', 68, 2013, 'Figure 1.3a, p. 27'),
    (2018, 'Télévision', 71, 2018, 'page France, p. 79'), (2018, 'Réseaux sociaux', 36, 2018, 'page France, p. 79'),
    (2018, 'En ligne (tout, y c. réseaux sociaux)', 68, 2018, 'page France, p. 79'),
    (2018, 'Presse papier', 20, 2018, 'page France, p. 79 (texte : « 46 % to 20 % »)'),
]


def printed():
    return pd.DataFrame([dict(annee=y, indicateur=SOURCES, groupe=g, valeur=v, exactitude='exacte (étiquette imprimée)',
                              document='Reuters Institute, Digital News Report', edition=e, page=p, url=URL[e], retenue='contrôle')
                         for y, g, v, e, p in PRINTED])


if __name__ == '__main__':
    folder = sys.argv[1]
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else OUT
    t = pd.concat([rows(folder), printed()], ignore_index=True)
    t = t.sort_values(['indicateur', 'groupe', 'annee', 'edition'], kind='stable')
    t.to_csv(out, index=False)
    kept = t[t.retenue == 'oui']
    # contrôle : chaque valeur retenue est la même dans toutes les éditions 2020–2024 (hors 2025, voir README)
    for r in kept.itertuples():
        other = t[(t.annee == r.annee) & (t.indicateur == r.indicateur) & (t.groupe == r.groupe) & t.edition.isin([2020, 2023, 2024])
                  & (t.retenue != 'contrôle')]
        assert other.valeur.nunique() <= 1, (r.annee, r.groupe, list(other.valeur))
        check = t[(t.annee == r.annee) & (t.groupe == r.groupe) & (t.indicateur == r.indicateur) & (t.retenue == 'contrôle')]
        assert (check.valeur == r.valeur).all(), (r.annee, r.groupe, list(check.valeur), r.valeur)
    print(f'{len(t)} lignes, {len(kept)} retenues → {out}')
