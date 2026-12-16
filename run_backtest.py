"""Top-level CLI runner for the S&P 100 Point-in-Time Pairs-Trading Backtest (2005-2025).

Usage (offline, bootcamp_env only):
    C:\\Users\\kzhan\\miniconda3\\envs\\bootcamp_env\\python.exe run_backtest.py
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    DEFAULT_PROCESSED_DIR,
    DEFAULT_RAW_DIR,
    DEFAULT_ROOT,
    build_universe_and_panel_from_raw,
    load_raw_bundle,
)
from src.evaluation import build_full_evaluation_report
from src.strategy import run_backtest
from src.tear_sheet import (
    export_all_csv_tables,
    generate_all_figures,
    write_html_tear_sheet,
    write_markdown_tear_sheet,
)
from src.validation import (
    format_build_logs,
    run_hard_fail_validations,
    verify_reproducibility_against_cache,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Execute S&P 100 Point-in-Time Pairs-Trading Backtest & Tear Sheet (2005-2025)."
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_ROOT / "outputs",
        help="Output directory for tear_sheet.md, tear_sheet.html, figures/, and tables/.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=10,
        help="Max parallel worker processes for Cohort Engle-Granger screening.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    t_start = time.time()

    print("[1/5] Loading offline cached raw & processed parquet tables...")
    raw_bundle = load_raw_bundle(DEFAULT_RAW_DIR)
    cached_universe = pd.read_parquet(DEFAULT_RAW_DIR / "universe_40_periods.parquet")
    cached_panel = pd.read_parquet(DEFAULT_PROCESSED_DIR / "panel_2005_2025.parquet")

    print("[2/5] Rebuilding Universe & daily panel in-memory to verify reproducibility & hard-fail checks...")
    built = build_universe_and_panel_from_raw(raw_bundle)
    val_summary = run_hard_fail_validations(
        universe_df=built.universe,
        panel_df=built.panel,
        dsf_df=raw_bundle.dsf_v2,
        drop_logs_df=built.drop_logs,
        active_normal_fills_df=built.active_normal_fills,
    )
    verify_reproducibility_against_cache(
        built=built,
        cached_universe=cached_universe,
        cached_panel=cached_panel,
    )
    print(format_build_logs(built))
    print(
        f"  -> All 5 hard-fail checks & exact cache reproducibility verified: {val_summary}\n"
    )

    print("[3/5] Running Headline Backtest (40 Cohorts, 8-digit Sub-industry, 20 Slots)...")
    t_bt = time.time()
    headline_bt, headline_screens = run_backtest(
        universe_df=cached_universe,
        panel_df=cached_panel,
        variant_name="Headline (gsubind, 12m/6m, EG p-rank)",
        grouping_col="gsubind",
        ranking_mode="eg_pvalue",
        return_screens_cache=True,
        max_workers=args.workers,
    )
    print(
        f"  -> Headline backtest complete in {time.time() - t_bt:.2f}s "
        f"({len(headline_bt.daily_df):,} trading days, {len(headline_bt.trades_df):,} closed trades)."
    )

    print("[4/5] Computing evaluation metrics, regime splits, and 7-row robustness suite...")
    t_ev = time.time()
    report = build_full_evaluation_report(
        headline_bt=headline_bt,
        headline_screens_cache=headline_screens,
        universe_40_df=cached_universe,
        panel_2005_2025_df=cached_panel,
        raw_bundle=raw_bundle,
        max_workers=args.workers,
    )
    print(f"  -> Evaluation & robustness suite complete in {time.time() - t_ev:.2f}s.")

    print("[5/5] Generating minimalist 300-dpi charts, CSV tables, and Markdown/HTML Tear Sheets...")
    out_dir: Path = args.output_dir
    figures_dir = out_dir / "figures"
    tables_dir = out_dir / "tables"

    fig_paths = generate_all_figures(report, figures_dir)
    csv_paths = export_all_csv_tables(report, headline_bt, tables_dir)
    md_path = out_dir / "tear_sheet.md"
    html_path = out_dir / "tear_sheet.html"
    write_markdown_tear_sheet(report, built, md_path)
    write_html_tear_sheet(report, built, fig_paths, html_path)

    m = report.headline_metrics
    print("\n" + "=" * 78)
    print("HEADLINE SUMMARY (2006-01-03 .. 2025-12-31, T = 5,031 TRADING DAYS)")
    print("=" * 78)
    print(f"  Excess CAGR          : {100.0 * float(m['excess_cagr']):+.3f}%")
    print(f"  Collateralized CAGR  : {100.0 * float(m['collateralized_cagr']):+.3f}%")
    print(f"  Annualized Volatility: {100.0 * float(m['ann_vol']):.3f}%")
    print(f"  Annualized Sharpe    : {float(m['sharpe']):+.4f}")
    print(
        f"  Max Drawdown         : {100.0 * float(m['max_dd']):.3f}% "
        f"({m['max_dd_peak_date']} -> {m['max_dd_trough_date']}; {m['max_dd_recovery_date']})"
    )
    print(
        f"  SPY Market Beta      : {float(m['beta_spy']):+.4f} "
        f"(corr = {float(m['corr_spy']):+.4f}, alpha_ann = {100.0 * float(m['alpha_ann']):+.3f}%)"
    )
    print(f"  Figures written      : {len(fig_paths)} -> {figures_dir}")
    print(f"  CSV tables written   : {len(csv_paths)} -> {tables_dir}")
    print(f"  Markdown Tear Sheet  : {md_path}")
    print(f"  HTML Tear Sheet      : {html_path}")
    print(f"  Total elapsed time   : {time.time() - t_start:.1f}s")
    print("=" * 78)


if __name__ == "__main__":
    main()
