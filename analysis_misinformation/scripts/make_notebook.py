"""Create and execute a compact companion notebook for the first exploration."""
from pathlib import Path
import nbformat
from nbclient import NotebookClient

BASE=Path(__file__).resolve().parents[1]
n=nbformat.v4.new_notebook()
n.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}}
md=nbformat.v4.new_markdown_cell
code=nbformat.v4.new_code_cell
n.cells=[
md('''# ARCOM misinformation: first exploration

The official March 2026 release supports analysis of **reported exposure and judgments of selected test posts**. It does not directly estimate misinformation prevalence on TV or a social platform.

The weighted share reporting exposure at least weekly is **70.2% overall**, **66.5% for respondents preferring TV for news**, and **82.5% for those preferring social media**. These are descriptive group differences, not effects of using a medium.

The file contains **2,001 unique respondents**, while the guide states 2,000. All supplied records are retained. Seven test-item acceptance rates reproduce the report's whole-percentage rounding.'''),
md('''## Context and methods

Source: [ARCOM, Les Français et les fausses informations](https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations), fieldwork **14–26 November 2025**. Online quota survey of people aged 15+.

* `POIDS`: supplied respondent weight. Percentages use sums of weights, not raw counts.
* `FAKE1`: codes 1–3 mean at least weekly exposure, codes 1–5 mean any exposure. The question covers media or the Internet without attributing the exposure to a channel.
* `NEWS1BIS`: preferred news access. Code 2 = television, code 7 = social networks. This is not exclusive use.
* `CRED_1` to `CRED_7`: seven false test posts, confirmed in report pages 28–32. Codes 1 or 2 mean accurate/rather accurate. All stimuli used social-media post formats.
* No survey-design confidence intervals or causal claims are made. Preferred-source groups may differ in age, education and other characteristics.

Original files and dictionaries remain unchanged. See `sources/*manifest.json` for URLs, retrieval timestamps and hashes.'''),
md('### Load the reproducible analysis'),
code('''from pathlib import Path
import sys, io, contextlib, csv, json
from IPython.display import display, Image
import pandas as pd
BASE = Path.cwd()
if not (BASE / "scripts" / "explore_misinformation.py").exists():
    BASE = BASE / "analysis_misinformation"
assert (BASE / "scripts" / "explore_misinformation.py").exists(), "Run from the analysis_misinformation folder or its parent."
sys.path.insert(0, str(BASE / "scripts"))
from explore_misinformation import analyse
with contextlib.redirect_stdout(io.StringIO()):
    groups, claims, checks = analyse()
print(f"Observed sample: {checks['respondents_observed']:,} respondents; {checks['columns']:,} columns")
print("All weights positive, respondent identifiers unique, and observed response codes valid.")'''),
md('## Results\n### Reported exposure by preferred news access'),
code('''table = pd.DataFrame(groups)[["group", "n_unweighted", "weekly_self_reported_exposure_pct", "false_posts_judged_accurate_pct"]]
display(table.round(2))
display(Image(filename=str(BASE / "outputs" / "exposure_by_preferred_source.png")))'''),
md('''Exposure may have happened anywhere. The roughly 16 percentage point difference does **not** show how much false content exists on either medium. All other preferred channels and the 41 respondents without a recorded preference remain visible in the table.'''),
md('### Judgments of seven false posts'),
code('''display(pd.DataFrame(claims)[["item", "false_claim", "n_unweighted", "judged_accurate_pct", "published_rounded_pct"]].round(2))
display(Image(filename=str(BASE / "outputs" / "false_claim_judgments.png")))'''),
md('''The measured unit is a judgment of a selected test post. The proportion judged accurate ranges from 18.6% to 65.2%. The items differ in topic and presentation, so this is not a ranking of the general danger of each topic.'''),
md('### Reconciliation and outstanding checks'),
code('''assert all(round(row["judged_accurate_pct"]) == row["published_rounded_pct"] for row in claims)
assert checks["independent_exposure_recalculation_passed"]
display(pd.DataFrame([
    {"Check": "Observed unique respondents", "Result": checks["respondents_observed"]},
    {"Check": "Sample stated in guide", "Result": checks["respondents_stated_in_guide"]},
    {"Check": "Missing preferred channel", "Result": checks["no_preferred_channel_n"]},
    {"Check": "Weight minimum", "Result": checks["weight_min"]},
    {"Check": "Weight maximum", "Result": checks["weight_max"]},
    {"Check": "Weight sum", "Result": round(checks["weight_sum"], 8)},
]))
print("All seven published rounded acceptance rates reproduced.")'''),
md('''## Public TV/radio content data

The non-government OME / Science Feedback observatory provides a public case table of climate misinformation. The downloaded snapshot contains 529 unique case IDs from **January–August 2025**, even though the requested date filter covered the full year. The dataset is a monitored case collection, not a denominator-based prevalence estimate.'''),
code('''tv_metadata = json.loads((BASE / "outputs" / "ome_case_structure.json").read_text(encoding="utf-8"))
print(f"TV/radio case rows: {tv_metadata['rows']}; unique IDs: {tv_metadata['distinct_case_ids']}")
print(f"Coverage: {tv_metadata['first_date'][:10]} to {tv_metadata['last_date'][:10]}")
tv_cases = pd.read_csv(BASE / "outputs" / "ome_broadcast_cases_2025_snapshot.csv")
display(tv_cases[["start", "channel_title", "channel_program"]].head(5))
print("Do not compare this case count directly with the ARCOM survey percentages.")'''),
md('''## Takeaways and next work

1. Use ARCOM for reported exposure and susceptibility. Keep these measures separate from verified-content monitoring.
2. The release contains 2,001 people and 20,010 person–item observations, despite rounded documentation referring to 2,000. Verify linkage and clustering before modelling the experiment.
3. Investigate age and education composition before interpreting TV/social-media group differences. The present estimates are descriptive.
4. The released data give 96.49% ever exposed, versus a 97% report headline. Preserve the computed result and document this modest unresolved release/report discrepancy.
5. Do not use `NB_EVAL_CORRECTE_INFOS_FAUSSES` until its construction is reconciled: a naive strict or broad count does not reproduce all rows. The present charts use directly coded `CRED` responses instead.
6. For the older barometer, label observation years 2023 and 2025. The 2026 guide's reference to `POIDS03` does not match the CSV's `POIDS` column. The 2024 datamap documents removal of ten respondents during anonymisation.
7. Next increment: a dashboard view backed by the exported aggregate CSVs, with visible sample sizes, definitions and caveats. See `README.md` for the source comparison and TV-data options.'''),
]
path=BASE/'first_exploration.ipynb'
nbformat.write(n,path)
NotebookClient(n,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(BASE)}}).execute()
nbformat.write(n,path)
nbformat.validate(n)
print('Saved and executed',path)
