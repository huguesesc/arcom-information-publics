from pathlib import Path
import nbformat
from nbclient import NotebookClient

BASE=Path(__file__).resolve().parents[1]
md=nbformat.v4.new_markdown_cell
code=nbformat.v4.new_code_cell
book=nbformat.v4.new_notebook()
book.metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python'}}
book.cells=[
md('''# Dashboard exploration: news habits and misinformation

This increment uses **only ARCOM's dedicated misinformation survey**, its dictionary, and its report for benchmark checks. It does not combine the barometer, OME, INSEE or VIGINUM data.

The central descriptive findings are:

* **31.3%** use both television and social networks daily for news, so audiences overlap.
* Weekly reported exposure is **66.5%** among TV-preferring respondents and **82.5%** among social-network-preferring respondents. The exposure could occur anywhere.
* TV-preferring respondents accept fewer false posts **and fewer true posts**. Display both outcomes together, rather than interpreting false acceptance alone as general discernment.
* Education and age offer useful breakdowns, but small joint cells constrain filtering.

See [dashboard_direction.md](dashboard_direction.md) for the proposed four-view dashboard and exact interpretation limits.'''),
md('''## Data and method

ARCOM, *Les Français et les fausses informations*. Publication March 2026, fieldwork **14–26 November 2025**, online quota survey aged 15+. The individual release has **2,001 unique respondents** despite documentation stating 2,000. All supplied records remain.

* `POIDS`: respondent weight, used for all percentages.
* `NEWS1BIS`: preferred news source. `NEWS1_2` and `NEWS1_7`: news-use frequency on TV/social networks.
* `FAKE1`: reported frequency of exposure to false information in media or on the Internet, without attribution to a medium.
* `CRED_1`–`CRED_7`: judgments of seven false posts. `CRED_8`–`CRED_10`: judgments of three true posts. Codes 1–2 mean accurate/rather accurate. All stimuli use social-media post formats.
* `FAKE2`: most frequent reaction, routed away from respondents reporting no exposure. `FAKE3`: sharing history. `FAKE3B`: declared verification before sharing.
* `RS2C`: age bands. `RS5`: study level, grouped below baccalaureate / baccalaureate / higher education including BTS/DUT.

For judgment rates, calculate an average **within each respondent** before applying respondent weights. Do not count seven or ten observations as independent people. No causal effects or statistical-significance claims are made.'''),
md('### Execute the preparation and checks'),
code('''from pathlib import Path
import sys, io, contextlib, json
import pandas as pd
from IPython.display import display, Image
BASE = Path.cwd()
if not (BASE / "scripts" / "dashboard_eda.py").exists():
    BASE = BASE / "analysis_misinformation"
assert (BASE / "scripts" / "dashboard_eda.py").exists()
sys.path.insert(0, str(BASE / "scripts"))
from dashboard_eda import run
with contextlib.redirect_stdout(io.StringIO()):
    result = run()
OUT = BASE / "outputs" / "dashboard_eda"
print(f"Respondents: {result['quality']['n']:,}")
print(f"Published rounded benchmarks reproduced: {result['quality']['published_benchmarks_reproduced']}")
print(f"Routed reaction responses missing: {result['quality']['routed_reaction_missing_n']}")
print("All analysed response domains valid; weighted subgroup totals reconcile.")'''),
md('## 1. News habits and audience overlap'),
code('''display(pd.read_csv(OUT / "preferred_sources.csv")[["category", "n_unweighted", "weighted_pct"]].round(1))
display(Image(filename=str(OUT / "daily_use_overlap.png")))'''),
md('''The four overlap cells partition the entire sample. “Less than daily” can include weekly use, and every group can also use other news sources. This supports a news-habits view before any TV/social-network comparison.'''),
md('## 2. Exposure and test responses'),
code('''source = pd.read_csv(OUT / "by_preferred_source.csv")
columns = ["group", "n_unweighted", "weekly_exposure_pct", "false_acceptance_pct", "true_acceptance_pct"]
display(source[columns].round(1))
display(Image(filename=str(OUT / "source_comparison.png")))'''),
md('''The raw exposure gap is about 16 percentage points. The difference in false-post acceptance is smaller, about 4.6 points. TV-preferring respondents also accept fewer true posts (64.7% versus 68.9%). These outcomes should be displayed together. Reported exposure is not a measure of false-content prevalence on either medium.'''),
md('## 3. Age and education'),
code('''display(Image(filename=str(OUT / "age_judgments.png")))
display(Image(filename=str(OUT / "education_judgments.png")))'''),
md('''The 25–34 group accepts more of the selected false posts than the youngest group; the pattern does not support a blanket claim that the youngest respondents are always most susceptible. Higher-education respondents accept fewer false posts and more true posts than respondents below baccalaureate level. These are sample patterns for selected test items, not effects of education.'''),
md('## 4. Verification, reactions and sharing'),
code('''display(pd.read_csv(OUT / "verification_frequency.csv")[["category", "n_unweighted", "weighted_pct"]].round(1))
display(pd.read_csv(OUT / "reaction_among_exposed.csv")[["category", "n_unweighted", "denominator_n", "weighted_pct"]].round(1))
display(Image(filename=str(OUT / "source_behaviour.png")))'''),
md('''Only 25.0% say they always check before sharing, and 34.3% say they have shared information later found false. The reaction question has **1,931 valid respondents**: all 70 missing answers belong to respondents reporting no exposure. Among those with a valid reaction answer, 34.4% say trying to verify is their most frequent reaction. Do not label the routed missing answers “no action”.'''),
md('## 5. Composition and filter limits'),
code('''composition = pd.read_csv(OUT / "source_composition.csv")
display(composition.loc[composition["dimension"] == "preferred_group", ["group", "category", "n_unweighted", "weighted_pct"]].round(1))
cells = pd.read_csv(OUT / "filter_cell_sizes.csv")
print(f"Occupied source × age × education cells: {len(cells)}")
print(f"Cells with fewer than 50 respondents: {(cells['n'] < 50).sum()}")
standardised = pd.read_csv(OUT / "standardised_comparison.csv")
display(standardised.loc[standardised["metric"].isin(["weekly_exposure", "false_acceptance"]), ["strata", "metric", "social_minus_tv_pp", "min_cell_n", "small_base"]].round(2))'''),
md('''TV- and social-network-preferring respondents differ strongly in age. Standardising to a common age composition is a useful diagnostic, but the age-only calculation includes a cell with n=18 and the joint age/education version includes n=4. Keep these adjusted comparisons exploratory, outside headline dashboard figures.

Use one demographic filter at a time at first. Proposed display rule: for n<50, retain the sample count and show an insufficient-base message instead of a comparative percentage. This is a project proposal, not an official ARCOM rule. The 41 missing news preferences remain in overall figures.'''),
md('''## Dashboard direction

1. **News habits:** preferred sources and daily TV/social overlap.
2. **Reported exposure:** weekly reported exposure with explicit bases.
3. **Judging information:** false/true acceptance together, plus item detail.
4. **Verification and sharing:** declared habits and responses, with routing respected.

The prepared local `analysis_sample.csv` and aggregate tables support the first prototype. It is a single survey period: no time-trend view is justified. Automatic acquisition, deployment and publishing respondent-level data are outside this increment.'''),
]
path=BASE/'dashboard_exploration.ipynb'
nbformat.write(book,path)
NotebookClient(book,timeout=180,kernel_name='python3',resources={'metadata':{'path':str(BASE)}}).execute()
nbformat.write(book,path)
nbformat.validate(book)
assert not any(o.get('output_type')=='error' for c in book.cells if c.cell_type=='code' for o in c.get('outputs',[]))
print('Saved executed notebook:',path)
