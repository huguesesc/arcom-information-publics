# Analyse statistique : qui croit les fausses informations, et pourquoi ?

R scripts behind `FINDINGS.md` (ARCOM note, stage 1). Results in `output/`.

## Run

From the repository root:

```bash
python3 scripts/fetch_dashboard_data.py          # fetch the SHA256-pinned ARCOM files (gitignored)
Rscript -e 'install.packages(c("readxl","data.table","survey","fixest","lme4","ggplot2","scales","jsonlite","marginaleffects","sandwich","lmtest"), repos="https://cloud.r-project.org")'
Rscript analysis/R/run_all.R                     # ~1 min, rebuilds everything in analysis/output/ and checks FINDINGS.md
```

Tested with R 4.5. Each script can also be run alone (after `01_prepare.R`, which writes the cache).

## Scripts

| Script | What it does |
|---|---|
| `00_setup.R` | Packages, paths, palette (mirrors `dashboard/palette.py`), helpers |
| `01_prepare.R` | Builds respondent table and respondent × statement table; checks dashboard reference figures (n = 2001, 42.474 % false, 67.392 % true) |
| `02_descriptives.R` | Weighted shares with 95 % CIs, by statement and by group (groups n < 50 masked) |
| `03_variance_decomposition.R` | How much the statement vs the person explains (Shapley R², fixed effects, crossed random effects) |
| `04_regressions.R` | Survey-weighted regressions (4 nested specs × false / true / discernment), age tests, statement × characteristic gaps |
| `05_experiment.R` | Randomised presentation (fact-check label, community note, title, engagement, source, format): balance, causal effects, subgroups |
| `06_robustness.R` | Unweighted, strict / graded / "sure" outcomes, logit vs linear, Benjamini–Hochberg correction |
| `07_other_angles.R` | "Already seen" and belief; self-assessed ability vs performance; certainty when wrong |
| `08_appendix.R` | Dashboard-ready appendix CSVs in `output/appendix/` (see its README) |
| `09_check_findings.R` | Checks ~230 numbers quoted in `FINDINGS.md` against the exact table cell they come from; stops on any mismatch |

## Definitions

- **Accept** = statement judged "Exacte" or "Plutôt exacte" (same as the dashboard, `dashboard/judgments_data.py`). Statements 1–7 are false, 8–10 true.
- **Discernment** = share of true posts accepted minus share of false posts accepted (per respondent, in points).
- Weights `POIDS` (Ipsos-BVA quotas + light reweighting on sex, age, activity, town size, region; see `analysis_misinformation/sources/arcom_misinformation_metadata.json`) only (`svydesign(ids = ~1, weights = ~w)`): no strata or clusters are published for this quota panel.
- Item-level models: statement fixed effects, standard errors clustered by respondent.
