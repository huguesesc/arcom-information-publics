# Setup validation ? 13 November 2026

## Reproducibility checks actually executed

- Created a fresh Python 3.12 virtual environment without system site packages. Installed the pinned dashboard requirements successfully. `pip check`: no broken requirements.
- Exported only the proposed Git files into `.local/clean-checkout`; copied no raw data, respondent CSV or dashboard cache.
- Ran that copy's acquisition script: downloaded all four required official inputs and verified every SHA256 against the preserved original release.
- Ran the three test suites in that clean file-only checkout using the fresh environment. Results below.
- Started a real Streamlit server from the clean checkout on an unused local port: `/` HTTP 200, `/_stcore/health` HTTP 200 with `ok`. Stopped that test server afterwards.
- Negative downloader check: an existing mismatched file was rejected and preserved byte-for-byte.
- Proposed-share review: no credential-pattern hits or credential assignments/authenticated URLs found; CSV headers reviewed to distinguish aggregate tables/metadata from respondent records. Raw surveys, respondent caches, `analysis_sample.csv`, environments and notebooks excluded.

| Suite | Result | Seconds |
|---|---|---:|
| `test_data.py` | PASS | 24.6 |
| `test_judgments.py` | PASS | 13.0 |
| `test_behaviour.py` | PASS | 11.8 |

## Coverage and limits

`test_data.py`: independent weighting/recode reconciliation for nine channels, format selection, conditional bases, YouTube bases, filters, suppression, failed-refresh cache preservation and navigation across all four panels. The stale panel 4 placeholder assertion was replaced with current checks.

`test_judgments.py`: all ten posts independently reconciled from the official workbook via pandas, paired acceptance, judgment/certainty states, criterion ranks, filters and reset. This no longer depends on an excluded respondent-level analysis CSV.

`test_behaviour.py`: independent weighted raw reconciliation of all four distributions, the 1,931-person FAKE2 routing, total 2,001, small/empty-base suppression and actual panel/filter/reset/navigation execution.

AppTest checks execution and widget state, not browser appearance. Browser visual review, a full click-through of Windows shortcuts on a second person's computer, macOS/Linux execution, and end-user usability review were **not** performed. No claim of complete visual QA is made. Historical reports/notebooks were preserved; they were not all rerun.

Initial non-elevated pip access failed under network restrictions; the authorised retry succeeded. Git writes required permission because `.git` is protected. A project-specific Git safety exception may be needed on this original computer because the sandbox created `.git`; teammates' normal clones do not inherit that ownership.

`git diff --cached --check` reports pre-existing trailing spaces in decoded dictionary/source-label text and `variable_topics_check.txt`. These are retained, not silently edited as analytical source material. No application calculation modules were changed during setup.

## GitHub handoff

Private repository: https://github.com/huguesesc/arcom-information-publics

Main is the stable integration branch; contributors use separate branches and reviewed pull requests. No collaborators have been invited. Branch protection was attempted after the initial push. GitHub returned HTTP 403: "Upgrade to GitHub Pro or make this repository public to enable this feature." The repository remains private; no plan change was made. **Main is not server-protected: branch/PR review is a team convention.** Hugues initially merges reviewed changes; do not push directly to main.

The refinement backlog is in `BACKLOG.md` and [GitHub issues](https://github.com/huguesesc/arcom-information-publics/issues). No analytical-scope recommendation or dashboard refinement was adopted/implemented by this setup.

Final remote check: authenticated HTTPS clone succeeded into a new local folder. Dashboard Python files match the tested version; no raw data, cache or respondent-level derived CSV was included in that clone. GitHub API confirmed private visibility and default branch `main`. Ten backlog issues were created; no collaborator invitations were sent.
