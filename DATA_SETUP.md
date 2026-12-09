# Official dashboard data setup

Run `python scripts/fetch_dashboard_data.py` from the repository root. It downloads only missing files and refuses changed files; `--verify-only` checks without downloading. No API key is required. Existing originals are never overwritten. The Streamlit app calls the same function on startup when files or caches are missing, so a clean Streamlit Community Cloud deploy does not need a manual fetch step.

These are pinned published releases, not a new-wave refresh. If a source changes, retain it separately and ask for methodological review.

For manual retrieval, download the exact file below and save it at the stated relative path. Then run verification. All SHA256 values are in `data_sources.json`.

- **`les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx`**: [official download](https://static.data.gouv.fr/resources/etude-sur-les-francais-et-linformation/20240430-162835/les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx); resource `65386c3a-b8e2-46a4-9d50-534734ad3908`.
- **`2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv`**: [official download](https://static.data.gouv.fr/resources/les-francais-et-linformation-barometre/20260604-074907/2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv); resource `8e499093-0d03-45ad-a5a9-1edb2d0a243f`.
- **`analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx`**: [official download](https://static.data.gouv.fr/resources/les-francais-et-les-fausses-informations/20260330-133138/2026-les-francais-et-les-fausses-informations-arcom-base-anonymisee-niveau-individus.xlsx); resource `92f58fa9-d953-4129-ab0f-5c1d1f85300d`.
- **`analysis_misinformation/documentation/arcom_misinformation_2026_individual_dictionary.xlsx`**: [official download](https://static.data.gouv.fr/resources/les-francais-et-les-fausses-informations/20260330-133131/2026-les-francais-et-les-fausses-informations-arcom-datamap-niveau-individus.xlsx); resource `445eb35e-9d83-480e-b837-87bdf85f5a15`.

Original portals: [information barometers](https://www.data.gouv.fr/datasets/les-francais-et-linformation-barometre) and [misinformation study](https://www.data.gouv.fr/datasets/les-francais-et-les-fausses-informations). Follow their dataset licence/usage terms and cite ARCOM. The code uses 2023/2025 fieldwork, not publication-year observations.

The decoded dictionary CSV is shared as metadata. The individual dictionary XLSX is still downloaded because preparation verifies its hash/signature. Caches under `dashboard/data/` are rebuilt locally. No cross-survey linkage is introduced.

The historical notebooks and extended research scripts use further reports/dictionaries listed in the saved `analysis_misinformation/sources/*manifest.json` files. These are optional for running the dashboard; retrieve them from their recorded official URLs to reproduce that extended work. Those scripts may need additional scientific/document packages.
