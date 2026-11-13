# Initial data work and dashboard direction

**Recommended focus:** news habits, reported exposure, judgments of true and false posts, and verification/sharing behaviour. Use the **dedicated ARCOM misinformation survey only** for the first dashboard. The existing barometer, TV-monitoring data, INSEE and VIGINUM are outside this increment.

The analysis uses the supplied respondent weight `POIDS`. The released file has **2,001 unique respondents aged 15+**, surveyed online on **14–26 November 2025**. The publication describes 2,000 respondents. All supplied records are retained, and the discrepancy remains documented.

## What the first data work shows

### 1. News audiences overlap

Television is the preferred news source for **39.1%** of the weighted sample and social networks for **13.1%**. Preference does not mean exclusive use.

**31.3% use both TV and social networks daily for news.** Another 32.5% use TV daily and social networks less often, 15.8% use social networks daily and TV less often, and 20.4% use neither daily. Other sources may be used by all four groups.

**Dashboard implication:** begin with news habits and overlap. Keep preferred source separate from daily-use frequency. A TV-versus-social-network selector must identify whether it refers to preference or use.

### 2. Reported exposure differs by news preference

| Weighted measure | All respondents | Prefer TV | Prefer social networks |
|---|---:|---:|---:|
| Respondents, unweighted | 2,001 | 801 | 238 |
| Reports exposure to false information at least weekly | 70.2% | 66.5% | 82.5% |
| Always checks information before sharing | 25.0% | 25.4% | 20.8% |
| Has knowingly or unknowingly shared information later found false | 34.3% | 27.3% | 40.6% |

Exposure could have occurred anywhere, not necessarily on the preferred medium. Sharing and verification are self-reports. These are descriptive associations with current news preferences, not causal effects or a measure of each medium's false-content prevalence.

### 3. False-post acceptance alone is an incomplete measure of discernment

All respondents evaluated ten posts: seven false and three true. These were selected stimuli presented in social-media post formats, not random samples of content from TV or platforms. “Accepted” means judged accurate or rather accurate (`CRED` codes 1–2).

| Average weighted acceptance rate across the selected items | All respondents | Prefer TV | Prefer social networks |
|---|---:|---:|---:|
| Seven false posts | 42.5% | 39.9% | 44.5% |
| Three true posts | 67.4% | 64.7% | 68.9% |

TV-preferring respondents accept fewer false posts **and fewer true posts**. Showing only the first row could confuse greater general distrust with better discrimination. The two item sets also differ in content and experimental presentation, so this is not a validated general-ability score.

**Dashboard implication:** show the false- and true-post response rates together. Also let readers inspect individual posts. Avoid audience league tables, a single “misinformation score” or the unsupported claim that one medium makes its users more gullible.

### 4. Education is a useful descriptive dimension

Higher-education respondents, including BTS/DUT, accept **39.4%** of the selected false posts on average, compared with **45.0%** among respondents below baccalaureate level. Their true-post acceptance is **69.6%**, compared with **65.1%**. **29.4%** say they always verify before sharing, compared with **18.0%** below baccalaureate level.

These patterns support an education breakdown. They do not establish the effect of education or the impact of a media-literacy intervention. “Education” here groups the survey's declared study levels, not verified qualifications.

Age is useful too, but the youngest group is not uniformly the most susceptible in these test items. False-post acceptance is 42.2% at ages 15–24, 47.5% at 25–34, and 40.8% at 60+. Do not turn this selected-item comparison into a general ranking of age groups.

### 5. Demographic composition and small samples constrain comparisons

The preferred-source groups have very different weighted age compositions: **46.4%** of the TV group is aged 60+, compared with **6.0%** of the social-network group. The latter also contains more higher-education respondents, **55.6% versus 42.0%**.

Direct standardisation was explored as a diagnostic, using the pooled weighted composition of these two groups as the target. It does not eliminate the exposure gap. However, the age-only standardisation includes a cell with **18 respondents**, and the joint age/education version includes one with **four**. The adjusted rates are retained in an explicitly exploratory CSV, not recommended as headline dashboard estimates.

Of the 58 occupied source × age × education combinations, **44 have fewer than 50 respondents**. A dashboard with unrestricted simultaneous filters would invite unstable comparisons.

## Proposed first dashboard

| View | Question | Initial visual | Supported controls |
|---|---|---|---|
| **News habits** | How do respondents access news? | Preferred-source distribution and daily TV/social overlap | One demographic breakdown at a time |
| **Reported exposure** | Who reports encountering false information? | Weekly exposure by news preference, with sample sizes | Preferred source plus either age or education, with small-base handling |
| **Judging information** | How do people evaluate the selected posts? | Paired false/true acceptance rates and item-level results | Source or demographic breakdown; optional item selector |
| **Verification and sharing** | How do people say they react? | Verification-frequency distribution, most frequent reaction and sharing history | Same source and demographic definitions |

Three overview figures are sufficient: **70.2% report weekly exposure**, **25.0% always check before sharing**, and **34.3% report having shared false information**. Keep the two test-response rates together inside the judgments view rather than compress them into one headline score.

### Display rules

* Label all estimates “weighted”, display unweighted respondent numbers, and state the fieldwork period. This is a single cross-section, so a time-trend filter is not supported.
* Keep the 41 respondents with no recorded preferred source in overall results and identify them in source tables. Do not silently drop them from denominators.
* Proposed guardrail: when a selected group has **n < 50**, show its sample size and an “insufficient base for comparison” message. Preserve the underlying data, but suppress the corresponding comparative rate in the initial interface. This is a proposed project rule, not an official ARCOM threshold.
* Start with one demographic filter at a time. Avoid a default age × education × source grid.
* The reaction question is routed: 70 respondents who report never encountering false information have no reaction response. Its denominator is **1,931 respondents**, not 2,001. They are not “ignore it” responses. Among valid respondents, 34.4% say trying to verify is their most frequent reaction, and 45.7% say they ignore it.
* Verification and sharing questions remain statements about respondents' behaviour, not observed behaviour. Avoid a causal interpretation of associations with test judgments.
* Do not add statistical stars or survey-design confidence intervals without an appropriate method for this quota sample. Small differences are exploratory.
* Keep the supplied derived detection score out of the first dashboard until its construction is reconciled. This increment uses direct item responses and certainty ratings.
* Distinguish data refresh from new fieldwork. Re-running the preparation script can regenerate this snapshot's outputs; automatic acquisition and a working dashboard are subsequent implementation steps.

## Work completed and where to inspect it

* [Executed dashboard exploration notebook](dashboard_exploration.ipynb): readable results, checks and five figures.
* [Preparation and analysis script](scripts/dashboard_eda.py): the single rerunnable calculation path for this increment.
* [Prepared analysis sample](outputs/dashboard_eda/analysis_sample.csv): selected coded fields and documented derived measures. No UUID or open-text responses are exported. This respondent-level file is for local analysis, not an instruction to publish microdata in a public dashboard.
* [Metric definitions](outputs/dashboard_eda/metric_definitions.csv): formulas, bases and interpretation.
* `outputs/dashboard_eda/`: aggregate tables by age, education and source, daily-use overlap, sample-size diagnostics, figures, and reconciliation with published ARCOM results.
* [Quality checks](outputs/dashboard_eda/quality_checks.json): hashes, routing, sample sizes and validation status.

The code reproduces the published rounded acceptance rates for **all ten posts**, and the headline verification, sharing and reaction-to-verify figures. Age, education and source groups reconcile to the full sample. The source file and dictionary hashes are recorded for traceability.

Run from `analysis_misinformation`:

```powershell
python -B scripts/dashboard_eda.py
python -B scripts/make_dashboard_notebook.py
```

**Next implementation step:** build the four-view prototype from this prepared data, implement sample-size handling, and verify that every filter recalculates the correct respondent denominator. The initial story should concern overlapping news habits, reported exposure and responses to selected posts, with demographic differences kept visible.
