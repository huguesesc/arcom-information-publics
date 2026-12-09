"""Factual sentences: ties, masks, small bases, paired acceptance, comparisons."""
import json
import re
import pandas as pd
from streamlit.testing.v1 import AppTest
import data
import judgments_data as jd
from formats import preference_table
from narrative import (
    COMPARISON_WORDING, MARKER, MIN_BASE, MODE_COMPARE, MODE_FACTUAL, MODE_NONE, MODES,
    PROTOTYPE_LABEL, audience_phrase, channel_subject, displayed_percent, explanatory_text,
    format_percent, format_subject,
)


def frame(rows):
    return pd.DataFrame(rows)


def no_digits(text):
    assert not any(character.isdigit() for character in text), text


def percent_tokens(text):
    return re.findall(r'\d+\.\d %', text)


def displayed_rates(table):
    rates = set()
    for row in table.itertuples(index=False):
        if pd.isna(row.percent):
            continue
        n = getattr(row, 'n', None)
        if n is not None and not pd.isna(n) and int(n) < MIN_BASE:
            continue
        rates.add(format_percent(displayed_percent(row.percent)))
    return rates


def assert_rates_come_from(text, *tables):
    allowed = set()
    for table in tables:
        allowed |= displayed_rates(table)
    for token in percent_tokens(text):
        assert token in allowed, (token, text)


def assert_pair(text):
    """A paired sentence never quotes one acceptance side alone."""
    mentions = ('fausses' in text) or ('vraies' in text)
    quoted = percent_tokens(text)
    if mentions or quoted:
        assert 'fausses' in text and 'vraies' in text, text
    if quoted:
        assert len(quoted) >= 2, text


def finish_ok(text):
    assert text.endswith(MARKER), text
    assert text.count(MARKER) == 1


def main():
    audience = audience_phrase(age='25–34 ans')
    assert audience == 'les 25–34 ans'
    assert audience_phrase() == 'l’ensemble des répondants'
    assert 'femmes' in audience_phrase(gender='Femme', education='Bac')
    subject = channel_subject(False)
    assert explanatory_text(frame([]), mode=MODE_NONE, audience=audience) == ''

    tied = frame([
        dict(channel='Alpha', percent=40.02, n=412),
        dict(channel='Beta', percent=40.04, n=412),
        dict(channel='Gamma', percent=10.0, n=412),
    ])
    tie_text = explanatory_text(tied, mode=MODE_FACTUAL, audience=audience, subject=subject)
    finish_ok(tie_text)
    assert 'sont Alpha et Beta (40.0 %)' in tie_text, tie_text
    assert 'devant Gamma (10.0 %)' in tie_text
    assert '(n = 412)' in tie_text
    assert '40.02' not in tie_text and '40.04' not in tie_text

    # Raw gap is 0.04 point, but the chart shows 40.0 and 40.1: not a tie.
    split = frame([
        dict(channel='Alpha', percent=40.02, n=200),
        dict(channel='Beta', percent=40.06, n=200),
    ])
    split_text = explanatory_text(split, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert 'est Beta (40.1 %)' in split_text, split_text
    assert 'devant Alpha (40.0 %)' in split_text
    assert 'sont Alpha et Beta' not in split_text
    assert abs(displayed_percent(40.02) - displayed_percent(40.06)) > 0.05

    three = frame([
        dict(label='A', percent=10.14, n=80),
        dict(label='B', percent=10.141, n=80),
        dict(label='C', percent=10.149, n=80),
    ])
    three_text = explanatory_text(three, mode=MODE_FACTUAL, audience=audience)
    assert 'sont A, B et C (10.1 %)' in three_text, three_text
    assert 'devant' not in three_text

    masked = frame([
        dict(channel='Télévision', percent=63.2, n=400),
        dict(channel='Radio', percent=40.0, n=400),
        dict(channel='SecretMasqueXYZ', percent=float('nan'), n=12),
    ])
    masked_text = explanatory_text(masked, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert 'SecretMasqueXYZ' not in masked_text
    assert '1 catégorie masquée (n < 50)' in masked_text, masked_text
    assert '63.2 %' in masked_text and '40.0 %' in masked_text
    # A rate kept in the table with n < 50 is still not quoted.
    hidden_rate = frame([
        dict(channel='Télévision', percent=63.2, n=400),
        dict(channel='SecretMasqueXYZ', percent=80.0, n=12),
    ])
    hidden_text = explanatory_text(hidden_rate, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert '80.0' not in hidden_text and 'SecretMasqueXYZ' not in hidden_text
    assert '1 catégorie masquée (n < 50)' in hidden_text

    small = frame([
        dict(channel='Télévision', percent=80.0, n=12),
        dict(channel='Radio', percent=None, n=12),
    ])
    small_text = explanatory_text(small, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert 'Base insuffisante' in small_text
    no_digits(small_text)
    assert '%' not in small_text
    # n = 49 with a filled percent is still the whole base, so no figures.
    under = frame([dict(channel='Télévision', percent=80.0, n=MIN_BASE - 1)])
    under_text = explanatory_text(under, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert 'Base insuffisante' in under_text
    no_digits(under_text)
    # n = 50 stays quotable.
    exact = frame([
        dict(channel='Télévision', percent=80.04, n=MIN_BASE),
        dict(channel='Radio', percent=10, n=MIN_BASE),
    ])
    exact_text = explanatory_text(exact, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert '(n = 50)' in exact_text and '80.0 %' in exact_text, exact_text
    assert 'Base insuffisante' not in exact_text

    empty = explanatory_text(
        pd.DataFrame(columns=['channel', 'percent', 'n']),
        mode=MODE_FACTUAL, audience=audience, subject=subject)
    finish_ok(empty)
    assert 'Aucune catégorie affichée' in empty
    no_digits(empty)
    assert '%' not in empty

    filtered = frame([
        dict(channel='Télévision', percent=42.57, n=419),
        dict(channel='Radio / podcasts', percent=30.04, n=419),
    ])
    reference = frame([
        dict(channel='Télévision', percent=63.2467, n=3377),
        dict(channel='Radio / podcasts', percent=45.0, n=3377),
    ])
    compared = explanatory_text(
        filtered, mode=MODE_COMPARE, audience=audience_phrase(age='15–24 ans'),
        subject=subject, reference=reference)
    finish_ok(compared)
    assert '42.6 %' in compared and '63.2 %' in compared, compared
    assert '-20.6 points' in compared
    assert '42.57' not in compared and '63.24' not in compared
    assert COMPARISON_WORDING in compared
    assert '45.0' not in compared  # runner-up is not given its own gap
    for stem in ('significati', 'vulnérab', 'causal', 'recommand', 'devrait', 'provoque'):
        assert stem not in compared.lower()
    # Gap is the difference of the displayed 1-decimal figures (0.1), not the raw gap (0.0).
    near = frame([dict(channel='Télévision', percent=42.57, n=200)])
    near_ref = frame([dict(channel='Télévision', percent=42.52, n=3000)])
    near_text = explanatory_text(
        near, mode=MODE_COMPARE, audience=audience, subject=subject, reference=near_ref)
    assert '42.6 %' in near_text and '42.5 %' in near_text, near_text
    assert '0.1 point' in near_text
    assert '0.0 point' not in near_text

    suppressed_ref = frame([
        dict(channel='Télévision', percent=63.2, n=40),
        dict(channel='Radio / podcasts', percent=45.0, n=3377),
    ])
    no_gap = explanatory_text(
        filtered, mode=MODE_COMPARE, audience=audience, subject=subject, reference=suppressed_ref)
    assert COMPARISON_WORDING not in no_gap, no_gap
    assert '42.6 %' in no_gap
    small_compared = explanatory_text(
        small, mode=MODE_COMPARE, audience=audience, subject=subject, reference=reference)
    assert 'Base insuffisante' in small_compared
    assert COMPARISON_WORDING not in small_compared
    no_digits(small_compared)
    no_reference = explanatory_text(
        filtered, mode=MODE_COMPARE, audience=audience, subject=subject, reference=None)
    assert COMPARISON_WORDING not in no_reference

    paired = frame([
        dict(channel='Publications fausses', percent=42.4742, n=2001),
        dict(channel='Publications vraies', percent=67.3923, n=2001),
    ])
    paired_text = explanatory_text(paired, mode=MODE_FACTUAL, audience=audience_phrase(), kind='paired')
    finish_ok(paired_text)
    assert_pair(paired_text)
    assert '42.5 %' in paired_text and '67.4 %' in paired_text, paired_text
    assert '42.4742' not in paired_text and '67.3923' not in paired_text
    assert 'le plus cité' not in paired_text
    assert '(n = 2 001)' in paired_text
    one_side = explanatory_text(paired.iloc[:1], mode=MODE_FACTUAL, audience=audience, kind='paired')
    assert_pair(one_side)
    assert not percent_tokens(one_side)
    one_masked = frame([
        dict(channel='Publications fausses', percent=42.5, n=200),
        dict(channel='Publications vraies', percent=float('nan'), n=40),
    ])
    one_masked_text = explanatory_text(one_masked, mode=MODE_FACTUAL, audience=audience, kind='paired')
    assert_pair(one_masked_text)
    assert '42.5' not in one_masked_text and not percent_tokens(one_masked_text)
    paired_ref = frame([
        dict(channel='Publications fausses', percent=40.0, n=2001),
        dict(channel='Publications vraies', percent=70.0, n=2001),
    ])
    paired_gap = explanatory_text(
        paired, mode=MODE_COMPARE, audience=audience, kind='paired', reference=paired_ref)
    assert_pair(paired_gap)
    assert COMPARISON_WORDING in paired_gap
    assert '+2.5 points' in paired_gap and '-2.6 points' in paired_gap, paired_gap
    weak_true = frame([
        dict(channel='Publications fausses', percent=40.0, n=2001),
        dict(channel='Publications vraies', percent=float('nan'), n=30),
    ])
    paired_no_gap = explanatory_text(
        paired, mode=MODE_COMPARE, audience=audience, kind='paired', reference=weak_true)
    assert_pair(paired_no_gap)
    assert COMPARISON_WORDING not in paired_no_gap
    assert '42.5 %' in paired_no_gap and '67.4 %' in paired_no_gap
    small_pair = explanatory_text(
        frame([
            dict(channel='Publications fausses', percent=None, n=12),
            dict(channel='Publications vraies', percent=None, n=12),
        ]),
        mode=MODE_FACTUAL, audience=audience, kind='paired')
    assert 'Base insuffisante' in small_pair
    no_digits(small_pair)
    assert_pair(small_pair)

    headlines = frame([
        dict(label='Exposition au moins hebdomadaire', percent=70.2462, n=2001),
        dict(label='Vérifient toujours avant partage', percent=24.9893, n=2001),
        dict(label='Ont déjà partagé une information fausse', percent=34.2745, n=2001),
    ])
    head_text = explanatory_text(headlines, mode=MODE_FACTUAL, audience=audience_phrase(), kind='headlines')
    finish_ok(head_text)
    assert head_text.index('70.2 %') < head_text.index('25.0 %') < head_text.index('34.3 %'), head_text
    assert 'le plus' not in head_text and 'devant' not in head_text
    for row in headlines.itertuples(index=False):
        assert format_percent(displayed_percent(row.percent)) in head_text
    head_ref = frame([
        dict(label='Exposition au moins hebdomadaire', percent=70.14, n=2001),
        dict(label='Vérifient toujours avant partage', percent=24.9893, n=20),
        dict(label='Ont déjà partagé une information fausse', percent=34.2745, n=2001),
    ])
    head_no_gap = explanatory_text(
        headlines, mode=MODE_COMPARE, audience=audience, kind='headlines', reference=head_ref)
    assert COMPARISON_WORDING not in head_no_gap
    assert '70.2 %' in head_no_gap and '25.0 %' in head_no_gap and '34.3 %' in head_no_gap
    # Different bases on a tie: each n is kept, no single n is invented.
    uneven = frame([
        dict(channel='Alpha', percent=50.0, n=100),
        dict(channel='Beta', percent=50.0, n=80),
    ])
    uneven_text = explanatory_text(uneven, mode=MODE_FACTUAL, audience=audience, subject=subject)
    assert 'Alpha (50.0 %, n = 100)' in uneven_text and 'Beta (50.0 %, n = 80)' in uneven_text, uneven_text

    app_checks = _app_checks()
    result = {
        'status': 'passed',
        'checks': [
            'Ties after 1-decimal rounding name every tied label',
            'Raw gaps within 0.05 that round apart are not ties',
            'Masked and n < 50 rows are unnamed; count is stated',
            'Whole base under 50 and empty tables quote no figures',
            'Comparison uses displayed points and drops out when a base is under 50',
            'False and true acceptance are quoted together or not at all',
            'Headline behaviours keep card order and are not ranked',
            'AppTest: default has no sentence; four charts match their tables',
        ],
        'app': app_checks,
    }
    (data.HERE / 'test_narrative_results.json').write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False, indent=2))


def _caption_with(app, expected):
    found = [caption.value for caption in app.caption if expected in caption.value]
    assert found, [caption.value for caption in app.caption]
    return found[0]


def _app_checks():
    snapshot = data.load_snapshot()
    waves = {year: pd.DataFrame(rows) for year, rows in snapshot['waves'].items()}
    app = AppTest.from_file(str(data.HERE / 'app.py'), default_timeout=90).run()
    assert not app.exception, str(app.exception)
    box = app.selectbox(key='narrative_mode')
    assert list(box.options) == list(MODES)
    assert box.value == MODE_NONE
    assert not any(MARKER in caption.value for caption in app.caption)

    app.selectbox(key='narrative_mode').select(MODE_FACTUAL).run()
    assert not app.exception, str(app.exception)
    channels = data.channel_table(waves['2025'], False)
    expected = explanatory_text(
        channels, mode=MODE_FACTUAL, audience=audience_phrase(), subject=channel_subject(False))
    shown = _caption_with(app, expected)
    assert shown.startswith(PROTOTYPE_LABEL)
    assert_rates_come_from(expected, channels)
    leader = format_percent(displayed_percent(channels.percent.max()))
    assert leader in expected

    age = data.AGES[1]
    app.selectbox(key='age').select(age).run()
    app.selectbox(key='narrative_mode').select(MODE_COMPARE).run()
    filtered = data.channel_table(data.filter_rows(waves['2025'], age=age), False)
    expected = explanatory_text(
        filtered, mode=MODE_COMPARE, audience=audience_phrase(age=age),
        subject=channel_subject(False), reference=channels)
    compared = _caption_with(app, expected)
    assert COMPARISON_WORDING in compared
    assert_rates_come_from(compared, filtered, channels)
    assert format_percent(displayed_percent(filtered.percent.max())) in compared

    app.button[0].click().run()
    app.selectbox(key='narrative_mode').select(MODE_FACTUAL).run()
    app.radio[0].set_value('2 · Formats').run()
    assert not app.exception, str(app.exception)
    formats = preference_table(waves['2023'])
    expected = explanatory_text(
        formats, mode=MODE_FACTUAL, audience=audience_phrase(), subject=format_subject())
    _caption_with(app, expected)
    assert_rates_come_from(expected, formats)

    app.radio[0].set_value('3 · Jugements').run()
    app.selectbox(key='narrative_mode').select(MODE_FACTUAL).run()
    assert not app.exception, str(app.exception)
    acceptance = jd.acceptance(pd.DataFrame(jd.load_snapshot()['records']))
    expected = explanatory_text(acceptance, mode=MODE_FACTUAL, audience=audience_phrase(), kind='paired')
    paired_caption = _caption_with(app, expected)
    assert_pair(paired_caption)
    assert_rates_come_from(paired_caption, acceptance)
    assert '42.5 %' in paired_caption and '67.4 %' in paired_caption

    app.radio[0].set_value('4 · Vérification et partage').run()
    app.selectbox(key='narrative_mode').select(MODE_FACTUAL).run()
    assert not app.exception, str(app.exception)
    assert [metric.value for metric in app.metric] == ['70.2 %', '25.0 %', '34.3 %']
    study = pd.DataFrame(jd.load_snapshot()['records'])
    specs = [
        ('Exposition au moins hebdomadaire', 'FAKE1', [1, 2, 3]),
        ('Vérifient toujours avant partage', 'FAKE3B', [1]),
        ('Ont déjà partagé une information fausse', 'FAKE3', [1, 2]),
    ]
    headline_table = pd.DataFrame([
        dict(label=label, **data.estimate(study, field, codes)) for label, field, codes in specs])
    expected = explanatory_text(
        headline_table, mode=MODE_FACTUAL, audience=audience_phrase(), kind='headlines')
    headline_caption = _caption_with(app, expected)
    assert_rates_come_from(headline_caption, headline_table)
    assert '70.2 %' in headline_caption and '25.0 %' in headline_caption and '34.3 %' in headline_caption
    assert 'le plus' not in headline_caption

    app.radio[0].set_value('1 · Canaux et plateformes').run()
    app.selectbox(key='narrative_mode').select(MODE_COMPARE).run()
    app.selectbox(key='gender').select('Non binaire').run()
    assert not app.exception, str(app.exception)
    narrative = [caption.value for caption in app.caption if MARKER in caption.value]
    assert narrative, [caption.value for caption in app.caption]
    assert all('Base insuffisante' in caption for caption in narrative)
    assert all(COMPARISON_WORDING not in caption and '%' not in caption for caption in narrative)
    for caption in narrative:
        no_digits(caption.split(PROTOTYPE_LABEL, 1)[-1])
    return {
        'default_mode': MODE_NONE,
        'panels_checked': 4,
        'small_base_comparison_suppressed': True,
    }


if __name__ == '__main__':
    main()
