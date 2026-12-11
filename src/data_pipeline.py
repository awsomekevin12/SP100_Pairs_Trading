"""Point-in-time Universe and daily panel construction (Spec Sections 2 & 3).

Implements the offline data loading, Cohort calendar scheduling, CCM + historical
GICS effective-date joins, five-step Cohort Universe selection, and daily panel
return/delisting/tr_index builder. Designed for both headline reproducibility
verification and direct in-memory reuse by the 24-month formation and quarterly
reselection robustness variants.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


DEFAULT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_RAW_DIR = DEFAULT_ROOT / "data" / "raw"
DEFAULT_PROCESSED_DIR = DEFAULT_ROOT / "data" / "processed"

LINKTYPE_VALID = {"LU", "LC", "LS"}
LINKPRIM_PRIORITY = {"P": 0, "C": 1, "J": 2}
MERGER_DELACTION_TYPES = {"MER", "GEX"}
SHUMWAY_FALLBACK_RET = -0.30


@dataclass
class RawDataBundle:
    """Container for all offline cached WRDS raw parquet tables."""

    dsp500list: pd.DataFrame
    ccmxpf_linktable: pd.DataFrame
    co_hgic: pd.DataFrame
    stkdelists: pd.DataFrame
    dsf_v2: pd.DataFrame
    spy: pd.DataFrame
    ff_factors: pd.DataFrame


@dataclass
class PanelBuildArtifacts:
    """Outputs produced by building a Universe and daily panel."""

    universe: pd.DataFrame
    panel: pd.DataFrame
    drop_logs: pd.DataFrame
    active_normal_fills: pd.DataFrame
    delisting_fills: pd.DataFrame


def load_raw_bundle(raw_dir: Path = DEFAULT_RAW_DIR) -> RawDataBundle:
    """Load all raw cached parquet tables respecting Section 2.2 dtype traps."""
    dsp500 = pd.read_parquet(raw_dir / "dsp500list_v2.parquet")
    ccm = pd.read_parquet(raw_dir / "ccmxpf_linktable.parquet")
    hgic = pd.read_parquet(raw_dir / "co_hgic.parquet")
    stkdelists = pd.read_parquet(raw_dir / "stkdelists.parquet")
    dsf = pd.read_parquet(
        raw_dir / "dsf_v2_sp500_2004_2025.parquet",
        columns=[
            "permno",
            "permco",
            "dlycaldt",
            "ticker",
            "dlyprc",
            "dlyret",
            "dlyretmissflg",
            "dlycap",
            "dlydelflg",
        ],
    )

    spy_raw = pd.read_parquet(
        raw_dir / "spy_2004_2025.parquet",
        columns=["permno", "dlycaldt", "dlyret"],
    )
    spy = pd.DataFrame(
        {
            "permno": spy_raw["permno"].astype("int64"),
            "date": spy_raw["dlycaldt"].astype(str),
            "spy_ret": spy_raw["dlyret"].astype(float),
        }
    ).sort_values("date").reset_index(drop=True)

    ff_raw = pd.read_parquet(
        raw_dir / "ff_factors_daily_2004_2025.parquet",
        columns=["date", "rf", "mktrf", "smb", "hml", "umd"],
    )
    # Section 2.2 item 7: rf is string decimal (e.g. '0.00020'), NEVER divide by 100
    ff = pd.DataFrame(
        {
            "date": ff_raw["date"].astype(str),
            "rf": ff_raw["rf"].astype(float),
            "mktrf": ff_raw["mktrf"].astype(float),
            "smb": ff_raw["smb"].astype(float),
            "hml": ff_raw["hml"].astype(float),
            "umd": ff_raw["umd"].astype(float),
        }
    ).sort_values("date").reset_index(drop=True)

    return RawDataBundle(
        dsp500list=dsp500,
        ccmxpf_linktable=ccm,
        co_hgic=hgic,
        stkdelists=stkdelists,
        dsf_v2=dsf,
        spy=spy,
        ff_factors=ff,
    )


def prepare_clean_ccm(ccm_df: pd.DataFrame) -> pd.DataFrame:
    """Filter and standardize CCM link table per Section 3.3.1."""
    mask = (
        ccm_df["linktype"].isin(LINKTYPE_VALID)
        & ccm_df["linkprim"].isin(LINKPRIM_PRIORITY.keys())
        & (ccm_df["usedflag"] == 1.0)
        & ccm_df["lpermno"].notna()
    )
    sub = ccm_df.loc[
        mask, ["gvkey", "lpermno", "linkdt", "linkenddt", "linkprim"]
    ].copy()
    sub["permno"] = sub["lpermno"].astype("int64")
    sub["linkdt"] = sub["linkdt"].astype(str)
    sub["linkenddt_eff"] = sub["linkenddt"].fillna("9999-12-31").astype(str)
    sub["prim_rank"] = sub["linkprim"].map(LINKPRIM_PRIORITY).astype("int64")
    return sub[["permno", "gvkey", "linkdt", "linkenddt_eff", "prim_rank"]].reset_index(
        drop=True
    )


def prepare_clean_hgic(hgic_df: pd.DataFrame) -> pd.DataFrame:
    """Filter and standardize Compustat historical GICS table per Section 3.3.2."""
    sub = hgic_df.loc[
        hgic_df["indtype"] == "GICS",
        ["gvkey", "indfrom", "indthru", "gsector", "ggroup", "gind", "gsubind"],
    ].copy()
    sub["indfrom"] = sub["indfrom"].astype(str)
    sub["indthru_eff"] = sub["indthru"].fillna("9999-12-31").astype(str)
    return sub[
        ["gvkey", "indfrom", "indthru_eff", "gsector", "ggroup", "gind", "gsubind"]
    ].reset_index(drop=True)


def build_cohort_schedule(
    calendar_dates: List[str],
    cadence: str = "semi_annual",
    formation_months: int = 12,
    start_year: int = 2006,
    end_year: int = 2025,
) -> pd.DataFrame:
    """Construct Cohort boundary dates on trading calendar C (Sections 3.2 & 7.6).

    Parameters
    ----------
    calendar_dates : sorted list of unique 'YYYY-MM-DD' trading dates
    cadence : 'semi_annual' (40 Cohorts) or 'quarterly' (80 Cohorts)
    formation_months : 12 (headline) or 24 (Section 7.6 Row 5)
    """
    cal = np.array(sorted(set(calendar_dates)), dtype="U10")
    if formation_months not in (12, 24):
        raise ValueError(f"Unsupported formation_months={formation_months}")
    years_back = formation_months // 12

    def first_on_or_after(target: str) -> str:
        idx = int(np.searchsorted(cal, target, side="left"))
        if idx >= len(cal):
            raise ValueError(f"No trading date on or after {target}")
        return str(cal[idx])

    def last_on_or_before(target: str) -> str:
        idx = int(np.searchsorted(cal, target, side="right")) - 1
        if idx < 0:
            raise ValueError(f"No trading date on or before {target}")
        return str(cal[idx])

    def last_strictly_before(target: str) -> str:
        idx = int(np.searchsorted(cal, target, side="left")) - 1
        if idx < 0:
            raise ValueError(f"No trading date strictly before {target}")
        return str(cal[idx])

    rows = []
    if cadence == "semi_annual":
        for y in range(start_year, end_year + 1):
            # H1
            rows.append(
                {
                    "period_id": f"{y}H1",
                    "form_start": first_on_or_after(f"{y - years_back}-01-01"),
                    "rank_date": last_on_or_before(f"{y - 1}-12-31"),
                    "trade_start": first_on_or_after(f"{y}-01-01"),
                    "trade_end": last_on_or_before(f"{y}-06-30"),
                }
            )
            # H2
            rows.append(
                {
                    "period_id": f"{y}H2",
                    "form_start": first_on_or_after(f"{y - years_back}-07-01"),
                    "rank_date": last_on_or_before(f"{y}-06-30"),
                    "trade_start": first_on_or_after(f"{y}-07-01"),
                    "trade_end": last_on_or_before(f"{y}-12-31"),
                }
            )
    elif cadence == "quarterly":
        quarter_specs = [
            ("Q1", 1, "03-31"),
            ("Q2", 4, "06-30"),
            ("Q3", 7, "09-30"),
            ("Q4", 10, "12-31"),
        ]
        for y in range(start_year, end_year + 1):
            for q_label, m0, end_mmdd in quarter_specs:
                rows.append(
                    {
                        "period_id": f"{y}{q_label}",
                        "form_start": first_on_or_after(f"{y - years_back}-{m0:02d}-01"),
                        "rank_date": last_strictly_before(f"{y}-{m0:02d}-01"),
                        "trade_start": first_on_or_after(f"{y}-{m0:02d}-01"),
                        "trade_end": last_on_or_before(f"{y}-{end_mmdd}"),
                    }
                )
    else:
        raise ValueError(f"Unsupported cadence={cadence}")

    return pd.DataFrame(rows)


def join_ccm_and_gics_on_keys(
    keys_df: pd.DataFrame,
    clean_ccm: pd.DataFrame,
    clean_hgic: pd.DataFrame,
) -> pd.DataFrame:
    """Attach point-in-time CCM gvkey and GICS codes to unique (permno, d_eff) keys.

    Expects `keys_df` to contain columns `['permno', 'd_eff']` with unique rows.
    Applies exact Section 3.3 tie-breakers:
      - CCM: linkdt <= d_eff <= linkenddt_eff; tie-break 'P' > 'C' > 'J', lowest gvkey
      - GICS: indfrom <= d_eff <= indthru_eff; tie-break latest indfrom, lowest gsubind
    """
    relevant_pms = keys_df["permno"].unique()
    ccm_sub = clean_ccm.loc[clean_ccm["permno"].isin(relevant_pms)].copy()

    # Pre-sort ccm_sub by tie-break priority so keep='first' after stable merge picks winner
    ccm_sub = ccm_sub.sort_values(
        ["permno", "prim_rank", "gvkey"], ascending=[True, True, True]
    ).reset_index(drop=True)

    keys_indexed = keys_df.reset_index(drop=True).copy()
    keys_indexed["_key_id"] = np.arange(len(keys_indexed), dtype="int64")

    m_ccm = keys_indexed.merge(ccm_sub, on="permno", how="inner", sort=False)
    valid_ccm = (m_ccm["linkdt"] <= m_ccm["d_eff"]) & (
        m_ccm["d_eff"] <= m_ccm["linkenddt_eff"]
    )
    m_ccm_valid = m_ccm.loc[valid_ccm]
    # Because keys_indexed is ordered and ccm_sub is pre-sorted by (prim_rank, gvkey),
    # sorting only colliding _key_id rows avoids sorting 3.8M string keys
    if m_ccm_valid["_key_id"].duplicated().any():
        m_ccm_valid = m_ccm_valid.sort_values(
            ["_key_id", "prim_rank", "gvkey"], ascending=[True, True, True]
        )
    ccm_best = m_ccm_valid.drop_duplicates(subset=["_key_id"], keep="first")[
        ["_key_id", "gvkey"]
    ]
    out = keys_indexed.merge(ccm_best, on="_key_id", how="left")

    # 2. Historical GICS join on unique (gvkey, d_eff)
    gv_mask = out["gvkey"].notna()
    gv_keys = (
        out.loc[gv_mask, ["gvkey", "d_eff"]]
        .drop_duplicates()
        .reset_index(drop=True)
    )
    gv_keys["_gv_id"] = np.arange(len(gv_keys), dtype="int64")

    hgic_sub = clean_hgic.loc[
        clean_hgic["gvkey"].isin(gv_keys["gvkey"].unique())
    ].sort_values(
        ["gvkey", "indfrom", "gsubind"], ascending=[True, False, True]
    )

    m_hgic = gv_keys.merge(hgic_sub, on="gvkey", how="inner", sort=False)
    valid_hgic = (m_hgic["indfrom"] <= m_hgic["d_eff"]) & (
        m_hgic["d_eff"] <= m_hgic["indthru_eff"]
    )
    m_hgic_valid = m_hgic.loc[valid_hgic]
    if m_hgic_valid["_gv_id"].duplicated().any():
        m_hgic_valid = m_hgic_valid.sort_values(
            ["_gv_id", "indfrom", "gsubind"], ascending=[True, False, True]
        )
    hgic_best = m_hgic_valid.drop_duplicates(subset=["_gv_id"], keep="first")[
        ["_gv_id", "gsector", "ggroup", "gind", "gsubind"]
    ]
    gv_resolved = gv_keys.merge(hgic_best, on="_gv_id", how="left").drop(
        columns=["_gv_id"]
    )

    out = out.merge(gv_resolved, on=["gvkey", "d_eff"], how="left").drop(
        columns=["_key_id"]
    )
    return out


def select_cohort_universes(
    schedule_df: pd.DataFrame,
    dsf_df: pd.DataFrame,
    dsp500_df: pd.DataFrame,
    clean_ccm: pd.DataFrame,
    clean_hgic: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Select the 100-Company Universe on each Cohort rank_date (Section 3.4)."""
    needed_dates = set(schedule_df["rank_date"]).union(set(schedule_df["form_start"]))
    dsf_sub = dsf_df.loc[
        dsf_df["dlycaldt"].isin(needed_dates) & (dsf_df["dlydelflg"] == "N"),
        ["permno", "permco", "dlycaldt", "ticker", "dlyprc", "dlycap"],
    ].copy()

    # Pre-index dsf snapshots by date for fast lookup
    dsf_by_date: Dict[str, pd.DataFrame] = {
        dt: grp.copy() for dt, grp in dsf_sub.groupby("dlycaldt", sort=False)
    }

    # Precompute CCM + GICS for all active (permno, rank_date) pairs
    # Note: on rank_date, Step 1 requires dlydelflg == 'N', so d_eff == rank_date.
    rank_dates = sorted(set(schedule_df["rank_date"]))
    rank_rows = dsf_sub.loc[
        dsf_sub["dlycaldt"].isin(rank_dates), ["permno", "dlycaldt"]
    ].drop_duplicates()
    rank_keys = rank_rows.rename(columns={"dlycaldt": "d_eff"})
    meta_on_rank = join_ccm_and_gics_on_keys(rank_keys, clean_ccm, clean_hgic).rename(
        columns={"d_eff": "dlycaldt"}
    )

    dsp = dsp500_df[["permno", "mbrstartdt", "mbrenddt"]].copy()
    dsp["mbrstartdt"] = dsp["mbrstartdt"].astype(str)
    dsp["mbrenddt"] = dsp["mbrenddt"].fillna("9999-12-31").astype(str)

    universe_chunks: List[pd.DataFrame] = []
    drop_records: List[Dict[str, object]] = []

    for row in schedule_df.itertuples(index=False):
        period_id = str(row.period_id)
        form_start = str(row.form_start)
        rank_date = str(row.rank_date)
        trade_start = str(row.trade_start)
        trade_end = str(row.trade_end)

        # Step 1: Active S&P 500 pool on rank_date
        active_sp500_permnos = set(
            dsp.loc[
                (dsp["mbrstartdt"] <= rank_date) & (rank_date <= dsp["mbrenddt"]),
                "permno",
            ]
        )
        snap_rank = dsf_by_date.get(rank_date)
        if snap_rank is None:
            raise ValueError(f"Missing dsf_v2 rows on rank_date={rank_date}")

        pool = snap_rank.loc[
            snap_rank["permno"].isin(active_sp500_permnos)
            & snap_rank["dlycap"].notna()
            & (snap_rank["dlycap"] > 0.0)
        ].copy()

        # Step 2: Total Company market cap across all active S&P 500 Securities of permco
        company_caps = (
            pool.groupby("permco", as_index=False)["dlycap"]
            .sum()
            .rename(columns={"dlycap": "company_cap"})
        )
        pool = pool.merge(company_caps, on="permco", how="left")

        # Attach CCM + GICS on rank_date
        pool = pool.merge(meta_on_rank, on=["permno", "dlycaldt"], how="left")

        # Check form_start trading presence (dlydelflg == 'N' already filtered, dlyprc non-NULL)
        snap_form = dsf_by_date.get(form_start)
        if snap_form is None:
            raise ValueError(f"Missing dsf_v2 rows on form_start={form_start}")
        permnos_on_form_start = set(
            snap_form.loc[snap_form["dlyprc"].notna(), "permno"]
        )
        pool["has_form_start"] = pool["permno"].isin(permnos_on_form_start)
        pool["has_ccm"] = pool["gvkey"].notna()
        pool["has_gics"] = (
            pool["gsector"].notna()
            & pool["ggroup"].notna()
            & pool["gind"].notna()
            & pool["gsubind"].notna()
        )

        # Step 3: Security-level Eligibility filter + sequential Company-level drop counts
        all_permcos = set(pool["permco"])

        pool_after_ipo = pool.loc[pool["has_form_start"]]
        permcos_after_ipo = set(pool_after_ipo["permco"])
        dropped_ipo_permcos = all_permcos - permcos_after_ipo

        pool_after_ccm = pool_after_ipo.loc[pool_after_ipo["has_ccm"]]
        permcos_after_ccm = set(pool_after_ccm["permco"])
        dropped_ccm_permcos = permcos_after_ipo - permcos_after_ccm

        pool_after_gics = pool_after_ccm.loc[pool_after_ccm["has_gics"]].copy()
        permcos_after_gics = set(pool_after_gics["permco"])
        dropped_gics_permcos = permcos_after_ccm - permcos_after_gics

        dropped_gics_rows = pool_after_ccm.loc[
            pool_after_ccm["permco"].isin(dropped_gics_permcos),
            ["permno", "permco", "ticker", "gvkey"],
        ]
        dropped_ipo_tickers = sorted(
            pool.loc[pool["permco"].isin(dropped_ipo_permcos), "ticker"]
            .dropna()
            .astype(str)
            .unique()
            .tolist()
        )

        drop_records.append(
            {
                "period_id": period_id,
                "form_start": form_start,
                "rank_date": rank_date,
                "active_sp500_companies": len(all_permcos),
                "drop_ipo": len(dropped_ipo_permcos),
                "drop_ccm": len(dropped_ccm_permcos),
                "drop_gics": len(dropped_gics_permcos),
                "eligible_companies": len(permcos_after_gics),
                "dropped_ipo_tickers": ",".join(dropped_ipo_tickers),
                "dropped_gics_permnos": ",".join(
                    str(int(p)) for p in sorted(dropped_gics_rows["permno"].unique())
                ),
                "dropped_gics_tickers": ",".join(
                    sorted(dropped_gics_rows["ticker"].dropna().astype(str).unique())
                ),
            }
        )

        # Step 4: One representative Eligible Security per Company (largest dlycap, tie lowest permno)
        reps = (
            pool_after_gics.sort_values(
                ["permco", "dlycap", "permno"],
                ascending=[True, False, True],
            )
            .drop_duplicates(subset=["permco"], keep="first")
            .copy()
        )

        # Step 5: Top-100 rank cut by descending company_cap (tie lowest permco)
        top100 = (
            reps.sort_values(
                ["company_cap", "permco"],
                ascending=[False, True],
            )
            .head(100)
            .reset_index(drop=True)
        )
        if len(top100) != 100:
            raise ValueError(
                f"Cohort {period_id} yielded {len(top100)} Eligible Companies (< 100)"
            )

        top100["period_id"] = period_id
        top100["cap_rank"] = np.arange(1, 101, dtype="int64")
        top100["ticker"] = top100["ticker"].astype(str)
        top100["form_start"] = pd.to_datetime(form_start)
        top100["rank_date"] = pd.to_datetime(rank_date)
        top100["trade_start"] = pd.to_datetime(trade_start)
        top100["trade_end"] = pd.to_datetime(trade_end)

        cols = [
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
        universe_chunks.append(top100[cols])

    universe_df = pd.concat(universe_chunks, ignore_index=True)
    universe_df["permno"] = universe_df["permno"].astype("int64")
    universe_df["permco"] = universe_df["permco"].astype("int64")
    universe_df["cap_rank"] = universe_df["cap_rank"].astype("int64")
    drop_logs_df = pd.DataFrame(drop_records)
    return universe_df, drop_logs_df


def build_daily_panel(
    dsf_df: pd.DataFrame,
    universe_df: pd.DataFrame,
    clean_ccm: pd.DataFrame,
    clean_hgic: pd.DataFrame,
    stkdelists_df: pd.DataFrame,
    start_date: str = "2005-01-03",
    end_date: str = "2025-12-31",
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Build daily Security panel following Section 3.3 and Section 3.5 rules.

    Returns
    -------
    panel_df : clean daily panel sorted by ['date', 'permno'] (Section 3.6.A schema)
    active_normal_fills_df : Section 4.3 List 1 (normal-day 0% fills in active windows)
    delisting_fills_df : Section 4.3 List 2 (full-panel NULL delisting return fills)
    """
    sub = dsf_df.loc[
        (dsf_df["dlycaldt"] >= start_date) & (dsf_df["dlycaldt"] <= end_date)
    ].copy()
    sub = sub.sort_values(["permno", "dlycaldt"], ascending=[True, True]).reset_index(
        drop=True
    )

    # Section 3.5.1: delisted_flag = (dlydelflg == 'Y'); keep at most first 'Y' row
    is_y = sub["dlydelflg"] == "Y"
    if is_y.any():
        # Any row strictly after a security's first 'Y' row is dropped
        y_cum = is_y.groupby(sub["permno"]).cumsum()
        keep_mask = (y_cum == 0) | (is_y & (y_cum == 1))
        if not keep_mask.all():
            sub = sub.loc[keep_mask].reset_index(drop=True)

    sub["delisted_flag"] = sub["dlydelflg"] == "Y"

    # Section 3.5.6: Ticker cleanup (forward-fill within permno, backward-fill leading)
    sub["ticker"] = (
        sub.groupby("permno", sort=False)["ticker"]
        .ffill()
        .groupby(sub["permno"], sort=False)
        .bfill()
        .astype(str)
    )

    # Track last non-NULL dlyprc on prior 'N' rows for Section 3.5.3 price-implied fallback
    n_prc = sub["dlyprc"].where(~sub["delisted_flag"] & (sub["dlyprc"] != 0.0))
    last_close_prc = (
        n_prc.groupby(sub["permno"], sort=False)
        .ffill()
        .groupby(sub["permno"], sort=False)
        .shift(1)
    )

    # Normal-day NULL return tracking before filling
    normal_null_mask = (~sub["delisted_flag"]) & sub["dlyret"].isna()
    delist_null_mask = sub["delisted_flag"] & sub["dlyret"].isna()

    ret = sub["dlyret"].to_numpy(dtype="float64", copy=True)

    # Section 3.5.2: Normal trading rows ('N') with NULL dlyret -> 0.0
    if normal_null_mask.any():
        ret[normal_null_mask.to_numpy()] = 0.0

    # Section 3.5.3: Delisting rows ('Y') with NULL dlyret -> fallback rules
    delist_fill_records: List[Dict[str, object]] = []
    if delist_null_mask.any():
        stk_action_map = dict(
            zip(
                stkdelists_df["permno"].astype("int64"),
                stkdelists_df["delactiontype"].astype(str),
            )
        )
        null_delist_indices = np.flatnonzero(delist_null_mask.to_numpy())
        for idx in null_delist_indices:
            pm = int(sub.iat[idx, sub.columns.get_loc("permno")])
            dt = str(sub.iat[idx, sub.columns.get_loc("dlycaldt")])
            tkr = str(sub.iat[idx, sub.columns.get_loc("ticker")])
            prc_y = sub.iat[idx, sub.columns.get_loc("dlyprc")]
            prev_prc = last_close_prc.iat[idx]
            del_action = stk_action_map.get(pm, " missing")

            if (
                pd.notna(prc_y)
                and float(prc_y) != 0.0
                and pd.notna(prev_prc)
                and float(prev_prc) != 0.0
            ):
                filled_val = abs(float(prc_y)) / abs(float(prev_prc)) - 1.0
                fill_method = "price_ratio"
            else:
                if del_action in MERGER_DELACTION_TYPES:
                    filled_val = 0.0
                    fill_method = "code_merger_0pct"
                else:
                    filled_val = SHUMWAY_FALLBACK_RET
                    fill_method = "code_shumway_neg30pct"

            ret[idx] = filled_val
            delist_fill_records.append(
                {
                    "date": dt,
                    "permno": pm,
                    "ticker": tkr,
                    "delactiontype": del_action,
                    "fill_method": fill_method,
                    "filled_ret": filled_val,
                }
            )

    sub["ret"] = ret

    # Section 3.5.4: Total-return index cumprod(1 + ret) per permno
    sub["one_plus_ret"] = 1.0 + sub["ret"]
    sub["tr_index"] = sub.groupby("permno", sort=False)["one_plus_ret"].cumprod()

    # Section 3.3: Effective lookup date d_eff = min(d, last_trading_dt(permno))
    last_trd_dt = (
        sub.loc[~sub["delisted_flag"]]
        .groupby("permno", sort=False)["dlycaldt"]
        .max()
        .rename("last_trading_dt")
    )
    sub = sub.merge(last_trd_dt, on="permno", how="left")
    # If a permno only had a 'Y' row inside the slice, fallback to dlycaldt itself
    sub["d_eff"] = np.where(
        sub["last_trading_dt"].isna() | (sub["dlycaldt"] <= sub["last_trading_dt"]),
        sub["dlycaldt"],
        sub["last_trading_dt"],
    )

    unique_keys = sub[["permno", "d_eff"]].drop_duplicates().reset_index(drop=True)
    meta_joined = join_ccm_and_gics_on_keys(unique_keys, clean_ccm, clean_hgic)
    sub = sub.merge(
        meta_joined[["permno", "d_eff", "gsector", "ggroup", "gind", "gsubind"]],
        on=["permno", "d_eff"],
        how="left",
    )

    # Section 3.5.5: in_universe boolean during [trade_start .. trade_end] for Cohort members
    u_intervals = universe_df[
        ["period_id", "permno", "form_start", "rank_date", "trade_start", "trade_end"]
    ].copy()
    u_intervals["form_start_s"] = pd.to_datetime(u_intervals["form_start"]).dt.strftime(
        "%Y-%m-%d"
    )
    u_intervals["trade_start_s"] = pd.to_datetime(
        u_intervals["trade_start"]
    ).dt.strftime("%Y-%m-%d")
    u_intervals["trade_end_s"] = pd.to_datetime(u_intervals["trade_end"]).dt.strftime(
        "%Y-%m-%d"
    )

    # Map every trading date in [2006..2025] to its active trading Cohort period_id
    cohort_bounds = (
        u_intervals[["period_id", "trade_start_s", "trade_end_s"]]
        .drop_duplicates()
        .sort_values("trade_start_s")
    )
    unique_dates = pd.DataFrame({"dlycaldt": sorted(sub["dlycaldt"].unique())})
    date_to_cohort: Dict[str, str] = {}
    all_dates_arr = unique_dates["dlycaldt"].to_numpy()
    for r in cohort_bounds.itertuples(index=False):
        i0 = int(np.searchsorted(all_dates_arr, r.trade_start_s, side="left"))
        i1 = int(np.searchsorted(all_dates_arr, r.trade_end_s, side="right"))
        for d_str in all_dates_arr[i0:i1]:
            date_to_cohort[str(d_str)] = str(r.period_id)

    sub["active_trade_period"] = sub["dlycaldt"].map(date_to_cohort)
    selected_pairs_set = set(
        zip(
            u_intervals["period_id"].astype(str),
            u_intervals["permno"].astype("int64"),
        )
    )
    sub["in_universe"] = [
        (prd, pm) in selected_pairs_set if pd.notna(prd) else False
        for prd, pm in zip(sub["active_trade_period"], sub["permno"])
    ]

    # Section 4.3 List 1: Active-window normal-day 0% return fills
    normal_null_rows = sub.loc[
        normal_null_mask.values,
        ["dlycaldt", "permno", "ticker", "dlyretmissflg"],
    ].rename(columns={"dlycaldt": "date"})

    delist_dates_map = (
        sub.loc[sub["delisted_flag"]]
        .set_index("permno")["dlycaldt"]
        .to_dict()
    )

    active_fill_records: List[Dict[str, object]] = []
    if not normal_null_rows.empty:
        m_fills = u_intervals.merge(normal_null_rows, on="permno", how="inner")
        for r in m_fills.itertuples(index=False):
            del_dt = delist_dates_map.get(int(r.permno), "9999-12-31")
            eff_end = min(str(r.trade_end_s), str(del_dt))
            if str(r.form_start_s) <= str(r.date) <= eff_end:
                active_fill_records.append(
                    {
                        "period_id": str(r.period_id),
                        "date": str(r.date),
                        "permno": int(r.permno),
                        "ticker": str(r.ticker),
                        "dlyretmissflg": str(r.dlyretmissflg),
                    }
                )

    active_normal_fills_df = pd.DataFrame(
        active_fill_records,
        columns=["period_id", "date", "permno", "ticker", "dlyretmissflg"],
    )
    if not active_normal_fills_df.empty:
        active_normal_fills_df = active_normal_fills_df.sort_values(
            ["date", "permno", "period_id"]
        ).reset_index(drop=True)

    delisting_fills_df = pd.DataFrame(
        delist_fill_records,
        columns=[
            "date",
            "permno",
            "ticker",
            "delactiontype",
            "fill_method",
            "filled_ret",
        ],
    )

    panel = (
        sub.rename(columns={"dlycaldt": "date"})[
            [
                "date",
                "permno",
                "permco",
                "ticker",
                "gsector",
                "ggroup",
                "gind",
                "gsubind",
                "ret",
                "tr_index",
                "in_universe",
                "delisted_flag",
            ]
        ]
        .sort_values(["date", "permno"], ascending=[True, True])
        .reset_index(drop=True)
    )
    panel["permno"] = panel["permno"].astype("int64")
    panel["permco"] = panel["permco"].astype("int64")
    for gcol in ("gsector", "ggroup", "gind", "gsubind"):
        panel[gcol] = panel[gcol].astype(object).where(panel[gcol].notna(), None)
    panel["ret"] = panel["ret"].astype("float64")
    panel["tr_index"] = panel["tr_index"].astype("float64")
    panel["in_universe"] = panel["in_universe"].astype(bool)
    panel["delisted_flag"] = panel["delisted_flag"].astype(bool)

    return panel, active_normal_fills_df, delisting_fills_df


def build_universe_and_panel_from_raw(
    raw_bundle: RawDataBundle,
    cadence: str = "semi_annual",
    formation_months: int = 12,
    panel_start_date: str = "2005-01-03",
    panel_end_date: str = "2025-12-31",
    start_year: int = 2006,
    end_year: int = 2025,
) -> PanelBuildArtifacts:
    """End-to-end builder for headline verification and robustness variants."""
    cal_dates = sorted(
        raw_bundle.dsf_v2.loc[
            (raw_bundle.dsf_v2["dlycaldt"] >= panel_start_date)
            & (raw_bundle.dsf_v2["dlycaldt"] <= panel_end_date),
            "dlycaldt",
        ]
        .unique()
        .tolist()
    )
    schedule = build_cohort_schedule(
        calendar_dates=cal_dates,
        cadence=cadence,
        formation_months=formation_months,
        start_year=start_year,
        end_year=end_year,
    )
    clean_ccm = prepare_clean_ccm(raw_bundle.ccmxpf_linktable)
    clean_hgic = prepare_clean_hgic(raw_bundle.co_hgic)

    universe_df, drop_logs_df = select_cohort_universes(
        schedule_df=schedule,
        dsf_df=raw_bundle.dsf_v2,
        dsp500_df=raw_bundle.dsp500list,
        clean_ccm=clean_ccm,
        clean_hgic=clean_hgic,
    )
    panel_df, active_normal_fills_df, delisting_fills_df = build_daily_panel(
        dsf_df=raw_bundle.dsf_v2,
        universe_df=universe_df,
        clean_ccm=clean_ccm,
        clean_hgic=clean_hgic,
        stkdelists_df=raw_bundle.stkdelists,
        start_date=panel_start_date,
        end_date=panel_end_date,
    )
    return PanelBuildArtifacts(
        universe=universe_df,
        panel=panel_df,
        drop_logs=drop_logs_df,
        active_normal_fills=active_normal_fills_df,
        delisting_fills=delisting_fills_df,
    )
