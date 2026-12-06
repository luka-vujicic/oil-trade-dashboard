# The Petrodollar Decoupling: an Interactive Dashboard

**Live page:** https://luka-vujicic.github.io/oil-trade-dashboard/ (served from `docs/`)

An interactive, accessible Altair / Vega-Lite dashboard asking: *is oil trade moving away from the US
dollar, and does that line up with gold buying by BRICS central banks and with OPEC output?* It started as
my final project for **Data & Information Visualisation** (FH Hagenberg, 2026). This version rebuilds it as a
reproducible script and adds a check on the correlations it shows.

![dashboard with a brushed time window](docs/brushing.png)

## Design

| Question | Chart | Why this chart |
|---|---|---|
| How is the invoicing share shifting between USD and other currencies? | 100 % stacked area over time | Part-of-a-whole over continuous time; the boundary between the two areas *is* the answer |
| Do BRICS gold reserves and RMB settlement rise together? | Scatter + regression line | A correlation question needs the two variables against each other, not side by side |
| Does OPEC output relate to the non-USD share? | Scatter + regression line | Same, and it makes a *missing* relationship visible |

**Interaction.** Dragging across the top chart (an interval *brush* on time) highlights those months in both
scatter plots and **refits the trend lines on just that window**. Clicking the legend emphasises one currency.
This answers "does the relationship hold in every period?", which a static chart can't.

**Accessibility.** The chart container has an ARIA label, and a written description sits below it. It states
the actual values (e.g. USD share 99 % → 80 %), not just the chart types. Colours are blue/red with
labelled legends.

## A finding the original project got wrong

My course write-up said the gold-vs-RMB scatter "proves" a correlation (r = 0.98). But both series simply grow
over 20 years, and **any two trending series correlate in levels**. Comparing 12-month *changes* removes the
shared trend:

| Pair | r (levels) | r (12-month changes) |
|---|---:|---:|
| BRICS gold reserves vs. RMB settlement share | 0.98 | 0.55 |
| OPEC production vs. non-USD oil trade share | −0.33 | −0.05 |

![correlation check](docs/correlation_check.png)

Some co-movement survives, but far weaker than the levels suggest. Selecting 2015–2017 in the dashboard even
shows RMB settlement *falling* while gold keeps rising. OPEC output and non-USD trade are essentially unrelated.

## Data caveat

The data comes from a [Kaggle compilation](https://www.kaggle.com/datasets/moaz1911/global-petrodollars-and-de-dollarization-trends)
that mixes official statistics (EIA, OPEC, IMF COFER, BIS) with **synthetic interpolation**; its own
`data_source` column says so. There are tell-tale artefacts too, e.g. five months with a *negative* RMB
settlement percentage. Treat the charts as a visualisation exercise, not as evidence about the world.
`data/dashboard_monthly.csv` holds only the derived monthly series the dashboard needs (252 months, 2005–2025).

## Build

```bash
pip install -r requirements.txt
python scripts/build.py              # writes docs/index.html and docs/correlation_check.png
python scripts/build.py --from-raw   # also rebuilds the CSV from the Kaggle files in data/raw/
pytest                               # data consistency + valid, linked Vega-Lite spec
```

To publish: repository **Settings → Pages → Deploy from branch → `main` / `docs`**.

## License

Code: MIT, see [LICENSE](LICENSE). Data: see the Kaggle source.
