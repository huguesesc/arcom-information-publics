# Coupes descriptives pondérées (POIDS) de l'enquête ARCOM « fausses informations » (nov. 2025, n=2001).
# Publications 1-7 fausses, 8-10 vraies. CRED 1-2 = jugée exacte. FACTCHECKING_i : 1 bandeau, 2 note, 3 sans étiquette.
# Règle : groupe masqué si n < 50 (personnes, ou jugements pour les tableaux par jugement).
# Usage (fichier officiel préparé par bootstrap) : python analysis/vague2/coupes_enquete.py
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]  # racine du dépôt
RAW = ROOT / 'analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx'
SRC = 'Enquête ARCOM fausses informations nov. 2025 (data.gouv « les-francais-et-les-fausses-informations »), feuille RECORDS'
d = pd.read_excel(RAW, sheet_name='RECORDS')
assert len(d) == 2001 and d.POIDS.gt(0).all() and d.RECORD.is_unique
w = d.POIDS

AGE = d.RS2C.map({1: '15-24 ans', 2: '15-24 ans', 3: '25-34 ans', 4: '35-44 ans', 5: '45-59 ans', 6: '60 ans et +', 7: '60 ans et +'})
CANAL = d.NEWS1BIS.map({1: 'Radio / podcasts', 2: 'Télévision', 3: 'Presse', 4: 'Médias en ligne', 5: 'Moteurs de recherche',
                        6: 'Portails', 7: 'Réseaux sociaux', 8: 'Plateformes vidéo', 9: 'IA conversationnelle'}).fillna('Non renseigné')
RS = d.NEWS1_7.map({1: 'Réseaux sociaux : chaque jour', 2: 'Réseaux sociaux : chaque jour', 3: 'Réseaux sociaux : chaque semaine',
                    4: 'Réseaux sociaux : moins souvent / jamais', 5: 'Réseaux sociaux : moins souvent / jamais', 6: 'Réseaux sociaux : moins souvent / jamais'})
VERIF = d.FAKE3B.map({1: 'Vérifie systématiquement', 2: 'Vérifie souvent', 3: 'Vérifie parfois', 4: 'Ne vérifie jamais'})
GROUPS = {'Ensemble': pd.Series('Ensemble', index=d.index), 'Âge': AGE, 'Canal préféré': CANAL,
          'Usage des réseaux sociaux pour s’informer': RS, 'Vérification avant partage': VERIF}
rows = []

def put(theme, ind, gtype, g, num, val_mask, n_unit='personnes', weights=None):
    """num : série 0/1 ou proportion ; val_mask : lignes valides."""
    ww = (w if weights is None else weights)[val_mask]
    n = int(val_mask.sum())
    v = round(100 * (ww * num[val_mask]).sum() / ww.sum(), 1) if n else None
    rows.append(dict(theme=theme, indicateur=ind, type_groupe=gtype, groupe=g, valeur_pct=v if n >= 50 else None,
                     n=n, unite_n=n_unit, masque=n < 50, source=SRC))

false_ok = pd.concat([d[f'CRED_{i}'].ge(3) for i in range(1, 8)], axis=1).mean(axis=1)    # part des 7 fausses bien jugées
true_ok = pd.concat([d[f'CRED_{i}'].le(2) for i in range(8, 11)], axis=1).mean(axis=1)    # part des 3 vraies bien jugées
person = {'Fausses publications jugées fausses (part moyenne des 7)': (false_ok, d.CRED_1.notna()),
          'Vraies publications jugées vraies (part moyenne des 3)': (true_ok, d.CRED_8.notna()),
          'A déjà partagé une fausse info (sciemment ou non)': (d.FAKE3.isin([1, 2]).astype(float), d.FAKE3.notna()),
          'Voit des fausses infos au moins chaque semaine': (d.FAKE1.isin([1, 2, 3]).astype(float), d.FAKE1.notna()),
          'Vérifie systématiquement avant de partager': (d.FAKE3B.eq(1).astype(float), d.FAKE3B.notna()),
          'Fait confiance à la plupart des infos (d’accord)': (d.CONF1.isin([1, 2]).astype(float), d.CONF1.notna())}
for ind, (num, valid) in person.items():
    for gtype, G in GROUPS.items():
        for g in sorted(G.dropna().unique()):
            if gtype == 'Vérification avant partage' and 'Vérifie' in ind:
                continue
            put('1. Jugements et comportements', ind, gtype, g, num, valid & G.eq(g))

# Réaction face à une fausse info (FAKE2, parmi les exposés)
for code, lab in {1: 'L’ignore', 2: 'La signale', 3: 'En parle à des proches', 4: 'Cherche à la vérifier', 5: 'La commente pour la contester'}.items():
    for gtype in ['Ensemble', 'Âge']:
        for g in sorted(GROUPS[gtype].dropna().unique()):
            put('2. Réaction face à une fausse info (exposés)', lab, gtype, g, d.FAKE2.eq(code).astype(float), d.FAKE2.notna() & GROUPS[gtype].eq(g))

# Long format des jugements (1 ligne = 1 personne × 1 publication)
L = []
for i in range(1, 11):
    L.append(pd.DataFrame({'pub': i, 'fausse': i <= 7, 'exacte': d[f'CRED_{i}'].le(2).astype(float), 'w': w, 'age': AGE, 'canal': CANAL,
                           'label': d[f'FACTCHECKING_{i}'].map({1: 'Bandeau de vérification', 2: 'Note de la communauté', 3: 'Sans étiquette'}),
                           'format': d[f'FORMAT_{i}'].map({1: 'Image + texte', 2: 'Vidéo + texte', 3: 'Texte seul'}),
                           'source': d[f'SOURCE_{i}'].map({1: 'Média connu', 2: 'Média peu connu', 3: 'Influenceur', 4: 'Source inconnue'}),
                           'titre': d[f'TITRE_{i}'].map({1: 'Titre neutre', 2: 'Titre sensationnel'})}))
L = pd.concat(L, ignore_index=True)

def put_j(theme, ind, gtype, g, sub):
    n = len(sub)
    v = round(100 * (sub.w * sub.exacte).sum() / sub.w.sum(), 1) if n else None
    rows.append(dict(theme=theme, indicateur=ind, type_groupe=gtype, groupe=g, valeur_pct=v if n >= 50 else None,
                     n=n, unite_n='jugements', masque=n < 50, source=SRC))

B = L[L.pub.le(6)]  # publications fausses avec étiquette tirée au hasard (la 7 n'est jamais étiquetée)
for lab in ['Sans étiquette', 'Bandeau de vérification', 'Note de la communauté']:
    put_j('3. Étiquettes (6 fausses publications) : part jugée exacte', lab, 'Ensemble', 'Ensemble', B[B.label.eq(lab)])
    for a in sorted(B.age.unique()):
        put_j('3. Étiquettes (6 fausses publications) : part jugée exacte', lab, 'Âge', a, B[B.label.eq(lab) & B.age.eq(a)])
    for c in sorted(B.canal.unique()):
        put_j('3. Étiquettes (6 fausses publications) : part jugée exacte', lab, 'Canal préféré', c, B[B.label.eq(lab) & B.canal.eq(c)])
    for i in list(range(1, 7)) + [10]:
        put_j('4. Étiquettes par publication : part jugée exacte', lab, 'Publication', f'{i} ({"vraie" if i >= 8 else "fausse"})',
              L[L.pub.eq(i) & L.label.eq(lab)])

for var, theme in [('format', '5. Format tiré au hasard'), ('source', '6. Source tirée au hasard'), ('titre', '7. Titre tiré au hasard')]:
    for kind, mask in [('fausses (1-7)', L.fausse), ('vraies (8-10)', ~L.fausse)]:
        for val in sorted(L[var].dropna().unique()):
            put_j(theme + ' : part jugée exacte', f'Publications {kind}', var, val, L[mask & L[var].eq(val)])
            if var == 'format' and kind.startswith('fausses'):
                for a in sorted(L.age.unique()):
                    put_j(theme + ' : part jugée exacte (par âge)', f'Publications {kind} · {a}', var, val, L[mask & L[var].eq(val) & L.age.eq(a)])

# Actions jugées efficaces (FAKE5 : rang 1 à 3 ; non cité = vide)
ACT = {1: 'Éduquer aux médias', 2: 'Renforcer journalistes et médias', 3: 'Sanctionner les auteurs',
       4: 'Mieux réguler les plateformes', 5: 'Outils de vérification (fact-checking, IA…)'}
for k, lab in ACT.items():
    for gtype in ['Ensemble', 'Âge', 'Canal préféré']:
        for g in sorted(GROUPS[gtype].dropna().unique()):
            m = GROUPS[gtype].eq(g)
            put('8. Actions jugées les plus efficaces (citée dans le top 3)', lab, gtype, g, d[f'FAKE5_{k}'].notna().astype(float), m)
            if gtype == 'Ensemble':
                put('8b. Actions jugées les plus efficaces (citée en 1er)', lab, gtype, g, d[f'FAKE5_{k}'].eq(1).astype(float), m)

# Outils de vérification : connaissance/usage (FACT1) et efficacité perçue (FACT2)
TOOL = {1: 'Community Notes', 2: 'Débunking par des créateurs', 3: 'Fact-checking de journalistes'}
for k, lab in TOOL.items():
    for gtype in ['Ensemble', 'Âge']:
        for g in sorted(GROUPS[gtype].dropna().unique()):
            m = GROUPS[gtype].eq(g)
            put('9. Outils de vérification : connaît et utilise', lab, gtype, g, d[f'FACT1_{k}'].eq(1).astype(float), m & d[f'FACT1_{k}'].notna())
            put('9b. Outils de vérification : ne connaît pas', lab, gtype, g, d[f'FACT1_{k}'].eq(3).astype(float), m & d[f'FACT1_{k}'].notna())
            put('10. Outil jugé efficace (tout à fait + plutôt, parmi ceux qui l’utilisent)', lab, gtype, g,
                d[f'FACT2_{k}'].isin([1, 2]).astype(float), m & d[f'FACT2_{k}'].notna())

# Confiance dans des acteurs (CONFINST, tout à fait + plutôt)
for k, lab in {4: 'Journalistes', 8: 'Patrons de médias', 9: 'Dirigeants des réseaux sociaux', 10: 'Créateurs de contenus', 7: 'Scientifiques'}.items():
    for gtype in ['Ensemble', 'Âge']:
        for g in sorted(GROUPS[gtype].dropna().unique()):
            put('11. Confiance dans… (tout à fait + plutôt)', lab, gtype, g, d[f'CONFINST_{k}'].isin([1, 2]).astype(float),
                GROUPS[gtype].eq(g) & d[f'CONFINST_{k}'].notna())

t = pd.DataFrame(rows)
t.to_csv(ROOT / 'dashboard/data_longues/coupes_enquete_fausses_infos.csv', index=False)
# Contrôles : retrouver les chiffres du plan de la note
chk = t.set_index(['theme', 'indicateur', 'groupe']).valeur_pct
assert chk[('3. Étiquettes (6 fausses publications) : part jugée exacte', 'Sans étiquette', 'Ensemble')] == 43.2
assert chk[('3. Étiquettes (6 fausses publications) : part jugée exacte', 'Bandeau de vérification', 'Ensemble')] == 38.9
assert chk[('1. Jugements et comportements', 'A déjà partagé une fausse info (sciemment ou non)', 'Ensemble')] == 34.3
print(len(t), 'lignes ;', int(t.masque.sum()), 'masquées')
