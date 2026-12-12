"""Render the charts in presentation.html from the exported deck series.

Inputs: .scratch/deck_series.parquet, deck_prices.parquet, deck_hesvlo_fit.json (from export_deck_series.py).
Style follows the deck: Source Sans 3, ledger palette, transparent background, direct labels, few notes
(the talk carries the explanation). Each figure is authored at its on-slide size (1 px = 1/100 in), saved at 2x.
Needs pandas 2.2 + numpy < 2.3 (numpy 2.4 segfaults on pandas datetimes in this repo's global Python).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation-assets" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
for f in (ROOT / ".scratch" / "fonts").glob("*.ttf"):
    font_manager.fontManager.addfont(str(f))

# Ledger palette: keep in step with presentation.html
BG, INK, MUTED, GRID = "#F5F3EE", "#18213A", "#566070", "#D2CDC2"
GOOD, BAD, GOLD, NAVY, GREY = "#2F6F62", "#A94A32", "#8F7442", "#1C2644", "#A8A398"
GOOD_5, GOOD_4, GOOD_3 = "#548C80", "#7FAA9F", "#A9C6BE"

PT = 72 / 100  # one stage px in points
plt.rcParams.update({
    "font.family": ["Source Sans 3 ExtraLight", "DejaVu Sans"],  # fontsource TTF family name; DejaVu fills σ
    "font.size": 22 * PT, "text.color": INK,
    "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "axes.linewidth": 1.2,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelsize": 22 * PT, "ytick.labelsize": 22 * PT,
    "xtick.major.size": 0, "ytick.major.size": 0, "xtick.minor.size": 0, "ytick.minor.size": 0,
    "xtick.major.pad": 10, "ytick.major.pad": 10,
    "savefig.transparent": True,
})


def fig(w, h, **kw):
    return plt.subplots(figsize=(w / 100, h / 100), **kw)


def clean(ax, grid="y"):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    if grid:
        getattr(ax, f"{grid}axis").grid(True, color=GRID, lw=1)
    ax.set_axisbelow(True)


def say(ax, x, y, text, color=INK, size=24, weight=600, **kw):
    kw.setdefault("ha", "left")
    kw.setdefault("va", "center")
    return ax.text(x, y, text, color=color, fontsize=size * PT, fontweight=weight, **kw)


def minus(s):
    return s.replace("-", "−")


def save(f, name):
    f.savefig(OUT / f"{name}.png", dpi=200, bbox_inches="tight", pad_inches=0.05)
    plt.close(f)
    print("wrote", name)


def years(ax):
    ax.xaxis.set_major_locator(mdates.YearLocator(4, month=1, day=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def dollars(ax):
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:.2f}"))


s = pd.read_parquet(ROOT / ".scratch" / "deck_series.parquet")
s["date"] = pd.to_datetime(s["date"])
d = s["date"]
eq = {c: (1 + s[c]).cumprod() for c in s.columns if c != "date"}
dd = {c: eq[c] / eq[c].cummax() - 1 for c in eq}
px = pd.read_parquet(ROOT / ".scratch" / "deck_prices.parquet")
px.index = pd.to_datetime(px.index)
end = d.iloc[-1] + pd.Timedelta(days=70)

# ---------------------------------------------------------------- 02 · PEP vs KO example trade
GAMMA, C, SIGMA = 0.806942, 0.099087, 0.014681  # frozen 2015 formation fit (selected_pairs_40_cohorts.csv)
ENTRY, EXIT = pd.Timestamp("2016-01-19"), pd.Timestamp("2016-04-29")
w = px.loc["2015-01-02":"2016-06-30", ["PEP", "KO"]].dropna()
z = (np.log(w["PEP"]) - C - GAMMA * np.log(w["KO"])) / SIGMA
f, (a1, a3, a2) = fig(1500, 760, nrows=3, sharex=True,
                     gridspec_kw={"hspace": 0.14, "height_ratios": [1, 0.17, 1]})
for ax in (a1, a2):
    clean(ax)
    ax.axvspan(ENTRY, EXIT, color=GOOD, alpha=0.10, lw=0)
pep, ko = 100 * w["PEP"] / w["PEP"].iloc[0], 100 * w["KO"] / w["KO"].iloc[0]
a1.plot(w.index, pep, color=NAVY, lw=2.4)
a1.plot(w.index, ko, color=BAD, lw=2.4)
lab_x = w.index[-1] + pd.Timedelta(days=8)
say(a1, lab_x, pep.iloc[-1] + 1.5, "Pepsi", NAVY)
say(a1, lab_x, ko.iloc[-1] - 1.5, "Coke", BAD)
# position strip: flat, then long the cheap leg / short the rich leg while the trade is on
a3.axis("off")
a3.plot([w.index[0], w.index[-1]], [0, 0], color=GRID, lw=2)
a3.fill_between([ENTRY, EXIT], -0.5, 0.5, color=GOOD, lw=0)
say(a3, ENTRY + (EXIT - ENTRY) / 2, 0.75, "long Pepsi, short Coke", GOOD, 21, ha="center", va="bottom")
a3.set_ylim(-1, 1.6)
a2.plot(z.index, z, color=INK, lw=1.8)
for lvl, col, txt in ((2, GOLD, "open"), (-2, GOLD, "open"), (0, GOOD, "close")):
    a2.axhline(lvl, color=col, lw=1.3, ls=(0, (5, 4)))
    say(a2, lab_x, lvl, txt, col, 21)
a2.scatter([ENTRY, EXIT], [z[ENTRY:].iloc[0], z[EXIT:].iloc[0]], s=60, color=GOOD, zorder=5)
a2.set_xlim(pd.Timestamp("2014-12-26"), pd.Timestamp("2016-07-05"))  # labels sit outside, clear of the dashed lines
a2.set_ylim(-4.3, 3.2)
a2.set_yticks([-2, 0, 2])
a2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: minus(f"{v:+.0f}σ") if v else "0"))
a2.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
save(f, "c02_pep_ko")

# ---------------------------------------------------------------- 04 · S&P 100 bleed
f, ax = fig(1150, 680)
clean(ax)
ax.axhline(1, color=MUTED, lw=1)
ax.plot(d, eq["sp100"], color=BAD, lw=2.6)
say(ax, end, eq["sp100"].iloc[-1], minus(f"{eq['sp100'].iloc[-1] - 1:+.0%}"), BAD, 26)
ax.set_ylim(0.86, 1.045)
ax.set_yticks([0.88, 0.92, 0.96, 1.00, 1.04])
dollars(ax)
years(ax)
save(f, "c04_sp100_bleed")

# ---------------------------------------------------------------- 05 · where the losses came from
items = [
    ("Semiconductors", -3.05), ("Aerospace & Defense", -2.82), ("Pharmaceuticals", -2.57), ("Movies & Media", -2.00),
    ("Systems Software", -1.64), ("Computer Hardware", -1.60), ("Biotechnology", -1.01),
    ("Diversified Chemicals", 0.51), ("Home Improvement", 0.54), ("Oil & Gas E&P", 1.02),
    ("Integrated Oil & Gas", 1.15), ("Health Care Equipment", 2.51),
]
f, ax = fig(1500, 720)
clean(ax, grid=None)
ax.spines["bottom"].set_visible(False)
y = np.arange(len(items))[::-1]
for yi, (name, v) in zip(y, items):
    neg = v < 0
    ax.barh(yi, v, color=BAD if neg else GOOD, height=0.62)
    say(ax, 0.1 if neg else -0.1, yi, name, INK, 23, 400, ha="left" if neg else "right")
    say(ax, v + (-0.08 if neg else 0.08), yi, minus(f"{v:+.1f}%"), BAD if neg else GOOD, 22, 600,
        ha="right" if neg else "left")
ax.axvline(0, color=INK, lw=1.2)
ax.set_yticks([])
ax.set_xticks([])
ax.set_xlim(-3.7, 3.3)
save(f, "c05_subindustries")

# Narrower 1150x680 version of c05 for .split slide layout
f, ax = fig(1150, 680)
clean(ax, grid=None)
ax.spines["bottom"].set_visible(False)
for yi, (name, v) in zip(y, items):
    neg = v < 0
    ax.barh(yi, v, color=BAD if neg else GOOD, height=0.62)
    say(ax, 0.1 if neg else -0.1, yi, name, INK, 22, 400, ha="left" if neg else "right")
    say(ax, v + (-0.08 if neg else 0.08), yi, minus(f"{v:+.1f}%"), BAD if neg else GOOD, 21, 600,
        ha="right" if neg else "left")
ax.axvline(0, color=INK, lw=1.2)
ax.set_yticks([])
ax.set_xticks([])
ax.set_xlim(-3.8, 3.4)
save(f, "c05_subindustries_split")

# ---------------------------------------------------------------- 06 · AAPL vs DELL break
w = px.loc["2006-07-03":"2007-12-31", ["AAPL", "DELL"]].dropna()
f, ax = fig(1150, 680)
clean(ax)
ia, ib = 100 * w["AAPL"] / w["AAPL"].iloc[0], 100 * w["DELL"] / w["DELL"].iloc[0]
ax.axvspan(w.index[0], pd.Timestamp("2007-06-29"), color=GREY, alpha=0.13, lw=0)
ax.plot(w.index, ia, color=INK, lw=2.6)
ax.plot(w.index, ib, color=NAVY, lw=2.6, alpha=0.75)
say(ax, w.index[-1] + pd.Timedelta(days=6), ia.iloc[-1], "Apple")
say(ax, w.index[-1] + pd.Timedelta(days=6), ib.iloc[-1], "Dell", NAVY)
say(ax, pd.Timestamp("2007-06-22"), 330, "iPhone launch", MUTED, 22, 600, ha="right")
ax.set_ylim(60, 345)
ax.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
save(f, "c06_aapl_dell")

# ---------------------------------------------------------------- 07 · 21-test sweep (dot plot)
sweep = [
    ("S&P 100, same sub-industry", -0.40, BAD), ("S&P 500, cross sub-industry", -0.31, BAD),
    ("Top-50, friendly", -0.10, BAD), ("Top-20 friendly, 24-month", -0.03, GREY),
    ("S&P 100, whole sector", -0.02, GREY), ("Top-20, oil rivals only", -0.02, GREY),
    ("S&P 100, friendly cross-sector", 0.05, GREY), ("Top-20, extended friendly", 0.06, GREY),
    ("Top-20, hospital equipment", 0.13, GOLD), ("Top-20, friendly core-4", 0.19, GOLD),
    ("Top-20, energy value chain", 0.39, GOOD),
]
f, ax = fig(1100, 740)
clean(ax, grid="x")
ax.spines["bottom"].set_visible(False)
for i, (name, v, col) in enumerate(sweep):
    strong = col != GREY
    ax.plot([0, v], [i, i], color=col, lw=2.4, alpha=1 if strong else 0.7)
    ax.scatter([v], [i], s=170, color=col, zorder=4)
    say(ax, -0.5, i, name, INK if strong else MUTED, 23, 600 if strong else 400, ha="right")
    say(ax, v + (0.03 if v >= 0 else -0.03), i, minus(f"{v:+.2f}"), col if strong else MUTED, 22, 600,
        ha="left" if v >= 0 else "right")
ax.axvline(0, color=INK, lw=1.2)
ax.set_yticks([])
ax.set_xlim(-0.5, 0.5)
ax.set_xticks([-0.4, -0.2, 0, 0.2, 0.4])
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: minus(f"{v:+.1f}") if v else "0"))
ax.set_ylim(-0.6, len(sweep) - 0.4)
save(f, "c07_sweep")

# ---------------------------------------------------------------- 08 · NVCR mirage
f, ax = fig(1150, 680)
clean(ax)
ax.axhline(1, color=MUTED, lw=1)
ax.plot(d, eq["core4"], color=GOLD, lw=2.6)
ax.plot(d, eq["core4_ex_nvcr"], color=BAD, lw=2.6)
say(ax, end, eq["core4"].iloc[-1], "With NVCR", GOLD)
say(ax, end, eq["core4_ex_nvcr"].iloc[-1], "Without", BAD)
ax.set_ylim(0.76, 1.3)
dollars(ax)
years(ax)
save(f, "c08_nvcr_curve")

# ---------------------------------------------------------------- 10 · slot caps
f, ax = fig(1500, 720)
clean(ax)
ax.axhline(1, color=MUTED, lw=1)
caps = [("en_m3", GOOD_3, "Max 3"), ("en_m4", GOOD_4, "Max 4"), ("en_m5", GOOD_5, "Max 5"), ("en_unc", GOOD, "No cap")]
nudge = {"en_unc": 0, "en_m5": 0.02, "en_m4": -0.004, "en_m3": -0.03}
for k, col, lab in caps:
    ax.plot(d, eq[k], color=col, lw=3 if k == "en_unc" else 2.2)
    say(ax, end, eq[k].iloc[-1] + nudge[k], lab, GOOD_4 if k == "en_m3" else col)
ax.plot(d, eq["sp100"], color=BAD, lw=2, ls=(0, (4, 3)))
say(ax, end, eq["sp100"].iloc[-1], "S&P 100 baseline", BAD)
ax.set_ylim(0.84, 1.62)
dollars(ax)
years(ax)
save(f, "c10_caps")

# Narrower 1150x680 version of c10 for .split slide layout (emphasizing Max 5 as hero)
f, ax = fig(1150, 680)
clean(ax)
ax.axhline(1, color=MUTED, lw=1)
caps_split = [
    ("en_m3", GOOD_3, 2.0, "-", "Max 3 (0.21)"),
    ("en_m4", GOOD_4, 2.1, "-", "Max 4 (0.27)"),
    ("en_m5", GOOD,   3.2, "-", "Max 5 (0.33)"),
    ("en_unc", GOOD_5, 1.9, (0, (5, 3)), "No cap (0.39)"),
]
for k, col, lw, ls, lab in caps_split:
    ax.plot(d, eq[k], color=col, lw=lw, ls=ls)
    say(ax, end, eq[k].iloc[-1] + nudge[k], lab, GOOD_4 if k == "en_m3" else col, 21, 700 if k == "en_m5" else 600)
ax.plot(d, eq["sp100"], color=BAD, lw=2, ls=(0, (4, 3)))
say(ax, end, eq["sp100"].iloc[-1], minus("S&P 100 (-0.40)"), BAD, 21)
ax.set_ylim(0.84, 1.62)
dollars(ax)
years(ax)
save(f, "c10_caps_split")

# ---------------------------------------------------------------- 11 · value-chain network (edge = 20-yr P&L)
nodes = {"Services": (0.0, 1.0), "E&P": (0.0, -1.0), "Integrated": (1.25, 0.0), "Refining": (2.6, 0.0)}
names = {"Services": "Oilfield\nservices", "E&P": "Oil\nproducers", "Integrated": "Integrated\nmajors", "Refining": "Refiners"}
edges = [("Services", "Refining", 20.37, -0.28, (1.45, 1.12)), ("E&P", "Refining", 13.72, 0.28, (1.45, -1.12)),
         ("Integrated", "Refining", 4.84, 0, (1.92, 0.17)), ("E&P", "Integrated", 2.76, 0, (0.8, -0.66)),
         ("Services", "Integrated", 2.41, 0, (0.8, 0.66)), ("Services", "E&P", -4.43, 0, (-0.3, 0))]
f, ax = fig(1000, 720)
ax.axis("off")
for a, b, v, rad, (lx, ly) in edges:
    col = GOOD if v > 0 else BAD
    ax.add_patch(FancyArrowPatch(nodes[a], nodes[b], arrowstyle="-", connectionstyle=f"arc3,rad={rad}",
                                 lw=1.5 + 1.1 * abs(v), color=col, alpha=0.85, shrinkA=58, shrinkB=58, capstyle="round"))
    say(ax, lx, ly, minus(f"{v:+.1f}%"), col, 25, 600, ha="center")
for k, (x, y) in nodes.items():
    ax.scatter([x], [y], s=6600, color=BG, edgecolor=INK, lw=1.5, zorder=5)
    say(ax, x, y, names[k], INK, 20, 600, ha="center", zorder=6, linespacing=1.05)
ax.set_xlim(-0.75, 3.0)
ax.set_ylim(-1.45, 1.45)
ax.set_aspect("equal")
save(f, "c11_network")

# ---------------------------------------------------------------- 12 · HES vs VLO, March 2020
fit = json.loads((ROOT / ".scratch" / "deck_hesvlo_fit.json").read_text())
w = px.loc["2019-01-02":"2020-06-30", ["HES", "VLO"]].dropna()
zz = (np.log(w["HES"]) - (fit["c"] + fit["gamma"] * np.log(w["VLO"]))) / fit["sigma"]
split = pd.Timestamp("2019-12-31")
trades = [(pd.Timestamp("2020-03-11"), pd.Timestamp("2020-03-25"), "+8.2%"),
          (pd.Timestamp("2020-03-30"), pd.Timestamp("2020-06-08"), "+20.5%")]
f, (a1, a2) = fig(1500, 720, nrows=2, sharex=True, gridspec_kw={"hspace": 0.18})
for ax in (a1, a2):
    clean(ax)
    for t0, t1, _ in trades:
        ax.axvspan(t0, t1, color=GOOD, alpha=0.12, lw=0)
h, v = 100 * w["HES"] / w["HES"].iloc[0], 100 * w["VLO"] / w["VLO"].iloc[0]
a1.plot(w.index, h, color=INK, lw=2.3)
a1.plot(w.index, v, color=GOOD, lw=2.3)
lab_x = w.index[-1] + pd.Timedelta(days=5)
say(a1, lab_x, h.iloc[-1] + 6, "Hess")
say(a1, lab_x, v.iloc[-1] - 6, "Valero", GOOD)
a2.plot(w.index[w.index <= split], zz[w.index <= split], color=GREY, lw=1.6)
a2.plot(w.index[w.index > split], zz[w.index > split], color=INK, lw=2.1)
for lvl, col in ((2, GOLD), (-2, GOLD), (0, GOOD)):
    a2.axhline(lvl, color=col, lw=1.3, ls=(0, (5, 4)))
for t0, t1, txt in trades:  # P&L above each trade window, clear of the spread line
    say(a2, t0 + (t1 - t0) / 2, 2.7, txt, GOOD, 23, ha="center")
a2.set_xlim(pd.Timestamp("2018-12-26"), pd.Timestamp("2020-07-03"))
a2.set_ylim(-4.6, 3.2)
a2.set_yticks([-2, 0, 2])
a2.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: minus(f"{v:+.0f}σ") if v else "0"))
a2.xaxis.set_major_locator(mdates.MonthLocator((1, 7)))
a2.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
save(f, "c12_hes_vlo")

# ---------------------------------------------------------------- 13 · drawdowns vs the market
f, ax = fig(1150, 680)
clean(ax)
ax.fill_between(d, 100 * dd["spy"], 0, color=GREY, alpha=0.35, lw=0)
ax.plot(d, 100 * dd["spy"], color=MUTED, lw=1.3)
ax.plot(d, 100 * dd["en_unc"], color=GOOD, lw=2.4)
say(ax, pd.Timestamp("2011-09-01"), -38, "S&P 500", MUTED)
say(ax, pd.Timestamp("2012-06-01"), -15, "Energy value chain", GOOD)
ax.set_ylim(-60, 3)
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: minus(f"{v:.0f}%")))
years(ax)
save(f, "c13_drawdown")

# ---------------------------------------------------------------- 14 · stacked on SPY
f, ax = fig(1150, 680)
clean(ax)
for k, col, lw, lab in ((2.5, GOOD, 2.8, "+ 2.5× pairs"), (1.0, GOOD_4, 2.3, "+ 1× pairs"), (0.0, MUTED, 2.2, "SPY alone")):
    e = (1 + s["spy"] + k * s["en_unc"]).cumprod()
    ax.plot(d, e, color=col, lw=lw)
    say(ax, end, e.iloc[-1], lab, col)
ax.set_yscale("log")
ax.set_yticks([0.5, 1, 2, 4, 8])
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mticker.NullFormatter())
years(ax)
save(f, "c14_overlay")

# Max-5 capped overlay on SPY
f, ax = fig(1150, 680)
clean(ax)
for k, col, lw, lab in ((2.5, GOOD, 2.8, "+ 2.5× Max-5 pairs"), (1.0, GOOD_5, 2.3, "+ 1× Max-5 pairs"), (0.0, MUTED, 2.2, "SPY alone")):
    e = (1 + s["spy"] + k * s["en_m5"]).cumprod()
    ax.plot(d, e, color=col, lw=lw)
    nudge_y = 1.07 if k == 2.5 else (0.98 if k == 1.0 else 0.89)
    say(ax, end, e.iloc[-1] * nudge_y, lab, col, 22)
ax.set_yscale("log")
ax.set_yticks([0.5, 1, 2, 4, 8])
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:g}"))
ax.yaxis.set_minor_formatter(mticker.NullFormatter())
years(ax)
save(f, "c14_overlay_m5")

# Leftover from the previous version of the deck
(OUT / "c08_audit_dumbbell.png").unlink(missing_ok=True)

# Inline all referenced chart PNGs as base64 data URIs in presentation.html so it runs standalone
import base64
import re

html_path = ROOT / "presentation.html"
if html_path.exists():
    html_text = html_path.read_text(encoding="utf-8")

    def _embed_rel(rel: str) -> str:
        b64 = base64.b64encode((ROOT / rel).read_bytes()).decode("ascii")
        return f'data-chart="{rel}" src="data:image/png;base64,{b64}"'

    pattern = re.compile(
        r'(?:data-chart="(presentation-assets/charts/[^"]+)"\s+src="data:image/png;base64,[^"]+"|src="(presentation-assets/charts/[^"]+)")'
    )
    new_html, n_sub = pattern.subn(lambda m: _embed_rel(m.group(1) or m.group(2)), html_text)
    html_path.write_text(new_html, encoding="utf-8")
    print(f"inlined {n_sub} standalone charts into presentation.html")
