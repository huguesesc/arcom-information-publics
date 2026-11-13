"""Acquire the four pinned official inputs; never replace differing local files.

This is a manual bootstrap, NOT the dashboard's future remote-refresh feature.
Only Python's standard library is required. --root supports a clean checkout test.
"""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--verify-only', action='store_true')
    args = parser.parse_args()
    manifest = json.loads((ROOT / 'data_sources.json').read_text(encoding='utf-8'))
    for entry in manifest['required_files']:
        path = args.root / entry['path']
        if path.exists():
            if digest(path) != entry['sha256']:
                raise RuntimeError(f'Hash mismatch: {path}. Keep your file; ask the team before replacing it.')
            print(f'OK {entry["path"]}', flush=True)
            continue
        if args.verify_only:
            raise FileNotFoundError(f'Missing: {path}. Run without --verify-only to download.')
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + '.part')
        print(f'Downloading {entry["path"]}', flush=True)
        request = Request(entry['url'], headers={'User-Agent': 'AMSE-ARCOM-student-project/1.0'})
        with urlopen(request, timeout=60) as response, temporary.open('wb') as output:
            while block := response.read(256 * 1024):
                output.write(block)
        if digest(temporary) != entry['sha256']:
            raise RuntimeError(f'Official download differs from pinned version: {temporary}. Do not promote without review.')
        temporary.replace(path)
        print(f'Verified {entry["path"]}', flush=True)
    print('All four official dashboard inputs verified.')


if __name__ == '__main__':
    main()
