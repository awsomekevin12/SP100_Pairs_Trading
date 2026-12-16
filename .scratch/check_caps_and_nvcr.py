"""Cache Top-20 panel & screens once, then compute NVCR audit + Max 3/4/5 slot-cap metrics."""

from __future__ import annotations

from collections import Counter
import importlib.util
import pickle
import numpy as np
import pandas as pd

from src.data_pipeline import (
    DEFAULT_RAW_DIR,
    DEFAULT_ROOT,
    build_cohort_schedule,
    build_daily_panel,
    load_raw_bundle,
    prepare_clean_ccm,
    prepare_clean_hgic,
)
from src.evaluation import compute_drawdown_stats
from src.strategy import N_SLOTS, filter_superset_screens_by_grouping, run_backtest


def cap_screens_per_permno(
    screens: dict[str, tuple[list[dict], int, int]], max_per_ticker: int
) -> dict[str, tuple[list[dict], int, int]]:
    sort_key = lambda r: (r["eg_pvalue"], r["min_permno"], r["max_permno"])
    out: dict[str, tuple[list[dict], int, int]] = {}
    for pid, (quals, n_cand, n_iso) in screens.items():
        counts: Counter[int] = Counter()
        kept: list[dict] = []
        for rec in sorted(quals, key=sort_key):
            pa, pb = int(rec["permno_a"]), int(rec["permno_b"])
            if counts[pa] < max_per_ticker and counts[pb] < max_per_ticker:
                kept.append(rec)
                counts[pa] += 1
                counts[pb] += 1
                if len(kept) == N_SLOTS:
                    break
        out[pid] = (kept, n_cand, n_iso)
    return out


def summarize_bt(label: str, bt, date_strs: list[str], r_spy: np.ndarray) -> dict:
    r = bt.daily_df["portfolio_excess_ret"].to_numpy(dtype="float64")
    eq, dd, _ = compute_drawdown_stats(r, date_strs)
    max_dd = float(np.min(dd))
    sr = float(np.mean(r) / np.std(r, ddof=1) * np.sqrt(252.0)) if np.std(r, ddof=1) > 0 else 0.0
    cagr = float(eq[-1] ** (252.0 / len(r)) - 1.0)
    beta = float(np.cov(r, r_spy, ddof=1)[0, 1] / np.var(r_spy, ddof=1))
    n_trades = len(bt.trades_df)
    avg_m = float(bt.cohort_summary_df["selected_pairs_m"].mean())
    pos_cohorts = int((bt.cohort_summary_df["cohort_excess_return"] > 0).sum())
    print(
        f"{label:44s} | M={avg_m:4.1f} | posC={pos_cohorts:2d}/40 | trades={n_trades:4d} | "
        f"sum={100*r.sum():+6.2f}% | eq={eq[-1]:.3f} | CAGR={100*cagr:+5.2f}% | SR={sr:+.3f} | "
        f"MaxDD={100*max_dd:6.2f}% | beta={beta:+.4f}",
        flush=True,
    )
    return {
        "label": label,
        "r": r,
        "eq": eq,
        "dd": dd,
        "max_dd": max_dd,
        "sr": sr,
        "cagr": cagr,
        "beta": beta,
        "trades": n_trades,
        "avg_m": avg_m,
        "pos_cohorts": pos_cohorts,
    }


def main() -> None:
    spec = importlib.util.spec_from_file_location(
        "exp", str(DEFAULT_ROOT / ".scratch" / "run_friendly_and_cross_experiments.py")
    )
    exp = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(exp)

    cache_path = DEFAULT_ROOT / ".scratch" / "top20_screens_cache.pkl"
    if cache_path.exists():
        print("Loading cached u_top20, panel, scr_gsec...", flush=True)
        with open(cache_path, "rb") as f:
            u_top20, panel, scr_gsec = pickle.load(f)
    else:
        print("Building u_top20, panel, and scr_gsec (one-time cache)...", flush=True)
        raw = load_raw_bundle()
        extra = pd.read_parquet(DEFAULT_RAW_DIR / "dsf_v2_friendly_extra_2004_2025.parquet")
        snap = pd.read_parquet(DEFAULT_RAW_DIR / "crsp_rank_dates_2005_2025.parquet")
        sp500_pms = set(raw.dsf_v2["permno"].unique())
        comb = pd.concat([raw.dsf_v2, extra[~extra["permno"].isin(sp500_pms)]], ignore_index=True)

        ccm = prepare_clean_ccm(raw.ccmxpf_linktable)
        hgic = prepare_clean_hgic(raw.co_hgic)
        cal = sorted(
            raw.spy.loc[(raw.spy["date"] >= "2004-01-02") & (raw.spy["date"] <= "2025-12-31"), "date"].unique()
        )
        sched12 = build_cohort_schedule(cal, "semi_annual", 12)
        d2i, pmd = exp.build_dense_form_checker(comb, cal)

        target_subs = exp.CORE4_FRIENDLY | exp.OIL_ALL4
        u_top20 = exp.select_expanded_friendly_universe(
            sched12, snap, comb, ccm, hgic, d2i, pmd, target_subs, top_k_per_subind=20
        )
        panel, _, _ = build_daily_panel(comb, u_top20, ccm, hgic, raw.stkdelists, "2005-01-03", "2025-12-31")
        _, scr_gsec = run_backtest(u_top20, panel, "_tmp", "gsector", return_screens_cache=True, max_workers=10)
        with open(cache_path, "wb") as f:
            pickle.dump((u_top20, panel, scr_gsec), f)
        print("Saved cache to", cache_path, flush=True)

    scr_gsub = filter_superset_screens_by_grouping(u_top20, scr_gsec, "gsubind")
    sp100_daily = pd.read_csv(DEFAULT_ROOT / "outputs" / "tables" / "daily_returns.csv")
    date_strs = sp100_daily["date"].astype(str).tolist()
    r_spy = sp100_daily["spy_excess_ret"].to_numpy(dtype="float64")

    # 1. Core-4 Friendly & Hospital Equipment with & without NVCR (PERMNO 15789)
    u_core4 = u_top20[u_top20["gsubind"].isin(exp.CORE4_FRIENDLY)].copy()
    scr_core4 = exp.filter_universe_subset_screens(u_core4, scr_gsub, "gsubind")
    bt_core4 = run_backtest(u_core4, panel, "Core4 Unconstrained", "gsubind", precomputed_screens=scr_core4)

    u_core4_no_nvcr = u_core4[u_core4["permno"] != 15789].copy()
    scr_core4_no_nvcr = exp.filter_universe_subset_screens(u_core4_no_nvcr, scr_gsub, "gsubind")
    bt_core4_no_nvcr = run_backtest(
        u_core4_no_nvcr, panel, "Core4 Ex-NVCR (refilled)", "gsubind", precomputed_screens=scr_core4_no_nvcr
    )

    u_hce = u_top20[u_top20["gsubind"] == "35101010"].copy()
    scr_hce = exp.filter_universe_subset_screens(u_hce, scr_gsub, "gsubind")
    bt_hce = run_backtest(u_hce, panel, "HCE Unconstrained", "gsubind", precomputed_screens=scr_hce)

    u_hce_no_nvcr = u_hce[u_hce["permno"] != 15789].copy()
    scr_hce_no_nvcr = exp.filter_universe_subset_screens(u_hce_no_nvcr, scr_gsub, "gsubind")
    bt_hce_no_nvcr = run_backtest(
        u_hce_no_nvcr, panel, "HCE Ex-NVCR (refilled)", "gsubind", precomputed_screens=scr_hce_no_nvcr
    )

    # 2. Energy Value-Chain Unconstrained & Max 5 / 4 / 3 / 2 slots/ticker (refilled) & Ex-top-1 ticker
    u_oil4 = u_top20[u_top20["gsubind"].isin(exp.OIL_ALL4)].copy()
    scr_energy = exp.filter_cross_subindustry_screens(
        u_oil4, exp.filter_universe_subset_screens(u_oil4, scr_gsec, "gsector")
    )
    bt_energy = run_backtest(u_oil4, panel, "Energy Unconstrained", "gsector", precomputed_screens=scr_energy)

    print("\n=== SUMMARY METRICS (PROPER WALK-FORWARD SLOT REFILL) ===", flush=True)
    summarize_bt("Core-4 Friendly (Unconstrained)", bt_core4, date_strs, r_spy)
    summarize_bt("Core-4 Friendly (Ex-NVCR, refilled)", bt_core4_no_nvcr, date_strs, r_spy)
    for cap in (5, 4, 3):
        bt_c = run_backtest(
            u_core4, panel, f"Core4 Max-{cap}", "gsubind", precomputed_screens=cap_screens_per_permno(scr_core4, cap)
        )
        summarize_bt(f"Core-4 Friendly (Max {cap} slots/ticker)", bt_c, date_strs, r_spy)

    print("-" * 120, flush=True)
    summarize_bt("Hospital Equipment (Unconstrained)", bt_hce, date_strs, r_spy)
    summarize_bt("Hospital Equipment (Ex-NVCR, refilled)", bt_hce_no_nvcr, date_strs, r_spy)
    for cap in (5, 4, 3):
        bt_h = run_backtest(
            u_hce, panel, f"HCE Max-{cap}", "gsubind", precomputed_screens=cap_screens_per_permno(scr_hce, cap)
        )
        summarize_bt(f"Hospital Equipment (Max {cap} slots/ticker)", bt_h, date_strs, r_spy)

    print("-" * 120, flush=True)
    summarize_bt("Energy Value-Chain (Unconstrained)", bt_energy, date_strs, r_spy)
    for cap in (5, 4, 3, 2):
        bt_e = run_backtest(
            u_oil4, panel, f"Energy Max-{cap}", "gsector", precomputed_screens=cap_screens_per_permno(scr_energy, cap)
        )
        summarize_bt(f"Energy Value-Chain (Max {cap} slots/ticker)", bt_e, date_strs, r_spy)

    for name, bt in [("Core-4", bt_core4), ("HCE", bt_hce), ("Energy", bt_energy)]:
        tdf = bt.trades_df
        tkr_pnl: Counter[str] = Counter()
        tkr_pm: dict[str, int] = {}
        for _, row in tdf.iterrows():
            tkr_pnl[str(row["ticker_a"])] += float(row["pnl_port"])
            tkr_pnl[str(row["ticker_b"])] += float(row["pnl_port"])
            tkr_pm[str(row["ticker_a"])] = int(row["permno_a"])
            tkr_pm[str(row["ticker_b"])] = int(row["permno_b"])
        top3 = tkr_pnl.most_common(3)
        print(f"\nTop 3 tickers in {name} (closed-trade pnl_port involvement):", flush=True)
        for tk, val in top3:
            print(f"  {tk:6s} (permno {tkr_pm[tk]}): {100*val:+.2f}%", flush=True)

    en_pm_pnl: Counter[int] = Counter()
    for _, row in bt_energy.trades_df.iterrows():
        en_pm_pnl[int(row["permno_a"])] += float(row["pnl_port"])
        en_pm_pnl[int(row["permno_b"])] += float(row["pnl_port"])
    top1_pm, _ = en_pm_pnl.most_common(1)[0]
    u_oil_no_top1 = u_oil4[u_oil4["permno"] != top1_pm].copy()
    scr_en_no_top1 = exp.filter_cross_subindustry_screens(
        u_oil_no_top1, exp.filter_universe_subset_screens(u_oil_no_top1, scr_gsec, "gsector")
    )
    bt_en_no_top1 = run_backtest(
        u_oil_no_top1, panel, "Energy Ex-Top1", "gsector", precomputed_screens=scr_en_no_top1
    )
    summarize_bt(f"Energy Value-Chain (Ex-#1 Ticker pm={top1_pm})", bt_en_no_top1, date_strs, r_spy)

    # Pure Energy Value-Chain overlay on SPY (1.0x and 2.5x, unconstrained & Max-4 slots/ticker)
    r_en = bt_energy.daily_df["portfolio_excess_ret"].to_numpy(dtype="float64")
    bt_en_m4 = run_backtest(
        u_oil4, panel, "Energy Max-4", "gsector", precomputed_screens=cap_screens_per_permno(scr_energy, 4)
    )
    r_en_m4 = bt_en_m4.daily_df["portfolio_excess_ret"].to_numpy(dtype="float64")
    for tag, r_slv in [("Unconstrained Energy", r_en), ("Max-4 Cap Energy", r_en_m4)]:
        for lev in (1.0, 2.0, 2.5):
            rp = r_spy + lev * r_slv
            sr_p = float(np.mean(rp) / np.std(rp, ddof=1) * np.sqrt(252.0))
            cagr_p = float(np.prod(1.0 + rp) ** (252.0 / len(rp)) - 1.0)
            print(f"SPY + {lev:.1f}x {tag:22s} | CAGR={100*cagr_p:+6.2f}% | SR={sr_p:.3f}", flush=True)


if __name__ == "__main__":
    main()
