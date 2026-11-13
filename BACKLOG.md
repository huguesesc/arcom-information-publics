# Dashboard refinement backlog

Planning proposals, not an approved research/design scope. One focused branch/PR per item. No feature below is implemented by this repository setup.

## Technical preparation — no new analytical claim required

| ID | Task | Acceptance check |
|---|---|---|
| T1 | Inventory colours, typography and current hover information | Document current mappings and inconsistent sizes; retain current visuals until design choices agreed |
| T2 | Improve factual hover metadata | Value, unit, source question, fieldwork, eligible base, unweighted n and weighting identified; filtered values reconcile with CSV |
| T3 | Make sample/denominator transparency consistent | Every view distinguishes total/filtered/valid/conditional n, weighted rates and suppression; no denominator changes |
| T4 | Make all ten statements easier to navigate | Full wording and truth status visible before interpretation; access to all 7 false + 3 true retained; interaction design discussed first |
| T5 | Specify and test formatted PDF/XLSX export | Export preserves current filters, bases, suppression, source/date and caveats; agree layout and included indicators first |
| T6 | Design remote data.gouv refresh and deployment | Separate download/staging/schema validation from promotion; preserve last good data, detect incompatible waves; choose host/access and review process before deployment |

## Collective choices required before implementation

| ID | Decision / dependent work | What the team must settle |
|---|---|---|
| D1 | Colour semantics and text hierarchy | What colours encode and whether the mapping is accessible/consistent; purposeful title/value/note sizes |
| D2 | Dynamic explanatory text | Central question, permitted descriptive comparisons, small-base wording and human review; factual templates before interpretations |
| D3 | Judgment distributions | Choose clearer representation and reading explanation; preserve all responses, bases, true/false distinction and respondent-weighted calculations |
| D4 | Core indicators and statement presentation | Review scope proposals, optional versus core views, default demographics and ten-stimulus limitations; no cherry-picking |
| D5 | Export audience and evidence package | Decide which tables/text are useful in the note; PDF versus XLSX; clarify that an official-data link is not a filtered export |
| D6 | Refresh ownership and hosting | Who approves new data/wave definitions, who maintains hosting, what access is needed; no blind new-wave replacement |

Suggested order: T1–T3 preparation; team decisions D1–D4; focused visual changes; export; remote refresh/deployment. The refresh requirement remains important but is separate from the manual reproducibility downloader supplied now.

Live issue board: https://github.com/huguesesc/arcom-information-publics/issues
