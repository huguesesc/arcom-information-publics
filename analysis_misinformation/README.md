# Misinformation: sources collected and first exploration

**Current narrow analysis:** see [initial findings and dashboard direction](dashboard_direction.md) and the [executed dashboard exploration](dashboard_exploration.ipynb). That increment uses only the dedicated ARCOM misinformation individual survey. The broader source inventory below is retained for reference.

This is a research increment for the ARCOM information note and dashboard. The strongest addition is ARCOM's dedicated **Les Français et les fausses informations** study, published in March 2026. Its anonymised respondent and person–item files, dictionaries, guide and full report are now local.

## What data exist?

| Source | What it measures | Role in this project |
|---|---|---|
| [ARCOM misinformation study](https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations) | Reported exposure, verification and sharing; judgments of ten selected posts | Core source for the new misinformation module |
| [ARCOM information barometer](https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre) | News habits, trust and perceived reliability | Existing project foundation, with documentation recovered |
| [INSEE household ICT tables](https://www.insee.fr/fr/statistiques/8616815?sommaire=8616883) | Reported false information online and verification behaviour, with demographic breakdowns | Official contextual benchmark; XLSX downloaded |
| [VIGINUM campaign data](https://github.com/VIGINUM-FR/Rapports-Techniques) | Identified foreign-interference infrastructure and campaigns | Two domain CSVs downloaded for possible case studies |
| [ARCOM platform report](https://www.arcom.fr/se-documenter/etudes-et-donnees/etudes-bilans-et-rapports-de-larcom/lutte-contre-la-manipulation-de-linformation-sur-les-plateformes-en-ligne-bilan-2026) | Platform measures and regulatory assessment | Background for the note; full PDF downloaded |
| [OME / Science Feedback broadcast observatory](https://observatoiremediaecologie.fr/desinformation-climatique/audiovisuel/) | Reviewed climate-misinformation cases in monitored TV/radio programmes | Non-government source. Downloaded a 529-row case snapshot covering January–August 2025 |
| [SIMODS social-platform measurement](https://science.feedback.org/second-measurement-mis-disinformation-major-platforms-europe/) | Annotated public-interest posts on six platforms in four countries, including France | Promising follow-up. Primary source reviewed, raw data not collected in this increment |

ARCOM is an independent public authority. INSEE and VIGINUM are official public sources. OME and SIMODS are **not government-produced data**. I did not identify a ready-made government dataset measuring comparable, verified misinformation prevalence across both TV and social media during this pass.

The complete source register, including measurement limits, is [source_inventory.csv](source_inventory.csv). Counts of detected incidents, platform moderation actions, survey perceptions and experimental judgments have different units and denominators. Keep them separate.

## What was recovered for the existing surveys?

The five documentation files listed by data.gouv are saved in `documentation/`: the **2024 questionnaire**, two dictionaries and two user guides. A standalone 2026 questionnaire was not listed among those five resources. The 2026 dictionary and full report provide question labels, response codes and substantial wording, but should not be described as a recovered standalone questionnaire.

* The release labelled **2024** was fielded **22 November–20 December 2023**.
* The release labelled **2026** was fielded **16 June–23 July 2025**.
* The 2024 datamap's methodological sheet explains why the local file has **3,346** records rather than the initial **3,356**: ten respondents were removed during anonymisation. Do not try to recreate those records.
* The 2026 barometer guide still names `POIDS03`, while the local CSV contains `POIDS`. This inconsistency must remain visible when implementing weighting. The new misinformation analysis uses the separate study's documented `POIDS` field.
* These are separate cross-sectional samples. Respondent identifiers cannot be used to join people across the two waves or to the separate misinformation study.

## First results from the dedicated misinformation study

Fieldwork: **14–26 November 2025**, online quota survey of people aged 15+. The released individual file contains **2,001 unique respondents and 2,340 columns**, although the guide/report describes 2,000. The separate item-level file contains **20,010 rows**, with ten rows per respondent. Retain the supplied sample and flag the discrepancy rather than delete an arbitrary person.

Weighted percentages use `POIDS`. `FAKE1` codes 1–3 define exposure at least weekly. `NEWS1BIS` defines **preferred** news access, not exclusive use. All valid respondents remain in the overall denominator.

| Preferred news access | Unweighted respondents | Reports exposure to false information at least weekly |
|---|---:|---:|
| All respondents | 2,001 | 70.2% |
| Television | 801 | 66.5% |
| Social networks | 238 | 82.5% |

**Interpretation:** people preferring social networks report more frequent exposure. The question concerns exposure in the media or on the Internet generally. These percentages do **not** measure the amount of misinformation on television versus social networks and do not establish an effect of using either medium. Age, education, total media use and reporting ability may account for part of the difference. No significance claim or survey-design confidence interval is made here.

The experiment presented ten posts, seven false and three true. All used social-media post formats. In the seven false items, the weighted share judging the post accurate or rather accurate ranges from **18.6% to 65.2%**. All seven reproduce the published whole-percentage figures on **PDF page 32** when rounded. These are selected test items, not a random sample of content on a platform. The false allegation about TF1 weather maps is an online claim *about* television, not evidence that TF1 broadcast that false claim.

Reviewed figures:

![Weighted reported exposure by preferred news access](outputs/exposure_by_preferred_source.png)

![Weighted judgments of seven false test posts](outputs/false_claim_judgments.png)

## Quality checks and limits

* Unique `RECORD` and `UUID`, positive complete weights, valid response codes in the selected fields. No arbitrary imputation.
* The 41 respondents without a recorded preferred channel are retained in overall results and reported separately in the exported table. The four source groups reconcile to the full sample.
* Weekly exposure was independently recalculated from weighted category totals.
* The seven post-acceptance rates match the official report's rounding. The computed **ever-exposed** rate is **96.49%**, while the report headline states 97%. This modest release/report discrepancy remains unresolved. Keep the computed value rather than overwrite it with the headline.
* The supplied `NB_EVAL_CORRECTE_INFOS_FAUSSES` score does not match a naive strict or broad count for all records. Its construction needs further review. The current results use direct `CRED` responses and do not use that score.
* OME's public case table returns 529 records ending in August, even when querying the full year 2025. The [full-year publication](https://science.feedback.org/2025-review-climate-misinformation-environmental-coverage-french-media/) discusses additional cases. Do not label the downloaded snapshot a full-year census. Check uniqueness and airtime denominators before channel comparisons.
* VIGINUM lists concern identified campaigns, not all misinformation. INSEE results concern internet users, not all French people. Platform transparency statistics often measure actions taken, not how much misinformation users encounter.

## Files and reproduction

* `first_exploration.ipynb`: executed notebook with definitions, calculations, tables and figures.
* `scripts/explore_misinformation.py`: rerunnable preparation, weighted estimates, checks and chart generation.
* `outputs/exposure_and_judgments_by_preferred_source.csv`: all preferred-source groups, sample sizes and weighted numerators/denominators.
* `outputs/false_claim_judgments.csv`: seven post estimates and reconciliation with the report.
* `outputs/ome_broadcast_cases_2025_snapshot.csv`: public TV/radio case snapshot, with date, channel, programme and narrative.
* `outputs/decoded_dictionary.csv`: decoded text and category labels from the four dictionaries.
* `outputs/quality_checks.json`, `tradeoff_structure.json`, `ome_case_structure.json`: checks and coverage.
* `sources/*manifest.json`: official URLs, resource IDs, download dates and hashes. `outputs/file_integrity.json` inventories collected files.

From this folder, run:

```powershell
python -B scripts/explore_misinformation.py
python -B scripts/build_inventory.py
python -B scripts/make_notebook.py
```

Analysis dependencies: `openpyxl`, `matplotlib`. Notebook: `pandas`, `nbformat`, `nbclient`, `ipykernel`. Downloads use Python's standard library, plus `beautifulsoup4` for contextual-page links. Existing project source files and presentations remain untouched.

## Next useful increment

1. Review the sample/report discrepancies and the derived detection-score construction. No external contact has been made.
2. Check age and education composition before interpreting preferred-source differences. Verify the within-study item/respondent linkage before using the trade-off data, and account for repeated observations per person.
3. Build a first dashboard view from the exported aggregate tables, with visible fieldwork dates, sample sizes and definitions. Keep reported exposure separate from tested judgments.
4. Decide whether to add a small **climate misinformation on TV/radio** case-study view from OME. This is a focused non-government extension, not a general TV/social-media prevalence ranking.
5. If the team wants measured social-platform content prevalence, examine France-specific SIMODS estimates and sampling before adding them. Do not pool European headline rates or compare them directly with survey percentages.
