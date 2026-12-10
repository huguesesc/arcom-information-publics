# Graphiques PNG simples à partir des CSV de donnees/. Une seule couleur (#12796C) sauf si la couleur porte une info.
# Usage : python graphiques.py [DOSSIER_DE_SORTIE]   (lit dashboard/data_longues/)
import sys
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / 'dashboard' / 'data_longues'
G = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('graphiques_vague2')
G.mkdir(exist_ok=True)
C, C2, GRIS = '#12796C', '#E0A030', '#9A9A9A'
plt.rcParams.update({'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False})
S = pd.read_csv(D / 'series_longues.csv')
Q = pd.read_csv(D / 'coupes_enquete_fausses_infos.csv')
B = pd.read_csv(D / 'confiance_barometre_2023_2025.csv')

def finish(fig, ax, title, source, name):
    ax.set_title(title, loc='left', fontsize=12, fontweight='bold')
    fig.text(0.01, 0.01, source, fontsize=7, color='#555555')
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(G / name, dpi=150)
    plt.close(fig)

def hbar(labels, values, title, source, name, xlabel='%', color=C):
    order = sorted(range(len(values)), key=lambda i: values[i])
    fig, ax = plt.subplots(figsize=(7.5, 0.45 * len(values) + 1.4))
    ax.barh([labels[i] for i in order], [values[i] for i in order], color=color)
    for k, i in enumerate(order):
        ax.text(values[i] + 0.8, k, f'{values[i]:.1f}'.replace('.', ','), va='center', fontsize=9)
    ax.set_xlabel(xlabel); ax.set_xlim(0, max(values) * 1.15)
    finish(fig, ax, title, source, name)

def grouped(cats, series, title, source, name, colors, ylabel='%'):
    fig, ax = plt.subplots(figsize=(8, 4.2))
    k = len(series); width = 0.8 / k
    for j, (lab, vals) in enumerate(series.items()):
        xs = [i + (j - (k - 1) / 2) * width for i in range(len(cats))]
        ax.bar(xs, vals, width, label=lab, color=colors[j])
        for x, v in zip(xs, vals):
            ax.text(x, v + 0.8, f'{v:.1f}'.replace('.', ','), ha='center', fontsize=8)
    ax.set_xticks(range(len(cats)), cats, fontsize=9); ax.set_ylabel(ylabel)
    ax.legend(frameon=False, fontsize=9); ax.set_ylim(0, max(max(v) for v in series.values()) * 1.18)
    finish(fig, ax, title, source, name)

# 1. Durée TV par âge (DEPS / Médiamétrie)
t = S[S.source.eq('Médiamétrie / DEPS')]
fig, ax = plt.subplots(figsize=(8, 4.2))
for g, col in [('50 ans et +', GRIS), ('Ensemble', '#555555'), ('15-34 ans', C), ('4-14 ans', C2)]:
    s = t[t.groupe.eq(g)].sort_values('annee')
    ax.plot(s.annee, s.valeur, marker='o', color=col, label=g)
    for x, v in [(s.annee.iloc[0], s.valeur.iloc[0]), (s.annee.iloc[-1], s.valeur.iloc[-1])]:
        ax.annotate(f'{int(v) // 60}h{int(v) % 60:02d}', (x, v), textcoords='offset points', xytext=(0, -14 if g == '4-14 ans' else 6), ha='center', fontsize=8, color=col)
ax.axvline(2019.75, color='#BBBBBB', ls=':'); ax.text(2019.8, 20, 'rupture\nmars 2020', fontsize=7, color='#777777')
ax.set_ylabel('minutes par jour'); ax.set_ylim(0, 380); ax.legend(frameon=False, fontsize=9, ncol=4, loc='upper center')
finish(fig, ax, 'Durée de télévision par jour, par âge (2014-2023)',
       'Source : Médiamétrie, Médiamat / DEPS, Chiffres clés 2024, fiche Télévision, tableau 2 (vu).', '01_duree_tv_age.png')

# 2. Reuters France : sources de la semaine
t = S[S.source.eq('Reuters DNR') & S.indicateur.str.startswith('Source d’info')]
fig, ax = plt.subplots(figsize=(8, 4.2))
for g, col in [('Télévision', C), ('Réseaux sociaux', C2), ('Presse papier', GRIS)]:
    s = t[t.groupe.eq(g)].sort_values('annee')
    ax.plot(s.annee, s.valeur, marker='o', color=col, label=g)
    for x, v in zip(s.annee, s.valeur):
        ax.annotate(f'{v:.0f}', (x, v), textcoords='offset points', xytext=(0, -14 if g == '4-14 ans' else 6), ha='center', fontsize=8, color=col)
ax.axvline(2020.5, color='#BBBBBB', ls=':'); ax.text(2020.6, 92, 'changement de méthode 2021', fontsize=7, color='#777777')
ax.set_ylabel('% utilisé la semaine passée'); ax.set_ylim(0, 100); ax.legend(frameon=False, fontsize=9)
finish(fig, ax, 'France : sources d’information de la semaine (2013-2025)',
       'Source : Reuters Institute Digital News Report, pages France 2018, 2020, 2023, 2024, 2025 (graphiques lus à l’œil). Années intermédiaires non lues.',
       '02_reuters_france_sources.png')

# 3. Eurobaromètre : média le plus cité, 15-24 ans France
t = S[S.source.eq('Eurobaromètre Flash') & S.groupe.eq('15-24 ans · France')].sort_values('annee')
fig, ax = plt.subplots(figsize=(6.5, 3.6))
cols = [GRIS if 'Télévision' in i else C for i in t.indicateur]
ax.bar(t.annee.astype(str), t.valeur, color=cols)
for x, (v, i) in enumerate(zip(t.valeur, t.indicateur)):
    ax.text(x, v + 1.5, f'{i.split(": ")[1]}\n{v:.0f} %', ha='center', fontsize=9)
ax.set_ylim(0, 90); ax.set_ylabel('% des 15-24 ans')
finish(fig, ax, 'Média le plus cité pour s’informer, 15-24 ans, France',
       'Source : Eurobaromètre Flash FL011EP (2022), FL012EP (2023), FL014EP (2025), fiches France (vu). Question reformulée en 2025.',
       '03_eurobarometre_15_24.png')

# 4. Étiquettes par âge et par canal préféré (enquête ARCOM)
th = '3. Étiquettes (6 fausses publications) : part jugée exacte'
for kind, name, title in [('Âge', '04_bandeau_par_age.png', 'Fausses publications jugées exactes, selon l’étiquette et l’âge'),
                          ('Canal préféré', '05_bandeau_par_canal.png', 'Fausses publications jugées exactes, selon l’étiquette et le canal préféré')]:
    q = Q[Q.theme.eq(th) & Q.type_groupe.eq(kind)]
    if kind == 'Canal préféré':  # graphique : seulement les canaux avec ≥ 150 jugements par étiquette (les autres restent dans le CSV)
        q = q[q.groupe.isin(q.groupe[q.n.ge(150)].value_counts()[lambda s: s.eq(3)].index)]
    t = q.pivot(index='groupe', columns='indicateur', values='valeur_pct').dropna()
    if kind == 'Canal préféré':
        t = t.sort_values('Sans étiquette')
    grouped(list(t.index), {c: list(t[c]) for c in ['Sans étiquette', 'Bandeau de vérification', 'Note de la communauté']}, title,
            'Source : enquête ARCOM fausses informations, nov. 2025 (n=2 001), 6 publications fausses, pondéré (vu). '
            + ('Canaux avec ≥ 150 jugements par étiquette.' if kind != 'Âge' else 'Groupes < 50 jugements masqués.'),
            name, [GRIS, C, C2], ylabel='% jugées exactes')

# 6. Actions jugées efficaces
t = Q[Q.theme.str.startswith('8. ') & Q.groupe.eq('Ensemble')]
hbar(list(t.indicateur), list(t.valeur_pct), 'Actions jugées les plus efficaces (top 3)',
     'Source : enquête ARCOM fausses informations, nov. 2025, question FAKE5, n=2 001, pondéré (vu).', '06_actions_efficaces.png')

# 7. Vidéo courte 2025 vs 2026 (Arcom Tendances audio-vidéo)
t = S[S.source.eq('Arcom Tendances audio-vidéo') & S.indicateur.eq('Vidéos courtes : au moins 1 fois/semaine')]
p = t.pivot(index='groupe', columns='annee', values='valeur').loc[['15-24 ans', '25-34 ans', '35 ans et +', 'Ensemble 15+']]
grouped(list(p.index), {'Vague 2025 (terrain nov. 2024)': list(p[2025]), 'Vague 2026': list(p[2026])},
        'Vidéos courtes au moins une fois par semaine, par âge',
        'Source : Arcom, Tendances audio-vidéo, microdonnées data.gouv, pondéré (vu). Échelle de fréquence modifiée en 2026 : comparaison prudente.',
        '07_video_courte_age.png', [GRIS, C])

# 8. Source de référence chez les 15-24 ans (baromètre 2025)
t = B[B.indicateur.str.contains('référence') & B.groupe.eq('15-24 ans') & B.valeur_pct.notna()]
hbar([i.split(': ')[1] + f' (n={n})' for i, n in zip(t.indicateur, t.n)], list(t.valeur_pct),
     '15-24 ans : média vu comme « source de référence »',
     'Source : baromètre ARCOM Les Français et l’information 2025, SOURCES1TER, parmi ceux qui consomment le média, pondéré (vu).',
     '08_source_reference_15_24.png')

# 9. Outils de vérification : connaît et utilise, par âge
t = Q[Q.theme.str.startswith('9. ') & Q.type_groupe.eq('Âge')].pivot(index='groupe', columns='indicateur', values='valeur_pct')
grouped(list(t.index), {c: list(t[c]) for c in t.columns}, 'Connaît et utilise chaque outil de vérification, par âge',
        'Source : enquête ARCOM fausses informations, nov. 2025, question FACT1, pondéré (vu).', '09_outils_verification_age.png', [C, C2, GRIS])

# 10. OCDE Truth Quest : France par âge vs moyenne
T = pd.read_csv(D / 'oecd_truthquest_france.csv')
t = T[T.indicateur.eq('Overall Truth Quest score') & T.groupe.str.startswith('France')]
labs = [g.split(' · ')[1].replace('Ensemble', 'France, ensemble') for g in t.groupe]
avg = T[T.indicateur.eq('Overall Truth Quest score') & T.groupe.eq('Moyenne OCDE · Ensemble')].valeur.iloc[0]
fig, ax = plt.subplots(figsize=(7, 3.8))
order = ['18-24', '25-34', '35-44', '45-54', '55-64', '65+', 'France, ensemble']
vals = [t.valeur.iloc[labs.index(o)] for o in order]
ax.bar(order, vals, color=C)
for x, v in enumerate(vals):
    ax.text(x, v + 0.4, f'{v:.1f}'.replace('.', ','), ha='center', fontsize=9)
ax.axhline(avg, color=GRIS, ls='--'); ax.text(-0.4, avg + 0.4, f'moyenne 21 pays : {avg:.1f}'.replace('.', ','), fontsize=8, color='#555555')
ax.set_ylim(50, 64); ax.set_ylabel('score sur 100')
finish(fig, ax, 'Repérer le vrai du faux en ligne : score France par âge (2024)',
       'Source : OCDE, Truth Quest 2024, CSV SDMX DF_TRUTH_QUEST (vu). Axe coupé à 50.', '10_truthquest_age.png')
print(sorted(p.name for p in G.glob('*.png')))
