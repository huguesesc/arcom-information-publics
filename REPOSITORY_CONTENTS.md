# Shared files and local-only files

The existing folders were preserved. No survey files or historical analytical outputs were moved or deleted.

## Version-controlled in the initial repository

- All dashboard Python modules, current theme, tests and methodology documents.
- Root onboarding, acquisition manifest/downloader, pinned dashboard requirements and Windows launchers.
- Project handoff and `PROJECT_SCOPE_DECISION.md` (proposed scope, not approved).
- Existing research scripts, narrative reports and aggregate tables/figures under `analysis_misinformation/outputs/`. These include exploratory/unstable comparisons: tracking them preserves evidence, not endorsement. Consult the scope document before using a result.
- Decoded variable dictionary CSV (metadata, no respondent rows), acquisition metadata/manifests, and roadmap PDF/TeX (`visuals/roadmap_sessions_3_6.pdf`, `visuals/roadmap_sessions_3_6.tex`).
- Two planning PDFs next to that roadmap: `visuals/project_management_roadmap_backlog_sessions_3_6.pdf` (nine-page project-management deck for sessions 3–6) and `visuals/project_roadmap_arcom_note_dashboard_sessions_3_6.pdf` (one-page timeline). The one-page file is a byte-for-byte copy of `roadmap_sessions_3_6.pdf` and is kept alongside it.

## Acquired or regenerated on each computer

Four required official inputs: the 2024 barometer XLSX, 2026 barometer CSV, dedicated misinformation individual XLSX and its dictionary XLSX. `DATA_SETUP.md` gives exact URLs/paths; the setup verifies original hashes.

`dashboard/data/*.json` are locally regenerated respondent-level caches. The private derived `analysis_sample.csv`, virtual environments, logs, credentials and notebook checkpoints are excluded. Tests now independently read the official raw workbook rather than requiring that derived CSV.

## Preserved locally, not included in this initial commit

- Other downloaded reference sources/reports/dictionaries: use the saved source manifests to obtain optional research inputs.
- Notebooks, pending output review for respondent-level information. Their generating scripts and aggregate outputs remain available. Do not add notebooks blindly.
- Original Word/Excel planning documents, course PDFs, prior presentation builds, screenshots, backups and rendered exports. These remain on the original computer; they are **not backed up by this repository**. Add selected team documents later after review and choose one editor for each binary file.
- TV/VOD workbooks and alternate TXT survey export: not required by the current dashboard. Keep the originals locally and use the official dataset links in the handoff if needed.

Only selected source/documentation and aggregate output files are staged, not a blanket `git add .`. The private repository does not replace safe handling of respondent-level data or provide a complete backup of the working directory.
