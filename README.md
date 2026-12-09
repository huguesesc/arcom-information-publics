# Information & publics — ARCOM student project

Private workspace for our five-person team. The Streamlit prototype has four functional panels: channels/platforms, format preferences, judgments of information, and verification/sharing. Final Session 6 deliverables are the dashboard and an evidence-based information note intended for ARCOM. This is a student project, not an official ARCOM product.

**Start here: [TEAM_SETUP.md](TEAM_SETUP.md).** On Windows with Python 3.12, run `setup_windows.cmd` once, then `launch_dashboard.cmd`. The setup downloads four official inputs after checking their hashes; survey data are not stored in Git.

## Existing structure (preserved)

| Location | Contents |
|---|---|
| `dashboard/` | Streamlit application, adapters, methodology and tests |
| `analysis_misinformation/scripts/` | Earlier acquisition and exploration scripts |
| `analysis_misinformation/outputs/` | Saved analytical results and decoded dictionary; exploratory results are not all approved findings |
| `visuals/` and root presentation files | One-page roadmap PDF/TeX (`roadmap_sessions_3_6`) and nine-page deck `project_management_roadmap_backlog_sessions_3_6.pdf` |
| `scripts/fetch_dashboard_data.py`, `data_sources.json` | Reproducible acquisition of the four required official files |
| `PROJECT_SCOPE_DECISION.md` | Proposals for collective discussion; **not adopted decisions** |
| `BACKLOG.md` | Next improvements, separated by decision dependency |
| `REPOSITORY_CONTENTS.md` | What is shared and what stays local |

## Run without the Windows shortcuts

From the repository root (Python 3.12):

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe scripts/fetch_dashboard_data.py
cd dashboard
..\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1
```

On macOS/Linux use `.venv/bin/python` instead. The browser address is http://127.0.0.1:8501; each teammate runs their own server. A localhost link is not a shared deployment.

If the four official files are missing, the app now downloads and verifies them on first run, then builds the caches. That is what Streamlit Community Cloud uses. See [DEPLOYMENT.md](DEPLOYMENT.md) for the Cloud settings (repository, branch, main file `dashboard/app.py`, Python 3.12, no secrets).

## Validation

From root, after obtaining data:

```powershell
.venv\Scripts\python.exe scripts/fetch_dashboard_data.py --verify-only
.venv\Scripts\python.exe dashboard/test_data.py
.venv\Scripts\python.exe dashboard/test_judgments.py
.venv\Scripts\python.exe dashboard/test_behaviour.py
```

Tests execute actual Streamlit widgets through AppTest and check calculations/bases. They are not a browser visual review. See `SETUP_VALIDATION.md` for the executed setup checks. Earlier analytical scripts may need additional packages and reference downloads; the pinned requirements cover the dashboard and its tests, not every historical document-building tool.

## Collaboration

Keep `main` stable. Use one branch per focused change and a pull request reviewed by another teammate. No credentials, respondent-level exports or raw survey files in commits. Access invitations wait for the five teammates' GitHub usernames. See the short workflow in `TEAM_SETUP.md`.
