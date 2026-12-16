"""Export PDF du tableau de bord ARCOM (app_arcom.py), en Python pur : matplotlib (Agg) + fpdf2.

Le contenu vient des pages de l'application rejouées avec les filtres choisis (`record_page` dans app_arcom.py) :
mêmes titres, lectures, repères « filtre Âge », légendes de source et mêmes tableaux (catalog(age)).
Règles des graphiques : une couleur #12796C sauf si la couleur porte un sens, barres horizontales triées,
courbes coupées aux changements de méthode, groupes n < 50 jamais tracés (déjà retirés des tableaux).
Polices DejaVu fournies avec matplotlib : accents, « – », « → », « ’ » s'affichent sans dépendance système.
"""
import datetime as dt
import io
import re
from pathlib import Path
from textwrap import wrap
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from fpdf import FPDF
from arcom_tables import fr, nfr
from i18n import t as tr, language, using_language

NEUTRAL = '#005FE8'  # bleu Arcom
TEXT = '#141433'  # marine Arcom
GREY_TEXT = (110, 110, 130)
NAVY_RGB = (20, 20, 51)
BLUE_RGB = (0, 95, 232)
FONTS = Path(matplotlib.get_data_path()) / 'fonts' / 'ttf'
MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre',
          'novembre', 'décembre']
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8, 'axes.edgecolor': '#999999',
                     'axes.spines.top': False, 'axes.spines.right': False, 'text.color': TEXT,
                     'xtick.color': TEXT, 'ytick.color': TEXT, 'axes.labelcolor': TEXT})


def date_fr(d=None):
    d = d or dt.date.today()
    months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August',
              'September', 'October', 'November', 'December'] if language() == 'en' else MONTHS
    return f'{d.day} {months[d.month - 1]} {d.year}'


# ---------------------------------------------------------------- graphiques (mêmes tableaux que Plotly)
def _label(text, width=38):
    return '\n'.join(wrap(str(text), width)) or str(text)


def _value(v, unit, digits, n=None):
    s = fr(v, digits) + unit
    return s if n is None or pd.isna(n) else f'{s}  (n = {nfr(n)})'


def _png(fig):
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=140, bbox_inches='tight')
    plt.close(fig)
    return buf.getvalue()


def hbars(t, unit=' %', xmax=100, digits=1, **_):
    rows = list(t.row)
    fig, ax = plt.subplots(figsize=(6.4, 0.3 * len(rows) + 0.45))
    y = range(len(rows))
    ax.barh(y, t.value, color=NEUTRAL, height=0.62)
    for yy, v, n in zip(y, t.value, t.n):
        ax.text(v + xmax * 0.01, yy, _value(v, unit, digits, n), va='center', fontsize=7)
    ax.set_yticks(list(y), [_label(r) for r in rows], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(0, xmax * 1.28)
    ax.set_xticks([x for x in ax.get_xticks() if x <= xmax])
    ax.xaxis.set_major_formatter(lambda x, _: f'{x:.0f}{unit}')
    ax.grid(axis='x', color='#E6ECEA')
    ax.set_axisbelow(True)
    return _png(fig)


def gbars(t, order, colors, unit=' %', xmax=100, digits=1, **_):
    rows = list(dict.fromkeys(t.row))
    k = len(order)
    h = 0.8 / k
    fig, ax = plt.subplots(figsize=(6.4, (0.2 * k + 0.12) * len(rows) + 0.7))
    for i, s in enumerate(order):
        sub = t[(t.series == s) & t.value.notna()]
        pos = [rows.index(r) + (i - (k - 1) / 2) * h for r in sub.row]
        ax.barh(pos, sub.value, height=h * 0.92, color=colors[s], label=s)
        for p, v, n in zip(pos, sub.value, sub.n):
            ax.text(v + xmax * 0.01, p, _value(v, unit, digits, n), va='center', fontsize=6.5)
    ax.set_yticks(range(len(rows)), [_label(r) for r in rows], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(0, xmax * 1.3)
    ax.set_xticks([x for x in ax.get_xticks() if x <= xmax])
    ax.xaxis.set_major_formatter(lambda x, _: f'{x:.0f}{unit}')
    ax.grid(axis='x', color='#E6ECEA')
    ax.set_axisbelow(True)
    if k > 1:
        ax.legend(frameon=False, fontsize=7, ncol=k, loc='lower left', bbox_to_anchor=(0, 1.0))
    return _png(fig)


def lines(t, colors, unit, ymax, brk, brk_text, text, labelled, ytitle=None, **_):
    fig, ax = plt.subplots(figsize=(6.4, 2.6))
    for s, c in colors.items():
        sub = t[t.series == s].sort_values('row')
        for part in (sub[sub.row < brk], sub[sub.row >= brk]):  # deux segments, jamais de trait entre eux
            ax.plot(part.row, part.value, '-o', color=c, lw=2, ms=3.5, label=s if part.row.min() < brk else None)
            for r, v in zip(part.row, part.value):
                if r in labelled:
                    ax.annotate(text(v), (r, v), textcoords='offset points', xytext=(0, 6), ha='center', fontsize=7, color=c)
    ax.axvline(brk - 0.5, color='#5F6B67', ls=':', lw=1)
    ax.set_xlabel(tr(f'Pointillé : {brk_text}'), fontsize=7, color='#5F4A2A')
    years = sorted(t.row.unique())
    ax.set_xticks(years, [str(y) for y in years], fontsize=7, rotation=0 if len(years) < 12 else 45)
    ax.set_ylim(0, ymax)
    if unit.strip() == '%':
        ax.yaxis.set_major_formatter(lambda x, _: f'{x:.0f}' + ('%' if language() == 'en' else ' %'))
    if ytitle:
        ax.set_ylabel(ytitle, fontsize=7.5)
    ax.grid(axis='y', color='#E6ECEA')
    if len(colors) > 1:
        ax.legend(frameon=False, fontsize=7, ncol=len(colors), loc='lower left', bbox_to_anchor=(0, 1.0))
    return _png(fig)


CHARTS = {'hbars': hbars, 'gbars': gbars, 'lines': lines}


# ---------------------------------------------------------------- texte
def clean(text):
    """Markdown de l'application → texte fpdf2 (seul le gras ** est gardé)."""
    text = re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'\2', text)  # [Lien](url) → url
    text = re.sub(r'(?<![*\w])\*([^*\n]+)\*(?![*\w])', r'\1', text)  # *italique* → texte
    text = re.sub(r'<[^>]+>', '', text).replace('####', '').replace('###', '')
    return text.strip()


class Report(FPDF):
    def __init__(self, subtitle, logo=None, note=''):
        super().__init__(format='A4')
        self.subtitle, self.logo, self.note = tr(subtitle), logo, note
        for style, name in [('', 'DejaVuSans.ttf'), ('B', 'DejaVuSans-Bold.ttf'), ('I', 'DejaVuSans-Oblique.ttf'),
                            ('BI', 'DejaVuSans-BoldOblique.ttf')]:
            self.add_font('DejaVu', style, str(FONTS / name))
        self.set_auto_page_break(True, margin=15)
        self.set_margins(15, 20, 15)
        self.set_title(tr('Tableau de bord Arcom'))
        self.set_creator('app_arcom.py')
        self.set_producer('fpdf2')

    def header(self):
        if self.logo:
            self.image(str(self.logo), x=self.w - self.r_margin - 26, y=6, h=9)
        self.set_draw_color(229, 240, 255)
        self.set_line_width(0.4)
        self.line(self.l_margin, 17, self.w - self.r_margin, 17)
        self.set_y(20)

    def footer(self):
        self.set_y(-12)
        self.set_font('DejaVu', '', 6.8)
        self.set_text_color(*GREY_TEXT)
        self.cell(0, 4, tr(self.note), align='C', new_x='LMARGIN', new_y='NEXT')
        self.cell(0, 4, f'{self.subtitle} · page {self.page_no()}/{{nb}}', align='C')

    def para(self, text, size=9, style='', color=NAVY_RGB, h=4.6):
        self.set_font('DejaVu', style, size)
        self.set_text_color(*color)
        self.multi_cell(0, h, clean(tr(text)), markdown=True, align='L', new_x='LMARGIN', new_y='NEXT')

    def block(self, text, size=9, color=NAVY_RGB):
        """Paragraphes et listes ; une puce par ligne « - » ou « 1. »."""
        for line in clean(tr(text)).split('\n'):
            if not line.strip():
                continue
            bullet = re.match(r'^(\s*)(-|\d+\.)\s+(.*)$', line)
            if bullet:
                self.set_x(self.l_margin + 4)
                mark = '•' if bullet.group(2) == '-' else bullet.group(2)
                self.set_font('DejaVu', '', size)
                self.set_text_color(*color)
                self.multi_cell(0, 4.6, f'{mark} {bullet.group(3)}', markdown=True, align='L', new_x='LMARGIN', new_y='NEXT')
            else:
                self.para(line, size, color=color)

    def tags(self, filtre, texts, warn):
        """Repère « filtre Âge » encadré (vert ou ocre), puis les autres pastilles."""
        self.set_font('DejaVu', 'B', 7.5)
        if filtre:
            text, applied = filtre
            fill, border, ink = ((229, 240, 255), (194, 219, 255), BLUE_RGB) if applied else \
                ((243, 243, 245), (210, 210, 218), (85, 85, 106))
            self.set_fill_color(*fill)
            self.set_draw_color(*border)
            self.set_line_width(0.3)
            self.set_text_color(*ink)
            w = min(self.get_string_width(text) + 5, self.epw)
            self.multi_cell(w, 5, text, border=1, fill=True, new_x='LMARGIN', new_y='NEXT')
            self.set_line_width(0.2)
        if texts:
            self.set_font('DejaVu', '', 7.5)
            self.set_text_color(*((122, 74, 42) if warn else (0, 33, 82)))
            self.multi_cell(0, 4.4, ' · '.join(f'[{t}]' for t in texts), new_x='LMARGIN', new_y='NEXT')
        self.ln(1)

    def boxed(self, text, fill):
        self.set_fill_color(*fill)
        self.set_font('DejaVu', '', 8.5)
        self.set_text_color(*NAVY_RGB)
        self.multi_cell(0, 4.6, clean(tr(text)), markdown=True, fill=True, align='L', new_x='LMARGIN', new_y='NEXT')
        self.ln(1.5)

    def image_png(self, png):
        from PIL import Image
        w_px, h_px = Image.open(io.BytesIO(png)).size
        w = min(self.epw, 175)
        h = w * h_px / w_px
        if self.get_y() + h > self.page_break_trigger:
            self.add_page()
        self.image(io.BytesIO(png), x=self.l_margin, w=w)
        self.ln(1.5)


def filters_lines(state, scope, names):
    out = [f'Date : {date_fr()}', f'Contenu : {scope}', f'Filtre Âge : {state.get("age", "Tous âges")}']
    if '2 · Problème' in names:
        out.append(f'Problème, indicateur des graphiques P1 et P3 : « {state.get("indicator", "Voit de fausses informations au moins chaque semaine")} »')
    if '3 · Recommandations' in names:
        reco = state.get('reco', 'R1 · Bandeau de vérification') if scope == 'Page en cours' else 'R1 à R4 (toutes)'
        labels = state.get('r1_labels', ['Bandeau de vérification', 'Sans étiquette'])
        out.append(f'Recommandations : {reco} ; étiquettes comparées en R1 : {", ".join(labels) or "aucune (sans étiquette)"}')
    return out


def build(pages, state, scope, logo=None, footer=''):
    with using_language(state.get('lang', language())):
        return _build(pages, state, scope, logo, footer)


def _build(pages, state, scope, logo=None, footer=''):
    """pages = [(nom de page, éléments enregistrés)] → octets du PDF."""
    names = [n for n, _ in pages]
    pdf = Report(f'Tableau de bord Arcom · {scope} · {date_fr()}', logo, footer)
    pdf.add_page()
    pdf.para('Les jeunes s’informent surtout sur les réseaux sociaux : comment l’Arcom peut agir', 15, 'B', h=7)
    pdf.para('Tableau de bord de la note d’information · Arcom · descriptif : pourcentages pondérés, comparaisons simples',
             8.5, color=GREY_TEXT)
    pdf.ln(2)
    pdf.set_fill_color(229, 240, 255)
    pdf.set_font('DejaVu', 'B', 9)
    pdf.cell(0, 6, tr('Filtres choisis'), fill=True, new_x='LMARGIN', new_y='NEXT')
    for line in filters_lines(state, scope, names):
        pdf.para(line, 8.5)
    pdf.para('Repère bleu « Filtre Âge appliqué » : le graphique suit le filtre. Repère gris : source externe ou chiffre tous '
             'âges, le filtre ne s’applique pas. Groupes de moins de 50 personnes masqués ; n entre parenthèses.',
             7.5, color=GREY_TEXT)
    for i, (name, items) in enumerate(pages):
        if i:
            pdf.add_page()
        pdf.ln(2)
        pdf.para(name, 13, 'B', color=BLUE_RGB, h=6.5)
        pdf.ln(1)
        for j, it in enumerate(items):
            kind = it['kind']
            if kind == 'title':
                if pdf.get_y() > pdf.page_break_trigger - 40:
                    pdf.add_page()
                pdf.ln(1.5)
                pdf.para(it['text'], 10.5, 'B', h=5.2)
            elif kind == 'badges':
                pdf.tags(it['filtre'], it['texts'], it['warn'])
            elif kind == 'text' and it['text'].startswith('### '):  # titre d'une recommandation
                if pdf.get_y() > pdf.page_break_trigger - 120:
                    pdf.add_page()
                pdf.ln(3)
                pdf.para(it['text'][4:], 12, 'B', color=BLUE_RGB, h=6)
            elif kind == 'text':
                pdf.block(it['text'], 9)
            elif kind == 'sub':
                pdf.para(it['text'], 7.5, 'B', color=BLUE_RGB)
            elif kind == 'caption':
                pdf.block(it['text'], 7.5, GREY_TEXT)
            elif kind == 'info':
                pdf.boxed(it['text'], (229, 240, 255))
            elif kind == 'warning':
                pdf.boxed(it['text'], (243, 243, 245))
            elif kind == 'chart':
                pdf.image_png(CHARTS[it['chart']](it['table'], **{k: v for k, v in it.items() if k not in ('kind', 'chart', 'table')}))
            elif kind == 'figures':
                for value, text, filtre in it['figures']:
                    pdf.para(f'**{value}** {text}', 10)
                    pdf.tags(filtre, [], False)
            elif kind == 'card':
                rest = items[j + 1:]
                stop = next((k for k, x in enumerate(rest) if x['kind'] == 'end'), len(rest))
                need = 90 if any(x['kind'] == 'chart' for x in rest[:stop]) else 30
                if pdf.get_y() > pdf.page_break_trigger - need:  # garde le titre avec son graphique
                    pdf.add_page()
            elif kind == 'end':
                pdf.ln(2.5)
    return bytes(pdf.output())
