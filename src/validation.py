"""Hard-fail data validation and reproducibility checks (Spec Section 4).

Enforces all five mandatory Section 4.2 assertions, verifies exact reproducibility
against the cached `universe_40_periods.parquet` and `panel_2005_2025.parquet`
files without overwriting them, and prints Section 3.4 drop logs + Section 4.3's
two mandatory logged fill lists.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import numpy as np
import pandas as pd

from src.data_pipeline import PanelBuildArtifacts


BENCHMARK_DELISTINGS = [
    ("Lehman Brothers", 80599, "2008-09-18", -0.6000),
    ("Anheuser-Busch", 59184, "2008-11-18", 0.020706),
    ("SVB Financial", 11786, "2023-03-13", -0.989840),
    ("Signature Bank", 90090, "2023-03-13", -0.998143),
]


def run_hard_fail_validations(
    universe_df: pd.DataFrame,
    panel_df: pd.DataFrame,
    dsf_df: pd.DataFrame,
    drop_logs_df: Optional[pd.DataFrame] = None,
    active_normal_fills_df: Optional[pd.DataFrame] = None,
    expected_cohorts: int = 40,
    panel_start_date: str = "2005-01-03",
    panel_end_date: str = "2025-12-31",
) -> Dict[str, object]:
    """Enforce all 5 hard-fail checks in Spec Section 4.2.

    Raises AssertionError immediately on any violation.
    """
    # -------------------------------------------------------------------------
    # Check 1: Clean Shape & Dense Active Histories
    # -------------------------------------------------------------------------
    n_periods = universe_df["period_id"].nunique()
    assert n_periods == expected_cohorts, (
        f"Check 1 failed: expected {expected_cohorts} Cohorts, found {n_periods}"
    )
    per_cohort_counts = universe_df.groupby("period_id").agg(
        n_rows=("permno", "size"),
        n_permco=("permco", "nunique"),
        n_permno=("permno", "nunique"),
    )
    bad_cohorts = per_cohort_counts.loc[
        (per_cohort_counts["n_rows"] != 100)
        | (per_cohort_counts["n_permco"] != 100)
        | (per_cohort_counts["n_permno"] != 100)
    ]
    assert bad_cohorts.empty, (
        f"Check 1 failed: Cohort counts != 100:\n{bad_cohorts}"
    )

    dup_count = int(panel_df.duplicated(subset=["date", "permno"]).sum())
    assert dup_count == 0, f"Check 1 failed: {dup_count} duplicate (date, permno) rows"

    ret_arr = panel_df["ret"].to_numpy()
    tr_arr = panel_df["tr_index"].to_numpy()
    assert np.isfinite(ret_arr).all(), "Check 1 failed: NULL/NaN/inf in panel.ret"
    assert np.isfinite(tr_arr).all(), "Check 1 failed: NULL/NaN/inf in panel.tr_index"
    assert ((tr_arr > 0.0) | (ret_arr == -1.0)).all(), (
        "Check 1 failed: non-positive tr_index without ret == -1.0"
    )

    # Dense trading calendar check across all Cohort members
    cal_dates = np.array(sorted(panel_df["date"].unique()), dtype="U10")
    date_to_idx = {str(d): i for i, d in enumerate(cal_dates)}

    # Group panel dates and GICS null status per permno for fast active-window checks
    delist_rows = panel_df.loc[panel_df["delisted_flag"], ["permno", "date"]]
    delist_map = dict(zip(delist_rows["permno"], delist_rows["date"]))

    # Map each permno to sorted array of calendar indices present in panel_df
    p_sorted = panel_df.sort_values(["permno", "date"], kind="mergesort")
    pm_vals = p_sorted["permno"].to_numpy()
    dt_idx_vals = np.array([date_to_idx[d] for d in p_sorted["date"]], dtype="int64")
    gics_null_vals = (
        p_sorted["gsector"].isna()
        | p_sorted["ggroup"].isna()
        | p_sorted["gind"].isna()
        | p_sorted["gsubind"].isna()
    ).to_numpy()

    split_pts = np.flatnonzero(np.diff(pm_vals) != 0) + 1
    unique_pms = pm_vals[np.r_[0, split_pts]]
    pm_date_indices = dict(zip(unique_pms, np.split(dt_idx_vals, split_pts)))
    pm_gics_nulls = dict(zip(unique_pms, np.split(gics_null_vals, split_pts)))

    u_check = universe_df[
        ["period_id", "permno", "form_start", "rank_date", "trade_start", "trade_end"]
    ].copy()
    u_check["fs"] = pd.to_datetime(u_check["form_start"]).dt.strftime("%Y-%m-%d")
    u_check["rd"] = pd.to_datetime(u_check["rank_date"]).dt.strftime("%Y-%m-%d")
    u_check["ts"] = pd.to_datetime(u_check["trade_start"]).dt.strftime("%Y-%m-%d")
    u_check["te"] = pd.to_datetime(u_check["trade_end"]).dt.strftime("%Y-%m-%d")

    missing_active_days = 0
    active_gics_null_rows = 0

    for r in u_check.itertuples(index=False):
        pm = int(r.permno)
        idx_arr = pm_date_indices.get(pm)
        assert idx_arr is not None, f"Check 1 failed: permno {pm} absent from panel"
        gnull_arr = pm_gics_nulls[pm]

        fs_i = date_to_idx[str(r.fs)]
        rd_i = date_to_idx[str(r.rd)]
        ts_i = date_to_idx[str(r.ts)]
        del_dt = delist_map.get(pm)
        eff_end_s = (
            min(str(r.te), str(del_dt)) if del_dt is not None else str(r.te)
        )
        eff_end_i = date_to_idx[eff_end_s]

        # Formation density [form_start .. rank_date]
        pos_fs = int(np.searchsorted(idx_arr, fs_i, side="left"))
        pos_rd = int(np.searchsorted(idx_arr, rd_i, side="right"))
        expected_form_len = rd_i - fs_i + 1
        actual_form_len = pos_rd - pos_fs
        if actual_form_len != expected_form_len:
            missing_active_days += expected_form_len - actual_form_len

        # Trading density [trade_start .. min(trade_end, delist_date)]
        if eff_end_i >= ts_i:
            pos_ts = int(np.searchsorted(idx_arr, ts_i, side="left"))
            pos_te = int(np.searchsorted(idx_arr, eff_end_i, side="right"))
            expected_trade_len = eff_end_i - ts_i + 1
            actual_trade_len = pos_te - pos_ts
            if actual_trade_len != expected_trade_len:
                missing_active_days += expected_trade_len - actual_trade_len
        else:
            pos_te = pos_rd

        # Full active interval [form_start .. min(trade_end, delist_date)] GICS completeness
        pos_end = int(np.searchsorted(idx_arr, eff_end_i, side="right"))
        active_gics_null_rows += int(gnull_arr[pos_fs:pos_end].sum())

    assert missing_active_days == 0, (
        f"Check 1 failed: {missing_active_days} missing trading days in active intervals"
    )

    # -------------------------------------------------------------------------
    # Check 2: Bounded Eligibility Drops on Every rank_date
    # -------------------------------------------------------------------------
    if drop_logs_df is not None:
        assert (drop_logs_df["drop_ccm"] == 0).all(), (
            f"Check 2 failed: non-zero drop_ccm:\n"
            f"{drop_logs_df.loc[drop_logs_df['drop_ccm'] != 0]}"
        )
        assert (drop_logs_df["drop_gics"] <= 1).all(), (
            f"Check 2 failed: drop_gics > 1:\n"
            f"{drop_logs_df.loc[drop_logs_df['drop_gics'] > 1]}"
        )
        non_empty_gics_drops = drop_logs_df.loc[
            drop_logs_df["dropped_gics_permnos"] != "", "dropped_gics_permnos"
        ]
        for val in non_empty_gics_drops:
            assert val == "83435", (
                f"Check 2 failed: unexpected GICS drop permno {val} (only 83435 YHOO allowed)"
            )
        assert (drop_logs_df["drop_ipo"] <= 10).all(), (
            f"Check 2 failed: drop_ipo > 10:\n"
            f"{drop_logs_df.loc[drop_logs_df['drop_ipo'] > 10]}"
        )

    # -------------------------------------------------------------------------
    # Check 3: Zero Lost Delistings & Four Benchmark Event Assertions
    # -------------------------------------------------------------------------
    dsf_slice = dsf_df.loc[
        (dsf_df["dlycaldt"] >= panel_start_date)
        & (dsf_df["dlycaldt"] <= panel_end_date)
    ]
    raw_delist_count = int((dsf_slice["dlydelflg"] == "Y").sum())
    panel_delist_count = int(panel_df["delisted_flag"].sum())
    assert panel_delist_count == raw_delist_count, (
        f"Check 3 failed: panel delistings ({panel_delist_count}) != "
        f"dsf_v2 'Y' rows ({raw_delist_count})"
    )

    delist_lookup = panel_df.loc[panel_df["delisted_flag"]].set_index(
        ["permno", "date"]
    )["ret"]
    for label, pm, dt, expected_ret in BENCHMARK_DELISTINGS:
        assert (pm, dt) in delist_lookup.index, (
            f"Check 3 failed: benchmark delisting {label} ({pm}, {dt}) missing"
        )
        actual_ret = float(delist_lookup.loc[(pm, dt)])
        assert abs(actual_ret - expected_ret) <= 0.0005, (
            f"Check 3 failed: {label} ({pm}, {dt}) ret={actual_ret:.6f}, "
            f"expected {expected_ret:.6f} (+/- 0.0005)"
        )

    # -------------------------------------------------------------------------
    # Check 4: Complete Active-Window GICS & Three Historical GICS Reshuffles
    # -------------------------------------------------------------------------
    assert active_gics_null_rows == 0, (
        f"Check 4 failed: {active_gics_null_rows} NULL GICS rows inside active intervals"
    )

    # Build quick point-in-time gsector lookup on specific historical dates
    # Note: American Tower (AMT) has CRSP permno=86111 (85914 in spec prose is BBY).
    reshuffle_dates = {
        "2016-06-30",
        "2016-12-30",
        "2018-06-29",
        "2018-12-31",
        "2022-12-30",
        "2023-06-30",
    }
    reshuffle_permnos = {80100, 86111, 13407, 90319, 89393, 26403, 92611, 91233}
    gsec_sub = (
        panel_df.loc[
            panel_df["date"].isin(reshuffle_dates)
            & panel_df["permno"].isin(reshuffle_permnos),
            ["permno", "date", "gsector"],
        ]
        .set_index(["permno", "date"])["gsector"]
        .to_dict()
    )

    # 2016 Real Estate split (40 -> 60): SPG (80100), AMT (86111)
    for pm in (80100, 86111):
        assert gsec_sub.get((pm, "2016-06-30")) == "40", (
            f"Check 4 failed: permno {pm} 2016-06-30 gsector != '40'"
        )
        assert gsec_sub.get((pm, "2016-12-30")) == "60", (
            f"Check 4 failed: permno {pm} 2016-12-30 gsector != '60'"
        )

    # 2018 Communication Services creation (-> 50): META (13407), GOOGL (90319), NFLX (89393), DIS (26403)
    for pm in (13407, 90319, 89393, 26403):
        assert gsec_sub.get((pm, "2018-06-29")) in {"45", "25"}, (
            f"Check 4 failed: permno {pm} 2018-06-29 gsector not in {{'45','25'}}"
        )
        assert gsec_sub.get((pm, "2018-12-31")) == "50", (
            f"Check 4 failed: permno {pm} 2018-12-31 gsector != '50'"
        )

    # 2023 Transaction & Payment Processing move (45 -> 40): V (92611), MA (91233)
    for pm in (92611, 91233):
        assert gsec_sub.get((pm, "2022-12-30")) == "45", (
            f"Check 4 failed: permno {pm} 2022-12-30 gsector != '45'"
        )
        assert gsec_sub.get((pm, "2023-06-30")) == "40", (
            f"Check 4 failed: permno {pm} 2023-06-30 gsector != '40'"
        )

    # -------------------------------------------------------------------------
    # Check 5: Active-Window Missing-Return & Halt Ceiling
    # -------------------------------------------------------------------------
    nt_rows = dsf_slice.loc[
        dsf_slice["dlyretmissflg"] == "NT", ["permno", "dlycaldt"]
    ]
    active_nt_count = 0
    if not nt_rows.empty:
        nt_merged = u_check.merge(nt_rows, on="permno", how="inner")
        for r in nt_merged.itertuples(index=False):
            del_dt = delist_map.get(int(r.permno))
            eff_end_s = (
                min(str(r.te), str(del_dt)) if del_dt is not None else str(r.te)
            )
            if str(r.fs) <= str(r.dlycaldt) <= eff_end_s:
                active_nt_count += 1
    assert active_nt_count == 0, (
        f"Check 5 failed: {active_nt_count} trading-halt ('NT') rows in active windows"
    )

    if active_normal_fills_df is not None:
        fill_count = len(active_normal_fills_df)
        assert fill_count <= 10, (
            f"Check 5 failed: {fill_count} active-window 0% fills exceeds ceiling 10"
        )
    else:
        # Compute from dsf_slice directly when validating pre-cached parquet
        null_n_rows = dsf_slice.loc[
            (dsf_slice["dlydelflg"] == "N") & dsf_slice["dlyret"].isna(),
            ["permno", "dlycaldt"],
        ]
        fill_count = 0
        if not null_n_rows.empty:
            nm = u_check.merge(null_n_rows, on="permno", how="inner")
            for r in nm.itertuples(index=False):
                del_dt = delist_map.get(int(r.permno))
                eff_end_s = (
                    min(str(r.te), str(del_dt)) if del_dt is not None else str(r.te)
                )
                if str(r.fs) <= str(r.dlycaldt) <= eff_end_s:
                    fill_count += 1
        assert fill_count <= 10, (
            f"Check 5 failed: {fill_count} active-window 0% fills exceeds ceiling 10"
        )

    return {
        "n_periods": n_periods,
        "panel_rows": len(panel_df),
        "unique_permnos": int(panel_df["permno"].nunique()),
        "trading_days": len(cal_dates),
        "delisting_count": panel_delist_count,
        "active_normal_fill_count": fill_count,
        "active_nt_count": active_nt_count,
    }


def verify_reproducibility_against_cache(
    built: PanelBuildArtifacts,
    cached_universe: pd.DataFrame,
    cached_panel: pd.DataFrame,
) -> None:
    """Assert exact column, row, key, and numerical agreement with cached parquet files."""
    assert list(built.universe.columns) == list(cached_universe.columns), (
        f"Universe columns mismatch: {list(built.universe.columns)} vs "
        f"{list(cached_universe.columns)}"
    )
    assert len(built.universe) == len(cached_universe), (
        f"Universe length mismatch: {len(built.universe)} vs {len(cached_universe)}"
    )
    pd.testing.assert_frame_equal(
        built.universe,
        cached_universe,
        check_dtype=True,
        check_exact=False,
        rtol=1e-12,
        atol=1e-12,
    )

    assert list(built.panel.columns) == list(cached_panel.columns), (
        f"Panel columns mismatch: {list(built.panel.columns)} vs "
        f"{list(cached_panel.columns)}"
    )
    assert len(built.panel) == len(cached_panel), (
        f"Panel length mismatch: {len(built.panel)} vs {len(cached_panel)}"
    )
    pd.testing.assert_frame_equal(
        built.panel,
        cached_panel,
        check_dtype=True,
        check_exact=False,
        rtol=1e-12,
        atol=1e-12,
    )


def format_build_logs(built: PanelBuildArtifacts) -> str:
    """Format Section 3.4 eligibility drop logs and Section 4.3 mandatory fill lists."""
    lines: List[str] = []
    lines.append("=" * 78)
    lines.append("SECTION 3.4 ELIGIBILITY DROP LOGS (40 COHORT RANKING DATES)")
    lines.append("=" * 78)
    for r in built.drop_logs.itertuples(index=False):
        gics_note = (
            f" [dropped GICS permno={r.dropped_gics_permnos} ({r.dropped_gics_tickers})]"
            if r.drop_gics > 0
            else ""
        )
        ipo_note = (
            f" [IPO/spinoff: {r.dropped_ipo_tickers}]" if r.drop_ipo > 0 else ""
        )
        lines.append(
            f"  {r.period_id} (rank_date={r.rank_date}): "
            f"active_SP500={r.active_sp500_companies:3d} | "
            f"drop_ipo={r.drop_ipo:2d}, drop_ccm={r.drop_ccm:1d}, drop_gics={r.drop_gics:1d} | "
            f"eligible={r.eligible_companies:3d}{gics_note}{ipo_note}"
        )

    lines.append("")
    lines.append("=" * 78)
    lines.append("SECTION 4.3 MANDATORY LOGGED FILL LIST 1: ACTIVE-WINDOW NORMAL-DAY 0% FILLS")
    lines.append("=" * 78)
    if built.active_normal_fills.empty:
        lines.append("  (none)")
    else:
        for r in built.active_normal_fills.itertuples(index=False):
            lines.append(
                f"  period_id={r.period_id}, date={r.date}, permno={r.permno}, "
                f"ticker={r.ticker}, dlyretmissflg={r.dlyretmissflg}"
            )

    lines.append("")
    lines.append("=" * 78)
    lines.append("SECTION 4.3 MANDATORY LOGGED FILL LIST 2: FULL-PANEL DELISTING RETURN FILLS")
    lines.append("=" * 78)
    if built.delisting_fills.empty:
        lines.append("  (none)")
    else:
        for r in built.delisting_fills.itertuples(index=False):
            lines.append(
                f"  date={r.date}, permno={r.permno}, ticker={r.ticker}, "
                f"delactiontype={r.delactiontype}, fill_method={r.fill_method}, "
                f"filled_ret={r.filled_ret:.6f}"
            )
    lines.append("=" * 78)
    return "\n".join(lines)
