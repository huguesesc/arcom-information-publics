"""Offline checks for the data.gouv refresh report. No network."""
import hashlib
import json
import sys
from io import StringIO
from pathlib import Path
from contextlib import redirect_stdout
from unittest.mock import patch
from urllib.error import URLError

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_data_updates as check

REPO = Path(__file__).resolve().parents[1]
SHA = {
    '2024': 'aa' * 32,
    '2026': 'bb' * 32,
    'study': 'cc' * 32,
    'dict': 'dd' * 32,
}


def manifest_files():
    return [
        {'path': 'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx',
         'resource_id': 'id-2024', 'url': 'https://example.test/2024.xlsx', 'sha256': SHA['2024']},
        {'path': '2026-les-francais-et-linformation-2eme-edition-arcom-base-anonymisee-complete.csv',
         'resource_id': 'id-2026', 'url': 'https://example.test/2026.csv', 'sha256': SHA['2026']},
        {'path': 'analysis_misinformation/sources/arcom_misinformation_2026_individual_data.xlsx',
         'resource_id': 'id-study', 'url': 'https://example.test/study.xlsx', 'sha256': SHA['study']},
        {'path': 'analysis_misinformation/documentation/arcom_misinformation_2026_individual_dictionary.xlsx',
         'resource_id': 'id-dict', 'url': 'https://example.test/dict.xlsx', 'sha256': SHA['dict']},
    ]


def resource(resource_id, url, sha, checksum='match', fmt='csv', filesize=10):
    if checksum == 'match':
        remote = {'type': 'sha256', 'value': sha}
    elif checksum == 'sha1':
        remote = {'type': 'sha1', 'value': '0123456789abcdef'}
    elif checksum == 'none':
        remote = None
    elif checksum == 'changed':
        remote = {'type': 'sha256', 'value': 'ff' * 32}
    else:
        remote = checksum
    return {
        'id': resource_id, 'url': url, 'checksum': remote, 'filesize': filesize,
        'last_modified': '2026-01-01T00:00:00+00:00', 'title': resource_id, 'format': fmt,
    }


def payloads_from(resources_by_slug):
    payloads = []
    for slug in check.DATASETS:
        payloads.append({'slug': slug, 'resources': resources_by_slug.get(slug, [])})
    return payloads


def base_resources(**overrides):
    files = {entry['resource_id']: entry for entry in manifest_files()}
    specs = {
        'id-2024': ('les-francais-et-linformation-barometre', 'xlsx', SHA['2024']),
        'id-2026': ('les-francais-et-linformation-barometre', 'csv', SHA['2026']),
        'id-study': ('les-francais-et-les-fausses-informations', 'xlsx', SHA['study']),
        'id-dict': ('les-francais-et-les-fausses-informations', 'xlsx', SHA['dict']),
    }
    grouped = {slug: [] for slug in check.DATASETS}
    for resource_id, (slug, fmt, sha) in specs.items():
        if resource_id in overrides and overrides[resource_id] is None:
            continue
        extra = overrides.get(resource_id, {})
        item = resource(resource_id, files[resource_id]['url'], sha, fmt=fmt)
        item.update(extra)
        grouped[slug].append(item)
    return grouped


class FakeResponse:
    def __init__(self, data):
        self._data = data
        self._pos = 0

    def read(self, size=-1):
        if size is None or size < 0:
            size = len(self._data) - self._pos
        chunk = self._data[self._pos:self._pos + size]
        self._pos += len(chunk)
        return chunk

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def run(argv, routes):
    calls = []

    def fake_urlopen(request, timeout=60):
        url = request.full_url
        calls.append(url)
        if url not in routes:
            raise AssertionError(f'unexpected URL {url}')
        payload = routes[url]
        if isinstance(payload, Exception):
            raise payload
        data = payload if isinstance(payload, bytes) else json.dumps(payload).encode()
        return FakeResponse(data)

    buffer = StringIO()
    with patch('check_data_updates.urlopen', fake_urlopen), redirect_stdout(buffer):
        code = check.main(argv)
    text = buffer.getvalue()
    return code, json.loads(text), calls


def write_manifest(directory, files=None):
    path = directory / 'data_sources.json'
    path.write_text(json.dumps({'required_files': files if files is not None else manifest_files()}), encoding='utf-8')
    return path


def write_known(directory, resources, name='known.json'):
    path = directory / name
    path.write_text(json.dumps({'resources': resources}), encoding='utf-8')
    return path


def routes_for(grouped, **extra):
    routes = {check.dataset_url(slug): {'slug': slug, 'resources': items} for slug, items in grouped.items()}
    routes.update(extra)
    return routes


def satisfying_columns(expectation):
    columns = list(expectation['columns'])
    columns.extend(prefix + '1' for prefix in expectation.get('prefixes', ()))
    return columns


def main():
    import tempfile
    from openpyxl import Workbook

    real_manifest = (REPO / 'data_sources.json').read_bytes()
    real_known = (REPO / 'scripts' / 'data_refresh_known_resources.json').read_bytes()
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary)
        manifest = write_manifest(root)
        empty_known = write_known(root, [])
        common = ['--json', '--manifest', str(manifest), '--root', str(root), '--known', str(empty_known)]

        code, report, calls = run(common, routes_for(base_resources()))
        assert code == 0 and report['exit_code'] == 0 and report['status'] == 'unchanged', report
        assert report['new_resources'] == []
        assert all(item['changes'] == [] and item['present'] for item in report['pinned'])
        assert all(item['checksum']['status'] == 'unchanged' for item in report['pinned'])
        assert all(item['filesize']['status'] == 'not_pinned' for item in report['pinned'])
        assert all(item['local_filesize']['note'] == 'fichier local absent : comparaison de taille impossible' for item in report['pinned'])
        assert all('local_filesize' not in item['changes'] for item in report['pinned'])
        assert calls == [check.dataset_url(slug) for slug in check.DATASETS]

        sha1 = base_resources(**{
            'id-2024': {'checksum': {'type': 'sha1', 'value': 'abc'}},
            'id-2026': {'checksum': None},
            'id-study': {'checksum': {'type': 'sha1', 'value': 'def'}},
            'id-dict': {'checksum': None},
        })
        code, report, _ = run(common, routes_for(sha1))
        assert code == 0, report
        assert all(item['checksum']['status'] == 'non_comparable' for item in report['pinned'])
        plain = StringIO()
        with patch('check_data_updates.urlopen', side_effect=lambda request, timeout=60: FakeResponse(
                json.dumps(routes_for(sha1)[request.full_url]).encode())), redirect_stdout(plain):
            assert check.main(['--manifest', str(manifest), '--root', str(root), '--known', str(empty_known)]) == 0
        assert 'checksum non comparable' in plain.getvalue()
        assert 'fichier local absent : comparaison de taille impossible' in plain.getvalue()

        changed = base_resources(**{'id-2026': {'checksum': {'type': 'sha256', 'value': 'ff' * 32}}})
        code, report, _ = run(common, routes_for(changed))
        assert code == 10 and report['status'] == 'review'
        flagged = [item for item in report['pinned'] if item['changes']]
        assert flagged == [item for item in report['pinned'] if item['resource_id'] == 'id-2026']
        assert flagged[0]['changes'] == ['checksum']
        assert flagged[0]['checksum']['status'] == 'changed'
        moved = base_resources(**{'id-2024': {'url': 'https://example.test/moved.xlsx'}})
        code, report, _ = run(common, routes_for(moved))
        assert code == 10 and report['pinned'][0]['url']['status'] == 'changed'
        assert report['pinned'][0]['changes'] == ['url']
        staged_urls = [item['url'] for item in check.resources_to_stage(report)]
        assert staged_urls == ['https://example.test/moved.xlsx']

        files = manifest_files()
        files[0] = {**files[0], 'filesize': 10, 'last_modified': '2026-01-01T00:00:00+00:00'}
        (root / 'sized').mkdir()
        sized = write_manifest(root / 'sized', files)
        code, report, _ = run(
            ['--json', '--manifest', str(sized), '--root', str(root), '--known', str(empty_known)],
            routes_for(base_resources(**{'id-2024': {'filesize': 99, 'last_modified': '2026-02-02T00:00:00+00:00'}})),
        )
        assert code == 10
        first = report['pinned'][0]
        assert first['changes'] == ['last_modified', 'filesize']

        removed = base_resources(**{'id-study': None})
        code, report, calls = run(common, routes_for(removed))
        assert code == 10
        missing = next(item for item in report['pinned'] if item['resource_id'] == 'id-study')
        assert missing['present'] is False and missing['changes'] == ['absent']
        assert all(not url.startswith('https://example.test/') for url in calls)

        extra = resource('id-new', 'https://example.test/new.csv', SHA['2026'], checksum='none', fmt='csv')
        extra['title'] = 'Candidat vague'
        grouped = base_resources()
        grouped['les-francais-et-linformation-barometre'].append(extra)
        code, report, _ = run(common, routes_for(grouped))
        assert code == 10
        assert [item['id'] for item in report['new_resources']] == ['id-new']
        assert report['writes_live_data'] is False

        code, report, calls = run(common, {
            check.dataset_url(check.DATASETS[0]): URLError('down'),
        })
        assert code == 2 and report['status'] == 'error' and report['exit_code'] == 2
        assert report['pinned'] == [] and report['new_resources'] == []
        assert calls == [check.dataset_url(check.DATASETS[0])]

        stage = root / 'stage'
        body = 'titre\n1\n'.encode()
        code, report, calls = run(
            common + ['--stage', str(stage)],
            routes_for(grouped, **{'https://example.test/new.csv': body}),
        )
        assert code == 10
        assert calls.count('https://example.test/new.csv') == 1
        assert not any(url in calls for url in ('https://example.test/2024.xlsx', 'https://example.test/2026.csv'))
        staged = report['staging']['files']
        assert len(staged) == 1 and staged[0]['status'] == 'staged'
        assert staged[0]['sha256'] == hashlib.sha256(body).hexdigest()
        assert staged[0]['schema']['status'] == 'incompatible'
        assert 'POIDS' in staged[0]['schema']['comparisons'][0]['missing_columns']
        assert (stage / 'staging_report.json').is_file()
        assert report['staging']['promoted'] is False
        assert not (root / 'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx').exists()

        code, report, calls = run(common + ['--stage', str(root)], routes_for(base_resources()))
        assert code == 2 and report['status'] == 'error'
        assert calls == []

        csv_path = root / 'good.csv'
        expectation = check.EXPECTATIONS[files[1]['path']]
        csv_path.write_text(';'.join(satisfying_columns(expectation)) + '\n', encoding='utf-8')
        checked = check.check_expectation(csv_path, expectation)
        assert checked['status'] == 'ok', checked
        book = Workbook()
        sheet = book.active
        sheet.title = 'RECORDS'
        study = check.EXPECTATIONS[files[2]['path']]
        sheet.append(list(study['columns']))
        study_path = root / 'study.xlsx'
        book.save(study_path)
        book.close()
        assert check.check_expectation(study_path, study)['status'] == 'ok'
        empty = Workbook()
        empty.active.title = 'Autre'
        dict_path = root / 'dict.xlsx'
        empty.save(dict_path)
        empty.close()
        dictionary = check.EXPECTATIONS[files[3]['path']]
        assert check.check_expectation(dict_path, dictionary)['status'] == 'ok'
        assert 'CRED_1' in study['columns'] and 'POIDS03' in check.BAROMETER_2024_COLUMNS

        acknowledged_status = 'connu, non utilisé par le tableau de bord (à confirmer par l\'équipe)'
        published = json.loads(real_known)['resources']
        assert len(published) == 9
        assert {item['status'] for item in published} == {acknowledged_status}
        assert all(item['dataset'] in check.DATASETS for item in published)
        grouped = base_resources()
        for item in published:
            grouped[item['dataset']].append({
                'id': item['id'], 'url': item['url'], 'filesize': item['filesize'],
                'last_modified': item['last_modified'], 'title': item['title'],
                'format': item['format'], 'checksum': None,
            })
        code, report, _ = run(
            ['--json', '--manifest', str(manifest), '--root', str(root)],
            routes_for(grouped),
        )
        assert code == 0 and report['new_resources'] == [], report['new_resources']
        assert len(report['known_resources']) == 9
        assert all(item['changes'] == [] and item['present'] for item in report['known_resources'])

        drifted = json.loads(json.dumps(grouped))
        drifted['les-francais-et-linformation-barometre'][-1]['filesize'] += 1
        code, report, _ = run(
            ['--json', '--manifest', str(manifest), '--root', str(root)],
            routes_for(drifted),
        )
        assert code == 10
        flagged = [item for item in report['known_resources'] if item['changes']]
        assert len(flagged) == 1 and flagged[0]['changes'] == ['filesize']
        assert [item['url'] for item in check.resources_to_stage(report)] == [flagged[0]['url']['remote']]

        renamed = json.loads(json.dumps(grouped))
        renamed['les-francais-et-les-fausses-informations'][-1]['url'] = 'https://example.test/moved.pdf'
        code, report, _ = run(
            ['--json', '--manifest', str(manifest), '--root', str(root)],
            routes_for(renamed),
        )
        assert code == 10
        assert [item['changes'] for item in report['known_resources'] if item['changes']] == [['url']]

        retimed = json.loads(json.dumps(grouped))
        retimed['les-francais-et-linformation-barometre'][-1]['last_modified'] = '2026-12-01T00:00:00+00:00'
        code, report, _ = run(
            ['--json', '--manifest', str(manifest), '--root', str(root)],
            routes_for(retimed),
        )
        assert code == 10
        assert [item['changes'] for item in report['known_resources'] if item['changes']] == [['last_modified']]

        fresh = resource('id-brand-new', 'https://example.test/brand-new.csv', SHA['2026'], checksum='none', fmt='csv')
        with_new = json.loads(json.dumps(grouped))
        with_new['les-francais-et-linformation-barometre'].append(fresh)
        code, report, _ = run(
            ['--json', '--manifest', str(manifest), '--root', str(root)],
            routes_for(with_new),
        )
        assert code == 10 and [item['id'] for item in report['new_resources']] == ['id-brand-new']

        code, report, _ = run(common, routes_for(grouped))
        assert code == 10 and len(report['new_resources']) == 9

        local = root / 'les-francais-et-l-information-arcom-2024-base-anonymisee.xlsx'
        target = root / 'real-2024.xlsx'
        target.write_bytes(b'x' * 10)
        local.symlink_to(target)
        code, report, _ = run(common, routes_for(base_resources()))
        assert code == 0
        assert report['pinned'][0]['local_filesize']['note'] == 'taille locale identique'
        assert report['pinned'][0]['local_filesize']['local'] == 10
        target.write_bytes(b'x' * 11)
        code, report, _ = run(common, routes_for(base_resources()))
        assert code == 10
        assert report['pinned'][0]['local_filesize']['note'] == 'taille locale différente'
        assert 'local_filesize' in report['pinned'][0]['changes']
        local.unlink()

        pin = {
            'id': 'id-2024',
            'title': 'repère de taille',
            'dataset': 'les-francais-et-linformation-barometre',
            'url': 'https://example.test/2024.xlsx',
            'filesize': 10,
            'last_modified': '2026-01-01T00:00:00+00:00',
            'status': 'repère optionnel, pas une donnée du tableau de bord',
        }
        pinned_known = write_known(root, [pin], name='pinned-size.json')
        argv = ['--json', '--manifest', str(manifest), '--root', str(root), '--known', str(pinned_known)]
        code, report, _ = run(argv, routes_for(base_resources()))
        assert code == 0
        assert report['pinned'][0]['filesize']['status'] == 'unchanged'
        assert report['pinned'][0]['filesize']['source'] == 'data_refresh_known_resources.json'
        assert report['pinned'][0]['local_filesize']['note'] == 'fichier local absent : comparaison de taille impossible'
        bigger = base_resources(**{'id-2024': {'filesize': 99}})
        code, report, _ = run(argv, routes_for(bigger))
        assert code == 10 and 'filesize' in report['pinned'][0]['changes']

    assert (REPO / 'data_sources.json').read_bytes() == real_manifest
    assert (REPO / 'scripts' / 'data_refresh_known_resources.json').read_bytes() == real_known
    print('OK check_data_updates: unchanged, acknowledgement, local size, checksum, removed, new, API error, stage')


if __name__ == '__main__':
    main()
