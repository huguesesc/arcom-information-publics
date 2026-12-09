"""Prepare official inputs and dashboard caches on a clean machine.

Used by the Streamlit app (including Community Cloud) so a clone with no
manual fetch step can still start. The fetch script and SHA256 pins are reused
unchanged in spirit: existing files are never overwritten on a hash mismatch.
"""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT / 'scripts') not in sys.path:
    sys.path.insert(0, str(ROOT / 'scripts'))

from fetch_dashboard_data import ensure_official_inputs  # noqa: E402


def caches_present():
    return (HERE / 'data' / 'snapshot.json').exists() and (HERE / 'data' / 'judgments.json').exists()


def official_files_present(root=ROOT):
    manifest = json.loads((Path(root) / 'data_sources.json').read_text(encoding='utf-8'))
    return all((Path(root) / entry['path']).exists() for entry in manifest['required_files'])


def needs_preparation(root=ROOT):
    """True when a first-run download or cache rebuild is still required."""
    return not official_files_present(root) or not caches_present()


def prepare_local_data(root=ROOT, log=None):
    """Download and verify the four official files, then build local caches."""
    ensure_official_inputs(root=root, log=log)
    # Imported after the files exist so signature() can stat them.
    from data import load_snapshot
    from judgments_data import load_snapshot as load_judgments
    load_snapshot()
    load_judgments()
    return True
