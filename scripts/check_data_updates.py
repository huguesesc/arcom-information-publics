"""Compare pinned data.gouv resources with the public API. Never promote.

Reads data_sources.json, scripts/data_refresh_known_resources.json, and the
two dataset payloads. Does not modify the manifest, the acknowledgement file,
live survey files, or caches. Exit 0: nothing new. Exit 10: a human must
review. Exit 2: the API could not be read, or --stage points at a directory
that already holds a pinned file.

An id listed in the acknowledgement file is known, not a new wave. Adding an
id there is a human review done by pull request; it does not edit
data_sources.json and it does not promote the file. The check flags that id
again if its URL, filesize, or last_modified differs from the acknowledged
values. An id in neither file is still a new resource (exit 10).

When a pinned file is on disk, its size is compared with the API filesize
(symlink-aware). A difference exits 10. A missing local file does not: GitHub
Actions has no microdata. Optional filesize and last_modified pins for a
pinned resource belong in the acknowledgement file, not in data_sources.json.

--stage downloads changed or new resources into that directory only, hashes
them, and for CSV/XLSX checks that the header still has the key columns the
loaders require. It does not copy anything onto the live paths.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATASETS = (
    'les-francais-et-linformation-barometre',
    'les-francais-et-les-fausses-informations',
)
API = 'https://www.data.gouv.fr/api/1/datasets/{slug}/'
USER_AGENT = 'AMSE-ARCOM-student-project/1.0'
EXIT_OK = 0
EXIT_API = 2
EXIT_REVIEW = 10
DEFAULT_KNOWN = ROOT / 'scripts' / 'data_refresh_known_resources.json'
LOCAL_SIZE_ABSENT = 'fichier local absent : comparaison de taille impossible'
LOCAL_SIZE_SAME = 'taille locale identique'
LOCAL_SIZE_DIFFERENT = 'taille locale différente'

# Column contracts copied from the loaders. Presence only: not codes, weights,
# routing, or the n < 50 rule.
# dashboard/data.py prepare_wave, year 2023 (2024 edition, weight POIDS03).
BAROMETER_2024_COLUMNS = (
    'RS1_R', 'POIDS03', 'RS2C_RECODE_AG_R', 'RS5_R',
    *(f'NEWS1_R_{i}' for i in range(1, 9)),
    *(f'FORMAT_R_{i}' for i in range(1, 5)),
    'FORMAT3_LR1_FORMAT3_1_R', 'FORMAT3_LR2_FORMAT3_2_R', 'FORMAT3_LR3_FORMAT3_3_R',
    'FORMAT2_LR1_FORMAT2_1_R', 'FORMAT2_LR3_FORMAT2_3_R',
)
# dashboard/data.py prepare_wave, year 2025 (2026 edition, weight POIDS).
# decode_mult() keeps columns that start with prefix + '_'.
BAROMETER_2026_COLUMNS = ('RS1_R', 'POIDS', 'RS2C_RECODE_AGE', 'YT2_R1', 'YT4_R')
BAROMETER_2026_PREFIXES = (
    'RS5_R_',
    *(f'NEWS1_R5_{i}_' for i in range(1, 10)),
    'NEWS1BIS_R1_',
    *(f'RSINFO_1_LR_R6_{i}_' for i in range(1, 16)),
)
# dashboard/judgments_data.py rebuild(), sheet RECORDS.
JUDGMENT_COLUMNS = (
    'RECORD', 'POIDS', 'RS1', 'RS2C', 'RS5', 'NEWS1BIS', 'FAKE1', 'FAKE2', 'FAKE3', 'FAKE3B',
    *(f'{prefix}_{i}' for prefix in ('CRED', 'DEG') for i in range(1, 11)),
    *(f'{prefix}_{i}' for prefix in ('CRITEVAL', 'CRITEVAL_BASETOTALE') for i in range(1, 9)),
)

EXPECTATIONS = {
    'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx': {
        'kind': 'xlsx',
        'sheet': None,
        'columns': BAROMETER_2024_COLUMNS,
        'prefixes': (),
        'note': 'Première feuille, comme pandas.read_excel dans data.py.',
    },
    '2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv': {
        'kind': 'csv',
        'sheet': None,
        'columns': BAROMETER_2026_COLUMNS,
        'prefixes': BAROMETER_2026_PREFIXES,
        'note': 'CSV point-virgule, UTF-8 avec BOM éventuel, comme data.py.',
    },
    'analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx': {
        'kind': 'xlsx',
        'sheet': 'RECORDS',
        'columns': JUDGMENT_COLUMNS,
        'prefixes': (),
        'note': 'Feuille RECORDS, colonnes lues par judgments_data.py.',
    },
    'analysis_misinformation/documentation/arcom_misinformation_2026_individual_dictionary.xlsx': {
        'kind': 'xlsx',
        'sheet': None,
        'columns': (),
        'prefixes': (),
        'dictionary': True,
        'note': 'Le chargeur ne lit pas de colonnes ici : il vérifie l’empreinte. Le classeur doit seulement s’ouvrir.',
    },
}


class ApiError(Exception):
    pass


def dataset_url(slug):
    return API.format(slug=slug)


def fetch_json(url):
    # shortcut: the dataset payload embeds every resource; follow another page if data.gouv starts truncating `resources`.
    request = Request(url, headers={'User-Agent': USER_AGENT})
    try:
        with urlopen(request, timeout=60) as response:
            raw = response.read()
    except (URLError, TimeoutError, OSError) as exc:
        raise ApiError(f'{url} : {exc}') from exc
    try:
        payload = json.loads(raw.decode('utf-8'))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ApiError(f'{url} : réponse non JSON ({exc})') from exc
    if not isinstance(payload, dict) or not isinstance(payload.get('resources'), list):
        raise ApiError(f'{url} : réponse API sans liste resources')
    return payload


def digest(path):
    hasher = hashlib.sha256()
    with path.open('rb') as handle:
        while block := handle.read(256 * 1024):
            hasher.update(block)
    return hasher.hexdigest()


def checksum_status(pinned_sha256, remote):
    remote_type = remote.get('type') if isinstance(remote, dict) else None
    remote_value = remote.get('value') if isinstance(remote, dict) else None
    comparable = (
        isinstance(remote_type, str) and remote_type.lower() == 'sha256'
        and isinstance(remote_value, str) and remote_value.strip()
    )
    if not comparable:
        status = 'non_comparable'
    elif remote_value.strip().lower() == pinned_sha256.strip().lower():
        status = 'unchanged'
    else:
        status = 'changed'
    return {
        'pinned_sha256': pinned_sha256,
        'remote_type': remote_type,
        'remote_value': remote_value,
        'status': status,
    }


def scalar_status(entry, field, remote_value):
    """Compare a value only when the manifest actually pins it."""
    if field not in entry:
        return {'pinned': None, 'remote': remote_value, 'status': 'not_pinned'}
    pinned_value = entry[field]
    status = 'unchanged' if pinned_value == remote_value else 'changed'
    return {'pinned': pinned_value, 'remote': remote_value, 'status': status}


def url_status(pinned_url, remote_url):
    if remote_url is None:
        status = 'absent'
    elif str(remote_url).strip() == str(pinned_url).strip():
        status = 'unchanged'
    else:
        status = 'changed'
    return {'pinned': pinned_url, 'remote': remote_url, 'status': status}


def absent_item(entry):
    return {
        'path': entry['path'],
        'resource_id': entry['resource_id'],
        'present': False,
        'dataset': None,
        'title': None,
        'format': None,
        'changes': ['absent'],
        'url': url_status(entry['url'], None),
        'checksum': {
            'pinned_sha256': entry['sha256'],
            'remote_type': None,
            'remote_value': None,
            'status': 'absent',
        },
        'last_modified': {'pinned': entry.get('last_modified'), 'remote': None, 'status': 'absent'},
        'filesize': {'pinned': entry.get('filesize'), 'remote': None, 'status': 'absent'},
    }


def present_item(entry, slug, resource):
    fields = {
        'url': url_status(entry['url'], resource.get('url')),
        'checksum': checksum_status(entry['sha256'], resource.get('checksum')),
        'last_modified': scalar_status(entry, 'last_modified', resource.get('last_modified')),
        'filesize': scalar_status(entry, 'filesize', resource.get('filesize')),
    }
    changes = [name for name, info in fields.items() if info['status'] == 'changed']
    return {
        'path': entry['path'],
        'resource_id': entry['resource_id'],
        'present': True,
        'dataset': slug,
        'title': resource.get('title'),
        'format': resource.get('format'),
        'changes': changes,
        **fields,
    }


def index_resources(payloads):
    found = {}
    for payload in payloads:
        slug = payload.get('slug')
        for resource in payload['resources']:
            resource_id = resource.get('id')
            if resource_id and resource_id not in found:
                found[resource_id] = (slug, resource)
    return found


def load_known(path):
    try:
        payload = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f'Fichier de ressources connues illisible : {exc}') from exc
    records = payload.get('resources') if isinstance(payload, dict) else None
    if not isinstance(records, list):
        raise ValueError('Fichier de ressources connues sans liste resources')
    found = {}
    for record in records:
        resource_id = record.get('id')
        if not resource_id:
            raise ValueError('Ressource connue sans id')
        found.setdefault(resource_id, record)
    return found


def local_size_check(root, relative, remote_filesize):
    path = root / relative
    if not path.is_file():
        return {
            'status': 'local_absent', 'local': None, 'remote': remote_filesize,
            'note': LOCAL_SIZE_ABSENT,
        }
    # Follow symlinks: the working copies in this repo are links to the microdata.
    local = path.stat().st_size
    if remote_filesize is None:
        return {
            'status': 'api_absent', 'local': local, 'remote': None,
            'note': 'taille API absente : comparaison de taille impossible',
        }
    if local == remote_filesize:
        return {'status': 'identical', 'local': local, 'remote': remote_filesize, 'note': LOCAL_SIZE_SAME}
    return {'status': 'different', 'local': local, 'remote': remote_filesize, 'note': LOCAL_SIZE_DIFFERENT}


def attach_local_size(item, root, relative, remote_filesize):
    info = local_size_check(root, relative, remote_filesize)
    item['local_filesize'] = info
    if info['status'] == 'different' and 'local_filesize' not in item['changes']:
        item['changes'].append('local_filesize')


def apply_known_pins(item, entry, known_record, resource):
    """Optional size/date pin lives in the acknowledgement file, not data_sources.json."""
    if not known_record or resource is None:
        return
    for field in ('filesize', 'last_modified'):
        if field in entry or field not in known_record:
            continue
        remote = resource.get(field)
        status = 'unchanged' if known_record[field] == remote else 'changed'
        item[field] = {
            'pinned': known_record[field],
            'remote': remote,
            'status': status,
            'source': 'data_refresh_known_resources.json',
        }
        if status == 'changed' and field not in item['changes']:
            item['changes'].append(field)


def acknowledged_field(pinned_value, remote_value):
    status = 'unchanged' if pinned_value == remote_value else 'changed'
    return {'acknowledged': pinned_value, 'remote': remote_value, 'status': status}


def known_present_item(record, slug, resource):
    url = url_status(record.get('url'), resource.get('url'))
    filesize = acknowledged_field(record.get('filesize'), resource.get('filesize'))
    modified = acknowledged_field(record.get('last_modified'), resource.get('last_modified'))
    changes = []
    if url['status'] != 'unchanged':
        changes.append('url')
    if filesize['status'] == 'changed':
        changes.append('filesize')
    if modified['status'] == 'changed':
        changes.append('last_modified')
    return {
        'id': record['id'],
        'title': record.get('title') or resource.get('title'),
        'dataset': slug,
        'format': resource.get('format'),
        'acknowledgement': record.get('status'),
        'present': True,
        'changes': changes,
        'url': url,
        'filesize': filesize,
        'last_modified': modified,
    }


def known_absent_item(record):
    return {
        'id': record['id'],
        'title': record.get('title'),
        'dataset': record.get('dataset'),
        'format': record.get('format'),
        'acknowledgement': record.get('status'),
        'present': False,
        'changes': [],
        'url': url_status(record.get('url'), None),
        'filesize': {'acknowledged': record.get('filesize'), 'remote': None, 'status': 'absent'},
        'last_modified': {'acknowledged': record.get('last_modified'), 'remote': None, 'status': 'absent'},
    }


def build_report(manifest, payloads, known, root):
    found = index_resources(payloads)
    pinned_ids = {entry['resource_id'] for entry in manifest['required_files']}
    pinned = []
    for entry in manifest['required_files']:
        hit = found.get(entry['resource_id'])
        if hit is None:
            item = absent_item(entry)
            resource = None
        else:
            item = present_item(entry, hit[0], hit[1])
            resource = hit[1]
        attach_local_size(item, root, entry['path'], None if resource is None else resource.get('filesize'))
        apply_known_pins(item, entry, known.get(entry['resource_id']), resource)
        pinned.append(item)
    new_resources = []
    known_items = []
    seen = set()
    for payload in payloads:
        slug = payload.get('slug')
        for resource in payload['resources']:
            resource_id = resource.get('id')
            if not resource_id or resource_id in pinned_ids:
                continue
            seen.add(resource_id)
            if resource_id in known:
                known_items.append(known_present_item(known[resource_id], slug, resource))
                continue
            checksum = resource.get('checksum') if isinstance(resource.get('checksum'), dict) else None
            new_resources.append({
                'dataset': slug,
                'id': resource_id,
                'title': resource.get('title'),
                'url': resource.get('url'),
                'format': resource.get('format'),
                'filesize': resource.get('filesize'),
                'last_modified': resource.get('last_modified'),
                'checksum_type': None if checksum is None else checksum.get('type'),
                'checksum_value': None if checksum is None else checksum.get('value'),
            })
    for resource_id, record in known.items():
        if resource_id in pinned_ids or resource_id in seen:
            continue
        known_items.append(known_absent_item(record))
    new_resources.sort(key=lambda item: (item['dataset'] or '', item['id']))
    known_items.sort(key=lambda item: (item.get('dataset') or '', item['id']))
    review = (
        any(item['changes'] for item in pinned)
        or any(item['changes'] for item in known_items)
        or bool(new_resources)
    )
    return {
        'checked_at': datetime.now(timezone.utc).isoformat(),
        'status': 'review' if review else 'unchanged',
        'exit_code': EXIT_REVIEW if review else EXIT_OK,
        'writes_live_data': False,
        'datasets': [
            {'slug': payload.get('slug'), 'resource_count': len(payload['resources'])}
            for payload in payloads
        ],
        'pinned': pinned,
        'known_resources': known_items,
        'new_resources': new_resources,
        'error': None,
    }


def error_report(message):
    return {
        'checked_at': datetime.now(timezone.utc).isoformat(),
        'status': 'error',
        'exit_code': EXIT_API,
        'writes_live_data': False,
        'datasets': [],
        'pinned': [],
        'known_resources': [],
        'new_resources': [],
        'error': message,
    }


def file_kind(path, remote_format):
    suffix = path.suffix.lower()
    fmt = (remote_format or '').lower().lstrip('.')
    if suffix == '.csv' or fmt == 'csv':
        return 'csv'
    if suffix in {'.xlsx', '.xlsm'} or fmt in {'xlsx', 'xlsm'}:
        return 'xlsx'
    return None


def csv_header(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return next(csv.reader(handle, delimiter=';'))


def xlsx_header(path, sheet_name):
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=True)
    try:
        if sheet_name is None:
            if not book.sheetnames:
                raise ValueError('classeur sans feuille')
            sheet_name = book.sheetnames[0]
        elif sheet_name not in book.sheetnames:
            raise ValueError(f'feuille absente : {sheet_name}')
        rows = book[sheet_name].iter_rows(max_row=1, values_only=True)
        header = next(rows, ())
    finally:
        book.close()
    return sheet_name, header


def header_names(header):
    return [str(cell).strip() for cell in header if cell is not None and str(cell).strip()]


def column_gaps(names, expectation):
    have = set(names)
    missing = [column for column in expectation['columns'] if column not in have]
    missing_prefixes = [
        prefix for prefix in expectation.get('prefixes', ())
        if not any(name.startswith(prefix) for name in names)
    ]
    return missing, missing_prefixes


def check_expectation(path, expectation):
    kind = file_kind(path, expectation['kind'])
    if kind != expectation['kind']:
        return {
            'status': 'skipped',
            'sheet': expectation.get('sheet'),
            'missing_columns': [],
            'missing_prefixes': [],
            'note': expectation.get('note'),
        }
    try:
        if kind == 'csv':
            sheet, names = None, header_names(csv_header(path))
        else:
            sheet, names = xlsx_header(path, expectation.get('sheet'))
            names = header_names(names)
    except Exception as exc:
        return {
            'status': 'error',
            'sheet': expectation.get('sheet'),
            'missing_columns': [],
            'missing_prefixes': [],
            'note': f'{expectation.get("note")} {exc}',
        }
    if expectation.get('dictionary'):
        return {
            'status': 'ok',
            'sheet': sheet,
            'missing_columns': [],
            'missing_prefixes': [],
            'note': expectation['note'],
        }
    missing, missing_prefixes = column_gaps(names, expectation)
    return {
        'status': 'ok' if not missing and not missing_prefixes else 'incompatible',
        'sheet': sheet,
        'missing_columns': missing,
        'missing_prefixes': missing_prefixes,
        'note': expectation['note'],
    }


def schema_for_download(path, pinned_path, remote_format):
    """Light header check. A new file is not labelled as a known wave."""
    kind = file_kind(path, remote_format)
    if kind is None:
        return {'status': 'skipped', 'comparisons': [], 'note': 'Pas un CSV/XLSX : contrôle de colonnes non applicable.'}
    if pinned_path in EXPECTATIONS:
        result = check_expectation(path, EXPECTATIONS[pinned_path])
        result['expectation'] = pinned_path
        return {'status': result['status'], 'comparisons': [result], 'note': result.get('note')}
    comparisons = []
    for key, expectation in EXPECTATIONS.items():
        if expectation.get('dictionary') or expectation['kind'] != kind:
            continue
        result = check_expectation(path, expectation)
        result['expectation'] = key
        comparisons.append(result)
    if any(item['status'] == 'ok' for item in comparisons):
        status = 'ok'
        note = 'Des colonnes clés d’un chargeur actuel sont présentes. Ce n’est pas une promotion ni une étiquette de vague.'
    elif comparisons:
        status = 'incompatible'
        note = 'Aucune correspondance avec les variables clés des chargeurs actuels.'
    else:
        status = 'skipped'
        note = 'Pas de contrat de colonnes pour ce type de fichier.'
    return {'status': status, 'comparisons': comparisons, 'note': note}


def safe_filename(resource_id, url, remote_format):
    tail = str(url or 'resource').split('?', 1)[0].rstrip('/').rsplit('/', 1)[-1]
    safe = ''.join(ch if ch.isalnum() or ch in '.-_' else '_' for ch in tail)[:120] or 'resource'
    if remote_format and '.' not in safe:
        safe = f'{safe}.{str(remote_format).lower().lstrip(".")}'
    return f'{resource_id}__{safe}'


def download(url, dest):
    partial = dest.with_name(dest.name + '.part')
    request = Request(url, headers={'User-Agent': USER_AGENT})
    try:
        with urlopen(request, timeout=120) as response, partial.open('wb') as output:
            while block := response.read(256 * 1024):
                output.write(block)
        partial.replace(dest)
    except Exception:
        partial.unlink(missing_ok=True)
        raise


def live_paths(root, manifest):
    return [(root / entry['path']).resolve() for entry in manifest['required_files']]


def reject_stage_dir(stage_dir, root, manifest):
    stage = stage_dir.resolve()
    occupied = {path.parent for path in live_paths(root, manifest)}
    occupied.add(root.resolve())
    if stage in occupied or stage in set(live_paths(root, manifest)):
        return 'Refus : --stage pointe vers un dossier qui contient déjà un fichier épinglé. Choisir un autre dossier. Rien n’a été téléchargé.'
    return None


def resources_to_stage(report):
    selected = []
    for item in report['pinned']:
        if item['present'] and item['changes'] and item['url']['remote']:
            selected.append({
                'id': item['resource_id'],
                'url': item['url']['remote'],
                'format': item.get('format'),
                'pinned_path': item['path'],
                'reason': 'changed',
            })
    for item in report['new_resources']:
        if item.get('url'):
            selected.append({
                'id': item['id'],
                'url': item['url'],
                'format': item.get('format'),
                'pinned_path': None,
                'reason': 'new',
            })
    for item in report.get('known_resources') or []:
        if item['present'] and item['changes'] and item['url'].get('remote'):
            selected.append({
                'id': item['id'],
                'url': item['url']['remote'],
                'format': item.get('format'),
                'pinned_path': None,
                'reason': 'known_changed',
            })
    return selected


def stage_resources(stage_dir, report):
    stage_dir.mkdir(parents=True, exist_ok=True)
    staged = []
    for item in resources_to_stage(report):
        dest = (stage_dir / safe_filename(item['id'], item['url'], item['format'])).resolve()
        record = {'id': item['id'], 'reason': item['reason'], 'url': item['url'], 'path': str(dest)}
        if not dest.is_relative_to(stage_dir.resolve()):
            record['status'] = 'error'
            record['error'] = 'chemin de staging hors du dossier demandé'
            staged.append(record)
            continue
        try:
            download(item['url'], dest)
            record['sha256'] = digest(dest)
            record['schema'] = schema_for_download(dest, item['pinned_path'], item['format'])
            record['status'] = 'staged'
        except Exception as exc:
            record['status'] = 'error'
            record['error'] = str(exc)
        staged.append(record)
    staging = {'directory': str(stage_dir.resolve()), 'files': staged, 'promoted': False}
    (stage_dir / 'staging_report.json').write_text(
        json.dumps(staging, ensure_ascii=False, indent=2), encoding='utf-8')
    return staging


def format_checksum(info):
    if info['status'] == 'non_comparable':
        shown = info['remote_type'] or 'aucun'
        return f'checksum non comparable (API : {shown}, manifeste : sha256)'
    if info['status'] == 'unchanged':
        return 'checksum sha256 identique au manifeste'
    if info['status'] == 'changed':
        return 'checksum sha256 différent du manifeste'
    return 'checksum absent (ressource introuvable)'


def format_scalar(label, info):
    source = 'fichier de ressources connues' if info.get('source') else 'manifeste'
    if info['status'] == 'not_pinned':
        return f'{label} non épinglé (distant : {info["remote"]})'
    if info['status'] == 'unchanged':
        return f'{label} identique au {source} ({info["remote"]})'
    if info['status'] == 'changed':
        return f'{label} différent (épinglé : {info["pinned"]}, distant : {info["remote"]})'
    return f'{label} absent'


def format_human(report):
    lines = [
        'Contrôle data.gouv — lecture seule. Aucune promotion, manifeste non modifié.',
        f'État : {report["status"]}.',
    ]
    if report.get('error'):
        lines.append(f'Erreur réseau ou API : {report["error"]}')
        lines.append('Code de sortie 2. Aucun fichier local modifié.')
        return '\n'.join(lines)
    for dataset in report['datasets']:
        lines.append(f'Jeu {dataset["slug"]} : {dataset["resource_count"]} ressources.')
    lines.append('Ressources épinglées :')
    for item in report['pinned']:
        mark = 'À REVOIR' if item['changes'] else 'inchangée'
        lines.append(f'- {mark} — {item["path"]} ({item["resource_id"]})')
        if not item['present']:
            lines.append('  absente des deux jeux surveillés')
            continue
        url_info = item['url']
        lines.append('  URL identique' if url_info['status'] == 'unchanged' else '  URL différente')
        if url_info['status'] == 'changed':
            lines.append(f'  épinglée : {url_info["pinned"]}')
            lines.append(f'  distante : {url_info["remote"]}')
        lines.append(f'  {format_checksum(item["checksum"])}')
        lines.append(f'  {format_scalar("last_modified", item["last_modified"])}')
        lines.append(f'  {format_scalar("filesize", item["filesize"])}')
        if item.get('local_filesize'):
            lines.append(f'  {item["local_filesize"]["note"]}')
    lines.append(f'Ressources connues (hors tableau de bord) : {len(report.get("known_resources") or [])}.')
    for item in report.get('known_resources') or []:
        if not item['present']:
            mark = 'absente'
        elif item['changes']:
            mark = 'À REVOIR'
        else:
            mark = 'connue'
        lines.append(f'- {mark} — {item.get("title")} ({item["id"]})')
        if item.get('acknowledgement'):
            lines.append(f'  {item["acknowledgement"]}')
        if not item['present']:
            lines.append('  absente des deux jeux surveillés')
            continue
        lines.append('  URL identique' if item['url']['status'] == 'unchanged' else '  URL différente de l’acquittement')
        if item['filesize']['status'] == 'changed' or item['last_modified']['status'] == 'changed':
            lines.append(f'  filesize acquitté {item["filesize"]["acknowledged"]} / distant {item["filesize"]["remote"]}')
            lines.append(f'  last_modified acquitté {item["last_modified"]["acknowledged"]} / distant {item["last_modified"]["remote"]}')
    lines.append(f'Nouvelles ressources (absentes du manifeste et du fichier de ressources connues) : {len(report["new_resources"])}.')
    for item in report['new_resources']:
        lines.append(f'- [{item.get("format")}] {item.get("title")}')
        lines.append(f'  id={item["id"]} jeu={item["dataset"]} taille={item.get("filesize")} modifié={item.get("last_modified")}')
        lines.append(f'  {item.get("url")}')
        lines.append('  candidat seulement : ne pas lui donner l’étiquette d’une vague déjà chargée')
    staging = report.get('staging')
    if staging:
        lines.append(f'Zone de staging : {staging["directory"]}')
        if not staging['files']:
            lines.append('Rien à télécharger (aucune ressource nouvelle ou modifiée avec une URL).')
        for item in staging['files']:
            if item['status'] != 'staged':
                lines.append(f'- échec {item["id"]} : {item.get("error")}')
                continue
            schema = item.get('schema') or {}
            lines.append(f'- staged {item["id"]} sha256={item["sha256"]} schéma={schema.get("status")}')
            for comparison in schema.get('comparisons') or []:
                missing = comparison.get('missing_columns') or []
                prefixes = comparison.get('missing_prefixes') or []
                if missing or prefixes:
                    lines.append(f'  {comparison.get("expectation")} : colonnes {missing or "—"} ; préfixes {prefixes or "—"}')
        lines.append('Rapport : staging_report.json dans la zone de staging. Aucune promotion.')
    code = report['exit_code']
    if code == EXIT_REVIEW:
        lines.append('Code de sortie 10 : revue humaine requise. Mettre à jour le manifeste ou le fichier de ressources connues seulement par pull request.')
    else:
        lines.append('Code de sortie 0 : rien de nouveau par rapport au manifeste.')
    return '\n'.join(lines)


def emit(report, as_json):
    if as_json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(format_human(report))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='Machine-readable report on stdout')
    parser.add_argument('--stage', type=Path, help='Download changed/new resources here. Never a live data directory.')
    parser.add_argument('--manifest', type=Path, default=ROOT / 'data_sources.json')
    parser.add_argument('--root', type=Path, default=ROOT, help='Repository root used to protect live files')
    parser.add_argument(
        '--known', type=Path, default=DEFAULT_KNOWN,
        help='Acknowledgement file for resources that are not dashboard inputs. '
             'Adding an id is a human review done by pull request. '
             'It does not promote the file and it does not edit data_sources.json.',
    )
    args = parser.parse_args(argv)
    try:
        manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError) as exc:
        emit(error_report(f'Manifeste illisible : {exc}'), args.json)
        return EXIT_API
    if not isinstance(manifest.get('required_files'), list):
        emit(error_report('Manifeste sans required_files'), args.json)
        return EXIT_API
    try:
        known = load_known(args.known)
    except ValueError as exc:
        emit(error_report(str(exc)), args.json)
        return EXIT_API
    if args.stage is not None:
        refusal = reject_stage_dir(args.stage, args.root, manifest)
        if refusal:
            emit(error_report(refusal), args.json)
            return EXIT_API
    try:
        payloads = [fetch_json(dataset_url(slug)) for slug in DATASETS]
    except ApiError as exc:
        emit(error_report(str(exc)), args.json)
        return EXIT_API
    try:
        report = build_report(manifest, payloads, known, args.root)
    except (KeyError, TypeError) as exc:
        emit(error_report(f'Manifeste incomplet : {exc}'), args.json)
        return EXIT_API
    if args.stage is not None:
        report['staging'] = stage_resources(args.stage, report)
    emit(report, args.json)
    return report['exit_code']


if __name__ == '__main__':
    sys.exit(main())
