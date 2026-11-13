# ARCOM project analytical scope decision preparation

**Review date: 12 November 2026 · End of Session 3 · Recommendations for team discussion, not adopted decisions.**

## Recommendation in brief

Keep the four panels, but make the project an **audience-focused descriptive study informing media-literacy options**, not an evaluation of media reliability or campaign effectiveness.

**Proposed central question:**

> How do audiences in France differ in their news habits and responses to information, and what should ARCOM consider when designing media-literacy actions?

Here, news habits include declared channel use and format preferences; responses include judgments of selected posts and reported checking/sharing. The product helps identify **options to test**, not a best campaign, optimal budget allocation or proven intervention.

The S6 deliverables remain a dashboard with documented refresh and an evidence-based information note. Four implemented panels do not mean those final deliverables are complete.

## 1. Evidence reviewed and actual project status

### What exists

- **All four panels are implemented** in `dashboard/app.py`, `formats.py`, `judgments.py` and `behaviour.py`. Demographic filters, weighted calculations, small-base suppression and filtered CSV downloads exist.
- Preparation is split between `dashboard/data.py` for the barometers and `dashboard/judgments_data.py` for the separate misinformation study. There is no respondent-level cross-survey join.
- `analysis_misinformation/dashboard_exploration.ipynb` contains executed outputs, with no recorded error outputs; scripts, metric definitions, recodes and quality records accompany it.
- Local-file monitoring exists. **Automatic acquisition from data.gouv, deployment, formatted evidence exports and the final information note have not been established as complete.**

### What has been checked

This review inspected the project brief and handoff; dashboard adapters and panels; original workbook dictionaries and decoded labels; source headers and selected raw records; notebook outputs; published-benchmark records; and earlier comparability/QA reports.

Read-only checks during this review confirmed:

- Barometer snapshots contain 3,346 and 3,377 rows; their stored hashes match the original local raw files.
- The 2025 preferred-channel base is 3,324; 53 responses are absent/outside the valid base.
- The 2023 online-channel questions have 133 missing responses, unlike TV/radio/press.
- Format-length bases are audio 1,855, written 1,365 and video 1,428; direct/replay bases are audio 1,855 and video 1,428. YouTube questions have 2,107 valid responses in 2025.
- Recalculation directly from the misinformation XLSX reproduces 70.25% weekly exposure, 24.99% systematic checking, 34.27% prior sharing, 42.47% false-post acceptance and 67.39% true-post acceptance.
- That raw file has 2,001 unique respondent records, 41 missing preferred channels and 1,931 valid reaction answers. Reaction missingness exactly matches the 70 people reporting no exposure.

Earlier saved checks report nine published daily-channel benchmarks and thirteen misinformation benchmarks reproduced, plus application/filter checks. **These are calculation and application checks, not comprehensive browser QA or an independent human review of every analysis.**

### What remains provisional or stale

- Historical comparisons, narrow subgroup contrasts and standardisation diagnostics remain provisional; details below.
- `dashboard/README.md` still describes panel 4 as unfinished. `dashboard/test_data.py` still expects an unfinished-panel message. Its saved success record therefore does not certify the current full application. Panel 4 had a separate ad hoc check, not a maintained complete regression suite.
- `dashboard_direction.md` describes an earlier, misinformation-only increment. The project brief originally prioritised change over time and broader audiovisual implications. Both are useful history, but neither is a current analytical decision.
- The hypothetical completed-product role-play briefs are **not evidence of actual delivery**.
- No code, datasets or earlier outputs were modified for this review. No full test scripts were rerun because some write existing outputs and one contains the stale assertion above.

## 2. Assessment of alternative research questions

ARCOM's published media-literacy activities include its own resources and actions as well as encouraging contributions by broadcasters and platforms. The relevant decision audience can therefore be **ARCOM's studies and media-literacy teams and their partners**, rather than assuming an existing ARCOM advertising campaign. [ARCOM activity description](https://www.arcom.fr/se-documenter/ressources-pedagogiques/education-aux-medias-et-citoyennete-numerique).

| Framing | Relevance and empirical feasibility | Four-panel coherence and note value | Assessment |
|---|---|---|---|
| **A. Current proposal:** “Which audiences could ARCOM reach through which information channels and formats, and what verification behaviours could its awareness messages address?” | Clear communication decision. Channels, preferences and reported behaviours are available. However, news use is only a proxy for an opportunity to engage; we do not observe campaign reach, receptiveness, cost or effectiveness. | Panels 1, 2 and 4 connect naturally. Panel 3 needs an explicit role in informing awareness content. Separate surveys cannot establish one measured audience-to-intervention pathway. | Useful policy motivation, but “reach” should be qualified, not treated as measured. |
| **B. Audience differences informing media literacy:** recommended question above. | Directly matches descriptive evidence and ARCOM's educational role. Allows all age groups rather than presupposing young people are most vulnerable. | Panels describe access, preferences, judgments and reported behaviour. The note can separate evidence, interpretation and options to test. | **Strongest overarching framing.** Less commercially specific, but more defensible and complete. |
| **C. TV versus social networks: which audience is more susceptible to misinformation?** | Within-study source groups can be compared descriptively. But audiences overlap, compositions differ, exposure is not attributed to a medium, and the selected test is not a general susceptibility measure. | Overweights panel 3; format preferences become an accessory. Encourages audience rankings and causal interpretations the data cannot support. | Reject as the central framing. Retain limited source-group descriptions only where useful and qualified. |

Do not retain the original brief's “how are practices changing?” as the main promise: historical harmonisation is incomplete and most core indicators are single-wave.

### Supporting questions

1. **Access:** which news channels are used regularly by different audiences, and how do their uses overlap?
2. **Preferences:** which formats, lengths and consultation modes do audiences report preferring, in the populations actually asked?
3. **Judgments:** how do acceptance and certainty vary across the study's selected true and false posts and sufficiently large audience groups?
4. **Behaviours:** how do reported checking, reactions and prior sharing vary across audiences within the misinformation survey?

The note then asks a separate synthesis question: **which engagement options and message themes warrant investigation or piloting?** This is an interpretation step, not an additional measured outcome.

## 3. Panel-by-panel analytical mapping

### Panel 1 — Channels and platforms

**Question:** where do different audiences report getting information? Primary source: information barometer edition 2026, **fieldwork 16 June–23 July 2025**, 3,377 people aged 15+ as defined by the survey; Internet and telephone collection. Earlier edition: **22 November–20 December 2023**, 3,346 released records.

- **Core:** daily/at-least-weekly news use, `NEWS1_R5_{channel}_{slot}` in 2025; TV/social-network overlap derived from the same respondents and frequencies.
- **Secondary:** preferred channel, `NEWS1BIS_R1_*`, conditional valid base 3,324; named-platform general use, `RSINFO_1_LR_R6_*`, base 3,377.
- **Weights/bases:** `POIDS` in the 2025 raw CSV; `POIDS03` in the 2023 XLSX. Frequency subtotal codes in the 2025 multiple-response export are excluded when decoding detailed answers. Rates use the valid base after filtering; channels overlap and are not additive market shares.
- **Legitimate:** audience differences in reported news access; possible distribution channels to investigate. **Not legitimate:** measured time spent, exclusive audiences, exact campaign reach, platform-specific misinformation exposure or platform reliability.
- **Visual priority:** retain channel use and overlap as core. Keep preference and general platform use as optional detail rather than equivalent indicators of reach. The latter must remain labelled general use.
- **Missing/useful:** finer age breakdowns within the recent wave, provided bases permit; explicit distinction between general platform use and news use. The original 2026 dictionary's VARIABLES sheet lists `RSINFO_2*`, but those fields are absent from the released local CSV and lack corresponding TEXTS entries. **A dictionary listing is not proof of released usable data.** The 2024 news-specific platform questions are a possible later extension with their own bases, not a substitute silently relabelled as 2025.

**History:** only TV/radio/press remain displayed, and only indicatively. Online comparisons were removed because the valid 2023 online base is 3,213 rather than the full released sample. Restoring them requires resolving routing and the correct population; no automatic zero imputation. Even retained channels are affected by different seasons, questionnaire context and the report's comparability warning.

### Panel 2 — Format preferences

**Question:** which presentation options might audiences welcome? This measures stated preferences, not actual attention, learning or persuasion.

- **Core:** 2023 `FORMAT_R_1…4`: selected audio, written, video and photos/images. These are response slots, not four raw yes/no columns; several formats can be selected. Base 3,346, weight `POIDS03`.
- **Core detail:** `FORMAT3_LR{i}_FORMAT3_{i}_R` for length, **only among people selecting that format**. Audio n=1,855; written n=1,365; video n=1,428. Categories use the questionnaire's minute-based thresholds, including for written content; do not reinterpret them as word counts.
- **Secondary:** `FORMAT2_LR{i}_FORMAT2_{i}_R`, live/replay for audio and video, on those conditional bases.
- **Optional platform focus:** 2025 `YT4_R` preferred duration and `YT2_R1` first-mentioned discovery route, each n=2,107, weight `POIDS`. `YT2_R1` concerns home recommendations/search/subscriptions/etc., **not content genres**.
- **Legitimate:** describe preferred options in each eligible audience. Within one barometer, demographic/channel-format cross-tabs are possible after checking eligibility and cell sizes. **Not legitimate:** a short-video preference proves better understanding, or 2023 preferences belong to the individual respondents of the November 2025 study.
- **Visual priority:** keep format preference and conditional length as the main evidence. Put live/replay and YouTube discovery into optional detail. YouTube is relevant only if the note actually discusses video-platform delivery.
- **Missing/useful:** 2025 `FORMAT3_NEW_R` provides a general length preference and is present in the raw CSV but **not implemented**. Consider it as a recent-wave complement; it cannot replace the format-specific 2023 questions or create a comparable trend. Current age options for panels 1–2 are coarse (15–24, 25–34, 35+) because the waves' detailed boundaries differ.

Do not create one combined ranking across these conditional groups or a 2023–2025 “formats evolution” without a verified crosswalk.

### Panel 3 — Judgments of information

**Question:** how do surveyed audiences judge these particular true and false publications? Source: dedicated ARCOM misinformation study, **14–26 November 2025**, online quota survey aged 15+, 2,001 released respondents; weight `POIDS`.

- **Core:** paired mean acceptance of false posts (`CRED_1…7`) and true posts (`CRED_8…10`), plus access to all ten item-level distributions and full wording. Acceptance = codes 1/2, “accurate/rather accurate”.
- **Secondary:** correctness × certainty using matched `CRED_i` and `DEG_i` (certain = codes 1/2); selected-group comparison of the paired rates. `CRITEVAL_*` ranks evaluation criteria; supplied `CRITEVAL_BASETOTALE_*` explicitly codes non-citation. First-cited and top-three measures are different and already selectable.
- **Unit/base:** average the selected items within each respondent, then weight respondents. With the current complete responses, the overall base is 2,001 for each item and paired summary. Ten answers do not become ten independent people. Filter by this study's age, education or preferred source; preserve 41 missing preferences in totals.
- **Legitimate:** identify which test claims were accepted, rejected or judged uncertainly, and describe group differences in this exercise. **Not legitimate:** a validated general gullibility score, a diagnostic of an individual, a media reliability ranking, or causal effects of a format/source.
- **Visual priority:** retain paired true/false acceptance and item detail. Certainty is useful drill-down; declared criteria are secondary because retrospective explanations do not demonstrate actual psychological mechanisms.
- **Coverage/navigation:** all ten posts are available, currently separated into seven false/three true by selector. We did not select a favourable subset. The study itself selected the stimuli, which do not represent all online information. State both facts. Full wording/status should precede interpretation; click-to-select is a usability proposal, not an implemented feature.
- **Missing/useful:** explain the divergent chart before it is read, or consider conventional 100% distributions. The negative coordinate is layout only, not a negative probability. Separate respondent judgment from study truth status and from correct/incorrect judgment.

The trade-off file is a separate person-item table within this same study. Its linkage and design need review; it is **not** evidence already analysed in the current presentation-attribute charts (none are implemented).

### Panel 4 — Verification and sharing

**Question:** which reported habits and reactions could awareness content address? Same November 2025 study and weights as panel 3, allowing legitimate within-study descriptions of behaviour alongside judgments.

| Indicator | Variable and current coding | Overall valid base | Priority |
|---|---|---:|---|
| Checking before sharing | `FAKE3B`: systematic/often/sometimes/never; headline code 1 | 2,001 | Core distribution |
| Prior sharing of false information | `FAKE3`: knowingly/thought true/never/other; headline codes 1+2 | 2,001, including “other” | Core; preserve distinction between knowing and mistaken sharing |
| Most frequent reaction | `FAKE2`: ignore/report/discuss/verify/contest/other | **1,931** | Core; this is a main reaction, not every action ever taken |
| Reported exposure | `FAKE1`: frequency; weekly codes 1–3 | 2,001 | Context; detailed distribution secondary |

Seventy people reporting never encountering false information have no reaction response. They are **outside that question's base**, not “ignore it”. Every filtered reaction rate must recalculate its own valid base.

**Legitimate:** describe self-reported routines and possible message themes, such as pausing to check before sharing. **Not legitimate:** observed sharing frequency, prevalence of false content, exposure attributed to a preferred medium, or proof that these people need a particular intervention. Social desirability, recall and ability to recognise falsehoods affect reporting.

**Visual priority:** three behavioural distributions with exposure as context. Avoid giving the same statistic equal prominence in both a headline card and a full graph unless the detail adds information. Awareness/use of checking tools (`FACT1/FACT2`) could be useful later but is not required for the core argument and is not implemented.

## 4. Project-wide methodological boundaries

1. **Describe, do not identify causes.** Source preference, age and study level are not assigned treatments. Audience compositions differ; a regression or unstable standardisation would not automatically remove confounding. Education associations are not estimated effects of education.
2. **Qualify population inference.** Apply each survey's documented weights and target population. Barometers include telephone/offline respondents; the misinformation study is online with quotas. Weighting does not guarantee every demographic intersection is representative or eliminate non-response and measurement bias. Do not extend findings to children under 15.
3. **Never join people across surveys.** Similar demographic labels permit separate population descriptions, not matched individual records or a joint distribution of format preference and checking behaviour. Do not multiply percentages from different surveys to invent a reachable/at-risk population.
4. **No unverified historical claims.** Edition years 2024/2026 are not observation years 2023/2025. Check wording, category definitions, eligibility, collection method and weights before comparison. Changes between independent cross-sections are not personal migration or continuous trends. Do not merge the November study into barometer history.
5. **Retain the right denominator.** Distinguish full sample, valid question base, conditional base, selected group and missing preference. Weighted sums are not respondent counts. Multiple-response percentages need not sum to 100%; exclusive distributions normally should.
6. **Treat small bases cautiously.** Existing n<50 suppression is a project safeguard, not an ARCOM rule or assurance of precision above 50. Prefer one breakdown at a time. Earlier analysis found 44/58 occupied source × age × education cells below 50. Do not promote standardised results using cells as small as 4. No significance stars or naive probability-sample confidence intervals without an explicit appropriate method. Effective n from weights is only a partial diagnostic.
7. **Keep stimulus limitations visible.** All ten selected posts are available; they use social-media-style presentation, not a matched TV-versus-social content experiment. Seven false and three true posts differ in content/presentation. Paired acceptance helps interpret distrust but does not establish a general detection scale. Certainty is stated, not verified knowledge. No post hoc selection of only dramatic claims.
8. **Do not confuse constructs.** General platform use ≠ news use; preference ≠ observed consumption; use ≠ time spent; reported exposure ≠ verified prevalence; habitual checking ≠ observed checking; credibility ≠ comprehension; engagement counts ≠ campaign success.
9. **No campaign-effectiveness claim.** Channel use and format preference suggest options to investigate. Demonstrating reach, learning, retention or reduced sharing requires additional evaluation data. Avoid “optimal”, “most effective” and “this intervention will reduce misinformation”.
10. **Preserve provenance and unresolved discrepancies.** Keep raw versions, exact variables/codes, weights, fieldwork dates and calculations recoverable. The 2024 release removes ten original respondents (3,356 → 3,346); keep the released file. The dedicated study describes 2,000 but releases 2,001; retain all and flag. Its 96.49% ever-exposed calculation versus the published 97% remains unresolved. The supplied detection-score construction is unreconciled; keep it out. Some barometer documentation names `POIDS03` while the 2026 CSV uses `POIDS`.

Refresh must not silently change analytical meaning: a new questionnaire or wave requires review and a new date/definition, not just an automatic chart update.

## 5. From dashboard evidence to the ARCOM information note

Use one chain for each paragraph: **observation → qualified interpretation → option → what still needs testing**. The dashboard supplies inspectable evidence; the note explains the decision relevance and the limits. No recommendation should be generated merely because a graph exists.

| Evidence status | Concrete finding or proposal | Permissible use in the note |
|---|---|---|
| **Recomputed descriptive finding** | 2025 daily TV/news-social use: 63.2%/44.1% overall; 42.6%/65.8% at ages 15–24 (n=419). The younger group is part of the overall sample. | National channel rankings do not describe every audience. Consider youth-relevant distribution options; do not claim a statistically tested difference, exclusive audience or guaranteed campaign reach. |
| **Recomputed descriptive finding** | On the selected posts, mean acceptance is 42.5% for false and 67.4% for true. Earlier subgroup output shows TV-preferring people accept less of both. | Explain why rejection alone is not sufficient evidence of discernment. Avoid ranking media audiences by intelligence or reliability. |
| **Recomputed descriptive finding** | 25.0% report systematic checking before sharing; 34.3% report previous sharing of false information. These refer to different question constructs/time horizons. | Checking before sharing is a reasonable awareness theme to explore. Do not label everyone else irresponsible, compute an unsupported behavioural gap, or assume sharing was deliberate. |
| **Existing calculated pattern, still exploratory** | Education and preferred-source differences; strong demographic composition differences and small intersected bases. | Describe cautiously after reviewing the specific comparison. Do not treat a young/less-educated population as a predetermined vulnerable target. |
| **Available data; no campaign conclusion established** | Conditional 2023 format/length preferences and 2025 YouTube preferences. | Identify formats worth considering after checking audience-specific bases. Do not infer preferences today or transfer them to individuals in the other survey. |
| **Hypothesis / recommendation to test** | An audience-adapted message on a suitable channel may improve engagement/checking. | Propose a bounded pilot, with outcomes such as comprehension and observed verification where feasible, comparison conditions and a stated target population. This evaluation is outside the present dataset. |

Suggested note structure: (1) audience access and preferences; (2) selected-post judgments and declared checking; (3) a small set of options for ARCOM/partners to investigate; (4) limitations and proposed evaluation. Focus on media-literacy support, not sanctions, broadcaster misconduct findings or platform-regulation recommendations unsupported by content/compliance evidence.

## 6. Recommended final analytical priorities

**Keep the four-panel navigation, but do not require four equally prominent graphs in each panel.** Default to one or two core views, with secondary material accessible when needed.

| Panel | Core views | Secondary detail | Defer / exclude |
|---|---|---|---|
| 1. Access | Daily/weekly news channels by a defensible demographic breakdown; overlap | Preferred channel; clearly labelled general platform use; indicative TV/radio/press history | Online history until routing resolved; channel reliability/prevalence rankings |
| 2. Preferences | Audio/text/video/images; length within the selected format and eligible group | Direct/replay; YouTube length; discovery routes only if delivery through YouTube is discussed | Cross-wave preference trends; assumed short-format effectiveness |
| 3. Judgments | Paired true/false acceptance; all-ten-post detail with wording and truth status | Correctness/certainty; retrospective criteria; sufficiently large audience comparisons | Unreconciled detection score; general gullibility league table; unaudited trade-off effects |
| 4. Behaviour | Checking frequency; prior sharing categories; main reaction with valid base | Exposure context; checking-tool awareness if it answers a selected note question | Attributing exposure to a preferred medium; causal intervention claims |

Primary breakdown: **age** for channel/format options; **education** as a secondary descriptive lens for judgments/behaviour. Preferred source is exploratory context, not a treatment. Gender and intersections remain optional where an explicit question and adequate base justify them. None implies that the team has already chosen a target audience. A “complete population profile” assembled across panels must show distinct survey sources and bases.

Core source set: the two ARCOM barometers and the dedicated misinformation individual file. Keep CNC TV/VOD market workbooks, VIGINUM, OME, INSEE contextual tables and SIMODS outside the main argument. They answer different questions/units and add work without repairing the missing campaign-evaluation evidence. Trade-off modelling is a separate optional research increment, not a requirement for S6.

### Scope acceptance before implementation

An indicator earns a core position only if the team can name its decision use, source variable, eligible population, formula, uncertainty/limitations and intended note sentence. Remove or demote one that cannot meet this test. Deliverable progress should be counted in such evidence modules, not graph totals.

## 7. Decisions requiring team agreement

1. **Question and intended decision:** adopt or amend the proposed descriptive framing; confirm that the note supports ARCOM's own/partner media-literacy actions rather than claiming campaign optimisation or regulatory enforcement.
2. **Audience strategy:** keep broad coverage with age as the primary breakdown, or choose a justified audience for the note. Do not select the youngest group by assumption. Agree the secondary education/source comparisons and limits on intersections.
3. **Core versus optional views:** approve the priority table, particularly the place of general platform use, YouTube and historical comparisons. Decide whether to assess the available 2025 general-length variable or retain the clearly dated 2023 format module alone.
4. **Evidence and recommendation standard:** agree denominator/small-base rules, explicit provisional labels and the observation-to-pilot distinction. Name owners/reviewers for the core evidence modules; require a reproducible calculation and shared visual review before a claim enters the note.

After these agreements, typography/colour, dynamic text, statement selection, exports, GitHub onboarding and remote refresh can be designed against stable definitions. They are implementation tasks, not substitutes for the analytical choices above.

## Evidence pointers

Local references use paths relative to this document:

- [Project handoff](HANDOFF_EQUIPE_ARCOM.md), `Project management - cleaned.docx`, `visuals/roadmap_sessions_3_6.pdf`: framing and planned deliverables; some scope/status statements are historical.
- [Dashboard code](dashboard/app.py), [barometer adapter](dashboard/data.py), [format panel](dashboard/formats.py), [judgment adapter](dashboard/judgments_data.py), [judgment panel](dashboard/judgments.py), [behaviour panel](dashboard/behaviour.py): actual implementation.
- [Comparability review](dashboard/COMPARABILITE.md), [saved QA](dashboard/QA.md), [initial analytical direction](analysis_misinformation/dashboard_direction.md): relevant checks and limitations; dates/status must be read critically.
- [Executed notebook](analysis_misinformation/dashboard_exploration.ipynb); `analysis_misinformation/outputs/dashboard_eda/{metric_definitions.csv,recode_rules.json,quality_checks.json,published_benchmark_reconciliation.csv,filter_cell_sizes.csv}`: definitions, saved results and diagnostics.
- Raw barometers at project root; dedicated study at `analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx`; original dictionaries/guides and report PDFs in `analysis_misinformation/documentation/`. No standalone 2026 barometer questionnaire was recovered.
- [Official barometer description and releases](https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre), [dedicated study data](https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations), [ARCOM study description](https://www.arcom.fr/se-documenter/etudes-et-donnees/etudes-bilans-et-rapports-de-larcom/les-francais-et-les-fausses-informations): source populations and fieldwork, checked during this review. Published sample descriptions do not override the released-record discrepancies documented above.

**Status:** decision preparation only. No scope recommendation is adopted by the team through the creation of this file.
