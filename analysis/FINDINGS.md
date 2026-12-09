# Who believes false information, and why? Findings

> **In short**
> - **H1 — the claim matters more than the person: partly true.** Which claim it is explains more than age, job or news habits, but some people are steadily more credulous than others, and that is linked to their mindset, not their demographics.
> - **H2 — young people are not the most credulous: true.** 15–24s accept 42.2 % of false posts, like everyone else; the slightly higher 47.5 % for 25–34s could be chance (p = 0.07).
> - **H3 — news diet and habits matter: partly true.** People who mainly get news from online video or AI chatbots believe far more false posts (+17 points); people who say they "always check" are no better at rejecting false posts, they just trust true ones more.
> - **Experiment:** a fact-check banner causes a small drop in belief in false posts (−3.7 points); community notes, sensational titles, likes counts, influencer source or video format have no effect larger than about 2–3.5 points.
> - **Strongest marker:** people who endorse two or more conspiracy theories accept 55.7 % of false posts vs 32.7 % for those who endorse none.

Data: ARCOM survey "Les Français et les fausses informations", 2,001 people aged 15+, online panel run by Ipsos-BVA,
14–26 Nov. 2025. Each person rated 10 real-looking social media posts (7 false, 3 true). Results are **weighted by the
survey firm to match the French population aged 15+ on sex, age, activity, town size and region (quota sample)**, as
stated in the dataset's documentation (`analysis_misinformation/sources/arcom_misinformation_metadata.json`).
All numbers come from `analysis/output/tables/` (script number in brackets).

How to read the numbers:
- **95 % CI** (in square brackets) = the range the true value very likely falls in.
- **p** = how likely a gap this big would appear by pure chance if there were no real difference; below 0.05 is usually called "significant".
- **q** = the same, corrected because we ran many tests at once (so a few chance "hits" don't slip through); below 0.05 still counts as significant.
- **"All else equal"** = compared with people who are alike on the other characteristics listed (age, sex, education, etc.), using a regression.
- **Discernment** = share of true posts accepted minus share of false posts accepted: how well someone tells true from false.

**Basic numbers** (02): on average people accept **42.5 %** of false posts [41.2–43.7] and **67.4 %** of true posts
[66.0–68.8]; discernment is **24.9 points** [23.4–26.4]. The false post most believed: "3 million people at an
anti-immigration march in London" (65.2 %); the least: the "€750 fine for lending your car" (18.6 %).

---

## H1. Belief in a false post depends more on the claim than on who you are — **partly holds**

- Which claim it is matters more than any single type of personal trait we can measure. Splitting what explains
  accepting a false post (03, `03_shapley_r2.csv`, fig. 3): the claim itself **7.1 points** of explained variation,
  attitudes (conspiracy beliefs, politics, trust) **4.4**, news habits **1.4**, age/sex/education/job/town size only
  **0.6**. Together this explains only 13.5 %: most variation is individual, post-by-post noise.
- **But people do differ in a stable way.** A model that separates "the person" from "the claim" (03,
  `03_mixed_variance_components.csv`) finds the person part **about twice as large** as the claim part (20 % vs 8 % of
  all variation; with a model suited to yes/no answers, 27 % vs 11 %). What we measure explains **31 %** of these personal
  differences (`03_person_variance_explained.csv`), mostly through attitudes, almost nothing through demographics.
- Meaning: *census-type traits (age, sex, job) barely matter; there is a real, stable tendency to believe, linked to a
  mindset (conspiracy beliefs, politics), not to a demographic group.*
- Caveat: only 7 false claims were tested, so the size of "the claim" part is imprecise.

## H2. Young people (15–24) are not the most credulous — **holds (the 25–34 "gap" is not solid)**

Note: the 15–24 group has **221** people (not 419).

- False posts accepted: 15–24 **42.2 %** [38.3–46.2] vs 25–34 **47.5 %** [43.5–51.4], 35–44 43.7 %, 45–59 41.5 %,
  60+ 40.8 % (02, fig. 2). Young people are in the middle of the pack.
- The 25–34 minus 15–24 gap is **+5.2 points** [−0.4; +10.9], p = 0.07 (04, `04_h2_young_vs_25_34.csv`). All else equal
  on sex, education, job and town: +5.0 [−1.3; +11.3], p = 0.12; also on news habits and attitudes: +4.2 [−1.4; +9.8],
  p = 0.14. **Not statistically significant.**
- Discernment: 15–24 **25.6** pts vs 25–34 **22.8** pts; gap −3.5 [−10.1; +3.0], p = 0.29. Age as a whole does not
  predict discernment (p = 0.45 on its own, p = 0.95 all else equal).
- Age as a whole is weakly linked to accepting false posts before taking habits and attitudes into account (p = 0.03),
  not after (p = 0.15). No single claim shows a young-vs-25–34 difference (p = 0.64 for "does the gap differ between
  claims?"; fig. 5).
- Meaning: *young people are not more credulous than others; the slightly higher figure for 25–34 could be chance.*

## H3. News source, exposure and verification habits relate to belief — **partly holds**

**Why two numbers.** Attitudes such as conspiracy beliefs may partly be a *result* of what people watch and read, so
holding them fixed could hide part of the link; we therefore show each habit compared with people alike on
demographics only (first number, "demographics only") and, second, also alike on other habits and on attitudes
("even after accounting for attitudes"). Full table: `04_h3_s2_vs_s4.csv` / `.md` (04); corrected q-values:
`06_h3_s2_vs_s4_multiple_testing.csv` (06). Of 39 tests, 20 stay significant after correction with demographics only,
10 after accounting for attitudes. All of this is association, not cause.

- **Main news source** (compared with television).
  - **Online video / AI chatbots** (n = 100): 56.1 % of false posts accepted vs 39.9 % for TV. Demographics only:
    **+17.1 points** [10.6; 23.6], q < 0.001; even after accounting for attitudes: +12.3 [6.3; 18.4], q < 0.001.
    Discernment: **−12.8** [−20.1; −5.4], q = 0.002; after attitudes −7.9 [−15.1; −0.8], q = 0.09 (fragile).
  - **Websites / search engines / portals**: +8.5 [4.9; 12.0] on false posts (after attitudes +6.9), but also more true
    posts (+5.9), so no difference in discernment (−2.5, p = 0.23).
  - **Press** readers have the best discernment: **+9.7** [4.1; 15.2], q = 0.002; after attitudes +8.3 [2.9; 13.7],
    q = 0.01 — mostly because they believe true posts more.
  - **Social networks** as main source: +4.7 [0.3; 9.1] on false posts, p = 0.04 but q = 0.06 (not significant after
    correction); after attitudes +3.5 [−0.9; 8.0].
- **Daily use of social networks for news** (any source mix): +5.8 [3.2; 8.4] on false posts, q < 0.001; after
  attitudes only +2.1 [−0.4; 4.5], q = 0.22. So the link is largely shared with attitudes.
- **Self-reported exposure to false news.** People who say they see false news every day accept more false posts
  (46.3 % vs 37.8 % for "rarely/never"; demographics only **+7.8** [4.7; 11.0], q < 0.001; after attitudes +3.0
  [0.0; 6.1], q = 0.13) but also more true ones (+7.1), so their discernment is the same (−0.7, p = 0.71).
- **Checking before sharing.** People who say they "always" check have better discernment: 33.1 pts vs 21.2 for
  "never" (02); demographics only **+9.8** [5.2; 14.4], q < 0.001; after attitudes +8.5 [4.0; 13.1], q = 0.002.
  **But this comes entirely from believing true posts more** (+12.4 [8.0; 16.7]); they are *not* better at rejecting
  false posts (+2.6 [−1.3; 6.5], p = 0.19; after attitudes +0.8, p = 0.64). Claim by claim, the "always check" group
  rejects no false post more than the "never" group (fig. 5).
- Meaning: *news diet matters, with online video / AI-chatbot users standing out; self-reported "I check" goes with
  trusting reliable news, not with spotting fakes.*

---

## The strongest other story: the randomised experiment on how posts look (05)

The survey randomly changed how each post looked for each person (format, source, title, number of reactions, and on
6 false posts + 1 true post a fact-check banner or a community note). Because this was random, differences are
**caused** by the presentation. Checks (`05_balance.csv`): the assigned presentation does not predict who the person is
(all corrected p > 0.07; the title shows a small imbalance before correction, p = 0.008, and its estimated effect is
unchanged when comparing within the same person). Each estimate compares versions of the same post, since the shares
of each version were not exactly equal across posts.

- A **fact-check banner** lowers acceptance of false posts by **3.7 points** [1.2; 6.3], p = 0.004 (fig. 6). Same result
  without weights (−3.4), with a model suited to yes/no answers (−3.8), and comparing within the same person (−2.6,
  p = 0.04) (06).
- A **community note** has **no detectable effect** overall: +1.1 [−1.3; +3.6], p = 0.36; the survey could have detected
  an effect of about 3.5 points (`05_mde.csv`). The banner works better than the note by 4.9 points, p = 0.003
  (`05_factcheck_vs_note.csv`).
- **Community note on the car-lending post.** On this one post the note *raised* belief by **+8.2 points** [2.8; 13.7],
  p = 0.003. It survives correction for the 12 post-by-label tests (q = 0.036), and the note's effect does vary between
  posts (p = 0.035) (`05_label_effect_by_statement.csv`). We do not know the note's exact wording, so this is a real
  warning sign that a note can backfire, not proof of why.
- **No effect larger than about 2–3 points** for the other features on false posts (`05_mde.csv`): sensational vs
  neutral title (−0.7; could have detected 2.3), influencer vs unknown account (+0.2; 2.3), image (−1.3; 2.8) or video
  (+0.9; 2.8) vs text, 1,000–9,999 reactions (−0.5; 2.9) or 10,000+ reactions (−0.8; 2.8) vs under 500. All p ≥ 0.19.
- On the one true post that could carry a label (Moldova vote-buying), the fact-check banner lowered belief by a
  similar amount (−3.5 [−10.0; +2.9], p = 0.28); the difference with false posts is zero (+0.1, p = 0.97). So we cannot
  say the banner improves *discernment*; it may make people more doubtful in general. We do not know what the label on
  that true post said.
- No group reacts clearly differently to the banner (age, conspiracy beliefs, politics, education, checking habits: all
  corrected p ≥ 0.40; fig. 7).
- Meaning: *how a post looks barely changes belief; a fact-check banner has a small, real effect; community notes, as
  shown here, do not, and can backfire.*

## Other credible angles

1. **Conspiracy mindset is the strongest marker of believing false posts** (02, 04). People endorsing none of six
   conspiracy theories accept 32.7 % of false posts; those endorsing two or more, **55.7 %**. All else equal: **+20.2
   points** [17.3; 23.1], p < 0.001, and they do *not* believe true posts more (+3.0, not significant): discernment
   13.0 vs 34.5 pts. The gap is largest on Zelensky (+38.4), health workers' vaccination (+28.3) and wind turbines
   (+27.4).
2. **Is the gap bigger on politically charged claims?** Before looking at results we coded four false claims as
   politicised (TF1 climate maps, wind turbines, London march, Zelensky). As a check we also count the vaccination
   claim (`04_gap_heterogeneity_tests.csv`).
   - Conspiracy mindset: yes under both codings, +7.8 extra points [4.6; 11.0] (4 claims) and +12.8 [9.2; 16.4]
     (5 claims), both p < 0.001.
   - Politics, right-leaning (7–10 on a 0–10 scale) vs left-leaning (0–3): 48.2 % vs 33.4 % of false posts; all else
     equal **+8.8** [5.5; 12.1], p < 0.001. The gap shows on **almost every** false post, including non-political ones
     (WhatsApp ads +8.5, car-lending fine +11.8; fig. 5). The extra gap on politicised claims is +3.2 [−0.8; 7.3],
     p = 0.12 with our coding, but +6.1 [1.6; 10.6], p = 0.008 if vaccination counts as politicised, and the gap does not
     differ significantly between the 7 claims overall (p = 0.13). So the evidence for "believing what suits your side"
     is **mixed**: right-leaning respondents are more accepting across the board, with at most a modest extra on charged
     topics.
3. **Overconfidence** (07). 60 % say they can spot false news. Those who say "yes, definitely" accept **47.3 %** of
   false posts [41.3; 53.4], no fewer than others (fig. 8); all else equal on demographics, saying "yes" goes with +2.2
   points on false posts (p = 0.09). And the same person is **as sure of wrong answers as of right ones** (difference
   +0.3 points, p = 0.70; `07_certainty_test.csv`).
4. **"I've already seen it"** (07). The same person accepts a false post **41.4 points** more often when they say
   they've seen it before [39.1; 43.7] (true posts: +35.4). E.g. London march: 88.5 % believe it among those who had seen
   it, 48.0 % among those who had not. Repetition is a plausible cause, but people may also "remember" what they already
   believe, so this is not proof.
5. **Education** (04). Higher education goes with better discernment (+5.2 [1.4; 9.1] all else equal), mostly by
   believing true posts more; the link with false posts shrinks to −2.5 (not significant) once attitudes are included.

## What the note should say

1. Belief in false information is **not a youth problem** and barely a demographic one. It is concentrated among people
   with a **conspiracy mindset**, and to a lesser extent among right-leaning people and people who get their news mainly
   from online video / AI chatbots.
2. The **claim itself** matters a lot: some false claims (London march) are believed by two-thirds of people, others
   (car-lending fine) by fewer than one in five.
3. **Fact-check banners work, but modestly** (−3.7 points); **community notes as tested did not, and on one post
   backfired**. Features often blamed (sensational titles, high reaction counts, influencer source, video) showed **no
   effect larger than about 2–3 points**.
4. People who say they verify, or say they can spot fakes, are **not** better at rejecting false posts. Self-reported
   skills are a poor proxy for resilience; media-literacy efforts should test real skills.

## Limits

- Online **quota panel**, weighted by the survey firm: people rarely online are under-represented, and margins of error
  are approximate (no sampling-design information is published).
- **One survey at one point in time**: apart from the randomised presentation, every result is an association, not a
  cause.
- Only **10 posts**, chosen by the survey designers; results may not generalise to other false claims. Judging a post in
  a survey is not the same as believing or sharing it in real life.
- The accuracy question had **no "don't know" option** (forced 4-point scale), so some "plutôt exacte" answers may be
  guesses. A stricter definition ("exacte" only: about 11 % of false posts accepted) gives the same direction for every
  significant result, with smaller gaps (06, `06_robustness_respondent.csv`).
- Experiment: the exact text of the fact-check banners and community notes is unknown.
- Small groups: 15–24 (n = 221), online video / AI as main source (n = 100). Groups under 50 people are masked.

## Suggested dashboard appendix

Dashboard-ready files in `analysis/output/appendix/` (French column names, unweighted n, CIs, n < 50 masked; columns
described in `analysis/output/appendix/README.md`).

| # | Figure | Data |
|---|---|---|
| 1 | Acceptance of each post, with 95 % CI (`fig1_acceptance_by_statement.png`) | `annexe1_acceptation_par_publication.csv` |
| 2 | Effect of randomised presentation on false and true posts (`fig6_experiment_effects.png`) | `annexe2_experience_presentation.csv` |
| 3 | Who believes false posts, all else equal (`fig4_adjusted_gaps.png`) | `annexe3_ecarts_ajustes_par_profil.csv` (rows `S4` = full comparison, as in the figure; rows `S2` = news habits compared on demographics only) |
| 4 | Gaps post by post: right vs left, conspiracy, checking, age (`fig5_gaps_by_statement.png`) | `annexe4_ecarts_par_publication.csv` |
| 5 | Self-assessed ability vs actual belief (`fig8_self_assessment.png`) | `annexe5_auto_evaluation.csv` |
