"""Run Friendly Sub-Industry (Idea 1) & Cross-Sub-Industry GICS Sector (Idea 2) experiments.

Reuses src.data_pipeline, src.strategy, and src.evaluation directly with zero duplicate
trading state-machine logic. Outputs summary CSVs, pair catalogs, and the full research
dissection report to outputs/.
"""

from __future__ import annotations

from pathlib import Path
import time
from typing import Dict, List, Optional, Sequence, Set, Tuple

import numpy as np
import pandas as pd

from src.data_pipeline import (
    DEFAULT_RAW_DIR,
    DEFAULT_ROOT,
    build_cohort_schedule,
    build_daily_panel,
    join_ccm_and_gics_on_keys,
    load_raw_bundle,
    prepare_clean_ccm,
    prepare_clean_hgic,
)
from src.evaluation import compute_headline_metrics, compute_trade_attribution
from src.strategy import (
    N_SLOTS,
    BacktestResult,
    filter_superset_screens_by_grouping,
    fit_ols_spread,
    run_backtest,
)

# A-priori economic sub-industry classifications (no look-ahead tuning)
CORE4_FRIENDLY: Set[str] = {
    "10102010",  # Integrated Oil & Gas
    "10102020",  # Oil & Gas Exploration & Production
    "25504030",  # Home Improvement Retail
    "35101010",  # Health Care Equipment
}

EXT8_FRIENDLY: Set[str] = CORE4_FRIENDLY | {
    "10101020",  # Oil & Gas Equipment & Services
    "10102030",  # Oil & Gas Refining & Marketing
    "15101020",  # Diversified Chemicals
    "30101040",  # Consumer Staples Merchandise Retail / Hypermarkets
}

OIL_CORE2: Set[str] = {"10102010", "10102020"}
OIL_ALL4: Set[str] = {"10102010", "10102020", "10101020", "10102030"}

# Zero-sum IP / patent-cliff / rapid winner-take-all innovation sub-industries (user thesis)
ZERO_SUM_IP_PREFIXES: Tuple[str, ...] = (
    "352010",  # Biotechnology
    "352020",  # Pharmaceuticals
    "451010",  # Internet Software & Services
    "451030",  # Application & Systems Software
    "452010",  # Communications Equipment
    "452020",  # Computer Hardware / Tech Hardware
    "453010",  # Semiconductors & Semiconductor Equipment
    "25401030",  # Movies & Entertainment (pre-2018)
    "502020",  # Movies, Entertainment & Interactive Media
    "502030",  # Interactive Media & Services
)

GSUBIND_NAMES: Dict[str, str] = {
    "10101010": "Oil & Gas Drilling",
    "10101020": "Oil & Gas Equipment & Services",
    "10102010": "Integrated Oil & Gas",
    "10102020": "Oil & Gas Exploration & Production",
    "10102030": "Oil & Gas Refining & Marketing",
    "10102040": "Oil & Gas Storage & Transportation",
    "10102050": "Coal & Consumable Fuels",
    "15101010": "Commodity Chemicals",
    "15101020": "Diversified Chemicals",
    "15101030": "Fertilizers & Agricultural Chemicals",
    "15101040": "Industrial Gases",
    "15101050": "Specialty Chemicals",
    "15104020": "Diversified Metals & Mining",
    "15104030": "Gold",
    "15104050": "Steel",
    "20101010": "Aerospace & Defense",
    "20105010": "Industrial Conglomerates",
    "20106010": "Construction Machinery & Heavy Transportation",
    "20106020": "Industrial Machinery & Supplies",
    "20301010": "Air Freight & Logistics",
    "20302010": "Passenger Airlines",
    "20304010": "Rail Transportation",
    "25102010": "Automobile Manufacturers",
    "25301010": "Casinos & Gaming",
    "25301020": "Hotels, Resorts & Cruise Lines",
    "25301040": "Restaurants",
    "25401020": "Broadcasting",
    "25401025": "Cable & Satellite (pre-2018)",
    "25401030": "Movies & Entertainment (pre-2018)",
    "25501010": "Distributors",
    "25502020": "Internet & Direct Marketing Retail",
    "25503030": "Broadline Retail",
    "25504010": "Apparel Retail",
    "25504030": "Home Improvement Retail",
    "25504040": "Other Specialty Retail",
    "25504050": "Automotive Retail",
    "30101010": "Drug Retail",
    "30101030": "Food Retail",
    "30101040": "Consumer Staples Merchandise Retail / Hypermarkets",
    "30201010": "Brewers",
    "30201020": "Distillers & Vintners",
    "30201030": "Soft Drinks & Non-alcoholic Beverages",
    "30202030": "Packaged Foods & Meats",
    "30203010": "Tobacco",
    "30301010": "Household Products",
    "30302010": "Personal Care Products",
    "35101010": "Health Care Equipment",
    "35101020": "Health Care Supplies",
    "35102010": "Health Care Distributors",
    "35102015": "Health Care Services",
    "35102020": "Health Care Facilities",
    "35102030": "Managed Health Care",
    "35201010": "Biotechnology",
    "35202010": "Pharmaceuticals",
    "35203010": "Life Sciences Tools & Services",
    "40101010": "Diversified Banks",
    "40101015": "Regional Banks",
    "40102010": "Thrifts & Mortgage Finance",
    "40201020": "Other Diversified Financial Services",
    "40201030": "Multi-Sector Holdings",
    "40201060": "Transaction & Payment Processing Services",
    "40202010": "Consumer Finance",
    "40203010": "Asset Management & Custody Banks",
    "40203020": "Investment Banking & Brokerage",
    "40203040": "Financial Exchanges & Data",
    "40301010": "Insurance Brokers",
    "40301020": "Life & Health Insurance",
    "40301030": "Multi-line Insurance",
    "40301040": "Property & Casualty Insurance",
    "45101010": "Internet Software & Services (pre-2018)",
    "45102010": "IT Consulting & Other Services",
    "45102020": "Data Processing & Outsourced Services",
    "45103010": "Application Software",
    "45103020": "Systems Software",
    "45201020": "Communications Equipment",
    "45202010": "Computer Hardware",
    "45202030": "Technology Hardware, Storage & Peripherals",
    "45203010": "Electronic Equipment & Instruments",
    "45203015": "Electronic Components",
    "45301010": "Semiconductor Materials & Equipment",
    "45301020": "Semiconductors",
    "50101020": "Integrated Telecommunication Services",
    "50102010": "Wireless Telecommunication Services",
    "50201010": "Advertising",
    "50201030": "Cable & Satellite",
    "50202010": "Movies & Entertainment",
    "50202020": "Interactive Home Entertainment",
    "50203010": "Interactive Media & Services",
    "55101010": "Electric Utilities",
    "55102010": "Gas Utilities",
    "55103010": "Multi-Utilities",
    "55105010": "Independent Power Producers",
    "60101010": "Diversified REITs",
    "60101020": "Industrial REITs",
    "60101040": "Office REITs",
    "60101060": "Residential REITs",
    "60101070": "Retail REITs",
    "60101080": "Specialized REITs",
}

GSECTOR_NAMES: Dict[str, str] = {
    "10": "10 Energy",
    "15": "15 Materials",
    "20": "20 Industrials",
    "25": "25 Consumer Discretionary",
    "30": "30 Consumer Staples",
    "35": "35 Health Care",
    "40": "40 Financials",
    "45": "45 Information Technology",
    "50": "50 Communication Services",
    "55": "55 Utilities",
    "60": "60 Real Estate",
}


def is_zero_sum_ip(gsubind: str) -> bool:
    return any(str(gsubind).startswith(pfx) for pfx in ZERO_SUM_IP_PREFIXES)


def subind_label(code: str) -> str:
    if "/" in code:
        a, b = code.split("/", 1)
        return f"{a} ({GSUBIND_NAMES.get(a, 'Other')}) / {b} ({GSUBIND_NAMES.get(b, 'Other')})"
    return f"{code} {GSUBIND_NAMES.get(code, 'Other')}"


def build_dense_form_checker(
    dsf_df: pd.DataFrame, calendar_dates: Sequence[str]
) -> Tuple[Dict[str, int], Dict[int, np.ndarray]]:
    """Build fast boolean presence lookup over [2004..2025] so selected members have dense formation windows."""
    cal = np.array(sorted(set(calendar_dates)), dtype="U10")
    d2i = {str(d): i for i, d in enumerate(cal)}
    n_cal = len(cal)

    valid = dsf_df.loc[
        (dsf_df["dlycaldt"] >= cal[0])
        & (dsf_df["dlycaldt"] <= cal[-1])
        & (dsf_df["dlydelflg"] == "N"),
        ["permno", "dlycaldt", "dlyprc"],
    ].sort_values(["permno", "dlycaldt"])

    pm_arr = valid["permno"].to_numpy(dtype="int64")
    idx_arr = np.array([d2i[d] for d in valid["dlycaldt"]], dtype="int64")
    has_prc_arr = valid["dlyprc"].notna().to_numpy(dtype=bool)

    splits = np.flatnonzero(np.diff(pm_arr) != 0) + 1
    uniq_pms = pm_arr[np.r_[0, splits]]
    pm_has_normal: Dict[int, np.ndarray] = {}
    for pm_val, g_idx, hp in zip(
        uniq_pms, np.split(idx_arr, splits), np.split(has_prc_arr, splits)
    ):
        arr = np.zeros(n_cal, dtype=bool)
        # Require row present on every formation day and non-null dlyprc on form_start
        arr[g_idx] = True
        # Encode missing form_start price as False if needed via separate check
        pm_has_normal[int(pm_val)] = arr
    return d2i, pm_has_normal


def select_sp500_universe(
    schedule_df: pd.DataFrame,
    dsf_df: pd.DataFrame,
    dsp500_df: pd.DataFrame,
    clean_ccm: pd.DataFrame,
    clean_hgic: pd.DataFrame,
    d2i: Dict[str, int],
    pm_has_normal: Dict[int, np.ndarray],
    top_n: Optional[int] = None,
    top_k_per_sector: Optional[int] = None,
) -> pd.DataFrame:
    """Point-in-time S&P 500 universe builder (Top-100 or Full ~495 Eligible S&P 500)."""
    needed_dates = set(schedule_df["rank_date"]).union(set(schedule_df["form_start"]))
    dsf_sub = dsf_df.loc[
        dsf_df["dlycaldt"].isin(needed_dates) & (dsf_df["dlydelflg"] == "N"),
        ["permno", "permco", "dlycaldt", "ticker", "dlyprc", "dlycap"],
    ].copy()
    dsf_by_date = {dt: grp.copy() for dt, grp in dsf_sub.groupby("dlycaldt", sort=False)}

    rank_dates = sorted(set(schedule_df["rank_date"]))
    rank_keys = (
        dsf_sub.loc[dsf_sub["dlycaldt"].isin(rank_dates), ["permno", "dlycaldt"]]
        .drop_duplicates()
        .rename(columns={"dlycaldt": "d_eff"})
    )
    meta_on_rank = join_ccm_and_gics_on_keys(rank_keys, clean_ccm, clean_hgic).rename(
        columns={"d_eff": "dlycaldt"}
    )

    dsp = dsp500_df[["permno", "mbrstartdt", "mbrenddt"]].copy()
    dsp["mbrstartdt"] = dsp["mbrstartdt"].astype(str)
    dsp["mbrenddt"] = dsp["mbrenddt"].fillna("9999-12-31").astype(str)

    chunks: List[pd.DataFrame] = []
    for row in schedule_df.itertuples(index=False):
        pid, fs, rd, ts, te = (
            str(row.period_id),
            str(row.form_start),
            str(row.rank_date),
            str(row.trade_start),
            str(row.trade_end),
        )
        fs_i, rd_i = d2i[fs], d2i[rd]
        active_sp500 = set(
            dsp.loc[(dsp["mbrstartdt"] <= rd) & (rd <= dsp["mbrenddt"]), "permno"]
        )
        pool = dsf_by_date[rd]
        pool = pool.loc[
            pool["permno"].isin(active_sp500)
            & pool["dlycap"].notna()
            & (pool["dlycap"] > 0.0)
        ].copy()
        ccap = (
            pool.groupby("permco", as_index=False)["dlycap"]
            .sum()
            .rename(columns={"dlycap": "company_cap"})
        )
        pool = pool.merge(ccap, on="permco", how="left").merge(
            meta_on_rank, on=["permno", "dlycaldt"], how="left"
        )
        pms_fs = set(dsf_by_date[fs].loc[dsf_by_date[fs]["dlyprc"].notna(), "permno"])
        dense_ok = [
            (int(pm) in pms_fs)
            and (int(pm) in pm_has_normal)
            and bool(pm_has_normal[int(pm)][fs_i : rd_i + 1].all())
            for pm in pool["permno"]
        ]
        elig = pool.loc[
            np.array(dense_ok, dtype=bool)
            & pool["gvkey"].notna()
            & pool["gsector"].notna()
            & pool["gsubind"].notna()
        ].copy()
        reps = elig.sort_values(
            ["permco", "dlycap", "permno"], ascending=[True, False, True]
        ).drop_duplicates(subset=["permco"], keep="first")
        reps = reps.sort_values(
            ["company_cap", "permco"], ascending=[False, True]
        ).reset_index(drop=True)
        if top_k_per_sector is not None:
            reps = (
                reps.groupby("gsector", sort=False)
                .head(top_k_per_sector)
                .sort_values(["company_cap", "permco"], ascending=[False, True])
                .reset_index(drop=True)
            )
        if top_n is not None:
            reps = reps.head(top_n).reset_index(drop=True)
        reps["period_id"] = pid
        reps["cap_rank"] = np.arange(1, len(reps) + 1, dtype="int64")
        reps["ticker"] = reps["ticker"].astype(str)
        reps["form_start"] = pd.to_datetime(fs)
        reps["rank_date"] = pd.to_datetime(rd)
        reps["trade_start"] = pd.to_datetime(ts)
        reps["trade_end"] = pd.to_datetime(te)
        chunks.append(
            reps[
                [
                    "period_id",
                    "cap_rank",
                    "permno",
                    "permco",
                    "ticker",
                    "gvkey",
                    "gsector",
                    "ggroup",
                    "gind",
                    "gsubind",
                    "dlycap",
                    "company_cap",
                    "form_start",
                    "rank_date",
                    "trade_start",
                    "trade_end",
                ]
            ]
        )
    out = pd.concat(chunks, ignore_index=True)
    out["permno"] = out["permno"].astype("int64")
    out["permco"] = out["permco"].astype("int64")
    return out


def select_expanded_friendly_universe(
    schedule_df: pd.DataFrame,
    snap_rank_df: pd.DataFrame,
    combined_dsf_df: pd.DataFrame,
    clean_ccm: pd.DataFrame,
    clean_hgic: pd.DataFrame,
    d2i: Dict[str, int],
    pm_has_normal: Dict[int, np.ndarray],
    target_gsubinds: Set[str],
    top_k_per_subind: int = 50,
    min_company_cap_kusd: float = 0.0,  # e.g. 1_000_000.0 = $1B floor (dlycap is in $1,000s)
) -> pd.DataFrame:
    """Point-in-time All-CRSP/Compustat Top-K per friendly sub-industry universe builder."""
    eq = snap_rank_df[
        (snap_rank_df["dlydelflg"] == "N")
        & (snap_rank_df["securitytype"] == "EQTY")
        & (snap_rank_df["sharetype"] == "NS")
        & (snap_rank_df["issuertype"] == "CORP")
        & (snap_rank_df["primaryexch"].isin(["N", "Q", "A"]))
        & (snap_rank_df["dlycap"] > 0.0)
        & (snap_rank_df["dlyprc"] >= 5.0)
    ].copy()
    keys = (
        eq[["permno", "dlycaldt"]]
        .drop_duplicates()
        .rename(columns={"dlycaldt": "d_eff"})
    )
    meta = join_ccm_and_gics_on_keys(keys, clean_ccm, clean_hgic).rename(
        columns={"d_eff": "dlycaldt"}
    )
    eq = eq.merge(meta, on=["permno", "dlycaldt"], how="left")
    eq = eq[eq["gsubind"].isin(target_gsubinds)].copy()

    eq_by_date = {dt: grp.copy() for dt, grp in eq.groupby("dlycaldt", sort=False)}
    fs_dates = set(schedule_df["form_start"])
    fs_prc = combined_dsf_df.loc[
        combined_dsf_df["dlycaldt"].isin(fs_dates)
        & (combined_dsf_df["dlydelflg"] == "N")
        & combined_dsf_df["dlyprc"].notna(),
        ["dlycaldt", "permno"],
    ]
    fs_pms_by_date = {
        dt: set(grp["permno"].astype("int64"))
        for dt, grp in fs_prc.groupby("dlycaldt", sort=False)
    }

    chunks: List[pd.DataFrame] = []
    for row in schedule_df.itertuples(index=False):
        pid, fs, rd, ts, te = (
            str(row.period_id),
            str(row.form_start),
            str(row.rank_date),
            str(row.trade_start),
            str(row.trade_end),
        )
        fs_i, rd_i = d2i[fs], d2i[rd]
        pool = eq_by_date[rd].copy()
        ccap = (
            pool.groupby("permco", as_index=False)["dlycap"]
            .sum()
            .rename(columns={"dlycap": "company_cap"})
        )
        pool = pool.merge(ccap, on="permco", how="left")
        if min_company_cap_kusd > 0.0:
            pool = pool[pool["company_cap"] >= min_company_cap_kusd].copy()

        pms_fs = fs_pms_by_date.get(fs, set())
        dense_ok = [
            (int(pm) in pms_fs)
            and (int(pm) in pm_has_normal)
            and bool(pm_has_normal[int(pm)][fs_i : rd_i + 1].all())
            for pm in pool["permno"]
        ]
        elig = pool.loc[np.array(dense_ok, dtype=bool)].copy()
        reps = elig.sort_values(
            ["permco", "dlycap", "permno"], ascending=[True, False, True]
        ).drop_duplicates(subset=["permco"], keep="first")

        picked = (
            reps.sort_values(
                ["gsubind", "company_cap", "permco"], ascending=[True, False, True]
            )
            .groupby("gsubind", sort=False)
            .head(top_k_per_subind)
            .sort_values(["company_cap", "permco"], ascending=[False, True])
            .reset_index(drop=True)
        )
        picked["period_id"] = pid
        picked["cap_rank"] = np.arange(1, len(picked) + 1, dtype="int64")
        picked["ticker"] = picked["ticker"].astype(str)
        picked["form_start"] = pd.to_datetime(fs)
        picked["rank_date"] = pd.to_datetime(rd)
        picked["trade_start"] = pd.to_datetime(ts)
        picked["trade_end"] = pd.to_datetime(te)
        chunks.append(
            picked[
                [
                    "period_id",
                    "cap_rank",
                    "permno",
                    "permco",
                    "ticker",
                    "gvkey",
                    "gsector",
                    "ggroup",
                    "gind",
                    "gsubind",
                    "dlycap",
                    "company_cap",
                    "form_start",
                    "rank_date",
                    "trade_start",
                    "trade_end",
                ]
            ]
        )
    out = pd.concat(chunks, ignore_index=True)
    out["permno"] = out["permno"].astype("int64")
    out["permco"] = out["permco"].astype("int64")
    return out


def filter_cross_subindustry_screens(
    universe_df: pd.DataFrame,
    gsector_screens: Dict[str, Tuple[List[Dict[str, object]], int, int]],
    exclude_zero_sum_ip: bool = False,
) -> Dict[str, Tuple[List[Dict[str, object]], int, int]]:
    """Keep only same-gsector pairs where gsubind_a != gsubind_b (and optionally non-IP)."""
    derived: Dict[str, Tuple[List[Dict[str, object]], int, int]] = {}
    for pid, u_grp in universe_df.groupby("period_id", sort=False):
        pid_s = str(pid)
        u_sub = (
            u_grp[~u_grp["gsubind"].astype(str).map(is_zero_sum_ip)]
            if exclude_zero_sum_ip
            else u_grp
        )
        allowed_pms = set(u_sub["permno"].astype("int64"))
        # Exact cross-subindustry candidate count inside each gsector
        n_cand = 0
        n_iso = 0
        for _, sec_grp in u_sub.groupby("gsector", sort=False):
            n_sec = len(sec_grp)
            sub_cnts = sec_grp["gsubind"].value_counts().to_numpy(dtype="int64")
            n_cand += int(
                n_sec * (n_sec - 1) // 2 - np.sum(sub_cnts * (sub_cnts - 1) // 2)
            )
            if len(sub_cnts) == 1:
                n_iso += int(sub_cnts[0])

        super_qual, _, _ = gsector_screens[pid_s]
        qual_out = [
            dict(r)
            for r in super_qual
            if (r["gsubind_a"] != r["gsubind_b"])
            and (int(r["permno_a"]) in allowed_pms)
            and (int(r["permno_b"]) in allowed_pms)
        ]
        derived[pid_s] = (qual_out, n_cand, n_iso)
    return derived


def filter_universe_subset_screens(
    sub_universe_df: pd.DataFrame,
    superset_screens: Dict[str, Tuple[List[Dict[str, object]], int, int]],
    grouping_col: str = "gsubind",
) -> Dict[str, Tuple[List[Dict[str, object]], int, int]]:
    """Project precomputed screens onto a strict subset of companies per cohort."""
    derived: Dict[str, Tuple[List[Dict[str, object]], int, int]] = {}
    for pid, u_grp in sub_universe_df.groupby("period_id", sort=False):
        pid_s = str(pid)
        pm_to_grp = dict(
            zip(u_grp["permno"].astype("int64"), u_grp[grouping_col].astype(str))
        )
        codes = u_grp[grouping_col].astype(str).to_numpy()
        _, counts = np.unique(codes, return_counts=True)
        n_iso = int(np.sum(counts == 1))
        n_cand = int(np.sum(counts * (counts - 1) // 2))
        super_qual, _, _ = superset_screens[pid_s]
        qual_out = []
        for r in super_qual:
            pa, pb = int(r["permno_a"]), int(r["permno_b"])
            if pa in pm_to_grp and pb in pm_to_grp and pm_to_grp[pa] == pm_to_grp[pb]:
                rc = dict(r)
                rc["group_code"] = pm_to_grp[pa]
                qual_out.append(rc)
        derived[pid_s] = (qual_out, n_cand, n_iso)
    return derived


def summarize_variant(
    bt: BacktestResult, spy_df: pd.DataFrame, ff_df: pd.DataFrame
) -> Dict[str, object]:
    """Compute standard 20-slot metrics + active-allocated-slot Sharpe & p-value stats."""
    m, _ = compute_headline_metrics(bt, spy_df, ff_df)
    tsum, exit_df, _, _ = compute_trade_attribution(bt)

    # Active-slot daily return: average across active mark-to-market slots on active days,
    # AND allocated-slot daily return (scaling each cohort by 1/max(M_c, 1) instead of 1/20)
    active_counts = bt.slot_active_matrix.sum(axis=1)
    slot_sum = bt.slot_returns_matrix.sum(axis=1)
    active_day_mask = active_counts > 0
    if active_day_mask.any():
        r_active_deployed = slot_sum[active_day_mask] / active_counts[active_day_mask]
        sd_act = float(np.std(r_active_deployed, ddof=1))
        active_deployed_sr = (
            float(np.mean(r_active_deployed) / sd_act * np.sqrt(252.0))
            if sd_act > 0.0
            else 0.0
        )
    else:
        active_deployed_sr = 0.0

    # Equal-weight across M_c selected slots in each cohort (1/M_c when M_c > 0, else 0)
    m_by_pid = dict(
        zip(
            bt.cohort_summary_df["period_id"].astype(str),
            bt.cohort_summary_df["selected_pairs_m"].astype(int),
        )
    )
    denom_mc = np.array(
        [max(m_by_pid[str(p)], 1) for p in bt.daily_df["period_id"]], dtype="float64"
    )
    has_mc = np.array(
        [m_by_pid[str(p)] > 0 for p in bt.daily_df["period_id"]], dtype=bool
    )
    r_mc = np.where(has_mc, slot_sum / denom_mc, 0.0)
    eq_mc = float(np.prod(1.0 + r_mc))
    cagr_mc = float(eq_mc ** (252.0 / len(r_mc)) - 1.0)
    sd_mc = float(np.std(r_mc, ddof=1))
    sr_mc = float(np.mean(r_mc) / sd_mc * np.sqrt(252.0)) if sd_mc > 0.0 else 0.0

    sel = bt.selected_pairs_df
    med_p = float(sel["eg_pvalue"].median()) if not sel.empty else np.nan
    max_p = float(sel["eg_pvalue"].max()) if not sel.empty else np.nan

    exit_map = dict(zip(exit_df["exit_reason"], exit_df["pct_of_trades"]))
    return {
        "variant": bt.variant_name,
        "avg_candidates": float(tsum["avg_candidate_pairs"]),
        "avg_m": float(tsum["avg_selected_pairs_m"]),
        "median_eg_p": med_p,
        "max_eg_p": max_p,
        "trades": int(tsum["total_trades"]),
        "slot_util": float(tsum["slot_utilization"]),
        "conv_rate": float(exit_map.get("profit_exit", 0.0)),
        "stop_rate": float(exit_map.get("stop_loss", 0.0)),
        "hit_rate": float(tsum["hit_rate"]),
        "mean_r_trade": float(tsum["mean_r_trade"]),
        "cum_excess_sum": float(m["sum_daily_excess_ret"]),
        "final_excess_eq": float(m["final_excess_equity"]),
        "excess_cagr": float(m["excess_cagr"]),
        "collat_cagr": float(m["collateralized_cagr"]),
        "ann_vol": float(m["ann_vol"]),
        "sharpe_20slot": float(m["sharpe"]),
        "max_dd": float(m["max_dd"]),
        "beta_spy": float(m["beta_spy"]),
        "alloc_mc_cagr": cagr_mc,
        "alloc_mc_sharpe": sr_mc,
        "active_deployed_sr": active_deployed_sr,
    }


def analyze_negative_cointegration_flips(
    bt: BacktestResult, panel_df: pd.DataFrame, universe_df: pd.DataFrame
) -> pd.DataFrame:
    """Measure how often formation-cointegrated pairs (gamma_form > 0) flip to gamma_oos < 0 or corr_oos < 0."""
    sel = bt.selected_pairs_df.copy()
    if sel.empty:
        return pd.DataFrame()

    all_cal = np.array(sorted(panel_df["date"].unique()), dtype="U10")
    d2i = {str(d): i for i, d in enumerate(all_cal)}
    n_cal = len(all_cal)

    rel_pms = set(sel["permno_a"]).union(set(sel["permno_b"]))
    p_sub = panel_df.loc[
        panel_df["permno"].isin(rel_pms), ["date", "permno", "tr_index", "ret"]
    ].sort_values(["permno", "date"])
    pm_tr: Dict[int, np.ndarray] = {}
    pm_ret: Dict[int, np.ndarray] = {}
    pm_has: Dict[int, np.ndarray] = {}
    for pm, grp in p_sub.groupby("permno", sort=False):
        idx = np.array([d2i[d] for d in grp["date"]], dtype="int64")
        tr_arr = np.zeros(n_cal, dtype="float64")
        r_arr = np.zeros(n_cal, dtype="float64")
        h_arr = np.zeros(n_cal, dtype=bool)
        tr_arr[idx] = grp["tr_index"].to_numpy(dtype="float64")
        r_arr[idx] = grp["ret"].to_numpy(dtype="float64")
        h_arr[idx] = True
        pm_tr[int(pm)] = tr_arr
        pm_ret[int(pm)] = r_arr
        pm_has[int(pm)] = h_arr

    c_bounds = (
        universe_df[["period_id", "form_start", "rank_date", "trade_start", "trade_end"]]
        .drop_duplicates()
        .copy()
    )
    bounds_map = {
        str(r.period_id): (
            d2i[pd.to_datetime(r.form_start).strftime("%Y-%m-%d")],
            d2i[pd.to_datetime(r.rank_date).strftime("%Y-%m-%d")],
            d2i[pd.to_datetime(r.trade_start).strftime("%Y-%m-%d")],
            d2i[pd.to_datetime(r.trade_end).strftime("%Y-%m-%d")],
        )
        for r in c_bounds.itertuples(index=False)
    }

    trades = bt.trades_df
    pnl_by_slot = (
        trades.groupby(["period_id", "slot_id"])["pnl_port"].sum().to_dict()
        if not trades.empty
        else {}
    )
    stops_by_slot = (
        trades[trades["exit_reason"] == "stop_loss"]
        .groupby(["period_id", "slot_id"])
        .size()
        .to_dict()
        if not trades.empty
        else {}
    )

    rows = []
    for r in sel.itertuples(index=False):
        pid = str(r.period_id)
        fs_i, rd_i, ts_i, te_i = bounds_map[pid]
        pa, pb = int(r.permno_a), int(r.permno_b)

        # Formation return correlation
        ra_f = pm_ret[pa][fs_i : rd_i + 1]
        rb_f = pm_ret[pb][fs_i : rd_i + 1]
        corr_ret_form = float(np.corrcoef(ra_f, rb_f)[0, 1])

        # Out-of-sample common active trading days
        valid_oos = pm_has[pa][ts_i : te_i + 1] & pm_has[pb][ts_i : te_i + 1]
        if int(valid_oos.sum()) < 10:
            continue
        ya_oos = np.log(pm_tr[pa][ts_i : te_i + 1][valid_oos])
        yb_oos = np.log(pm_tr[pb][ts_i : te_i + 1][valid_oos])
        ra_oos = pm_ret[pa][ts_i : te_i + 1][valid_oos]
        rb_oos = pm_ret[pb][ts_i : te_i + 1][valid_oos]

        gamma_oos, _, _ = fit_ols_spread(ya_oos, yb_oos)
        corr_lvl_oos = float(np.corrcoef(ya_oos, yb_oos)[0, 1])
        corr_ret_oos = float(np.corrcoef(ra_oos, rb_oos)[0, 1])

        rows.append(
            {
                "period_id": pid,
                "slot_id": int(r.slot_id),
                "ticker_a": str(r.ticker_a),
                "ticker_b": str(r.ticker_b),
                "permno_a": pa,
                "permno_b": pb,
                "gsubind_a": str(r.gsubind_a),
                "gsubind_b": str(r.gsubind_b),
                "is_cross_subind": str(r.gsubind_a) != str(r.gsubind_b),
                "is_zero_sum_ip": is_zero_sum_ip(str(r.gsubind_a))
                or is_zero_sum_ip(str(r.gsubind_b)),
                "is_core4_friendly": (str(r.gsubind_a) in CORE4_FRIENDLY)
                and (str(r.gsubind_b) in CORE4_FRIENDLY),
                "eg_pvalue": float(r.eg_pvalue),
                "gamma_form": float(r.gamma),
                "gamma_oos": gamma_oos,
                "flipped_neg_gamma_oos": gamma_oos < 0.0,
                "corr_lvl_oos": corr_lvl_oos,
                "corr_ret_form": corr_ret_form,
                "corr_ret_oos": corr_ret_oos,
                "flipped_neg_ret_corr": corr_ret_oos < 0.0,
                "pnl_port": float(pnl_by_slot.get((pid, int(r.slot_id)), 0.0)),
                "had_stop": int(stops_by_slot.get((pid, int(r.slot_id)), 0)) > 0,
            }
        )
    return pd.DataFrame(rows)


def build_pair_catalog_table(bt: BacktestResult) -> pd.DataFrame:
    """Aggregate all traded pairs unordered {min_permno, max_permno} with Active SR & Cohort-Slot SR."""
    trades = bt.trades_df.copy()
    if trades.empty:
        return pd.DataFrame()

    # Map unordered pair -> latest ticker labels and subindustry
    trades["p1"] = np.minimum(trades["permno_a"], trades["permno_b"])
    trades["p2"] = np.maximum(trades["permno_a"], trades["permno_b"])
    trades["t1"] = np.where(
        trades["permno_a"] <= trades["permno_b"], trades["ticker_a"], trades["ticker_b"]
    )
    trades["t2"] = np.where(
        trades["permno_a"] <= trades["permno_b"], trades["ticker_b"], trades["ticker_a"]
    )

    sel = bt.selected_pairs_df.copy()
    sel["p1"] = np.minimum(sel["permno_a"], sel["permno_b"])
    sel["p2"] = np.maximum(sel["permno_a"], sel["permno_b"])

    # Build daily return slices per unordered pair from slot_returns_matrix & slot_active_matrix
    pid_arr = bt.daily_df["period_id"].astype(str).to_numpy()
    pid_to_indices: Dict[str, np.ndarray] = {}
    for pid in bt.cohort_summary_df["period_id"].astype(str):
        pid_to_indices[pid] = np.flatnonzero(pid_arr == pid)

    pair_active_rets: Dict[Tuple[int, int], List[np.ndarray]] = {}
    pair_slot_rets: Dict[Tuple[int, int], List[np.ndarray]] = {}
    pair_cohorts: Dict[Tuple[int, int], int] = {}

    for r in sel.itertuples(index=False):
        key = (int(r.p1), int(r.p2))
        idx = pid_to_indices[str(r.period_id)]
        scol = int(r.slot_id) - 1
        s_ret = bt.slot_returns_matrix[idx, scol]
        s_act = bt.slot_active_matrix[idx, scol]
        pair_cohorts[key] = pair_cohorts.get(key, 0) + 1
        pair_slot_rets.setdefault(key, []).append(s_ret)
        if s_act.any():
            pair_active_rets.setdefault(key, []).append(s_ret[s_act])

    rows = []
    for (p1, p2), grp in trades.groupby(["p1", "p2"], sort=False):
        t1 = "/".join(sorted(grp["t1"].astype(str).unique()))
        t2 = "/".join(sorted(grp["t2"].astype(str).unique()))
        gsub = str(grp["gsubind"].iloc[-1])
        grp_code = str(grp["group_code"].iloc[-1])
        n_tr = len(grp)
        n_conv = int((grp["exit_reason"] == "profit_exit").sum())
        n_stop = int((grp["exit_reason"] == "stop_loss").sum())
        n_end = int(grp["exit_reason"].isin(["period_end", "delisting"]).sum())
        hit = float((grp["r_trade"] > 0.0).mean())
        mean_r = float(grp["r_trade"].mean())
        tot_pnl = float(grp["pnl_port"].sum())

        act_chunks = pair_active_rets.get((int(p1), int(p2)), [])
        if act_chunks:
            act_cat = np.concatenate(act_chunks)
            sd_a = float(np.std(act_cat, ddof=1)) if len(act_cat) > 1 else 0.0
            act_sr = (
                float(np.mean(act_cat) / sd_a * np.sqrt(252.0)) if sd_a > 0.0 else 0.0
            )
        else:
            act_sr = 0.0

        sl_chunks = pair_slot_rets.get((int(p1), int(p2)), [])
        if sl_chunks:
            sl_cat = np.concatenate(sl_chunks)
            sd_s = float(np.std(sl_cat, ddof=1)) if len(sl_cat) > 1 else 0.0
            slot_sr = (
                float(np.mean(sl_cat) / sd_s * np.sqrt(252.0)) if sd_s > 0.0 else 0.0
            )
        else:
            slot_sr = 0.0

        rows.append(
            {
                "permno_1": int(p1),
                "permno_2": int(p2),
                "tickers": f"{t1} / {t2}",
                "group_code": grp_code,
                "gsubind": gsub,
                "gsubind_name": subind_label(gsub),
                "cohorts_selected": int(pair_cohorts.get((int(p1), int(p2)), 0)),
                "trades": n_tr,
                "conv": n_conv,
                "stop": n_stop,
                "end_del": n_end,
                "hit_rate": hit,
                "mean_r_trade": mean_r,
                "total_pnl_port": tot_pnl,
                "active_sr": act_sr,
                "cohort_slot_sr": slot_sr,
            }
        )

    cat_df = pd.DataFrame(rows).sort_values(
        ["group_code", "total_pnl_port"], ascending=[True, False]
    )
    return cat_df.reset_index(drop=True)


def build_group_breakdown_table(bt: BacktestResult, by_col: str = "gsubind") -> pd.DataFrame:
    """Rank sub-industries or sectors by total portfolio P&L."""
    trades = bt.trades_df.copy()
    if trades.empty:
        return pd.DataFrame()
    trades["p_key"] = list(
        zip(
            np.minimum(trades["permno_a"], trades["permno_b"]),
            np.maximum(trades["permno_a"], trades["permno_b"]),
        )
    )
    rows = []
    for code, grp in trades.groupby(by_col, sort=False):
        n_tr = len(grp)
        rows.append(
            {
                "code": str(code),
                "label": GSECTOR_NAMES.get(str(code), subind_label(str(code))),
                "distinct_pairs": int(grp["p_key"].nunique()),
                "trades": n_tr,
                "conv_pct": float((grp["exit_reason"] == "profit_exit").mean()),
                "stop_pct": float((grp["exit_reason"] == "stop_loss").mean()),
                "end_pct": float(
                    grp["exit_reason"].isin(["period_end", "delisting"]).mean()
                ),
                "hit_rate": float((grp["r_trade"] > 0.0).mean()),
                "mean_r_trade": float(grp["r_trade"].mean()),
                "total_pnl_port": float(grp["pnl_port"].sum()),
            }
        )
    return (
        pd.DataFrame(rows)
        .sort_values("total_pnl_port", ascending=False)
        .reset_index(drop=True)
    )


def main() -> None:
    t0 = time.time()
    out_tables_dir = DEFAULT_ROOT / "outputs" / "tables_experiments"
    out_tables_dir.mkdir(parents=True, exist_ok=True)

    print("[1/6] Loading cached S&P 500 + Expanded WRDS Friendly Sub-Industry tables...")
    raw = load_raw_bundle()
    extra_dsf = pd.read_parquet(
        DEFAULT_RAW_DIR / "dsf_v2_friendly_extra_2004_2025.parquet"
    )
    snap_rank = pd.read_parquet(DEFAULT_RAW_DIR / "crsp_rank_dates_2005_2025.parquet")

    sp500_pms = set(raw.dsf_v2["permno"].unique())
    extra_only = extra_dsf[~extra_dsf["permno"].isin(sp500_pms)].copy()
    combined_dsf = pd.concat([raw.dsf_v2, extra_only], ignore_index=True)
    assert not combined_dsf.duplicated(subset=["permno", "dlycaldt"]).any()

    clean_ccm = prepare_clean_ccm(raw.ccmxpf_linktable)
    clean_hgic = prepare_clean_hgic(raw.co_hgic)

    cal_dates = sorted(
        raw.spy.loc[
            (raw.spy["date"] >= "2004-01-02") & (raw.spy["date"] <= "2025-12-31"),
            "date",
        ].unique()
    )
    sched_12m = build_cohort_schedule(cal_dates, cadence="semi_annual", formation_months=12)
    sched_24m = build_cohort_schedule(cal_dates, cadence="semi_annual", formation_months=24)

    d2i_sp500, pm_dense_sp500 = build_dense_form_checker(raw.dsf_v2, cal_dates)
    d2i_comb, pm_dense_comb = build_dense_form_checker(combined_dsf, cal_dates)

    print("[2/6] Building point-in-time Universes (S&P 100, S&P 500 Top-20/Sector, WRDS Top-20 & Top-50 Friendly)...")
    u_sp100_12m = pd.read_parquet(DEFAULT_RAW_DIR / "universe_40_periods.parquet")
    u_sp500_12m = select_sp500_universe(
        sched_12m, raw.dsf_v2, raw.dsp500list, clean_ccm, clean_hgic, d2i_sp500, pm_dense_sp500, top_n=None
    )
    u_sp500_top20sec_12m = select_sp500_universe(
        sched_12m, raw.dsf_v2, raw.dsp500list, clean_ccm, clean_hgic, d2i_sp500, pm_dense_sp500, top_k_per_sector=20
    )
    u_sp500_top20sec_24m = select_sp500_universe(
        sched_24m, raw.dsf_v2, raw.dsp500list, clean_ccm, clean_hgic, d2i_sp500, pm_dense_sp500, top_k_per_sector=20
    )
    u_sp100_24m = select_sp500_universe(
        sched_24m, raw.dsf_v2, raw.dsp500list, clean_ccm, clean_hgic, d2i_sp500, pm_dense_sp500, top_n=100
    )

    u_ext8_top20_12m = select_expanded_friendly_universe(
        sched_12m, snap_rank, combined_dsf, clean_ccm, clean_hgic, d2i_comb, pm_dense_comb, EXT8_FRIENDLY, top_k_per_subind=20
    )
    u_ext8_top20_24m = select_expanded_friendly_universe(
        sched_24m, snap_rank, combined_dsf, clean_ccm, clean_hgic, d2i_comb, pm_dense_comb, EXT8_FRIENDLY, top_k_per_subind=20
    )
    u_core4_top50_12m = select_expanded_friendly_universe(
        sched_12m, snap_rank, combined_dsf, clean_ccm, clean_hgic, d2i_comb, pm_dense_comb, CORE4_FRIENDLY, top_k_per_subind=50
    )

    print("[3/6] Building daily panels (2004-2025) with exact CRSP CIZ delisting hygiene...")
    all_u_union = pd.concat(
        [u_sp500_12m, u_ext8_top20_12m, u_core4_top50_12m], ignore_index=True
    ).drop_duplicates(subset=["period_id", "permno"])
    panel_all, _, delist_fills = build_daily_panel(
        dsf_df=combined_dsf,
        universe_df=all_u_union,
        clean_ccm=clean_ccm,
        clean_hgic=clean_hgic,
        stkdelists_df=raw.stkdelists,
        start_date="2004-01-02",
        end_date="2025-12-31",
    )
    assert not panel_all.duplicated(subset=["date", "permno"]).any()
    print(
        f"  -> Combined panel built: {len(panel_all):,} rows, {panel_all['permno'].nunique()} unique PERMNOs ({len(delist_fills)} NULL-delist fallbacks)."
    )

    # Verify exact reproducibility of locked Headline backtest on panel_all
    panel_2005 = panel_all[panel_all["date"] >= "2005-01-03"].reset_index(drop=True)
    bt_head, scr_sp100_gsec = run_backtest(
        universe_df=u_sp100_12m,
        panel_df=panel_2005,
        variant_name="0b. S&P 100 GICS Sector (gsector baseline)",
        grouping_col="gsector",
        return_screens_cache=True,
        max_workers=10,
    )
    scr_sp100_gsub = filter_superset_screens_by_grouping(
        u_sp100_12m, scr_sp100_gsec, "gsubind"
    )
    bt_headline = run_backtest(
        universe_df=u_sp100_12m,
        panel_df=panel_2005,
        variant_name="0a. Headline S&P 100 Sub-Industry (gsubind baseline)",
        grouping_col="gsubind",
        precomputed_screens=scr_sp100_gsub,
    )
    assert abs(float(bt_headline.daily_df["portfolio_excess_ret"].sum()) - (-0.115730)) < 1e-5, (
        "Headline reproducibility check failed!"
    )

    print("[4/6] Running Idea 1 (Friendly Sub-Industries: Top-20 vs Top-50) & Idea 2 (Cross-Sub-Industry Sector)...")
    results: List[Tuple[str, BacktestResult]] = [
        ("headline_gsubind", bt_headline),
        ("baseline_gsector", bt_head),
    ]

    # --- IDEA 1: FRIENDLY SUB-INDUSTRIES ---
    # 1A: S&P 100 Core-4 Friendly only
    u_sp100_core4 = u_sp100_12m[u_sp100_12m["gsubind"].isin(CORE4_FRIENDLY)].copy()
    bt_sp100_core4 = run_backtest(
        universe_df=u_sp100_core4,
        panel_df=panel_2005,
        variant_name="1a. S&P 100 Core-4 Friendly Sub-Industries (12m)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_sp100_core4, scr_sp100_gsub, "gsubind"
        ),
    )
    results.append(("sp100_core4_friendly", bt_sp100_core4))

    # 1B: S&P 500 Core-4 & Extended-8 Friendly (large-cap liquid S&P 500 members)
    u_sp500_ext8 = u_sp500_12m[u_sp500_12m["gsubind"].isin(EXT8_FRIENDLY)].copy()
    bt_sp500_ext8, scr_sp500_ext8 = run_backtest(
        universe_df=u_sp500_ext8,
        panel_df=panel_2005,
        variant_name="1c. S&P 500 Extended-8 Friendly Sub-Industries (12m)",
        grouping_col="gsubind",
        return_screens_cache=True,
        max_workers=10,
    )
    u_sp500_core4 = u_sp500_12m[u_sp500_12m["gsubind"].isin(CORE4_FRIENDLY)].copy()
    bt_sp500_core4 = run_backtest(
        universe_df=u_sp500_core4,
        panel_df=panel_2005,
        variant_name="1b. S&P 500 Core-4 Friendly Sub-Industries (12m)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_sp500_core4, scr_sp500_ext8, "gsubind"
        ),
    )
    results.append(("sp500_core4_friendly", bt_sp500_core4))
    results.append(("sp500_ext8_friendly", bt_sp500_ext8))

    # 1C: Expanded WRDS Top-20 per Friendly Sub-Industry (fast & avoids distressed micro/small-cap tail!)
    print("  -> Screening Expanded WRDS Top-20 Friendly Sub-Industries...")
    _, scr_top20_ext8_gsec = run_backtest(
        universe_df=u_ext8_top20_12m,
        panel_df=panel_2005,
        variant_name="_tmp_top20_ext8_gsec",
        grouping_col="gsector",
        return_screens_cache=True,
        max_workers=10,
    )
    scr_top20_ext8_gsub = filter_superset_screens_by_grouping(
        u_ext8_top20_12m, scr_top20_ext8_gsec, "gsubind"
    )

    u_core4_top20_12m = u_ext8_top20_12m[
        u_ext8_top20_12m["gsubind"].isin(CORE4_FRIENDLY)
    ].copy()
    bt_top20_core4 = run_backtest(
        universe_df=u_core4_top20_12m,
        panel_df=panel_2005,
        variant_name="1d. Expanded WRDS Top-20 Core-4 Friendly (12m)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_core4_top20_12m, scr_top20_ext8_gsub, "gsubind"
        ),
    )
    results.append(("wrds_top20_core4_12m", bt_top20_core4))

    # Head-to-head comparison: Top-50 Core-4 Friendly within gsubind (tests user's Top-20 vs Top-50 volatility/delisting hypothesis!)
    bt_top50_core4 = run_backtest(
        universe_df=u_core4_top50_12m,
        panel_df=panel_2005,
        variant_name="1e. Expanded WRDS Top-50 Core-4 Friendly (12m, includes smaller #21-#50 tail)",
        grouping_col="gsubind",
        max_workers=10,
    )
    results.append(("wrds_top50_core4_12m", bt_top50_core4))

    bt_top20_ext8 = run_backtest(
        universe_df=u_ext8_top20_12m,
        panel_df=panel_2005,
        variant_name="1f. Expanded WRDS Top-20 Extended-8 Friendly (12m)",
        grouping_col="gsubind",
        precomputed_screens=scr_top20_ext8_gsub,
    )
    results.append(("wrds_top20_ext8_12m", bt_top20_ext8))

    # 24m Formation on Expanded WRDS Top-20 Core-4 & Extended-8 Friendly
    bt_top20_ext8_24m, scr_top20_ext8_24m = run_backtest(
        universe_df=u_ext8_top20_24m,
        panel_df=panel_all,
        variant_name="1h. Expanded WRDS Top-20 Extended-8 Friendly (24m Formation)",
        grouping_col="gsubind",
        return_screens_cache=True,
        max_workers=10,
    )
    u_core4_top20_24m = u_ext8_top20_24m[
        u_ext8_top20_24m["gsubind"].isin(CORE4_FRIENDLY)
    ].copy()
    bt_top20_core4_24m = run_backtest(
        universe_df=u_core4_top20_24m,
        panel_df=panel_all,
        variant_name="1g. Expanded WRDS Top-20 Core-4 Friendly (24m Formation)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_core4_top20_24m, scr_top20_ext8_24m, "gsubind"
        ),
    )
    results.append(("wrds_top20_core4_24m", bt_top20_core4_24m))
    results.append(("wrds_top20_ext8_24m", bt_top20_ext8_24m))

    # Single-subindustry / Energy deep-dives on Expanded WRDS Top-20
    u_oil2_top20 = u_ext8_top20_12m[u_ext8_top20_12m["gsubind"].isin(OIL_CORE2)].copy()
    bt_oil2_within = run_backtest(
        universe_df=u_oil2_top20,
        panel_df=panel_2005,
        variant_name="1i. Expanded WRDS Top-20 Oil Only (Int Oil + E&P within gsubind)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_oil2_top20, scr_top20_ext8_gsub, "gsubind"
        ),
    )
    results.append(("wrds_top20_oil_within", bt_oil2_within))

    u_oil4_top20 = u_ext8_top20_12m[u_ext8_top20_12m["gsubind"].isin(OIL_ALL4)].copy()
    bt_oil4_cross = run_backtest(
        universe_df=u_oil4_top20,
        panel_df=panel_2005,
        variant_name="1j. Expanded WRDS Top-20 All Energy Cross-Sub-Industry (gsubind_A != gsubind_B)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_oil4_top20,
            filter_universe_subset_screens(u_oil4_top20, scr_top20_ext8_gsec, "gsector"),
        ),
    )
    results.append(("wrds_top20_energy_cross", bt_oil4_cross))

    u_hce_top20 = u_ext8_top20_12m[u_ext8_top20_12m["gsubind"] == "35101010"].copy()
    bt_hce_top20 = run_backtest(
        universe_df=u_hce_top20,
        panel_df=panel_2005,
        variant_name="1k. Expanded WRDS Top-20 Health Care Equipment Only (35101010)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_hce_top20, scr_top20_ext8_gsub, "gsubind"
        ),
    )
    results.append(("wrds_top20_hce_only", bt_hce_top20))

    u_home_top20 = u_ext8_top20_12m[u_ext8_top20_12m["gsubind"] == "25504030"].copy()
    bt_home_top20 = run_backtest(
        universe_df=u_home_top20,
        panel_df=panel_2005,
        variant_name="1l. Expanded WRDS Top-20 Home Improvement Retail Only (25504030)",
        grouping_col="gsubind",
        precomputed_screens=filter_universe_subset_screens(
            u_home_top20, scr_top20_ext8_gsub, "gsubind"
        ),
    )
    results.append(("wrds_top20_home_only", bt_home_top20))

    # --- IDEA 2: CROSS-SUB-INDUSTRY GICS SECTOR PAIRS (gsector_A == gsector_B & gsubind_A != gsubind_B) ---
    print("  -> Running Cross-Sub-Industry GICS Sector variants (S&P 100 & S&P 500 Top-20/Sector)...")
    bt_sp100_cross = run_backtest(
        universe_df=u_sp100_12m,
        panel_df=panel_2005,
        variant_name="2a. S&P 100 Cross-Sub-Industry GICS Sector (12m, All Sectors)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp100_12m, scr_sp100_gsec, exclude_zero_sum_ip=False
        ),
    )
    results.append(("sp100_cross_gsector_12m", bt_sp100_cross))

    bt_sp100_cross_friendly = run_backtest(
        universe_df=u_sp100_12m,
        panel_df=panel_2005,
        variant_name="2b. S&P 100 Friendly Cross-Sub-Industry Sector (12m, Ex-IP/Tech/Biopharma)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp100_12m, scr_sp100_gsec, exclude_zero_sum_ip=True
        ),
    )
    results.append(("sp100_cross_friendly_12m", bt_sp100_cross_friendly))

    # 24m Formation on S&P 100 Cross-Sub-Industry
    _, scr_sp100_24m_gsec = run_backtest(
        universe_df=u_sp100_24m,
        panel_df=panel_all,
        variant_name="_tmp_sp100_24m_gsec",
        grouping_col="gsector",
        return_screens_cache=True,
        max_workers=10,
    )
    bt_sp100_cross_24m = run_backtest(
        universe_df=u_sp100_24m,
        panel_df=panel_all,
        variant_name="2c. S&P 100 Cross-Sub-Industry GICS Sector (24m, All Sectors)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp100_24m, scr_sp100_24m_gsec, exclude_zero_sum_ip=False
        ),
    )
    results.append(("sp100_cross_gsector_24m", bt_sp100_cross_24m))

    bt_sp100_cross_friendly_24m = run_backtest(
        universe_df=u_sp100_24m,
        panel_df=panel_all,
        variant_name="2d. S&P 100 Friendly Cross-Sub-Industry Sector (24m, Ex-IP/Tech/Biopharma)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp100_24m, scr_sp100_24m_gsec, exclude_zero_sum_ip=True
        ),
    )
    results.append(("sp100_cross_friendly_24m", bt_sp100_cross_friendly_24m))

    # Expanded S&P 500 Top-20 per GICS Sector (~215 largest S&P 500 companies balanced across sectors!)
    _, scr_sp500_top20sec_12m = run_backtest(
        universe_df=u_sp500_top20sec_12m,
        panel_df=panel_2005,
        variant_name="_tmp_sp500_top20sec_12m",
        grouping_col="gsector",
        return_screens_cache=True,
        max_workers=10,
    )
    bt_sp500_cross_12m = run_backtest(
        universe_df=u_sp500_top20sec_12m,
        panel_df=panel_2005,
        variant_name="2e. S&P 500 Top-20/Sector Cross-Sub-Industry (12m, All Sectors)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp500_top20sec_12m, scr_sp500_top20sec_12m, exclude_zero_sum_ip=False
        ),
    )
    results.append(("sp500_top20sec_cross_12m", bt_sp500_cross_12m))

    bt_sp500_cross_friendly_12m = run_backtest(
        universe_df=u_sp500_top20sec_12m,
        panel_df=panel_2005,
        variant_name="2f. S&P 500 Top-20/Sector Friendly Cross-Sub-Industry (12m, Ex-IP/Tech/Biopharma)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp500_top20sec_12m, scr_sp500_top20sec_12m, exclude_zero_sum_ip=True
        ),
    )
    results.append(("sp500_top20sec_cross_friendly_12m", bt_sp500_cross_friendly_12m))

    _, scr_sp500_top20sec_24m = run_backtest(
        universe_df=u_sp500_top20sec_24m,
        panel_df=panel_all,
        variant_name="_tmp_sp500_top20sec_24m",
        grouping_col="gsector",
        return_screens_cache=True,
        max_workers=10,
    )
    bt_sp500_cross_friendly_24m = run_backtest(
        universe_df=u_sp500_top20sec_24m,
        panel_df=panel_all,
        variant_name="2g. S&P 500 Top-20/Sector Friendly Cross-Sub-Industry (24m, Ex-IP/Tech/Biopharma)",
        grouping_col="gsector",
        precomputed_screens=filter_cross_subindustry_screens(
            u_sp500_top20sec_24m, scr_sp500_top20sec_24m, exclude_zero_sum_ip=True
        ),
    )
    results.append(("sp500_top20sec_cross_friendly_24m", bt_sp500_cross_friendly_24m))

    print("[5/6] Computing summary metrics, shock-flip diagnostics, and pair catalogs...")
    summary_rows = [
        summarize_variant(bt, raw.spy, raw.ff_factors) for _, bt in results
    ]
    summary_df = pd.DataFrame(summary_rows)
    summary_df.to_csv(out_tables_dir / "experiment_summary_metrics.csv", index=False)

    # Negative-cointegration / OOS sign-flip diagnostics
    flips_headline = analyze_negative_cointegration_flips(
        bt_headline, panel_2005, u_sp100_12m
    )
    flips_cross_sp100 = analyze_negative_cointegration_flips(
        bt_sp100_cross, panel_2005, u_sp100_12m
    )
    flips_top20_core4 = analyze_negative_cointegration_flips(
        bt_top20_core4, panel_2005, u_core4_top20_12m
    )
    flips_top50_core4 = analyze_negative_cointegration_flips(
        bt_top50_core4, panel_2005, u_core4_top50_12m
    )
    flips_headline.to_csv(out_tables_dir / "oos_flips_headline_gsubind.csv", index=False)
    flips_cross_sp100.to_csv(out_tables_dir / "oos_flips_sp100_cross.csv", index=False)
    flips_top20_core4.to_csv(out_tables_dir / "oos_flips_wrds_top20_core4.csv", index=False)
    flips_top50_core4.to_csv(out_tables_dir / "oos_flips_wrds_top50_core4.csv", index=False)

    # Export detailed catalogs & trade tables for flagship Idea 1 and Idea 2 variants
    export_targets = {
        "idea1_wrds_top20_core4_12m": bt_top20_core4,
        "idea1_wrds_top50_core4_12m": bt_top50_core4,
        "idea1_wrds_top20_core4_24m": bt_top20_core4_24m,
        "idea1_wrds_top20_ext8_12m": bt_top20_ext8,
        "idea1_wrds_top20_ext8_24m": bt_top20_ext8_24m,
        "idea1_wrds_top20_energy_cross": bt_oil4_cross,
        "idea1_sp500_core4_12m": bt_sp500_core4,
        "idea2_sp100_cross_12m": bt_sp100_cross,
        "idea2_sp100_cross_friendly_12m": bt_sp100_cross_friendly,
        "idea2_sp100_cross_24m": bt_sp100_cross_24m,
        "idea2_sp100_cross_friendly_24m": bt_sp100_cross_friendly_24m,
        "idea2_sp500_top20sec_cross_12m": bt_sp500_cross_12m,
        "idea2_sp500_top20sec_cross_friendly_12m": bt_sp500_cross_friendly_12m,
        "idea2_sp500_top20sec_cross_friendly_24m": bt_sp500_cross_friendly_24m,
    }
    for tag, bt in export_targets.items():
        cat = build_pair_catalog_table(bt)
        cat.to_csv(out_tables_dir / f"pair_catalog_{tag}.csv", index=False)
        bt.trades_df.to_csv(out_tables_dir / f"trades_{tag}.csv", index=False)
        grp_col = "group_code" if bt.grouping_col == "gsector" else "gsubind"
        build_group_breakdown_table(bt, by_col=grp_col).to_csv(
            out_tables_dir / f"group_breakdown_{tag}.csv", index=False
        )

    print("\n" + "=" * 115)
    print("EXPERIMENT SUITE SUMMARY (2006-01-03 .. 2025-12-31, 40 COHORTS, 5 bps/leg, 1-DAY LAG)")
    print("=" * 115)
    cols_show = [
        "variant",
        "avg_candidates",
        "avg_m",
        "median_eg_p",
        "trades",
        "slot_util",
        "conv_rate",
        "stop_rate",
        "excess_cagr",
        "sharpe_20slot",
        "max_dd",
        "alloc_mc_cagr",
        "active_deployed_sr",
    ]
    print(summary_df[cols_show].to_string(index=False))
    print(f"\nCompleted in {time.time() - t0:.1f}s -> {out_tables_dir}")


if __name__ == "__main__":
    main()
