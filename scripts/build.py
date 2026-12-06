"""
Builds the dashboard (docs/index.html, served by GitHub Pages) and the correlation check figure.

The monthly table data/dashboard_monthly.csv is included. To rebuild it from the original Kaggle files
(https://www.kaggle.com/datasets/moaz1911/global-petrodollars-and-de-dollarization-trends), put
petrodollar_2_opec_quotas_events.csv and petrodollar_4_dedollarization.csv into data/raw/ and run
`python scripts/build.py --from-raw`.
"""

import argparse
import json
from pathlib import Path

import altair as alt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA, DOCS = ROOT / "data", ROOT / "docs"
COLS = ["oil_trade_usd_invoicing_pct", "oil_trade_non_usd_pct", "china_rmb_xborder_settlement_pct",
        "brics_gold_reserves_tonnes"]


def monthly_from_raw(raw=DATA / "raw"):
    dd = pd.read_csv(raw / "petrodollar_4_dedollarization.csv")[["year", "month"] + COLS]
    opec = pd.read_csv(raw / "petrodollar_2_opec_quotas_events.csv")[["year", "month", "opec_actual_production_mbd"]]
    df = dd.merge(opec, on=["year", "month"], how="inner")
    df.insert(0, "date", pd.to_datetime(dict(year=df.year, month=df.month, day=1)))
    return df.drop(columns=["year", "month"]).sort_values("date").reset_index(drop=True)


def load():
    return pd.read_csv(DATA / "dashboard_monthly.csv", parse_dates=["date"])


def dashboard(df):
    long = df.melt(id_vars="date", value_vars=COLS[:2], var_name="currency", value_name="share")
    long["currency"] = long["currency"].map({COLS[0]: "USD", COLS[1]: "Non-USD"})
    brush = alt.selection_interval(encodings=["x"], name="brush")
    legend = alt.selection_point(fields=["currency"], bind="legend")

    area = alt.Chart(long).mark_area(opacity=0.85).encode(
        x=alt.X("date:T", title="Drag to select a time window"),
        y=alt.Y("share:Q", stack="normalize", title="Share of oil trade invoicing", axis=alt.Axis(format="%")),
        color=alt.Color("currency:N", title="Currency", scale=alt.Scale(domain=["USD", "Non-USD"], range=["#1f77b4", "#d62728"])),
        opacity=alt.condition(legend, alt.value(0.9), alt.value(0.15)),
        tooltip=[alt.Tooltip("date:T", format="%b %Y"), "currency:N", alt.Tooltip("share:Q", format=".1f", title="share (%)")],
    ).add_params(brush, legend).properties(width=720, height=190, title="1 · Oil trade invoicing: USD vs. other currencies")

    def scatter(x, xt, y, yt, colour, title):
        base = alt.Chart(df).encode(
            x=alt.X(f"{x}:Q", title=xt, scale=alt.Scale(zero=False)),
            y=alt.Y(f"{y}:Q", title=yt, scale=alt.Scale(zero=False)))
        pts = base.mark_circle(size=55, color=colour).encode(
            opacity=alt.condition(brush, alt.value(0.85), alt.value(0.08)),
            tooltip=[alt.Tooltip("date:T", format="%b %Y"), alt.Tooltip(f"{x}:Q", format=",.1f"), alt.Tooltip(f"{y}:Q", format=".1f")])
        trend = base.transform_filter(brush).transform_regression(x, y).mark_line(color="black", strokeDash=[4, 3])
        return (pts + trend).properties(width=330, height=260, title=title)

    gold = scatter(COLS[3], "BRICS gold reserves (tonnes)", COLS[2], "RMB cross-border settlement (%)", "#d4a017",
                   "2 · Gold reserves vs. RMB settlement")
    opec = scatter("opec_actual_production_mbd", "OPEC production (million barrels/day)", COLS[1], "Non-USD oil trade (%)",
                   "#2ca02c", "3 · OPEC output vs. non-USD trade")
    return alt.vconcat(area, alt.hconcat(gold, opec)).configure_title(fontSize=14, anchor="start")


def correlation_check(df):
    """Correlation of levels vs. of year-over-year changes: trending series correlate in levels anyway."""
    out = {}
    pairs = {"gold vs RMB": (COLS[3], COLS[2]), "OPEC output vs non-USD": ("opec_actual_production_mbd", COLS[1])}
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    yoy = df.set_index("date")[COLS + ["opec_actual_production_mbd"]].diff(12).dropna()
    for ax, (name, (x, y)) in zip(axes, pairs.items()):
        r_level = df[x].corr(df[y])
        r_yoy = yoy[x].corr(yoy[y])
        out[name] = (r_level, r_yoy, len(yoy))
        ax.scatter(yoy[x], yoy[y], s=12, alpha=0.6)
        ax.set(xlabel=f"12-month change: {x}", ylabel=f"12-month change: {y}",
               title=f"{name}\nr(levels) = {r_level:.2f}   r(12-month changes) = {r_yoy:.2f}")
    fig.tight_layout()
    fig.savefig(DOCS / "correlation_check.png", dpi=130)
    return out


TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Petrodollar Decoupling - interactive dashboard</title>
<script src="https://cdn.jsdelivr.net/npm/vega@{vega}"></script>
<script src="https://cdn.jsdelivr.net/npm/vega-lite@{vegalite}"></script>
<script src="https://cdn.jsdelivr.net/npm/vega-embed@{embed}"></script>
<style>
 body {{ font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; max-width: 980px; margin: 32px auto; padding: 0 16px; line-height: 1.55; color: #222; }}
 h1 {{ margin-bottom: 0; }} .sub {{ color: #555; margin-top: 4px; }}
 .box {{ background: #f3f6fa; padding: 12px 16px; border-radius: 6px; margin: 16px 0; }}
 .warn {{ background: #fff6e5; border-left: 4px solid #f0a500; }}
 figcaption {{ font-size: 0.92em; color: #444; margin-top: 8px; }}
</style>
</head>
<body>
<h1>The Petrodollar Decoupling</h1>
<p class="sub">Is oil trade moving away from the US dollar, and does that line up with gold buying and OPEC output? (2005-2025)</p>
<div class="box"><b>How to read it.</b> The top chart shows what share of oil trade is invoiced in USD (blue) and in other currencies (red).
<ul><li><b>Drag</b> across the top chart to select years; the two scatter plots below highlight those months and refit their trend lines.</li>
<li><b>Click</b> a legend entry to emphasise one currency. <b>Hover</b> over any point for exact values.</li></ul>
Example: select 2015-2017. RMB settlement <em>falls</em> while gold reserves keep rising, so the strong overall trend line doesn't hold everywhere.</div>
<div class="box warn"><b>Data caveat.</b> The source is a Kaggle compilation that mixes official statistics (EIA, OPEC, IMF COFER, BIS) with
<em>synthetic interpolation</em> (its own data_source column says so). Treat the charts as a visualisation exercise, not as evidence.</div>
<figure>
<div id="vis" role="img" aria-label="{alt}"></div>
<figcaption><b>Description for screen readers:</b> {alt}</figcaption>
</figure>
<p style="font-size:0.85em;color:#666">Built with Altair / Vega-Lite by Luka Vujičić · <a href="https://github.com/luka-vujicic/oil-trade-dashboard">source</a></p>
<script>vegaEmbed('#vis', {spec}, {{actions: false}});</script>
</body>
</html>
"""


def alt_text(df):
    first, last = df.iloc[0], df.iloc[-1]
    return (f"Three linked charts. Chart 1, a 100 percent stacked area chart over time, shows the USD share of oil trade invoicing "
            f"falling from {first[COLS[0]]:.0f} percent in {first.date:%Y} to {last[COLS[0]]:.0f} percent in {last.date:%Y}, "
            f"while the non-USD share rises from {first[COLS[1]]:.0f} to {last[COLS[1]]:.0f} percent. "
            f"Chart 2 is a scatter plot of BRICS gold reserves against RMB cross-border settlement with a dashed regression line; "
            f"both rise over time (gold from {first[COLS[3]]:,.0f} to {last[COLS[3]]:,.0f} tonnes, RMB settlement from "
            f"{first[COLS[2]]:.1f} to {last[COLS[2]]:.1f} percent), giving a strong positive linear relationship. "
            f"Chart 3 plots OPEC production against the non-USD trade share and shows only a weak relationship.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from-raw", action="store_true")
    args = ap.parse_args()
    if args.from_raw:
        monthly_from_raw().to_csv(DATA / "dashboard_monthly.csv", index=False, float_format="%.4g")
    df = load()
    spec = dashboard(df).to_dict()
    html = TEMPLATE.format(vega=alt.VEGA_VERSION, vegalite=alt.VEGALITE_VERSION, embed=alt.VEGAEMBED_VERSION,
                           spec=json.dumps(spec), alt=alt_text(df))
    (DOCS / "index.html").write_text(html, encoding="utf-8")
    for name, (rl, ry, n) in correlation_check(df).items():
        print(f"{name}: r(levels) = {rl:.2f}, r(12-month changes) = {ry:.2f} (n = {n})")


if __name__ == "__main__":
    main()
