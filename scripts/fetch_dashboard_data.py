"""Acquire the four pinned official inputs; never replace differing local files.

This is a manual bootstrap, and is also reused by the dashboard on a clean
machine (including Streamlit Community Cloud). Only Python's standard library
is required. --root supports a clean checkout test.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = 'AMSE-ARCOM-student-project/1.0'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ensure_official_inputs(root=None, verify_only=False, log=None):
    """Download any missing pinned files and verify SHA256 hashes.

    Existing files with the expected hash are left untouched. A hash mismatch
    or a download that does not match the pin raises RuntimeError (or
    FileNotFoundError in verify-only mode). Returns the resolved root.
    """
    root = Path(root).resolve() if root is not None else ROOT
    if log is None:
        log = lambda message: print(message, flush=True)
    manifest_path = root / 'data_sources.json'
    if not manifest_path.exists():
        raise FileNotFoundError(f'Manifest introuvable : {manifest_path}')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    for entry in manifest['required_files']:
        path = root / entry['path']
        if path.exists():
            if digest(path) != entry['sha256']:
                raise RuntimeError(
                    f'Hash mismatch: {path}. Keep your file; ask the team before replacing it.'
                )
            log(f'OK {entry["path"]}')
            continue
        if verify_only:
            raise FileNotFoundError(f'Missing: {path}. Run without --verify-only to download.')
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + '.part')
        log(f'Downloading {entry["path"]}')
        request = Request(entry['url'], headers={'User-Agent': USER_AGENT})
        with urlopen(request, timeout=60) as response, temporary.open('wb') as output:
            while block := response.read(256 * 1024):
                output.write(block)
        if digest(temporary) != entry['sha256']:
            temporary.unlink(missing_ok=True)
            raise RuntimeError(
                f'Official download differs from pinned version: {temporary}. Do not promote without review.'
            )
        temporary.replace(path)
        log(f'Verified {entry["path"]}')
    log('All four official dashboard inputs verified.')
    return root


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    ensure_official_inputs(root=args.root, verify_only=args.verify_only)


if __name__ == '__main__':
    main()
