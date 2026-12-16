"""Display-only FR/EN translation. Data and widget values always stay in French.

The language is session-local (never a mutable module global). The catalogue contains
whole sentences and literal fragments of dynamic sentences; substitutions are made
in one pass, longest first, so translated text is never translated again.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import json
from pathlib import Path
import re

_OVERRIDE = ContextVar('arcom_language', default=None)
TRANSLATIONS = json.loads(Path(__file__).with_name('translations_en.json').read_text(encoding='utf-8'))
# Sentence fragments can also occur after a colon or at the start of a sentence.
_VARIANTS = dict(TRANSLATIONS)
for _fr, _en in TRANSLATIONS.items():
    if _fr and _fr[0].isupper():
        _VARIANTS.setdefault(_fr[0].lower() + _fr[1:], _en[0].lower() + _en[1:])
# These category names are also ordinary English words; translate exact labels only.
for _key in ('Social', 'social', 'Les ', 'les ', ' des ', '% des personnes interrogées'):
    _VARIANTS.pop(_key, None)
_PATTERN = re.compile('|'.join(
    (r'(?<![\wÀ-ÿ])' if key[0].isalnum() else '') + re.escape(key)
    + (r'(?![\wÀ-ÿ])' if key[-1].isalnum() else '')
    + (r'(?!al\.)' if key == ' et ' else '')
    for key in sorted(_VARIANTS, key=len, reverse=True)))


def language():
    if _OVERRIDE.get() is not None:
        return _OVERRIDE.get()
    import streamlit as st
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    if get_script_run_ctx(suppress_warning=True) is None:
        return 'fr'
    return st.session_state.get('lang', 'fr')


@contextmanager
def using_language(lang):
    token = _OVERRIDE.set(lang)
    try:
        yield
    finally:
        _OVERRIDE.reset(token)


def _text(text):
    text = _PATTERN.sub(lambda m: _VARIANTS[m.group()], text)
    text = re.sub(r'\bLes (?=\d)', 'Ages ', text)
    text = re.sub(r'(?<=%) des (?=\d)', ' of those aged ', text)
    return _numbers(text)


def _numbers(text):
    # Static French numbers in prose; computed values use arcom_tables' formatters.
    text = re.sub(r'(?<=\d),(?=\d{1,2}(?!\d))', '.', text)
    text = re.sub(r'(?<=\d) (?=\d{3}(?:\D|$))', ',', text)
    text = re.sub(r'(?<=\d) %', '%', text).replace('«', '“').replace('»', '”')
    # French typographic spaces before ':' ';' '?' '!' are not used in English.
    return re.sub(r'(?<=\S)[ \u00a0\u202f]+(?=[:;?!](?:\s|$))', '', text)


def t(text):
    if language() != 'en' or not isinstance(text, str) or not text:
        return text
    if text in TRANSLATIONS:
        return _numbers(TRANSLATIONS[text])
    if text.lstrip().startswith('<style>'):
        return text
    # Never rewrite HTML attributes, asset data URIs, or source destinations.
    parts = re.split(r'(<[^>]*>|https?://[^\s)<>]+|data:[^\s"<>]+)', text)
    return ''.join(p if p.startswith(('<', 'http', 'data:')) else _text(p) for p in parts)


def table(frame):
    out = frame.copy()
    for col in ('row', 'series'):
        if col in out:
            out[col] = out[col].map(t)
    return out


def init_language(st):
    """URL changes win; otherwise retain the current session language."""
    query = st.query_params.get('lang', 'fr').lower()
    query = query if query in ('fr', 'en') else 'fr'
    if 'lang' not in st.session_state or query != st.session_state.get('_lang_url', query):
        st.session_state['lang'] = query
    st.session_state['_lang_url'] = query


def language_changed():
    import streamlit as st
    lang = st.session_state['lang']
    st.query_params['lang'] = lang
    st.session_state['_lang_url'] = lang


class TranslatedStreamlit:
    """Wrap only display arguments, forwarding all data, keys and return values."""
    DISPLAY = {'markdown', 'caption', 'subheader', 'header', 'title', 'info', 'warning',
               'error', 'success', 'expander', 'button', 'download_button', 'metric',
               'spinner', 'status', 'write', 'text', 'update'}
    WIDGETS = {'radio', 'selectbox', 'multiselect', 'select_slider', 'segmented_control'}

    def __init__(self, target):
        self.target = target

    def __enter__(self):
        self.target.__enter__()
        return self

    def __exit__(self, *exc):
        return self.target.__exit__(*exc)

    def __getattr__(self, name):
        method = getattr(self.target, name)
        if name not in self.DISPLAY | self.WIDGETS | {'set_page_config'}:
            return method

        def render(*args, **kwargs):
            translate = kwargs.pop('translate', True)
            if translate:
                args = list(args)
                if args:
                    args[0] = t(args[0])
                for key in ('label', 'help', 'placeholder', 'page_title'):
                    if key in kwargs:
                        kwargs[key] = t(kwargs[key])
                if name in self.WIDGETS:
                    # Streamlit 1.66 keeps keyed widget values when formatted options change,
                    # but its radio DOM needs a set_value message to refresh the selection.
                    import streamlit as st
                    key = kwargs.get('key')
                    if self.target is st and key and name in {'radio', 'selectbox', 'multiselect'}:
                        seen = st.session_state.setdefault('_widget_languages', {})
                        if key in seen and seen[key] != language() and key in st.session_state:
                            st.session_state[key] = st.session_state[key]
                            # Avoid conflicting default/session-state warnings.
                            kwargs['default' if name == 'multiselect' else 'index'] = None
                        seen[key] = language()
                    original = kwargs.get('format_func', str)
                    widget_language = language()
                    def format_value(value):
                        with using_language(widget_language):
                            return t(original(value))
                    kwargs['format_func'] = format_value
            result = method(*args, **kwargs)
            return TranslatedStreamlit(result) if name == 'status' else result
        return render
