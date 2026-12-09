"""Meaningful calculation and application checks; no browser automation."""
import json
from hover_checks import check_hovers
from base_checks import check_base_notes
import tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
import data


def check_channel_bases(app, frames, filtered):
    current = filtered['2025']
    def spec(year, n, condition='sans condition supplémentaire', missing=None):
        return (len(frames[year]), len(filtered[year]), n,
                'POIDS03' if year == '2023' else 'POIDS', condition, missing)
    check_base_notes(app, [
        spec('2025', int(current.channel_1.notna().sum())),
        spec('2025', int(current.preferred.notna().sum()),
             'Personnes s’informant régulièrement dans le filtre ; réponses valides',
             int(current.preferred.isna().sum())),
        spec('2025', int(current.platform_1.notna().sum())),
        spec('2025', int((current.channel_2.notna() & current.channel_7.notna()).sum())),
        *[spec(y, int(filtered[y].channel_1.notna().sum())) for y in ['2023', '2025']],
    ])


def check_format_bases(app, frames, filtered, compare=False):
    old, recent = filtered['2023'], filtered['2025']
    def spec(year, n, condition='sans condition supplémentaire'):
        return (len(frames[year]), len(filtered[year]), n,
                'POIDS03' if year == '2023' else 'POIDS', condition, None)
    preferred = int(old.format_1.notna().sum())
    if compare:
        preferred = {age: len(group) for age, group in old.groupby('age', sort=True)}
        if not preferred:
            preferred = {'Aucun groupe': 0}
    routing = 'Personnes du filtre privilégiant ce format ; réponses valides'
    youtube = 'Répondants du filtre à la question sur l’information via YouTube'
    labels = {1: 'Audio / son', 2: 'Écrit', 3: 'Vidéo'}
    check_base_notes(app, [
        spec('2023', preferred),
        spec('2023', {label: int(old[f'length_{i}'].notna().sum()) for i, label in labels.items()}, routing),
        spec('2023', {labels[i]: int(old[f'live_{i}'].notna().sum()) for i in [1, 3]}, routing),
        spec('2025', int(recent.youtube_discovery.notna().sum()), youtube),
        spec('2025', {'YouTube': int(recent.youtube_length.notna().sum())}, youtube),
    ])


def main():
    snapshot = data.load_snapshot()
    frames = {y: pd.DataFrame(v) for y, v in snapshot['waves'].items()}
    assert len(frames['2023']) == 3346 and len(frames['2025']) == 3377
    assert frames['2023'].channel_7.isna().sum() == 133
    assert data.HISTORY_CHANNELS == data.CHANNELS[:3]
    for i in [1, 2, 3]:
        assert frames['2023'][f'channel_{i}'].notna().all()
    # Independent published reference: ARCOM 2026 report PDF page 45.
    published = [45, 63, 35, 17, 44, 37, 44, 25, 12]
    rates = data.channel_table(frames['2025']).percent.tolist()
    assert [round(v) for v in rates] == published, rates
    # Independently decode daily use from raw detailed-code membership.
    raw = pd.read_csv(data.FILES['2025'], sep=';', encoding='utf-8-sig', low_memory=False)
    w = np.array([float(str(v).replace(',', '.')) for v in raw.POIDS])
    for i in range(1, 10):
        cols = [c for c in raw if c.startswith(f'NEWS1_R5_{i}_')]
        direct = raw[cols].apply(pd.to_numeric, errors='coerce').isin([5, 6]).any(axis=1)
        independent = 100 * np.sum(w[direct]) / np.sum(w)
        assert abs(independent - rates[i-1]) < 1e-7
    old_raw = pd.read_excel(data.FILES['2023'])
    old = frames['2023']
    ow = np.array([float(str(v).replace(',', '.')) for v in old_raw.POIDS03])
    for i in range(1, 5):
        chosen = old_raw[[f'FORMAT_R_{j}' for j in range(1, 5)]].eq(i).any(axis=1)
        result = data.estimate(old, f'format_{i}', [1])
        assert abs(result['percent'] - 100 * ow[chosen].sum()/ow.sum()) < 1e-7
    for i in [1, 2, 3]:
        assert old[f'length_{i}'].notna().eq(old[f'format_{i}'].eq(1)).all()
        total = sum(data.estimate(old, f'length_{i}', [c])['percent'] for c in [1, 2, 3])
        assert abs(total - 100) < 1e-8
    for i in [1, 3]:
        assert old[f'live_{i}'].notna().eq(old[f'format_{i}'].eq(1)).all()
    recent = frames['2025']
    assert recent.youtube_length.notna().sum() == 2107
    assert recent.youtube_discovery.notna().sum() == 2107
    yt_valid = raw.YT4_R.notna()
    yt_short = pd.to_numeric(raw.YT4_R, errors='coerce').eq(3)
    independent = 100*w[yt_short].sum()/w[yt_valid].sum()
    assert abs(data.estimate(recent, 'youtube_length', [3])['percent']-independent) < 1e-7
    for y, f in frames.items():
        daily, weekly = data.channel_table(f), data.channel_table(f, True)
        assert (weekly.percent >= daily.percent).all()
        for age in data.AGES:
            sub = data.filter_rows(f, age=age)
            result = data.estimate(sub, 'channel_7', [1, 2])
            valid = sub.channel_7.notna()
            expected = np.average(sub.loc[valid, 'channel_7'].isin([1, 2]),
                                  weights=sub.loc[valid, 'weight']) * 100
            assert abs(result['percent'] - expected) < 1e-8
        assert sum(len(data.filter_rows(f, age=a)) for a in data.AGES) == len(f)
    small = frames['2025'].iloc[:12]
    assert data.estimate(small, 'channel_7', [1, 2])['percent'] is None
    assert data.estimate(small.iloc[:0], 'channel_7', [1, 2])['percent'] is None
    # Failure during rebuild must preserve an existing snapshot byte for byte.
    with tempfile.TemporaryDirectory() as td:
        cache = Path(td) / 'snapshot.json'
        cache.write_text('previous-valid-snapshot', encoding='utf-8')
        with patch.object(data, 'prepare_wave', side_effect=ValueError('invalid schema')):
            try:
                data.rebuild(cache)
            except ValueError:
                pass
            else:
                raise AssertionError('Invalid input was accepted')
        assert cache.read_text(encoding='utf-8') == 'previous-valid-snapshot'
    # Native Streamlit testing: execute real app and rerun its widgets.
    app = AppTest.from_file(str(data.HERE / 'app.py'), default_timeout=30).run()
    assert not app.exception, str(app.exception)
    assert any('133 personnes' in x.value for x in app.caption)
    assert app.metric[0].value == '3 377'
    check_channel_bases(app, frames, frames)
    check_hovers(app)
    app.selectbox(key='age').select('15–24 ans').run()
    assert not app.exception
    check_hovers(app)
    next(r for r in app.radio if r.label == 'Fréquence d’usage').set_value('Au moins hebdomadaire').run()
    check_hovers(app)
    assert app.metric[0].value == str(len(data.filter_rows(frames['2025'], age='15–24 ans')))
    check_hovers(app)
    app.selectbox(key='gender').select('Non binaire').run()
    check_hovers(app)
    assert not app.exception
    check_hovers(app)
    assert any('Base 2025 insuffisante' in x.value for x in app.warning)
    restrictive = {y: data.filter_rows(f, age='15–24 ans', gender='Non binaire') for y, f in frames.items()}
    check_channel_bases(app, frames, restrictive)
    app.button[0].click().run()  # reset
    assert app.metric[0].value == '3 377'
    app.radio[0].set_value('2 · Formats').run()
    assert not app.exception, str(app.exception)
    assert app.metric[0].value == '3 346'
    assert not any('fin 2023' in getattr(x, 'value', '') for x in app.info)
    assert any('fin 2023' in x.value and 'juin–juillet 2025' in x.value for x in app.caption)
    check_format_bases(app, frames, frames)
    check_hovers(app)
    app.toggle(key='format_age_comparison').set_value(True).run()
    check_format_bases(app, frames, frames, compare=True)
    check_hovers(app)
    assert not app.exception
    check_hovers(app)
    app.selectbox(key='age').select('15–24 ans').run()
    assert not app.exception
    check_hovers(app)
    app.selectbox(key='gender').select('Non binaire').run()
    check_hovers(app)
    assert not app.exception
    check_format_bases(app, frames, restrictive, compare=True)
    app.toggle(key='format_age_comparison').set_value(False).run()
    check_format_bases(app, frames, restrictive)
    app.button[0].click().run()
    assert app.metric[0].value == '3 346'
    app.radio[0].set_value('1 · Canaux et plateformes').run()
    assert not app.exception and app.metric[0].value == '3 377'
    app.radio[0].set_value('3 · Jugements').run()
    assert not app.exception, str(app.exception)
    assert app.metric[0].value == '2 001'
    app.radio[0].set_value('4 · Vérification et partage').run()
    assert not app.exception, str(app.exception)
    assert app.metric[1].value == '25.0 %'
    assert any('Public filtré : N=2001' in x.value for x in app.caption)
    report = {'status': 'passed', 'rows': {y: len(f) for y, f in frames.items()},
              'published_daily_benchmarks': 9,
              'checks': ['Independent weighted raw-code reconciliation (9 channels)',
                         'Weekly >= daily, age partitions and filtered denominator checks',
                         'Empty and small bases suppressed',
                         'Rendered total, filtered, valid, conditional and historical bases match counts under default and restrictive filters',
                         'Failed refresh preserves last valid snapshot',
                         'Format choices independently weighted from raw multiple-response columns',
                         'Length and live/replay routing matches format selection exactly',
                         'YouTube bases (2107) and raw weighted short-duration reconciliation',
                         'AppTest all four panels, age filter, small group, reset, age comparison toggle and navigation'],
              'browser_qa': 'Not completed: Computer Use could not establish browser URL on Windows.'}
    (data.HERE / 'test_results.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
