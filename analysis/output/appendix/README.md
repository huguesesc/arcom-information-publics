# Données de l'annexe du tableau de bord

Built by `analysis/R/08_appendix.R` (run `Rscript analysis/R/run_all.R` from the repo root); this README is copied from
`analysis/appendix_README.md`. One CSV per appendix figure, UTF-8 with BOM, comma-separated. All estimates are weighted
(`POIDS`); `n_*` columns are **unweighted** counts. Percentages and gaps are in percent / percentage points, rounded to
0.1. `ic_bas` / `ic_haut` = 95 % confidence interval. `p` = p-value (chance of a gap this large if there were no real
difference). Rows for groups with fewer than 50 respondents are kept but their estimates are left empty (dashboard rule).

## annexe1_acceptation_par_publication.csv — reproduces `fig1_acceptance_by_statement.png`

| Column | Meaning |
|---|---|
| publication_num | 1–10 (1–7 false, 8–10 true) |
| publication, theme, enonce | Short name, theme, full wording shown to respondents |
| statut | Fausse / Vraie |
| n_repondants | Respondents who rated the post (all 2 001) |
| part_jugee_exacte_pct, ic_bas, ic_haut | % judging it "exacte" or "plutôt exacte", with 95 % CI |

## annexe2_experience_presentation.csv — reproduces `fig6_experiment_effects.png`

| Column | Meaning |
|---|---|
| caracteristique | Randomised presentation feature and its comparison level |
| publications | `Fausses (7)`, `Vraies (3)` or `Vraie n°10 (Moldavie)` (labels on true posts exist on post 10 only) |
| n_jugements | Judgments in the model (respondent × post) |
| n_jugements_avec_caracteristique | Judgments shown with that feature |
| effet_points, ic_bas, ic_haut, p | Causal effect on % judging the post accurate (points) |
| effet_minimal_detectable_points | False posts only: smallest effect the survey could reliably detect (80 % power, 5 % level) |

## annexe3_ecarts_ajustes_par_profil.csv — reproduces `fig4_adjusted_gaps.png` (rows `modele` = S4)

| Column | Meaning |
|---|---|
| famille, modalite | Characteristic and category (reference category in `famille`) |
| mesure | Acceptance of false posts / of true posts / discernment (true minus false) |
| modele | `S4` = compared with people alike on demographics, news habits and attitudes; `S2` = news-habit variables compared with people alike on demographics only (no attitude controls) |
| n_repondants | Unweighted respondents in the category |
| ecart_points, ic_bas, ic_haut, p | Gap vs reference category, in points |

Figure 4 shows `modele` S4, families Âge, Études, Source préférée, Exposition, Vérifie, Politique, Théories du complot,
for the false-post and discernment measures.

## annexe4_ecarts_par_publication.csv — reproduces `fig5_gaps_by_statement.png`

| Column | Meaning |
|---|---|
| comparaison | Pair of groups compared (first named minus second) |
| publication_num, publication, statut | Post |
| n_groupe, n_reference | Unweighted respondents in each group |
| ecart_points, ic_bas, ic_haut, p | Gap in % accepting that post, people alike on age, sex, education, job, town size |

Figure 5 shows the first four comparisons (not "Réseaux sociaux vs télévision").

## annexe5_auto_evaluation.csv — reproduces `fig8_self_assessment.png`

| Column | Meaning |
|---|---|
| reponse_capable_de_detecter | Answer to "Pensez-vous être capable de détecter les fausses informations ?" |
| mesure | Acceptance of false posts (%), of true posts (%), discernment (points) |
| n_repondants, part_population_pct | Unweighted respondents; weighted share of the population giving that answer |
| valeur, ic_bas, ic_haut | Weighted mean with 95 % CI |

Figure 8 shows the two acceptance measures.
