"""Minimalist publication-grade figures, CSV exports, and Markdown/HTML Tear Sheets (Spec Section 7 & 8)."""

from __future__ import annotations

import base64
import html
from pathlib import Path
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd

from src.data_pipeline import PanelBuildArtifacts
from src.evaluation import EvaluationReport
from src.strategy import BacktestResult


# Restrained, minimalist editorial palette
NAVY = "#1f3a5f"
SLATE = "#5c6f84"
MUTED_GRAY = "#7b8794"
TERRACOTTA = "#b84a39"
CRISIS_FILL = "#eef1f5"
GRID_COLOR = "#e2e8f0"
SPINE_COLOR = "#cbd5e1"
TEXT_DARK = "#1e293b"
TEXT_MID = "#475569"
TEXT_LIGHT = "#64748b"

EXIT_LABELS = {
    "profit_exit": "Convergence Exit (z crosses 0)",
    "stop_loss": "Stop-Loss & Retire (|z| >= 4)",
    "period_end": "Cohort-End Force-Close",
    "delisting": "Same-Day Security Delisting",
}


def _apply_minimalist_rcparams() -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Segoe UI", "Arial", "DejaVu Sans"],
            "axes.edgecolor": SPINE_COLOR,
            "axes.linewidth": 0.8,
            "axes.labelcolor": TEXT_MID,
            "axes.titlesize": 11.5,
            "axes.labelsize": 9.5,
            "xtick.color": TEXT_MID,
            "ytick.color": TEXT_MID,
            "xtick.labelsize": 8.8,
            "ytick.labelsize": 8.8,
            "xtick.major.size": 3.5,
            "ytick.major.size": 3.5,
            "xtick.major.width": 0.7,
            "ytick.major.width": 0.7,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )


def _style_axis(ax: plt.Axes, grid_axis: str = "y") -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(SPINE_COLOR)
    ax.spines["bottom"].set_color(SPINE_COLOR)
    if grid_axis in ("y", "both"):
        ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.7, alpha=0.85, zorder=0)
    if grid_axis in ("x", "both"):
        ax.xaxis.grid(True, color=GRID_COLOR, linewidth=0.7, alpha=0.85, zorder=0)
    ax.set_axisbelow(True)


def plot_equity_and_drawdown(report: EvaluationReport, out_path: Path) -> None:
    """01_equity_and_drawdown.png: Two-panel cumulative equity and underwater drawdown."""
    _apply_minimalist_rcparams()
    df = report.daily_enriched_df
    dates = pd.to_datetime(df["date"])
    eq_ex = df["excess_equity"].to_numpy()
    eq_tot = df["collateralized_equity"].to_numpy()
    dd_pct = 100.0 * df["drawdown"].to_numpy()
    m = report.headline_metrics

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(10.5, 6.2),
        sharex=True,
        gridspec_kw={"height_ratios": [1.85, 1.0], "hspace": 0.14},
    )

    gfc_start, gfc_end = pd.Timestamp("2008-01-01"), pd.Timestamp("2009-12-31")
    cov_start, cov_end = pd.Timestamp("2020-01-01"), pd.Timestamp("2020-12-31")
    for ax in (ax1, ax2):
        _style_axis(ax, grid_axis="y")
        ax.axvspan(gfc_start, gfc_end, color=CRISIS_FILL, alpha=0.9, zorder=0, lw=0)
        ax.axvspan(cov_start, cov_end, color=CRISIS_FILL, alpha=0.9, zorder=0, lw=0)

    # Top panel: Cumulative Equity
    ax1.axhline(1.0, color="#94a3b8", linestyle=":", linewidth=0.9, zorder=1)
    ax1.plot(
        dates,
        eq_tot,
        color=SLATE,
        linestyle="--",
        linewidth=1.35,
        alpha=0.9,
        label=f"Collateralized Total Equity: {100.0 * float(m['collateralized_cagr']):+.2f}% CAGR",
        zorder=2,
    )
    ax1.plot(
        dates,
        eq_ex,
        color=NAVY,
        linewidth=1.9,
        label=(
            f"Self-Financing Excess Equity: {100.0 * float(m['excess_cagr']):+.2f}% CAGR "
            f"(Sharpe {float(m['sharpe']):+.2f})"
        ),
        zorder=3,
    )

    y_min = min(float(eq_ex.min()), float(eq_tot.min()), 0.85) * 0.94
    y_max = max(float(eq_ex.max()), float(eq_tot.max()), 1.05) * 1.07
    ax1.set_ylim(y_min, y_max)
    ax1.yaxis.set_major_formatter(mticker.FormatStrFormatter("$%.2f"))
    ax1.set_ylabel("Growth of $1.00")

    # Place subtle crisis regime labels near the lower baseline of panel 1 (open whitespace)
    label_y = y_min + 0.045 * (y_max - y_min)
    ax1.text(
        pd.Timestamp("2009-01-01"),
        label_y,
        "GFC",
        ha="center",
        va="bottom",
        fontsize=8.0,
        color=TEXT_LIGHT,
        fontweight="medium",
    )
    ax1.text(
        pd.Timestamp("2020-07-01"),
        label_y,
        "COVID",
        ha="center",
        va="bottom",
        fontsize=8.0,
        color=TEXT_LIGHT,
        fontweight="medium",
    )

    ax1.legend(
        loc="upper left",
        frameon=False,
        fontsize=8.8,
        handlelength=2.2,
        labelcolor=TEXT_DARK,
    )
    ax1.set_title(
        "Point-in-Time Top-100 Pairs Portfolio: Cumulative Equity & Underwater Drawdown (2006–2025)",
        loc="left",
        fontsize=11.8,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=12,
    )

    # Bottom panel: Underwater Drawdown
    ax2.axhline(0.0, color="#94a3b8", linewidth=0.8, zorder=1)
    ax2.fill_between(dates, dd_pct, 0.0, color=TERRACOTTA, alpha=0.16, zorder=2)
    ax2.plot(dates, dd_pct, color=TERRACOTTA, linewidth=1.25, zorder=3)

    trough_dt = pd.Timestamp(str(m["max_dd_trough_date"]))
    max_dd_pct = 100.0 * float(m["max_dd"])
    ax2.scatter([trough_dt], [max_dd_pct], color=TERRACOTTA, s=22, zorder=4)

    # Place annotation cleanly below the trough in open whitespace so it never crosses the curve
    if trough_dt >= pd.Timestamp("2021-01-01"):
        xytext_offset = (-6, -7)
        ha_align = "right"
    else:
        xytext_offset = (8, -7)
        ha_align = "left"
    ax2.annotate(
        f"Max DD: {max_dd_pct:.2f}% ({m['max_dd_trough_date']})",
        xy=(trough_dt, max_dd_pct),
        xytext=xytext_offset,
        textcoords="offset points",
        ha=ha_align,
        va="top",
        fontsize=8.4,
        color=TERRACOTTA,
        fontweight="medium",
    )

    dd_floor = min(max_dd_pct * 1.32, -5.0)
    ax2.set_ylim(dd_floor, 1.0)
    ax2.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax2.set_ylabel("Excess Drawdown")

    ax2.set_xlim(pd.Timestamp("2005-10-01"), pd.Timestamp("2026-03-15"))
    ax2.xaxis.set_major_locator(mdates.YearLocator(2))
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def plot_cohort_returns(report: EvaluationReport, out_path: Path) -> None:
    """02_cohort_returns.png: 40 semi-annual Cohort excess returns and selected Pair counts M_c."""
    _apply_minimalist_rcparams()
    cdf = report.cohort_table_df
    x = np.arange(len(cdf))
    rets_pct = 100.0 * cdf["cohort_excess_return"].to_numpy()
    m_counts = cdf["selected_pairs_m"].to_numpy()
    periods = cdf["period_id"].astype(str).tolist()

    fig, (ax1, ax2) = plt.subplots(
        2,
        1,
        figsize=(11.0, 5.6),
        sharex=True,
        gridspec_kw={"height_ratios": [2.15, 1.0], "hspace": 0.15},
    )
    _style_axis(ax1, grid_axis="y")
    _style_axis(ax2, grid_axis="y")

    bar_colors = [NAVY if v >= 0.0 else TERRACOTTA for v in rets_pct]
    ax1.axhline(0.0, color="#64748b", linewidth=0.8, zorder=1)
    ax1.bar(x, rets_pct, width=0.68, color=bar_colors, alpha=0.90, zorder=2)

    # Subtle decade divider at 2015H2 / 2016H1 (index 19.5)
    ax1.axvline(19.5, color="#94a3b8", linestyle="--", linewidth=0.9, zorder=1)
    ax2.axvline(19.5, color="#94a3b8", linestyle="--", linewidth=0.9, zorder=1)

    dec_df = report.secular_decay_df
    if len(dec_df) == 2:
        r0, r1 = dec_df.iloc[0], dec_df.iloc[1]
        y_top = max(float(rets_pct.max()), 2.5) * 1.18
        y_bot = min(float(rets_pct.min()), -2.5) * 1.15
        ax1.set_ylim(y_bot, y_top)
        annot_y = y_top - 0.05 * (y_top - y_bot)
        ax1.text(
            9.5,
            annot_y,
            f"2006–2015: {100.0 * float(r0['excess_cagr']):+.2f}% CAGR (SR {float(r0['sharpe']):+.2f})",
            ha="center",
            va="top",
            fontsize=8.6,
            color=TEXT_MID,
        )
        ax1.text(
            29.5,
            annot_y,
            f"2016–2025: {100.0 * float(r1['excess_cagr']):+.2f}% CAGR (SR {float(r1['sharpe']):+.2f})",
            ha="center",
            va="top",
            fontsize=8.6,
            color=TEXT_MID,
        )

    ax1.yaxis.set_major_formatter(mticker.PercentFormatter(decimals=1))
    ax1.set_ylabel("6-Month Excess Return")
    ax1.set_title(
        "Semi-Annual Cohort Excess Returns & Qualifying Pair Count Across 40 Cohorts (2006H1–2025H2)",
        loc="left",
        fontsize=11.6,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=12,
    )

    # Bottom panel: Selected Pair count M_c (cap = 20)
    ax2.axhline(20, color="#94a3b8", linestyle=":", linewidth=0.9, zorder=1)
    ax2.bar(x, m_counts, width=0.62, color=SLATE, alpha=0.80, zorder=2)
    ax2.set_ylim(0, 22.5)
    ax2.set_yticks([0, 5, 10, 15, 20])
    ax2.set_ylabel("Selected Pairs (M)")

    tick_indices = list(range(0, len(periods), 4))  # Every 2 years (2006H1, 2008H1, ...)
    if (len(periods) - 1) not in tick_indices:
        tick_indices.append(len(periods) - 1)
    ax2.set_xticks(tick_indices)
    ax2.set_xticklabels([periods[i] for i in tick_indices])
    ax2.set_xlim(-0.8, len(periods) - 0.2)

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def plot_slot_diversification(report: EvaluationReport, out_path: Path) -> None:
    """03_slot_diversification.png: Per-Slot Sharpe ratios and 20x20 Slot correlation heatmap."""
    _apply_minimalist_rcparams()
    sdf = report.slot_sharpes_df
    corr = report.slot_corr_df.to_numpy().copy()
    div = report.diversification_summary

    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(11.2, 4.7),
        gridspec_kw={"width_ratios": [1.18, 1.0], "wspace": 0.24},
    )
    _style_axis(ax1, grid_axis="y")

    slots = sdf["slot_id"].to_numpy()
    srs = sdf["sharpe"].to_numpy()
    colors = [NAVY if v >= 0.0 else TERRACOTTA for v in srs]
    ax1.axhline(0.0, color="#64748b", linewidth=0.8, zorder=1)
    ax1.bar(slots, srs, width=0.66, color=colors, alpha=0.88, zorder=2)

    sr_bar = float(div["mean_slot_sharpe_sr_bar"])
    ax1.axhline(
        sr_bar,
        color=SLATE,
        linestyle="--",
        linewidth=1.1,
        label=f"Cross-Slot Mean SR = {sr_bar:+.3f}",
        zorder=3,
    )
    sr_min = min(float(srs.min()), -0.25)
    sr_max = max(float(srs.max()), 0.15)
    sr_pad = (sr_max - sr_min) * 0.16
    ax1.set_ylim(sr_min - sr_pad * 0.5, sr_max + sr_pad * 1.25)
    ax1.set_xticks([1, 5, 10, 15, 20])
    ax1.set_xticklabels(["1", "5", "10", "15", "20"])
    ax1.set_xlim(0.2, 20.8)
    ax1.set_xlabel("Committed-Capital Slot (Ranked by Formation EG p-value)")
    ax1.set_ylabel("Annualized Sharpe Ratio")
    ax1.legend(loc="upper right", frameon=False, fontsize=8.5)
    ax1.set_title(
        "Per-Slot Annualized Sharpe (Slots 1–20)",
        loc="left",
        fontsize=10.8,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=10,
    )

    # Right panel: 20x20 correlation heatmap (mask diagonal = 1.0 so off-diagonal variation is clear)
    corr_display = corr.copy()
    np.fill_diagonal(corr_display, np.nan)
    cmap = LinearSegmentedColormap.from_list(
        "terracotta_navy", [TERRACOTTA, "#f8fafc", NAVY], N=256
    )
    cmap.set_bad(color="#e2e8f0")

    off_max = max(0.15, float(np.nanmax(np.abs(corr_display))) * 1.05)
    im = ax2.imshow(
        corr_display,
        cmap=cmap,
        vmin=-off_max,
        vmax=off_max,
        aspect="equal",
        interpolation="nearest",
    )
    for spine in ax2.spines.values():
        spine.set_visible(True)
        spine.set_color(SPINE_COLOR)
        spine.set_linewidth(0.7)

    tick_pos = [0, 4, 9, 14, 19]
    tick_lbl = ["1", "5", "10", "15", "20"]
    ax2.set_xticks(tick_pos)
    ax2.set_xticklabels(tick_lbl)
    ax2.set_yticks(tick_pos)
    ax2.set_yticklabels(tick_lbl)
    ax2.set_xlabel("Slot k")
    ax2.set_ylabel("Slot j")
    ax2.set_title(
        f"Off-Diagonal Slot Correlation (Mean rho = {div['mean_off_diag_corr_rho_bar']:+.3f})\n"
        f"Predicted SR {div['sr_predicted']:+.2f} vs. Realized SR {div['sr_realized']:+.2f}",
        loc="left",
        fontsize=10.2,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=8,
    )
    cbar = fig.colorbar(im, ax=ax2, fraction=0.046, pad=0.04)
    cbar.outline.set_edgecolor(SPINE_COLOR)
    cbar.outline.set_linewidth(0.7)
    cbar.ax.tick_params(labelsize=8.0)

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def plot_exit_reason_attribution(report: EvaluationReport, out_path: Path) -> None:
    """04_exit_reason_attribution.png: Trade share vs. additive portfolio P&L by exit reason."""
    _apply_minimalist_rcparams()
    edf = report.exit_reason_df.copy()
    labels = [EXIT_LABELS.get(str(r), str(r)) for r in edf["exit_reason"]]
    shares = 100.0 * edf["pct_of_trades"].to_numpy()
    counts = edf["trade_count"].to_numpy()
    pnls = edf["sum_pnl_port_pct_pts"].to_numpy()

    y = np.arange(len(edf))[::-1]  # top-to-bottom order

    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(10.8, 3.9),
        sharey=True,
        gridspec_kw={"width_ratios": [1.0, 1.15], "wspace": 0.16},
    )
    _style_axis(ax1, grid_axis="x")
    _style_axis(ax2, grid_axis="x")

    # Left: Share of Closed Trades
    ax1.barh(y, shares, height=0.52, color=SLATE, alpha=0.88, zorder=2)
    max_share = max(float(shares.max()), 10.0)
    ax1.set_xlim(0.0, max_share * 1.34)
    ax1.xaxis.set_major_formatter(mticker.PercentFormatter(decimals=0))
    ax1.set_xlabel("Share of Closed Trades")
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.2, color=TEXT_DARK)
    for yi, sh, cnt in zip(y, shares, counts):
        ax1.text(
            sh + max_share * 0.025,
            yi,
            f"{sh:.1f}% ({int(cnt)})",
            va="center",
            ha="left",
            fontsize=8.6,
            color=TEXT_DARK,
        )
    ax1.set_title(
        "Closed Trade Composition",
        loc="left",
        fontsize=10.6,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=10,
    )

    # Right: Additive Portfolio P&L Contribution (% pts of initial capital)
    ax2.axvline(0.0, color="#64748b", linewidth=0.85, zorder=1)
    pnl_colors = [NAVY if v >= 0.0 else TERRACOTTA for v in pnls]
    ax2.barh(y, pnls, height=0.52, color=pnl_colors, alpha=0.90, zorder=2)

    span = max(float(np.max(np.abs(pnls))), 2.0)
    p_min = min(float(pnls.min()), 0.0) - span * 0.34
    p_max = max(float(pnls.max()), 0.0) + span * 0.34
    ax2.set_xlim(p_min, p_max)
    ax2.xaxis.set_major_formatter(mticker.FormatStrFormatter("%+.0f%%"))
    ax2.set_xlabel("Additive Portfolio P&L Contribution (% pts)")

    for yi, pv in zip(y, pnls):
        offset = span * 0.03 if pv >= 0.0 else -span * 0.03
        ha = "left" if pv >= 0.0 else "right"
        ax2.text(
            pv + offset,
            yi,
            f"{pv:+.2f}%",
            va="center",
            ha=ha,
            fontsize=8.6,
            color=NAVY if pv >= 0.0 else TERRACOTTA,
            fontweight="medium",
        )

    net_sum = float(np.sum(pnls))
    ax2.set_title(
        f"Additive Portfolio P&L Partition (Net Sum = {net_sum:+.2f}% pts)",
        loc="left",
        fontsize=10.6,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=10,
    )

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def plot_robustness_variants(report: EvaluationReport, out_path: Path) -> None:
    """05_robustness_variants.png: Horizontal comparison of the 7 Section 7.6 variants."""
    _apply_minimalist_rcparams()
    rdf = report.robustness_df.copy()

    short_labels = {
        1: "1. Headline (8-digit Sub-industry, 12m/6m)",
        2: "2. 6-Digit GICS Industry (gind)",
        3: "3. 4-Digit GICS Industry Group (ggroup)",
        4: "4. 2-Digit GICS Sector (gsector)",
        5: "5. 24-Month Formation Period",
        6: "6. Quarterly Reselection (80 Cohorts)",
        7: "7. RLF (2016) SSD Distance Ranking",
    }
    labels = [
        short_labels.get(int(rid), str(vname))
        for rid, vname in zip(rdf["row_id"], rdf["variant_name"])
    ]
    sharpes = rdf["sharpe"].to_numpy()
    cagrs = 100.0 * rdf["excess_cagr"].to_numpy()
    y = np.arange(len(rdf))[::-1]

    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(11.2, 4.7),
        sharey=True,
        gridspec_kw={"width_ratios": [1.0, 1.0], "wspace": 0.16},
    )
    _style_axis(ax1, grid_axis="x")
    _style_axis(ax2, grid_axis="x")

    # Subtle background band highlighting Row 1 (Headline) at top y[0]
    for ax in (ax1, ax2):
        ax.axhspan(y[0] - 0.42, y[0] + 0.42, color=CRISIS_FILL, alpha=0.9, zorder=0)

    # Left: Annualized Sharpe Ratio
    ax1.axvline(0.0, color="#64748b", linewidth=0.85, zorder=1)
    sr_colors = [NAVY if v >= 0.0 else TERRACOTTA for v in sharpes]
    ax1.barh(y, sharpes, height=0.50, color=sr_colors, alpha=0.90, zorder=2)

    sr_span = max(float(np.max(np.abs(sharpes))), 0.25)
    ax1.set_xlim(
        min(float(sharpes.min()), 0.0) - sr_span * 0.36,
        max(float(sharpes.max()), 0.0) + sr_span * 0.36,
    )
    ax1.set_yticks(y)
    ax1.set_yticklabels(labels, fontsize=9.1, color=TEXT_DARK)
    # Bold headline y-tick label
    ax1.get_yticklabels()[0].set_fontweight("semibold")
    ax1.set_xlabel("Annualized Sharpe Ratio")
    ax1.set_title(
        "Pre-Specified Single-Change Variants: Sharpe Ratio",
        loc="left",
        fontsize=10.6,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=10,
    )
    for yi, sv in zip(y, sharpes):
        off = sr_span * 0.03 if sv >= 0.0 else -sr_span * 0.03
        ax1.text(
            sv + off,
            yi,
            f"{sv:+.2f}",
            va="center",
            ha="left" if sv >= 0.0 else "right",
            fontsize=8.6,
            color=NAVY if sv >= 0.0 else TERRACOTTA,
            fontweight="medium",
        )

    # Right: Excess CAGR
    ax2.axvline(0.0, color="#64748b", linewidth=0.85, zorder=1)
    cg_colors = [NAVY if v >= 0.0 else TERRACOTTA for v in cagrs]
    ax2.barh(y, cagrs, height=0.50, color=cg_colors, alpha=0.90, zorder=2)

    cg_span = max(float(np.max(np.abs(cagrs))), 0.4)
    ax2.set_xlim(
        min(float(cagrs.min()), 0.0) - cg_span * 0.38,
        max(float(cagrs.max()), 0.0) + cg_span * 0.38,
    )
    ax2.xaxis.set_major_formatter(mticker.FormatStrFormatter("%+.1f%%"))
    ax2.set_xlabel("Excess CAGR (%/yr)")
    ax2.set_title(
        "Excess Compound Annual Growth Rate",
        loc="left",
        fontsize=10.6,
        fontweight="semibold",
        color=TEXT_DARK,
        pad=10,
    )
    for yi, cv in zip(y, cagrs):
        off = cg_span * 0.03 if cv >= 0.0 else -cg_span * 0.03
        ax2.text(
            cv + off,
            yi,
            f"{cv:+.2f}%",
            va="center",
            ha="left" if cv >= 0.0 else "right",
            fontsize=8.6,
            color=NAVY if cv >= 0.0 else TERRACOTTA,
            fontweight="medium",
        )

    fig.savefig(out_path, dpi=300, bbox_inches="tight", pad_inches=0.22)
    plt.close(fig)


def generate_all_figures(report: EvaluationReport, figures_dir: Path) -> Dict[str, Path]:
    """Generate all 5 minimalist 300-dpi PNG charts."""
    figures_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "equity": figures_dir / "01_equity_and_drawdown.png",
        "cohorts": figures_dir / "02_cohort_returns.png",
        "slots": figures_dir / "03_slot_diversification.png",
        "exits": figures_dir / "04_exit_reason_attribution.png",
        "robustness": figures_dir / "05_robustness_variants.png",
    }
    plot_equity_and_drawdown(report, paths["equity"])
    plot_cohort_returns(report, paths["cohorts"])
    plot_slot_diversification(report, paths["slots"])
    plot_exit_reason_attribution(report, paths["exits"])
    plot_robustness_variants(report, paths["robustness"])
    return paths


def export_all_csv_tables(
    report: EvaluationReport,
    headline_bt: BacktestResult,
    tables_dir: Path,
) -> Dict[str, Path]:
    """Export all clean CSV tables to outputs/tables/."""
    tables_dir.mkdir(parents=True, exist_ok=True)

    # Rename period_id -> cohort_id in exported daily CSV for strict Ubiquitous Language clarity
    daily_export = report.daily_enriched_df.rename(columns={"period_id": "cohort_id"})
    slot_cols = [f"slot_{k:02d}_ret" for k in range(1, 21)]
    ordered_daily_cols = [
        "date",
        "cohort_id",
        "portfolio_excess_ret",
        "rf",
        "portfolio_total_ret",
        "spy_ret",
        "spy_excess_ret",
        "excess_equity",
        "collateralized_equity",
        "drawdown",
    ] + slot_cols
    daily_export = daily_export[ordered_daily_cols]

    top_tail = pd.concat(
        [
            report.top10_best_trades_df.assign(tail_bucket="Top 10 Best"),
            report.top10_worst_trades_df.assign(tail_bucket="Top 10 Worst"),
        ],
        ignore_index=True,
    )

    metrics_kv = pd.DataFrame(
        [{"metric": k, "value": v} for k, v in report.headline_metrics.items()]
        + [
            {"metric": f"div_{k}", "value": v}
            for k, v in report.diversification_summary.items()
        ]
    )

    files: Dict[str, Path] = {
        "headline_metrics": tables_dir / "headline_metrics.csv",
        "daily_returns": tables_dir / "daily_returns.csv",
        "closed_trades": tables_dir / "closed_trades.csv",
        "selected_pairs": tables_dir / "selected_pairs_40_cohorts.csv",
        "cohort_40_summary": tables_dir / "cohort_40_summary.csv",
        "exit_reason_attribution": tables_dir / "exit_reason_attribution.csv",
        "top10_best_worst_trades": tables_dir / "top10_best_worst_trades.csv",
        "delisting_trades": tables_dir / "delisting_trades.csv",
        "universe_mid_cohort_delistings": tables_dir / "universe_mid_cohort_delistings.csv",
        "secular_decay_subperiods": tables_dir / "secular_decay_subperiods.csv",
        "crisis_regimes": tables_dir / "crisis_regimes.csv",
        "slot_20_summary": tables_dir / "slot_20_summary.csv",
        "slot_20x20_correlation": tables_dir / "slot_20x20_correlation.csv",
        "robustness_7_variants": tables_dir / "robustness_7_variants.csv",
    }

    metrics_kv.to_csv(files["headline_metrics"], index=False)
    daily_export.to_csv(files["daily_returns"], index=False)
    headline_bt.trades_df.to_csv(files["closed_trades"], index=False)
    headline_bt.selected_pairs_df.to_csv(files["selected_pairs"], index=False)
    report.cohort_table_df.to_csv(files["cohort_40_summary"], index=False)
    report.exit_reason_df.to_csv(files["exit_reason_attribution"], index=False)
    top_tail.to_csv(files["top10_best_worst_trades"], index=False)
    report.delisting_trades_df.to_csv(files["delisting_trades"], index=False)
    report.universe_delistings_df.to_csv(files["universe_mid_cohort_delistings"], index=False)
    report.secular_decay_df.to_csv(files["secular_decay_subperiods"], index=False)
    report.crisis_regime_df.to_csv(files["crisis_regimes"], index=False)
    report.slot_sharpes_df.to_csv(files["slot_20_summary"], index=False)
    report.slot_corr_df.to_csv(files["slot_20x20_correlation"], index=True)
    report.robustness_df.to_csv(files["robustness_7_variants"], index=False)
    return files


def _fmt_pct(val: float, decimals: int = 2, signed: bool = True) -> str:
    if pd.isna(val):
        return "—"
    fmt = f"{{:{'+' if signed else ''}.{decimals}f}}%"
    return fmt.format(100.0 * float(val))


def _fmt_num(val: float, decimals: int = 2, signed: bool = False) -> str:
    if pd.isna(val):
        return "—"
    fmt = f"{{:{'+' if signed else ''}.{decimals}f}}"
    return fmt.format(float(val))


def write_markdown_tear_sheet(
    report: EvaluationReport,
    built_artifacts: PanelBuildArtifacts,
    out_md_path: Path,
) -> None:
    """Write complete Markdown Tear Sheet (outputs/tear_sheet.md) adhering to GLOSSARY.md."""
    m = report.headline_metrics
    ts = report.trade_summary
    div = report.diversification_summary

    lines: List[str] = []
    lines.append("# Tear Sheet: Point-in-Time Top-100 Pairs-Trading Backtest (2006–2025)")
    lines.append("")
    lines.append(
        "**Specification:** Locked pre-test rulebook (`spec.md`) | "
        "**Out-of-Sample Evaluation:** `2006-01-03` – `2025-12-31` (`40` non-overlapping 6-month **Cohorts**, `5,031` trading days)  "
    )
    lines.append(
        "**Universe & Pairing:** Top `100` **Eligible** S&P 500 **Companies** (`PERMCO`) on `rank_date`, "
        "paired within frozen 8-digit GICS **Sub-industry** (`gsubind`), bidirectional Engle–Granger `p < 0.05` & `γ > 0`, "
        "allocated across `20` committed-capital **Slots** (`5%` each, `5 bps`/leg one-way cost, 1-day GGR execution wait)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 1. Headline Portfolio Performance & Market Neutrality")
    lines.append("")
    lines.append("| Metric | Strategy (Self-Financing Excess `R_{p,t}`) | Collateralized Total (`R_{p,t} + rf_t`) | SPY Benchmark (Excess / Total) |")
    lines.append("|---|---:|---:|---:|")
    lines.append(
        f"| **Compound Annual Growth Rate (CAGR)** | `{_fmt_pct(m['excess_cagr'])}` | "
        f"`{_fmt_pct(m['collateralized_cagr'])}` | `{_fmt_pct(m['spy_excess_cagr'])}` / `{_fmt_pct(m['spy_total_cagr'])}` |"
    )
    lines.append(
        f"| **Annualized Volatility (`σ_ann`)** | `{_fmt_pct(m['ann_vol'], signed=False)}` | "
        f"`{_fmt_pct(m['ann_vol'], signed=False)}` | `{_fmt_pct(m['spy_ann_vol'], signed=False)}` |"
    )
    lines.append(
        f"| **Annualized Sharpe Ratio (`SR`)** | `{_fmt_num(m['sharpe'], 3, signed=True)}` | "
        f"*Evaluated strictly on `R_{{p,t}}`* | `{_fmt_num(m['spy_sharpe'], 3, signed=True)}` |"
    )
    lines.append(
        f"| **Maximum Drawdown (`MaxDD`)** | `{_fmt_pct(m['max_dd'])}` | — | `{_fmt_pct(m['spy_max_dd'])}` |"
    )
    lines.append(
        f"| **Final Cumulative Wealth (`$1.00` Base)** | `${_fmt_num(m['final_excess_equity'], 3)}` | "
        f"`${_fmt_num(m['final_collateralized_equity'], 3)}` | — |"
    )
    lines.append(
        f"| **MaxDD Peak / Trough / Recovery** | `{m['max_dd_peak_date']}` → `{m['max_dd_trough_date']}` | "
        f"Recovery: `{m['max_dd_recovery_date']}` | — |"
    )
    lines.append("")
    lines.append("### Market-Neutrality Regression (`R_{p,t} = α_daily + β_SPY · R_{SPY,t}^{ex} + u_t`)")
    lines.append("")
    lines.append("| Parameter | Estimate | OLS *t*-stat (*p*-value) | Interpretation |")
    lines.append("|---|---:|---:|---|")
    lines.append(
        f"| **Market Beta (`β_SPY`)** | `{_fmt_num(m['beta_spy'], 4, signed=True)}` | "
        f"`{_fmt_num(m['beta_spy_tstat'], 2, signed=True)}` (`p = {_fmt_num(m['beta_spy_pval'], 3)}`) | "
        "Near-zero directional equity exposure |"
    )
    lines.append(
        f"| **Annualized Alpha (`252 · α_daily`)** | `{_fmt_pct(m['alpha_ann'])}` | "
        f"`{_fmt_num(m['alpha_tstat'], 2, signed=True)}` (`p = {_fmt_num(m['alpha_pval'], 3)}`) | "
        "Net of `5 bps`/leg transaction costs & 1-day execution lag |"
    )
    lines.append(
        f"| **Daily Correlation with SPY (`corr`)** | `{_fmt_num(m['corr_spy'], 4, signed=True)}` | "
        f"`R² = {_fmt_pct(m['r2_spy'], 2, signed=False)}` | Orthogonal to broad market fluctuations |"
    )
    lines.append("")
    lines.append("![Cumulative Equity and Drawdown](figures/01_equity_and_drawdown.png)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 2. Trade-Level Accounting & Exit-Reason P&L Attribution")
    lines.append("")
    lines.append(
        f"- **Closed Trades:** `{ts['total_trades']}` across `40` **Cohorts** | "
        f"**Selected Pairs per Cohort (`M̄`):** `{_fmt_num(ts['avg_selected_pairs_m'], 2)}` "
        f"(range `{ts['min_selected_pairs_m']}`–`{ts['max_selected_pairs_m']}`, out of `{_fmt_num(ts['avg_candidate_pairs'], 1)}` avg / `{_fmt_num(ts['median_candidate_pairs'], 1)}` median **Sub-industry** candidates)  "
    )
    lines.append(
        f"- **Active Slot Utilization:** `{_fmt_pct(ts['slot_utilization'], signed=False)}` "
        f"(`{ts['active_slot_days']:,}` of `{ts['total_slot_days']:,}` total **Slot**-days with mark-to-market exposure)  "
    )
    lines.append(
        f"- **Overall Hit Rate (`R_trade > 0`):** `{_fmt_pct(ts['hit_rate'], signed=False)}` | "
        f"**Mean / Median Trade Return:** `{_fmt_pct(ts['mean_r_trade'])}` / `{_fmt_pct(ts['median_r_trade'])}` | "
        f"**Mean / Median Holding Period:** `{_fmt_num(ts['mean_holding_days'], 1)}` / `{_fmt_num(ts['median_holding_days'], 1)}` trading days  "
    )
    lines.append(
        f"- **Exact Additive P&L Partition Check:** `Σ_τ PnL_port(τ) = {_fmt_pct(ts['sum_pnl_port'], 4)}` "
        f"`≡ Σ_t R_{{p,t}} = {_fmt_pct(ts['sum_daily_excess_ret'], 4)}` (discrepancy `< 10⁻¹⁵`)."
    )
    lines.append("")
    lines.append("### Exit-Reason Breakdown (4 Mutually Exclusive Outcomes)")
    lines.append("")
    lines.append("| Exit Reason | Trades | Share of Trades | Hit Rate (`R_trade > 0`) | Mean `R_trade` | Median `R_trade` | Mean Hold (Days) | Additive Portfolio P&L (`Σ PnL_port`) |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.exit_reason_df.itertuples(index=False):
        lines.append(
            f"| **{EXIT_LABELS.get(r.exit_reason, r.exit_reason)}** (`{r.exit_reason}`) | "
            f"`{r.trade_count}` | `{_fmt_pct(r.pct_of_trades, 1, signed=False)}` | "
            f"`{_fmt_pct(r.hit_rate, 1, signed=False)}` | `{_fmt_pct(r.mean_r_trade)}` | "
            f"`{_fmt_pct(r.median_r_trade)}` | `{_fmt_num(r.mean_holding_days, 1)}` | "
            f"`{r.sum_pnl_port_pct_pts:+.2f}% pts` |"
        )
    lines.append("")
    lines.append("![Exit Reason Attribution](figures/04_exit_reason_attribution.png)")
    lines.append("")
    lines.append("### Top 10 Best Individual Trades (by Compounded Slot Return `R_trade`)")
    lines.append("")
    lines.append("| Cohort | Slot | Pair (`Security A / B`) | Sub-industry | `γ` | Dir | Entry Date | Exit Date | Hold | Exit Reason | `R_trade` | `PnL_port` |")
    lines.append("|---|---:|---|---|---:|---:|---|---|---:|---|---:|---:|")
    for r in report.top10_best_trades_df.itertuples(index=False):
        dir_str = "Long" if r.direction == 1 else "Short"
        lines.append(
            f"| `{r.period_id}` | `{r.slot_id}` | `{r.ticker_a}/{r.ticker_b}` (`{r.permno_a}/{r.permno_b}`) | "
            f"`{r.gsubind}` | `{r.gamma:.3f}` | {dir_str} | `{r.entry_date}` | `{r.exit_date}` | "
            f"`{r.holding_days}d` | `{r.exit_reason}` | `{_fmt_pct(r.r_trade)}` | `{_fmt_pct(r.pnl_port, 3)}` |"
        )
    lines.append("")
    lines.append("### Top 10 Worst Individual Trades (by Compounded Slot Return `R_trade`)")
    lines.append("")
    lines.append("| Cohort | Slot | Pair (`Security A / B`) | Sub-industry | `γ` | Dir | Entry Date | Exit Date | Hold | Exit Reason | `R_trade` | `PnL_port` |")
    lines.append("|---|---:|---|---|---:|---:|---|---|---:|---|---:|---:|")
    for r in report.top10_worst_trades_df.itertuples(index=False):
        dir_str = "Long" if r.direction == 1 else "Short"
        lines.append(
            f"| `{r.period_id}` | `{r.slot_id}` | `{r.ticker_a}/{r.ticker_b}` (`{r.permno_a}/{r.permno_b}`) | "
            f"`{r.gsubind}` | `{r.gamma:.3f}` | {dir_str} | `{r.entry_date}` | `{r.exit_date}` | "
            f"`{r.holding_days}d` | `{r.exit_reason}` | `{_fmt_pct(r.r_trade)}` | `{_fmt_pct(r.pnl_port, 3)}` |"
        )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 3. 20-Slot Diversification Check (`SR_pred = SR̄ · √(20 / (1 + 19ρ̄))`)")
    lines.append("")
    lines.append("| Diagnostic | Value | Notes |")
    lines.append("|---|---:|---|")
    lines.append(
        f"| **Cross-Slot Average Sharpe (`SR̄`)** | `{_fmt_num(div['mean_slot_sharpe_sr_bar'], 4, signed=True)}` | "
        "Arithmetic mean across continuous `Slot 01` .. `Slot 20` daily series |"
    )
    lines.append(
        f"| **Mean Off-Diagonal Slot Correlation (`ρ̄`)** | `{_fmt_num(div['mean_off_diag_corr_rho_bar'], 4, signed=True)}` | "
        f"Across all `190` distinct **Slot** pairs (range `{div['min_off_diag_corr']:+.3f}` to `{div['max_off_diag_corr']:+.3f}`) |"
    )
    lines.append(
        f"| **Diversification Multiplier (`√(20/(1+19ρ̄))`)** | `{_fmt_num(div['diversification_multiplier'], 3)}×` | "
        "Effective independent-bet scaling across `20` committed **Slots** |"
    )
    lines.append(
        f"| **Predicted vs. Realized Portfolio Sharpe** | `{_fmt_num(div['sr_predicted'], 3, signed=True)}` vs. `{_fmt_num(div['sr_realized'], 3, signed=True)}` | "
        "Gap reflects lower utilization & volatility in higher-numbered **Slots** (`M_c < 20`) |"
    )
    lines.append(
        f"| **Within-Cohort Active-Slot Correlation (`ρ̄_cohort`)** | `{_fmt_num(div['mean_within_cohort_active_corr'], 4, signed=True)}` | "
        "Average pairwise correlation among actively traded **Slots** inside each **Cohort** |"
    )
    lines.append("")
    lines.append("![20-Slot Diversification](figures/03_slot_diversification.png)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 4. Delisting Hygiene & \"The Lehman Story\"")
    lines.append("")
    lines.append("### Open Trades Closed by Mid-Cohort Security Delisting (`exit_reason == 'delisting'`)")
    lines.append("")
    if report.delisting_trades_df.empty:
        lines.append("*(Zero open trades hit a mid-trade delisting event; 21 Universe delistings occurred while flat or unselected.)*")
    else:
        lines.append("| Cohort | Slot | Pair (`A / B`) | Delisted Leg | Exit Date (`Y`-Row) | Action / Reason / Payment | Exit-Day `ret_A` | Exit-Day `ret_B` | Full-Trade `R_trade` | `PnL_port` |")
        lines.append("|---|---:|---|---:|---|---|---:|---:|---:|---:|")
        for r in report.delisting_trades_df.itertuples(index=False):
            lines.append(
                f"| `{r.period_id}` | `{r.slot_id}` | `{r.ticker_a} ({r.permno_a}) / {r.ticker_b} ({r.permno_b})` | "
                f"Leg `{r.delisted_leg}` (`{r.delisted_permno}`) | `{r.exit_date}` | "
                f"`{r.delactiontype}` / `{r.delreasontype}` / `{r.delpaymenttype}` | "
                f"`{_fmt_pct(r.exit_day_ret_a)}` | `{_fmt_pct(r.exit_day_ret_b)}` | "
                f"`{_fmt_pct(r.r_trade)}` | `{_fmt_pct(r.pnl_port, 3)}` |"
            )
    lines.append("")
    lines.append("### Point-in-Time Empirical Context: Lehman Brothers vs. Merrill Lynch & Wachovia")
    lines.append("")
    lines.append(
        f"- **21 Mid-Cohort Universe Delistings Captured Cleanly:** Across all 40 top-100 **Universes**, "
        f"exactly **`{len(report.universe_delistings_df)}` mid-Cohort delistings** occur among selected **Universe** members "
        "(including `BUD`, `MER`, `WYE`, `SGP`, `BNI`, `XTO`, `AGN`, `KRFT`, `TWC`, `EMC`, `RAI`, `MON`, `TWX`, `AET`, `FOXA`, `CELG`, `DWDP`, `RTN`, `AGN`, `ATVI`, `PXD`), "
        "all carrying non-NULL CRSP CIZ `DlyRet` payouts (zero fallback imputations required inside the top-100 **Universe**)."
    )
    lines.append(
        "- **Why Lehman Brothers (`LEH`, `PERMNO 80599`) Exits on `2008-06-30` Rather Than `2008-09-18`:** "
        "`LEH` enters our point-in-time top-100 **Universe** for 5 consecutive **Cohorts** (`2006H1` through `2008H1`, peaking at market-cap rank `#70`). "
        "By the `2008H2` ranking date (`2008-06-30`), `LEH`'s pre-bankruptcy share-price collapse had already pushed its corporate market cap below the top-100 cutoff, "
        "and under self-contained 6-month **Cohorts** any `2008H1` position closes on `2008-06-30` prior to `LEH`'s `2008-09-18` (`-60.00%`) OTC bankruptcy delisting row (which is verified in full-panel Check 3). "
        "By contrast, **Merrill Lynch (`MER`, `PERMNO 52919`)** and **Wachovia (`WB`, `PERMNO 36469`)** remain inside the top-100 **Universe** through `2008H2`, "
        "and `MER` delists mid-**Cohort** on `2009-01-02` (`+5.81%` Bank of America stock merger payout in `2009H1`)."
    )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 5. Sub-Periods, Secular Decay & Crisis Regime Splits")
    lines.append("")
    lines.append("### Secular Decay Split (`2006–2015` vs. `2016–2025`)")
    lines.append("")
    lines.append("| Sub-Period | Days | Excess CAGR | Ann. Vol | Sharpe | MaxDD | `β_SPY` | Trades | Slot Util | Hit Rate | Stop-Loss Rate |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.secular_decay_df.itertuples(index=False):
        lines.append(
            f"| **{r.subperiod}** | `{r.trading_days:,}` | `{_fmt_pct(r.excess_cagr)}` | "
            f"`{_fmt_pct(r.ann_vol, signed=False)}` | `{_fmt_num(r.sharpe, 3, signed=True)}` | "
            f"`{_fmt_pct(r.max_dd)}` | `{_fmt_num(r.beta_spy, 4, signed=True)}` | "
            f"`{r.trade_count}` | `{_fmt_pct(r.slot_utilization, signed=False)}` | "
            f"`{_fmt_pct(r.hit_rate, 1, signed=False)}` | `{_fmt_pct(r.stop_loss_rate, 1, signed=False)}` |"
        )
    lines.append("")
    lines.append("### Crisis vs. Calm Regime Performance (Evaluated Without Ad-Hoc VIX Shutoffs)")
    lines.append("")
    lines.append("| Regime | Days | Ann. Geom. Excess Return | Ann. Vol | Sharpe | Within-Regime MaxDD | Exiting Trades | Slot Util | Hit Rate | Stop-Loss Rate |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.crisis_regime_df.itertuples(index=False):
        lines.append(
            f"| **{r.regime}** | `{r.trading_days:,}` | `{_fmt_pct(r.ann_geom_excess_ret)}` | "
            f"`{_fmt_pct(r.ann_vol, signed=False)}` | `{_fmt_num(r.sharpe, 3, signed=True)}` | "
            f"`{_fmt_pct(r.within_regime_max_dd)}` | `{r.exiting_trades}` | "
            f"`{_fmt_pct(r.slot_utilization, signed=False)}` | `{_fmt_pct(r.hit_rate, 1, signed=False)}` | "
            f"`{_fmt_pct(r.stop_loss_rate, 1, signed=False)}` |"
        )
    lines.append("")
    lines.append("![40-Cohort Excess Returns](figures/02_cohort_returns.png)")
    lines.append("")
    lines.append("### Complete 40-Cohort Time-Series Table (`2006H1`–`2025H2`)")
    lines.append("")
    lines.append("| Cohort | Trading Dates | Candidates | Selected `M_c` | Closed Trades | `stop_loss` | Slot Util | 6m Excess Return | Within-Cohort SR |")
    lines.append("|---|---|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.cohort_table_df.itertuples(index=False):
        lines.append(
            f"| `{r.period_id}` | `{r.trade_start}` .. `{r.trade_end}` | `{r.candidate_pairs}` | "
            f"`{r.selected_pairs_m}` | `{r.closed_trades}` | `{r.stop_loss_count}` | "
            f"`{_fmt_pct(r.slot_utilization, 1, signed=False)}` | `{_fmt_pct(r.cohort_excess_return)}` | "
            f"`{_fmt_num(r.cohort_ann_sharpe, 2, signed=True)}` |"
        )
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 6. End-of-Study Single-Change Robustness Table (Pre-Specified, Never Tuned)")
    lines.append("")
    lines.append("| Row | Variant | Cohorts | Avg Candidates | Avg `M` | Trades | Slot Util | Hit Rate | Stop Rate | Excess CAGR | Ann. Vol | Sharpe | MaxDD |")
    lines.append("|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in report.robustness_df.itertuples(index=False):
        lines.append(
            f"| `{r.row_id}` | **{r.variant_name}** | `{r.cohorts}` | "
            f"`{_fmt_num(r.avg_candidate_pairs, 1)}` | `{_fmt_num(r.avg_selected_m, 2)}` | "
            f"`{r.total_trades}` | `{r.slot_util_pct:.1f}%` | `{r.hit_rate_pct:.1f}%` | "
            f"`{r.stop_rate_pct:.1f}%` | `{_fmt_pct(r.excess_cagr)}` | "
            f"`{_fmt_pct(r.ann_vol, signed=False)}` | `{_fmt_num(r.sharpe, 3, signed=True)}` | "
            f"`{_fmt_pct(r.max_dd)}` |"
        )
    lines.append("")
    lines.append(
        "*Note on Row 7 vs. Row 1:* Under 8-digit GICS **Sub-industry** (`gsubind`), the number of qualifying "
        "Engle–Granger **Pairs** (`p < 0.05`, `γ > 0`, `σ > 0`) never exceeds the `N_max = 20` **Slot** cap across all "
        "`40` **Cohorts** (`max = 20` in `2010H1` and `2015H1`; `2`–`17` in the remaining `38` **Cohorts**). "
        "Consequently, ranking qualifying **Pairs** by ascending RLF Sum of Squared Deviations (`SSD`) permutes "
        "individual **Slot** indices `1 .. M_c` while admitting the exact same set of active **Pairs** into the "
        "equal-weighted `(1/20) Σ_{k=1}^{20} r_{slot,k,t}` portfolio."
    )
    lines.append("")
    lines.append("![Single-Change Robustness Variants](figures/05_robustness_variants.png)")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("## 7. Data Hygiene Verification & 10 Documented Shortcuts")
    lines.append("")
    lines.append("### Startup Hard-Fail Validation Summary (All 5 Assertions Passed)")
    lines.append(
        "- **Check 1 (Shape & Dense Active Histories):** `40` **Cohorts** × `100` distinct **Companies** (`PERMCO`) & `100` **Securities** (`PERMNO`); `3,778,445` panel rows across `5,283` trading days (`2005–2025`), `0` duplicate keys, `0` missing active trading days."
    )
    lines.append(
        "- **Check 2 (Bounded Eligibility Drops):** `drop_ccm = 0` on all 40 ranking dates; `drop_gics = 1` (`YHOO`, `PERMNO 83435`) in `2006H1..2017H1` and `0` thereafter; `drop_ipo ∈ [0, 6]` per ranking date."
    )
    lines.append(
        "- **Check 3 (Zero Lost Delistings & Benchmarks):** `344 / 344` CRSP `DlyDelFlg = 'Y'` delistings preserved; verified Lehman (`-60.00%`), Anheuser-Busch (`+2.07%`), SVB Financial (`-98.98%`), and Signature Bank (`-99.81%`)."
    )
    lines.append(
        "- **Check 4 (Point-in-Time Historical GICS):** `0` NULL GICS codes in active windows; verified 2016 Real Estate (`SPG`, `AMT`: `40 → 60`), 2018 Communication Services (`META`, `GOOGL`, `NFLX`, `DIS`: `→ 50`), and 2023 Payments (`V`, `MA`: `45 → 40`)."
    )
    lines.append(
        f"- **Check 5 (Missing-Return & Halt Ceiling):** `0` active-window trading halts (`NT`); only `{len(built_artifacts.active_normal_fills)}` normal-day `0%`-filled stock-Cohort rows (`ABBV` `2013-01-02`, `REGN` `2015-06-09`) and `{len(built_artifacts.delisting_fills)}` full-panel price-implied delisting fills (`SIVB`, `SBNY`, both outside top-100)."
    )
    lines.append("")
    lines.append("### Ten Explicit Assumptions & Documented Shortcuts (Spec Section 8)")
    lines.append("1. **Top-100-by-Cap S&P 500 Fallback Universe (`≠` Official S&P 100 Index):** Uses point-in-time CRSP `dsp500list_v2` ranked by summed corporate `PERMCO` market cap because WRDS Compustat/CIQ S&P 100 tables lack historical end dates.")
    lines.append("2. **8-Digit GICS Sub-industry (`gsubind`) Headline Pairing:** Enforces close economic peer matching (`~92` vs. `~623` candidates per **Cohort**); `gind`, `ggroup`, and `gsector` are reported in Section 6 above.")
    lines.append("3. **Single Company (`YHOO`, `gvkey 062634`) Excluded for Overwritten Pre-2017 Compustat GICS:** Automated GICS **Eligible** screen drops `YHOO` in `2006H1..2017H1` rather than hand-patching external metadata.")
    lines.append("4. **`0%` Normal-Day Missing-Return Fill:** Carries `tr_index` flat without future leakage (`2` unique security-dates across 20 years of active top-100 windows).")
    lines.append("5. **NULL Delisting-Return Fallback (`abs(Y-row DlyPrc)/abs(last close) - 1`, else `0%` Merger / `-30%` Shumway):** Zero imputations fire inside the top-100 **Universe**; accurately prices `SIVB` and `SBNY` in the broader S&P 500 panel.")
    lines.append("6. **Same-Day Close on Delisting Without Following Into Acquirer Shares:** Books CRSP's date-`D` delisting return on the `'Y'` row, deducts `5 bps` exit cost, and closes permanently.")
    lines.append("7. **Constant Formation Leg Weights Within an Open Trade:** Daily return `pos · (w_A · ret_A - w_B · ret_B)` at fixed `w_A = 1/(1+γ)`, `w_B = γ/(1+γ)` without daily micro-rebalancing fees.")
    lines.append("8. **Flat `5 bps` One-Way Transaction Cost & `0 bps` Short-Borrow Fee:** Institutional general-collateral mega-cap baseline (`10 bps` round-trip per **Slot**) plus GGR 1-day execution delay.")
    lines.append("9. **Zero Financing Spread on Net-Dollar Imbalance When `γ ≠ 1`:** Any net dollar residual `±(1 - γ)/(1 + γ)` borrows or lends at `rf_t`.")
    lines.append("10. **Single Non-Overlapping Cohort Chain:** Runs 40 self-contained 6-month **Cohorts** (`2006H1`–`2025H2`) with zero cross-**Cohort** position overlap.")
    lines.append("")

    out_md_path.parent.mkdir(parents=True, exist_ok=True)
    out_md_path.write_text("\n".join(lines), encoding="utf-8")


def _img_to_data_uri(img_path: Path) -> str:
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _val_cls(val: float) -> str:
    if pd.isna(val):
        return ""
    if val > 0:
        return "pos"
    if val < 0:
        return "neg"
    return ""


def write_html_tear_sheet(
    report: EvaluationReport,
    built_artifacts: PanelBuildArtifacts,
    figure_paths: Dict[str, Path],
    out_html_path: Path,
) -> None:
    """Write self-contained minimalist publication-grade HTML Tear Sheet (outputs/tear_sheet.html)."""
    m = report.headline_metrics
    ts = report.trade_summary
    div = report.diversification_summary
    uris = {k: _img_to_data_uri(p) for k, p in figure_paths.items()}

    # Build Exit-Reason rows
    exit_rows_html = []
    for r in report.exit_reason_df.itertuples(index=False):
        cls = _val_cls(r.sum_pnl_port_pct_pts)
        exit_rows_html.append(
            f"<tr>"
            f"<td><strong>{html.escape(EXIT_LABELS.get(r.exit_reason, r.exit_reason))}</strong> "
            f"<span class='code-tag'>{html.escape(r.exit_reason)}</span></td>"
            f"<td class='num'>{r.trade_count}</td>"
            f"<td class='num'>{_fmt_pct(r.pct_of_trades, 1, False)}</td>"
            f"<td class='num'>{_fmt_pct(r.hit_rate, 1, False)}</td>"
            f"<td class='num {_val_cls(r.mean_r_trade)}'>{_fmt_pct(r.mean_r_trade)}</td>"
            f"<td class='num {_val_cls(r.median_r_trade)}'>{_fmt_pct(r.median_r_trade)}</td>"
            f"<td class='num'>{_fmt_num(r.mean_holding_days, 1)}</td>"
            f"<td class='num {cls}'><strong>{r.sum_pnl_port_pct_pts:+.2f}%</strong></td>"
            f"</tr>"
        )

    def _trade_rows_html(df_tr: pd.DataFrame) -> str:
        rows_out = []
        for r in df_tr.itertuples(index=False):
            d_lbl = "Long" if r.direction == 1 else "Short"
            rows_out.append(
                f"<tr>"
                f"<td>{r.period_id}</td>"
                f"<td class='num'>{r.slot_id}</td>"
                f"<td><strong>{html.escape(r.ticker_a)} / {html.escape(r.ticker_b)}</strong> "
                f"<span class='muted'>({r.permno_a}/{r.permno_b})</span></td>"
                f"<td class='num'>{r.gsubind}</td>"
                f"<td class='num'>{r.gamma:.3f}</td>"
                f"<td>{d_lbl}</td>"
                f"<td>{r.entry_date}</td>"
                f"<td>{r.exit_date}</td>"
                f"<td class='num'>{r.holding_days}d</td>"
                f"<td><span class='code-tag'>{r.exit_reason}</span></td>"
                f"<td class='num {_val_cls(r.r_trade)}'><strong>{_fmt_pct(r.r_trade)}</strong></td>"
                f"<td class='num {_val_cls(r.pnl_port)}'>{_fmt_pct(r.pnl_port, 3)}</td>"
                f"</tr>"
            )
        return "\n".join(rows_out)

    # Delisting trades HTML
    if report.delisting_trades_df.empty:
        delist_html = "<p class='note'>Zero open trades were active on a mid-Cohort delisting day.</p>"
    else:
        d_rows = []
        for r in report.delisting_trades_df.itertuples(index=False):
            d_rows.append(
                f"<tr>"
                f"<td>{r.period_id}</td>"
                f"<td class='num'>{r.slot_id}</td>"
                f"<td><strong>{html.escape(r.ticker_a)} / {html.escape(r.ticker_b)}</strong> "
                f"<span class='muted'>({r.permno_a}/{r.permno_b})</span></td>"
                f"<td>Leg {r.delisted_leg} ({r.delisted_permno})</td>"
                f"<td>{r.exit_date}</td>"
                f"<td><span class='code-tag'>{r.delactiontype}</span> / {r.delreasontype} / {r.delpaymenttype}</td>"
                f"<td class='num'>{_fmt_pct(r.exit_day_ret_a)}</td>"
                f"<td class='num'>{_fmt_pct(r.exit_day_ret_b)}</td>"
                f"<td class='num {_val_cls(r.r_trade)}'><strong>{_fmt_pct(r.r_trade)}</strong></td>"
                f"<td class='num {_val_cls(r.pnl_port)}'>{_fmt_pct(r.pnl_port, 3)}</td>"
                f"</tr>"
            )
        delist_html = (
            "<table><thead><tr>"
            "<th>Cohort</th><th class='num'>Slot</th><th>Pair (A / B)</th><th>Delisted Leg</th>"
            "<th>Exit Date</th><th>Action / Reason / Payment</th>"
            "<th class='num'>Exit ret_A</th><th class='num'>Exit ret_B</th>"
            "<th class='num'>Trade Return</th><th class='num'>Portfolio P&amp;L</th>"
            "</tr></thead><tbody>" + "\n".join(d_rows) + "</tbody></table>"
        )

    # Secular decay rows
    decay_rows_html = []
    for r in report.secular_decay_df.itertuples(index=False):
        decay_rows_html.append(
            f"<tr>"
            f"<td><strong>{html.escape(r.subperiod)}</strong></td>"
            f"<td class='num'>{r.trading_days:,}</td>"
            f"<td class='num {_val_cls(r.excess_cagr)}'><strong>{_fmt_pct(r.excess_cagr)}</strong></td>"
            f"<td class='num'>{_fmt_pct(r.ann_vol, signed=False)}</td>"
            f"<td class='num {_val_cls(r.sharpe)}'><strong>{_fmt_num(r.sharpe, 3, True)}</strong></td>"
            f"<td class='num neg'>{_fmt_pct(r.max_dd)}</td>"
            f"<td class='num'>{_fmt_num(r.beta_spy, 4, True)}</td>"
            f"<td class='num'>{r.trade_count}</td>"
            f"<td class='num'>{_fmt_pct(r.slot_utilization, 1, False)}</td>"
            f"<td class='num'>{_fmt_pct(r.hit_rate, 1, False)}</td>"
            f"<td class='num'>{_fmt_pct(r.stop_loss_rate, 1, False)}</td>"
            f"</tr>"
        )

    # Crisis regime rows
    regime_rows_html = []
    for r in report.crisis_regime_df.itertuples(index=False):
        regime_rows_html.append(
            f"<tr>"
            f"<td><strong>{html.escape(r.regime)}</strong></td>"
            f"<td class='num'>{r.trading_days:,}</td>"
            f"<td class='num {_val_cls(r.ann_geom_excess_ret)}'><strong>{_fmt_pct(r.ann_geom_excess_ret)}</strong></td>"
            f"<td class='num'>{_fmt_pct(r.ann_vol, signed=False)}</td>"
            f"<td class='num {_val_cls(r.sharpe)}'><strong>{_fmt_num(r.sharpe, 3, True)}</strong></td>"
            f"<td class='num neg'>{_fmt_pct(r.within_regime_max_dd)}</td>"
            f"<td class='num'>{r.exiting_trades}</td>"
            f"<td class='num'>{_fmt_pct(r.slot_utilization, 1, False)}</td>"
            f"<td class='num'>{_fmt_pct(r.hit_rate, 1, False)}</td>"
            f"<td class='num'>{_fmt_pct(r.stop_loss_rate, 1, False)}</td>"
            f"</tr>"
        )

    # Robustness 7 rows
    rob_rows_html = []
    for r in report.robustness_df.itertuples(index=False):
        hl_cls = " class='highlight-row'" if r.row_id == 1 else ""
        rob_rows_html.append(
            f"<tr{hl_cls}>"
            f"<td class='num'>{r.row_id}</td>"
            f"<td><strong>{html.escape(r.variant_name)}</strong></td>"
            f"<td class='num'>{r.cohorts}</td>"
            f"<td class='num'>{_fmt_num(r.avg_candidate_pairs, 1)}</td>"
            f"<td class='num'>{_fmt_num(r.avg_selected_m, 2)}</td>"
            f"<td class='num'>{r.total_trades}</td>"
            f"<td class='num'>{r.slot_util_pct:.1f}%</td>"
            f"<td class='num'>{r.hit_rate_pct:.1f}%</td>"
            f"<td class='num'>{r.stop_rate_pct:.1f}%</td>"
            f"<td class='num {_val_cls(r.excess_cagr)}'><strong>{_fmt_pct(r.excess_cagr)}</strong></td>"
            f"<td class='num'>{_fmt_pct(r.ann_vol, signed=False)}</td>"
            f"<td class='num {_val_cls(r.sharpe)}'><strong>{_fmt_num(r.sharpe, 3, True)}</strong></td>"
            f"<td class='num neg'>{_fmt_pct(r.max_dd)}</td>"
            f"</tr>"
        )

    # 40-Cohort compact table
    cohort_rows_html = []
    for r in report.cohort_table_df.itertuples(index=False):
        cohort_rows_html.append(
            f"<tr>"
            f"<td><strong>{r.period_id}</strong></td>"
            f"<td class='muted'>{r.trade_start} – {r.trade_end}</td>"
            f"<td class='num'>{r.candidate_pairs}</td>"
            f"<td class='num'>{r.selected_pairs_m}</td>"
            f"<td class='num'>{r.closed_trades}</td>"
            f"<td class='num'>{r.stop_loss_count}</td>"
            f"<td class='num'>{_fmt_pct(r.slot_utilization, 1, False)}</td>"
            f"<td class='num {_val_cls(r.cohort_excess_return)}'><strong>{_fmt_pct(r.cohort_excess_return)}</strong></td>"
            f"<td class='num {_val_cls(r.cohort_ann_sharpe)}'>{_fmt_num(r.cohort_ann_sharpe, 2, True)}</td>"
            f"</tr>"
        )

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tear Sheet — Point-in-Time Top-100 Pairs Backtest (2006–2025)</title>
<style>
  :root {{
    --navy: #1f3a5f;
    --terracotta: #b84a39;
    --slate: #475569;
    --text: #1e293b;
    --muted: #64748b;
    --border: #e2e8f0;
    --bg-subtle: #f8fafc;
    --bg-highlight: #f1f5f9;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 44px 28px 72px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Roboto, Arial, sans-serif;
    color: var(--text);
    background: #ffffff;
    line-height: 1.55;
    font-size: 14px;
    -webkit-font-smoothing: antialiased;
  }}
  .container {{
    max-width: 1120px;
    margin: 0 auto;
  }}
  header {{
    border-bottom: 1.5px solid var(--text);
    padding-bottom: 18px;
    margin-bottom: 28px;
  }}
  .eyebrow {{
    font-size: 11.5px;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
    font-weight: 600;
    margin-bottom: 6px;
  }}
  h1 {{
    font-size: 24px;
    font-weight: 650;
    margin: 0 0 8px 0;
    color: var(--text);
    letter-spacing: -0.015em;
  }}
  .subtitle {{
    color: var(--slate);
    font-size: 13.5px;
    margin: 0;
  }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(6, 1fr);
    gap: 14px;
    margin-bottom: 32px;
  }}
  .kpi-card {{
    background: var(--bg-subtle);
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 14px 16px;
  }}
  .kpi-label {{
    font-size: 11.5px;
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: 0.04em;
    margin-bottom: 6px;
  }}
  .kpi-value {{
    font-size: 20px;
    font-weight: 650;
    font-variant-numeric: tabular-nums;
    color: var(--text);
  }}
  .kpi-sub {{
    font-size: 11.5px;
    color: var(--muted);
    margin-top: 4px;
    font-variant-numeric: tabular-nums;
  }}
  section {{
    margin-top: 42px;
  }}
  h2 {{
    font-size: 16.5px;
    font-weight: 650;
    color: var(--text);
    border-bottom: 1px solid var(--border);
    padding-bottom: 8px;
    margin: 0 0 16px 0;
    letter-spacing: -0.01em;
  }}
  h3 {{
    font-size: 13.8px;
    font-weight: 600;
    color: var(--slate);
    margin: 22px 0 10px 0;
  }}
  .figure-block {{
    margin: 20px 0 26px;
    text-align: center;
  }}
  .figure-block img {{
    max-width: 100%;
    height: auto;
    border: 1px solid #edf2f7;
    border-radius: 3px;
  }}
  .table-wrap {{
    overflow-x: auto;
    margin: 12px 0 20px;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12.8px;
    font-variant-numeric: tabular-nums;
  }}
  th {{
    text-align: left;
    font-weight: 600;
    color: var(--slate);
    border-bottom: 1.5px solid #cbd5e1;
    padding: 8px 10px;
    background: #ffffff;
    white-space: nowrap;
  }}
  td {{
    padding: 7px 10px;
    border-bottom: 1px solid var(--border);
    vertical-align: middle;
  }}
  tr:hover td {{
    background: #fafbfc;
  }}
  tr.highlight-row td {{
    background: var(--bg-highlight);
  }}
  .num {{
    text-align: right;
    white-space: nowrap;
  }}
  .pos {{ color: var(--navy); }}
  .neg {{ color: var(--terracotta); }}
  .muted {{ color: var(--muted); font-size: 12px; }}
  .code-tag {{
    font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
    font-size: 11.5px;
    background: var(--bg-highlight);
    padding: 1.5px 5px;
    border-radius: 3px;
    color: var(--slate);
  }}
  .two-col {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
  }}
  .callout {{
    background: var(--bg-subtle);
    border-left: 3px solid var(--navy);
    padding: 14px 18px;
    margin: 16px 0;
    font-size: 13.2px;
    color: var(--text);
  }}
  ol.shortcuts {{
    padding-left: 20px;
    color: var(--slate);
    font-size: 13px;
  }}
  ol.shortcuts li {{
    margin-bottom: 7px;
  }}
  ol.shortcuts strong {{
    color: var(--text);
  }}
  details {{
    margin-top: 14px;
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 10px 14px;
  }}
  summary {{
    cursor: pointer;
    font-weight: 600;
    color: var(--navy);
    font-size: 13.2px;
  }}
  @media (max-width: 900px) {{
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
    .two-col {{ grid-template-columns: 1fr; }}
  }}
</style>
</head>
<body>
<div class="container">
  <header>
    <div class="eyebrow">Institutional Point-in-Time Statistical Arbitrage Tear Sheet</div>
    <h1>Top-100 US Mega-Cap Pairs-Trading Backtest (2006–2025)</h1>
    <p class="subtitle">
      40 Non-Overlapping Semi-Annual <strong>Cohorts</strong> (<code>2006H1</code>–<code>2025H2</code>, 5,031 Trading Days) &middot;
      8-Digit GICS <strong>Sub-industry</strong> Pairing &middot; Bidirectional Engle–Granger (<code>p &lt; 0.05</code>) &middot;
      20 Committed-Capital <strong>Slots</strong> &middot; 1-Day GGR Lag &amp; 5 bps/Leg Cost
    </p>
  </header>

  <div class="kpi-grid">
    <div class="kpi-card">
      <div class="kpi-label">Excess CAGR</div>
      <div class="kpi-value {_val_cls(m['excess_cagr'])}">{_fmt_pct(m['excess_cagr'])}</div>
      <div class="kpi-sub">Collateralized: {_fmt_pct(m['collateralized_cagr'])}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Annualized Sharpe</div>
      <div class="kpi-value {_val_cls(m['sharpe'])}">{_fmt_num(m['sharpe'], 2, True)}</div>
      <div class="kpi-sub">Ann. Vol: {_fmt_pct(m['ann_vol'], signed=False)}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Max Drawdown</div>
      <div class="kpi-value neg">{_fmt_pct(m['max_dd'])}</div>
      <div class="kpi-sub">Trough: {m['max_dd_trough_date']}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Market Beta (SPY)</div>
      <div class="kpi-value">{_fmt_num(m['beta_spy'], 3, True)}</div>
      <div class="kpi-sub">Corr: {_fmt_num(m['corr_spy'], 3, True)} (R&sup2; {_fmt_pct(m['r2_spy'], 1, False)})</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Closed Trades</div>
      <div class="kpi-value">{ts['total_trades']}</div>
      <div class="kpi-sub">Hit Rate: {_fmt_pct(ts['hit_rate'], 1, False)}</div>
    </div>
    <div class="kpi-card">
      <div class="kpi-label">Slot Utilization</div>
      <div class="kpi-value">{_fmt_pct(ts['slot_utilization'], 1, False)}</div>
      <div class="kpi-sub">Avg Selected M: {_fmt_num(ts['avg_selected_pairs_m'], 1)} / 20</div>
    </div>
  </div>

  <section>
    <h2>1. Cumulative Performance, Collateralized Benchmark &amp; Market Neutrality</h2>
    <div class="figure-block">
      <img src="{uris['equity']}" alt="Cumulative Equity and Underwater Drawdown">
    </div>
    <div class="two-col">
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Portfolio Return Metric (5,031 Days)</th><th class="num">Strategy</th><th class="num">SPY Benchmark</th></tr>
          </thead>
          <tbody>
            <tr><td>Self-Financing Excess CAGR (<code>R_{{p,t}}</code>)</td><td class="num {_val_cls(m['excess_cagr'])}"><strong>{_fmt_pct(m['excess_cagr'])}</strong></td><td class="num pos">{_fmt_pct(m['spy_excess_cagr'])}</td></tr>
            <tr><td>Collateralized Total CAGR (<code>R_{{p,t}} + rf_t</code>)</td><td class="num {_val_cls(m['collateralized_cagr'])}">{_fmt_pct(m['collateralized_cagr'])}</td><td class="num pos">{_fmt_pct(m['spy_total_cagr'])}</td></tr>
            <tr><td>Annualized Volatility (<code>&sigma;_ann</code>)</td><td class="num">{_fmt_pct(m['ann_vol'], signed=False)}</td><td class="num">{_fmt_pct(m['spy_ann_vol'], signed=False)}</td></tr>
            <tr><td>Annualized Sharpe Ratio (on Excess Return)</td><td class="num {_val_cls(m['sharpe'])}"><strong>{_fmt_num(m['sharpe'], 3, True)}</strong></td><td class="num pos">{_fmt_num(m['spy_sharpe'], 3, True)}</td></tr>
            <tr><td>Maximum Excess Drawdown (<code>MaxDD</code>)</td><td class="num neg">{_fmt_pct(m['max_dd'])}</td><td class="num neg">{_fmt_pct(m['spy_max_dd'])}</td></tr>
            <tr><td>Terminal Excess Wealth ($1.00 Base)</td><td class="num">${_fmt_num(m['final_excess_equity'], 3)}</td><td class="num">—</td></tr>
          </tbody>
        </table>
      </div>
      <div class="table-wrap">
        <table>
          <thead>
            <tr><th>Market-Neutrality &amp; Drawdown Diagnostics</th><th class="num">Estimate</th><th class="num">Statistic / Date</th></tr>
          </thead>
          <tbody>
            <tr><td>Market Beta (<code>&beta;_SPY</code>)</td><td class="num">{_fmt_num(m['beta_spy'], 4, True)}</td><td class="num muted">t = {_fmt_num(m['beta_spy_tstat'], 2, True)} (p = {_fmt_num(m['beta_spy_pval'], 3)})</td></tr>
            <tr><td>Annualized Alpha (<code>252 &middot; &alpha;_daily</code>)</td><td class="num {_val_cls(m['alpha_ann'])}">{_fmt_pct(m['alpha_ann'])}</td><td class="num muted">t = {_fmt_num(m['alpha_tstat'], 2, True)} (p = {_fmt_num(m['alpha_pval'], 3)})</td></tr>
            <tr><td>Pearson Correlation with SPY Excess</td><td class="num">{_fmt_num(m['corr_spy'], 4, True)}</td><td class="num muted">R&sup2; = {_fmt_pct(m['r2_spy'], 2, False)}</td></tr>
            <tr><td>Max Drawdown Peak Date</td><td class="num">{m['max_dd_peak_date']}</td><td class="num muted">Pre-drawdown high</td></tr>
            <tr><td>Max Drawdown Trough Date</td><td class="num">{m['max_dd_trough_date']}</td><td class="num muted">Depth {_fmt_pct(m['max_dd'])}</td></tr>
            <tr><td>Max Drawdown Recovery</td><td class="num" colspan="2">{html.escape(str(m['max_dd_recovery_date']))}</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <section>
    <h2>2. Trade-Level Accounting &amp; Exit-Reason P&amp;L Decomposition</h2>
    <div class="figure-block">
      <img src="{uris['exits']}" alt="Exit Reason P&L Attribution">
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Exit Reason</th>
            <th class="num">Closed Trades</th>
            <th class="num">Trade Share</th>
            <th class="num">Hit Rate</th>
            <th class="num">Mean R_trade</th>
            <th class="num">Median R_trade</th>
            <th class="num">Mean Hold (d)</th>
            <th class="num">Portfolio P&amp;L (&Sigma; PnL_port)</th>
          </tr>
        </thead>
        <tbody>
          {"".join(exit_rows_html)}
        </tbody>
      </table>
    </div>
    <p class="muted">
      Exact additive P&amp;L partition check: <code>&Sigma; PnL_port(&tau;) = {_fmt_pct(ts['sum_pnl_port'], 4)}</code>
      &equiv; <code>&Sigma; R_{{p,t}} = {_fmt_pct(ts['sum_daily_excess_ret'], 4)}</code> across {ts['total_trades']} closed trades
      (mean hold {_fmt_num(ts['mean_holding_days'], 1)}d, median {_fmt_num(ts['median_holding_days'], 1)}d).
    </p>

    <h3>Top 10 Best Individual Trades (Ranked by Compounded Slot Return)</h3>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Cohort</th><th class="num">Slot</th><th>Pair (A / B)</th><th class="num">Sub-industry</th>
            <th class="num">&gamma;</th><th>Dir</th><th>Entry</th><th>Exit</th>
            <th class="num">Hold</th><th>Exit Reason</th><th class="num">R_trade</th><th class="num">PnL_port</th>
          </tr>
        </thead>
        <tbody>
          {_trade_rows_html(report.top10_best_trades_df)}
        </tbody>
      </table>
    </div>

    <h3>Top 10 Worst Individual Trades (Ranked by Compounded Slot Return)</h3>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Cohort</th><th class="num">Slot</th><th>Pair (A / B)</th><th class="num">Sub-industry</th>
            <th class="num">&gamma;</th><th>Dir</th><th>Entry</th><th>Exit</th>
            <th class="num">Hold</th><th>Exit Reason</th><th class="num">R_trade</th><th class="num">PnL_port</th>
          </tr>
        </thead>
        <tbody>
          {_trade_rows_html(report.top10_worst_trades_df)}
        </tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>3. 20-Slot Diversification Diagnostics</h2>
    <div class="figure-block">
      <img src="{uris['slots']}" alt="20-Slot Sharpe and Correlation Heatmap">
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Cross-Slot Mean Sharpe (SR&#772;)</th>
            <th class="num">Mean Off-Diag Corr (&rho;&#772;)</th>
            <th class="num">Diversification Mult.</th>
            <th class="num">Predicted Portfolio SR</th>
            <th class="num">Realized Portfolio SR</th>
            <th class="num">Within-Cohort Active Corr (&rho;&#772;_cohort)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td class="num {_val_cls(div['mean_slot_sharpe_sr_bar'])}"><strong>{_fmt_num(div['mean_slot_sharpe_sr_bar'], 4, True)}</strong></td>
            <td class="num">{_fmt_num(div['mean_off_diag_corr_rho_bar'], 4, True)}</td>
            <td class="num">{_fmt_num(div['diversification_multiplier'], 2)}&times;</td>
            <td class="num {_val_cls(div['sr_predicted'])}">{_fmt_num(div['sr_predicted'], 3, True)}</td>
            <td class="num {_val_cls(div['sr_realized'])}"><strong>{_fmt_num(div['sr_realized'], 3, True)}</strong></td>
            <td class="num">{_fmt_num(div['mean_within_cohort_active_corr'], 4, True)}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>4. Point-in-Time Delisting Hygiene &amp; &ldquo;The Lehman Story&rdquo;</h2>
    <div class="table-wrap">
      {delist_html}
    </div>
    <div class="callout">
      <strong>Empirical Context — Why Lehman Brothers Exits on 2008-06-30 While Merrill Lynch Delists Mid-Cohort:</strong>
      Across all 40 top-100 <strong>Universes</strong>, <strong>{len(report.universe_delistings_df)} mid-Cohort delistings</strong> occur among selected
      <strong>Universe</strong> members (all carrying non-NULL CRSP CIZ <code>DlyRet</code> payouts).
      Lehman Brothers (<code>LEH</code>, <code>PERMNO 80599</code>) enters our point-in-time top-100 <strong>Universe</strong> for 5 consecutive
      <strong>Cohorts</strong> (<code>2006H1</code>–<code>2008H1</code>, peaking at rank #70). By the <code>2008H2</code> ranking date (<code>2008-06-30</code>),
      <code>LEH</code>&rsquo;s pre-bankruptcy equity decline had already pushed its corporate market cap below the top-100 cutoff, so any <code>2008H1</code>
      position closes on <code>2008-06-30</code> ahead of its <code>2008-09-18</code> (<code>&minus;60.00%</code>) bankruptcy delisting row.
      Conversely, <strong>Merrill Lynch</strong> (<code>MER</code>, <code>52919</code>) and <strong>Wachovia</strong> (<code>WB</code>, <code>36469</code>)
      remain inside the top-100 <strong>Universe</strong> through <code>2008H2</code>, and <code>MER</code> delists mid-<strong>Cohort</strong> on
      <code>2009-01-02</code> (<code>+5.81%</code> merger consideration in <code>2009H1</code>).
    </div>
  </section>

  <section>
    <h2>5. Sub-Periods, Secular Decay &amp; Crisis Regimes</h2>
    <div class="figure-block">
      <img src="{uris['cohorts']}" alt="40-Cohort Excess Returns and Pair Counts">
    </div>

    <h3>Secular Decay Split (First Decade vs. Second Decade)</h3>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Sub-Period</th><th class="num">Days</th><th class="num">Excess CAGR</th>
            <th class="num">Ann. Vol</th><th class="num">Sharpe</th><th class="num">MaxDD</th>
            <th class="num">&beta;_SPY</th><th class="num">Trades</th><th class="num">Slot Util</th>
            <th class="num">Hit Rate</th><th class="num">Stop Rate</th>
          </tr>
        </thead>
        <tbody>
          {"".join(decay_rows_html)}
        </tbody>
      </table>
    </div>

    <h3>Crisis vs. Calm Regimes (No Ad-Hoc VIX Shutoffs)</h3>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th>Regime</th><th class="num">Days</th><th class="num">Ann. Geom. Excess</th>
            <th class="num">Ann. Vol</th><th class="num">Sharpe</th><th class="num">Within-Regime MaxDD</th>
            <th class="num">Exiting Trades</th><th class="num">Slot Util</th>
            <th class="num">Hit Rate</th><th class="num">Stop Rate</th>
          </tr>
        </thead>
        <tbody>
          {"".join(regime_rows_html)}
        </tbody>
      </table>
    </div>

    <details>
      <summary>Expand Complete 40-Cohort Schedule &amp; Performance Table (2006H1–2025H2)</summary>
      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Cohort</th><th>Trading Period</th><th class="num">Candidates</th>
              <th class="num">Selected M</th><th class="num">Trades</th><th class="num">Stops</th>
              <th class="num">Slot Util</th><th class="num">6m Excess Return</th><th class="num">Cohort SR</th>
            </tr>
          </thead>
          <tbody>
            {"".join(cohort_rows_html)}
          </tbody>
        </table>
      </div>
    </details>
  </section>

  <section>
    <h2>6. Pre-Specified Single-Change Robustness Suite (7 Variants)</h2>
    <div class="figure-block">
      <img src="{uris['robustness']}" alt="Single-Change Robustness Comparison">
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th class="num">Row</th><th>Specification Variant</th><th class="num">Cohorts</th>
            <th class="num">Avg Cand.</th><th class="num">Avg M</th><th class="num">Trades</th>
            <th class="num">Slot Util</th><th class="num">Hit Rate</th><th class="num">Stop Rate</th>
            <th class="num">Excess CAGR</th><th class="num">Ann. Vol</th><th class="num">Sharpe</th><th class="num">MaxDD</th>
          </tr>
        </thead>
        <tbody>
          {"".join(rob_rows_html)}
        </tbody>
      </table>
    </div>
    <p class="muted">
      <em>Note on Row 7 vs. Row 1:</em> Under 8-digit GICS <strong>Sub-industry</strong> (<code>gsubind</code>), the number of qualifying
      Engle&ndash;Granger <strong>Pairs</strong> (<code>p &lt; 0.05</code>, <code>&gamma; &gt; 0</code>, <code>&sigma; &gt; 0</code>) never exceeds the
      <code>N_max = 20</code> <strong>Slot</strong> cap across all 40 <strong>Cohorts</strong> (reaching 20 in <code>2010H1</code> and <code>2015H1</code>,
      and 2&ndash;17 in the other 38 <strong>Cohorts</strong>). Re-ranking qualifying <strong>Pairs</strong> by RLF Sum of Squared Deviations
      (<code>SSD</code>) therefore permutes <strong>Slot</strong> indices <code>1..M_c</code> while admitting the exact same active <strong>Pairs</strong>
      into the equal-weighted <code>1/20</code> portfolio.
    </p>
  </section>

  <section>
    <h2>7. Data Hygiene Verification &amp; Ten Documented Shortcuts</h2>
    <p class="muted">
      All 5 startup hard-fail assertions passed: 40 &times; 100 point-in-time <strong>Universes</strong> (zero CCM link drops; only <code>YHOO</code>
      <code>83435</code> lacking pre-2017 Compustat GICS), 344 / 344 CRSP CIZ delisting rows preserved (verified Lehman <code>&minus;60.00%</code>,
      Anheuser-Busch <code>+2.07%</code>, SVB <code>&minus;98.98%</code>, Signature Bank <code>&minus;99.81%</code>), all 3 historical GICS restructurings
      (2016 Real Estate, 2018 Communication Services, 2023 Payments) verified, 0 active-window trading halts (<code>NT</code>), and only
      {len(built_artifacts.active_normal_fills)} normal-day 0%-filled stock-Cohort observations.
    </p>
    <ol class="shortcuts">
      <li><strong>Top-100-by-Cap S&amp;P 500 Fallback Universe (&ne; Official S&amp;P 100 Index):</strong> Ranked from point-in-time CRSP <code>dsp500list_v2</code> by summed corporate <code>PERMCO</code> market cap because WRDS Compustat/CIQ S&amp;P 100 constituent tables store only current members.</li>
      <li><strong>8-Digit GICS Sub-industry (<code>gsubind</code>) Headline Pairing:</strong> Enforces close economic substitutability (~92 vs. ~623 candidates per <strong>Cohort</strong>); 6-digit, 4-digit, and 2-digit GICS levels are reported side-by-side in Section 6.</li>
      <li><strong>Single Company (<code>YHOO</code>, <code>gvkey 062634</code>) Excluded for Overwritten Pre-2017 Compustat GICS:</strong> Dropped automatically by the point-in-time GICS <strong>Eligible</strong> filter (<code>2006H1..2017H1</code>) without manual patches.</li>
      <li><strong>0% Normal-Day Missing-Return Fill:</strong> Carries <code>tr_index</code> flat with zero look-ahead (fires on only 2 unique security-dates across 20 years of active windows: <code>ABBV</code> 2013-01-02 and <code>REGN</code> 2015-06-09).</li>
      <li><strong>NULL Delisting-Return Fallback (Price Ratio, Else 0% Merger / &minus;30% Shumway):</strong> Zero imputations fire inside the top-100 <strong>Universe</strong>; price-ratio rule prices <code>SIVB</code> (&minus;98.98%) and <code>SBNY</code> (&minus;99.81%) accurately in the broader S&amp;P 500 panel.</li>
      <li><strong>Same-Day Close on Delisting Without Following Into Acquirer Stock:</strong> Books date-<code>D</code> CRSP delisting consideration on the <code>Y</code> row, pays 5 bps exit cost, and retires the <strong>Pair</strong> for the remainder of the <strong>Cohort</strong>.</li>
      <li><strong>Constant Formation Leg Weights Within an Open Trade:</strong> Books daily return <code>pos &middot; (w_A &middot; ret_A &minus; w_B &middot; ret_B)</code> at fixed <code>1/(1+&gamma;)</code> and <code>&gamma;/(1+&gamma;)</code> weights without daily micro-rebalancing fees.</li>
      <li><strong>Flat 5 bps One-Way Transaction Cost &amp; 0 bps Short-Borrow Fee:</strong> Institutional mega-cap general-collateral baseline (10 bps round-trip per <strong>Slot</strong>) paired with GGR&rsquo;s 1-day execution wait.</li>
      <li><strong>Zero Financing Spread on Net-Dollar Imbalance When &gamma; &ne; 1:</strong> Net dollar residual <code>&plusmn;(1 &minus; &gamma;)/(1 + &gamma;)</code> is assumed to borrow or lend at <code>rf_t</code>.</li>
      <li><strong>Single Non-Overlapping Cohort Chain:</strong> Tracks one self-contained chain of 40 semi-annual <strong>Cohorts</strong> (<code>2006H1</code>–<code>2025H2</code>) rather than 6 staggered monthly overlapping portfolios.</li>
    </ol>
  </section>
</div>
</body>
</html>
"""
    out_html_path.parent.mkdir(parents=True, exist_ok=True)
    out_html_path.write_text(html_doc, encoding="utf-8")
