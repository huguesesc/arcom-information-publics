# Confiance dans le baromètre ARCOM « Les Français et l'information » 2023 (POIDS03) et 2025 (POIDS), par âge.
# CONF1 : « on peut faire confiance à la plupart des infos » ; INF3 : confiance par type de personne ;
# SOURCES1TER (2025) : la marque est « une source de référence », parmi ceux qui la consomment.
# Usage (depuis la racine du dépôt, fichiers officiels préparés par bootstrap) : python analysis/vague2/confiance_barometre.py
from pathlib import Path
import pandas as pd

R = Path(__file__).resolve().parents[2]  # racine du dépôt
U = 'https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre'
num = lambda s: pd.to_numeric(s.astype(str).str.replace(',', '.'), errors='coerce')

a = pd.read_excel(R / 'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx',
                  usecols=['POIDS03', 'RS2C_RECODE_AG_R', 'CONF1_R'] + [f'INF3_R_{k}' for k in range(1, 10)])
b = pd.read_csv(R / '2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv', sep=';',
                encoding='utf-8-sig', low_memory=False)
A = {1: '15-24 ans', 2: '15-24 ans', 3: '25-34 ans'}
age23 = a.RS2C_RECODE_AG_R.map(lambda v: A.get(v, '35 ans et +'))
age25 = b.RS2C_RECODE_AGE.map(lambda v: A.get(v, '35 ans et +'))
w23, w25 = num(a.POIDS03), num(b.POIDS)
assert w23.gt(0).all() and w25.gt(0).all() and len(a) == 3346 and len(b) == 3377
rows = []

def put(year, ind, g, ok, valid, w, url=U, note=''):
    n = int(valid.sum())
    v = round(100 * w[valid & ok].sum() / w[valid].sum(), 1) if n else None
    rows.append(dict(source='Baromètre ARCOM Les Français et l’information', annee=year, indicateur=ind, groupe=g,
                     valeur_pct=v if n >= 50 else None, n=n, masque=n < 50, url=url, note=note))

for year, age, w, ok, valid in [
        (2023, age23, w23, a.CONF1_R.isin([1, 2]), a.CONF1_R.notna()),
        (2025, age25, w25, b.CONF1_R_1.eq(1), b.CONF1_R_1.notna())]:
    for g in ['15-24 ans', '25-34 ans', '35 ans et +', 'Ensemble']:
        m = valid if g == 'Ensemble' else valid & age.eq(g)
        put(year, 'D’accord : on peut faire confiance à la plupart des infos', g, ok, m, w,
            note='Base 2023 = questionnaire long ; base 2025 = intéressés par l’info (bases différentes)')

ITEMS = {1: 'Journalistes', 2: 'Experts invités dans les médias', 6: 'Créateurs de contenus', 8: 'Anonymes sur internet', 9: 'Proches'}
for k, lab in ITEMS.items():
    for year, age, w, ok, valid in [
            (2023, age23, w23, a[f'INF3_R_{k}'].isin([1, 2]), a[f'INF3_R_{k}'].notna()),
            (2025, age25, w25, b[f'INF3_R4_{k}_1'].eq(1), b[f'INF3_R4_{k}_1'].notna())]:
        for g in ['15-24 ans', '25-34 ans', '35 ans et +', 'Ensemble']:
            m = valid if g == 'Ensemble' else valid & age.eq(g)
            put(year, f'Confiance dans les infos venant de : {lab}', g, ok, m, w, note='Tout à fait + plutôt confiance')
ok, valid = b['INF3_R4_10_1'].eq(1), b['INF3_R4_10_1'].notna()
for g in ['15-24 ans', '25-34 ans', '35 ans et +', 'Ensemble']:
    put(2025, 'Confiance dans les infos venant de : IA conversationnelle', g, ok, valid if g == 'Ensemble' else valid & age25.eq(g), w25)

BRANDS = {57: 'France 2', 58: 'France 3', 66: 'Franceinfo (TV)', 6: 'Franceinfo (radio)', 3: 'France Inter', 60: 'Arte',
          56: 'TF1', 68: 'BFM TV', 69: 'CNews', 26: 'Le Monde', 84: 'Hugo Décrypte', 80: 'Brut', 78: 'Konbini', 79: 'Loopsider'}
for k, lab in BRANDS.items():
    col = b[f'SOURCES1TER_R2_{k}']
    for g in ['15-24 ans', '25-34 ans', '35 ans et +', 'Ensemble']:
        m = col.notna() if g == 'Ensemble' else col.notna() & age25.eq(g)
        put(2025, f'« Source de référence » (parmi ceux qui consomment) : {lab}', g, col.eq(1), m, w25)

t = pd.DataFrame(rows)
t.to_csv(R / 'dashboard/data_longues/confiance_barometre_2023_2025.csv', index=False)
print(t.pivot_table(index='indicateur', columns=['annee', 'groupe'], values='valeur_pct', sort=False).round(1).to_string())
print(t[t.indicateur.str.contains('référence')].pivot_table(index='indicateur', columns='groupe', values='n').to_string())
