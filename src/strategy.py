"""Bidirectional Engle-Granger formation screening and per-Pair trading engine (Spec Sections 5 & 6).

Implements:
  - Frozen Cohort candidate enumeration by GICS level (`gsubind` headline; `gind`,
    `ggroup`, `gsector` for Section 7.6 robustness).
  - Bidirectional two-step Engle-Granger cointegration screen (`coint(..., trend='c',
    autolag='aic')`) with deterministic tie-breaking, OLS `(gamma, c, sigma)` estimation,
    and Top-20 Slot assignment (by EG p-value or RLF SSD).
  - Isolated five-step daily trading state machine per Pair with 1-day GGR execution
    lag, same-day delisting override, same-day `trade_end` force-close, minimum 1-day
    holding guard (`idx <= K - 3`), and permanent Cohort retirement after `|z| >= 4`
    stop-loss.
"""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
import os
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from statsmodels.tsa.stattools import coint


N_SLOTS = 20
PVALUE_THRESHOLD = 0.05
ENTRY_Z = 2.0
EXIT_Z = 0.0
STOP_Z = 4.0
ONE_WAY_COST = 0.0005  # 5 bps per leg -> 5 bps * (w_A + w_B) = 5 bps per Slot


@dataclass(frozen=True)
class SelectedPair:
    """Frozen formation parameters and metadata for a selected Cohort Pair."""

    period_id: str
    slot_id: int  # 1 .. 20
    permno_a: int
    permno_b: int
    ticker_a: str
    ticker_b: str
    group_code: str
    gsubind_a: str
    gsubind_b: str
    eg_pvalue: float
    rlf_ssd: float
    gamma: float
    intercept_c: float
    spread_sigma: float
    weight_a: float
    weight_b: float


@dataclass
class ClosedTrade:
    """Complete accounting record for one closed Pair trade."""

    period_id: str
    slot_id: int
    permno_a: int
    permno_b: int
    ticker_a: str
    ticker_b: str
    group_code: str
    gsubind: str
    gamma: float
    weight_a: float
    weight_b: float
    direction: int  # +1 Long Spread, -1 Short Spread
    entry_signal_date: str
    entry_signal_z: float
    entry_date: str
    exit_date: str
    holding_days: int
    exit_reason: str  # 'profit_exit', 'stop_loss', 'period_end', 'delisting'
    r_trade: float
    pnl_port: float
    delisted_leg: str  # '', 'A', 'B', or 'AB'
    exit_day_ret_a: float
    exit_day_ret_b: float


@dataclass
class PairBookResult:
    """Output of running one Pair's isolated state machine over a Cohort."""

    slot_returns: np.ndarray  # shape (K,)
    active_mtm: np.ndarray  # bool shape (K,), True when overnight pos != 0
    closed_trades: List[ClosedTrade]


@dataclass
class BacktestResult:
    """Complete daily and trade-level output across all Cohorts."""

    variant_name: str
    grouping_col: str
    ranking_mode: str
    daily_df: pd.DataFrame  # T rows: date, period_id, portfolio_ret, slot_1..slot_20
    slot_returns_matrix: np.ndarray  # shape (T, 20)
    slot_active_matrix: np.ndarray  # bool shape (T, 20)
    trades_df: pd.DataFrame
    cohort_summary_df: pd.DataFrame
    selected_pairs_df: pd.DataFrame


def fit_ols_spread(y_a: np.ndarray, y_b: np.ndarray) -> Tuple[float, float, float]:
    """Fit formation OLS y_A = c + gamma * y_B + e and sample residual std (ddof=1)."""
    mean_a = float(np.mean(y_a))
    mean_b = float(np.mean(y_b))
    da = y_a - mean_a
    db = y_b - mean_b
    denom = float(np.dot(db, db))
    if denom <= 0.0:
        return 0.0, mean_a, 0.0
    gamma = float(np.dot(da, db) / denom)
    intercept_c = float(mean_a - gamma * mean_b)
    resid = y_a - (intercept_c + gamma * y_b)
    sigma = float(np.std(resid, ddof=1))
    return gamma, intercept_c, sigma


def screen_cohort_candidates(
    cohort_universe: pd.DataFrame,
    form_tr_matrix: Dict[int, np.ndarray],
    grouping_col: str = "gsubind",
) -> Tuple[List[Dict[str, object]], int, int]:
    """Run bidirectional Engle-Granger screen across all candidate Pairs in a Cohort.

    Returns
    -------
    qualifying_records : list of dicts for all Pairs satisfying p < 0.05, gamma > 0, sigma > 0
    n_candidates : total unordered candidate Pairs tested
    n_isolated_companies : Companies with zero candidate partners in this Cohort
    """
    u_sorted = cohort_universe.sort_values("permno", ascending=True).reset_index(
        drop=True
    )
    permnos = u_sorted["permno"].to_numpy(dtype="int64")
    tickers = u_sorted["ticker"].astype(str).to_numpy()
    groups = u_sorted[grouping_col].astype(str).to_numpy()
    gsubinds = u_sorted["gsubind"].astype(str).to_numpy()

    # Precompute log(tr_index) and formation-start-normalized tr_index for each Security
    log_tr: Dict[int, np.ndarray] = {}
    norm_tr: Dict[int, np.ndarray] = {}
    for pm in permnos:
        pm_int = int(pm)
        tr_arr = form_tr_matrix[pm_int]
        log_tr[pm_int] = np.log(tr_arr)
        norm_tr[pm_int] = tr_arr / tr_arr[0]

    # Count isolated companies
    _, group_counts = np.unique(groups, return_counts=True)
    n_isolated = int(np.sum(group_counts == 1))

    n_sec = len(permnos)
    n_candidates = 0
    qualifying: List[Dict[str, object]] = []

    for idx_i in range(n_sec):
        grp_i = groups[idx_i]
        pm_i = int(permnos[idx_i])
        yi = log_tr[pm_i]
        ni = norm_tr[pm_i]

        for idx_j in range(idx_i + 1, n_sec):
            if groups[idx_j] != grp_i:
                continue
            n_candidates += 1
            pm_j = int(permnos[idx_j])  # pm_i < pm_j guaranteed by sort
            yj = log_tr[pm_j]
            nj = norm_tr[pm_j]

            _, p_ij, _ = coint(yi, yj, trend="c", autolag="aic")
            _, p_ji, _ = coint(yj, yi, trend="c", autolag="aic")

            # Section 6.3.3: '<=' breaks exact ties deterministically by permno_i < permno_j
            if float(p_ij) <= float(p_ji):
                pm_a, pm_b = pm_i, pm_j
                tkr_a, tkr_b = str(tickers[idx_i]), str(tickers[idx_j])
                gsub_a, gsub_b = str(gsubinds[idx_i]), str(gsubinds[idx_j])
                ya, yb = yi, yj
                p_val = float(p_ij)
            else:
                pm_a, pm_b = pm_j, pm_i
                tkr_a, tkr_b = str(tickers[idx_j]), str(tickers[idx_i])
                gsub_a, gsub_b = str(gsubinds[idx_j]), str(gsubinds[idx_i])
                ya, yb = yj, yi
                p_val = float(p_ji)

            if not (p_val < PVALUE_THRESHOLD):
                continue

            gamma, intercept_c, sigma = fit_ols_spread(ya, yb)
            if not (gamma > 0.0 and sigma > 0.0 and np.isfinite(gamma) and np.isfinite(sigma)):
                continue

            ssd = float(np.sum((ni - nj) ** 2))
            qualifying.append(
                {
                    "permno_a": pm_a,
                    "permno_b": pm_b,
                    "ticker_a": tkr_a,
                    "ticker_b": tkr_b,
                    "group_code": str(grp_i),
                    "gsubind_a": gsub_a,
                    "gsubind_b": gsub_b,
                    "eg_pvalue": p_val,
                    "rlf_ssd": ssd,
                    "gamma": gamma,
                    "intercept_c": intercept_c,
                    "spread_sigma": sigma,
                    "min_permno": min(pm_a, pm_b),
                    "max_permno": max(pm_a, pm_b),
                }
            )

    return qualifying, n_candidates, n_isolated


def rank_and_assign_slots(
    period_id: str,
    qualifying_records: List[Dict[str, object]],
    ranking_mode: str = "eg_pvalue",
    max_slots: int = N_SLOTS,
) -> List[SelectedPair]:
    """Rank qualifying Pairs and assign Top-M permanently to Slots 1..M (Section 6.3.6)."""
    if ranking_mode == "eg_pvalue":
        sort_key = lambda r: (r["eg_pvalue"], r["min_permno"], r["max_permno"])
    elif ranking_mode == "rlf_ssd":
        sort_key = lambda r: (r["rlf_ssd"], r["min_permno"], r["max_permno"])
    else:
        raise ValueError(f"Unsupported ranking_mode={ranking_mode}")

    ranked = sorted(qualifying_records, key=sort_key)[:max_slots]
    selected: List[SelectedPair] = []
    for slot_idx, rec in enumerate(ranked, start=1):
        gamma = float(rec["gamma"])
        w_a = 1.0 / (1.0 + gamma)
        w_b = gamma / (1.0 + gamma)
        selected.append(
            SelectedPair(
                period_id=period_id,
                slot_id=slot_idx,
                permno_a=int(rec["permno_a"]),
                permno_b=int(rec["permno_b"]),
                ticker_a=str(rec["ticker_a"]),
                ticker_b=str(rec["ticker_b"]),
                group_code=str(rec["group_code"]),
                gsubind_a=str(rec["gsubind_a"]),
                gsubind_b=str(rec["gsubind_b"]),
                eg_pvalue=float(rec["eg_pvalue"]),
                rlf_ssd=float(rec["rlf_ssd"]),
                gamma=gamma,
                intercept_c=float(rec["intercept_c"]),
                spread_sigma=float(rec["spread_sigma"]),
                weight_a=w_a,
                weight_b=w_b,
            )
        )
    return selected


def run_pair_trading_book(
    pair: SelectedPair,
    trade_dates: Sequence[str],
    has_row_a: np.ndarray,
    ret_a: np.ndarray,
    tr_a: np.ndarray,
    delist_a: np.ndarray,
    has_row_b: np.ndarray,
    ret_b: np.ndarray,
    tr_b: np.ndarray,
    delist_b: np.ndarray,
    cost_one_way: float = ONE_WAY_COST,
) -> PairBookResult:
    """Execute the exact five-step daily trading state machine for one Pair (Section 6.4)."""
    k_days = len(trade_dates)
    slot_returns = np.zeros(k_days, dtype="float64")
    active_mtm = np.zeros(k_days, dtype=bool)
    closed_trades: List[ClosedTrade] = []

    pos = 0
    pending_order: Optional[int] = None
    pending_reason: Optional[str] = None
    pending_retire = False
    retired = False

    open_entry_idx: Optional[int] = None
    open_entry_date: Optional[str] = None
    open_signal_date: Optional[str] = None
    open_signal_z: float = np.nan
    open_direction: int = 0
    queued_signal_z: float = np.nan

    w_a = pair.weight_a
    w_b = pair.weight_b
    gamma = pair.gamma
    c_int = pair.intercept_c
    sigma = pair.spread_sigma
    gsub_label = (
        pair.gsubind_a
        if pair.gsubind_a == pair.gsubind_b
        else f"{pair.gsubind_a}/{pair.gsubind_b}"
    )

    def _record_close(
        exit_idx: int,
        exit_reason: str,
        delisted_leg: str = "",
    ) -> None:
        assert open_entry_idx is not None and open_entry_date is not None
        assert open_signal_date is not None
        r_slice = slot_returns[open_entry_idx : exit_idx + 1]
        r_trade = float(np.prod(1.0 + r_slice) - 1.0)
        pnl_port = float(np.sum(r_slice) / N_SLOTS)
        holding_days = int(exit_idx - open_entry_idx)
        closed_trades.append(
            ClosedTrade(
                period_id=pair.period_id,
                slot_id=pair.slot_id,
                permno_a=pair.permno_a,
                permno_b=pair.permno_b,
                ticker_a=pair.ticker_a,
                ticker_b=pair.ticker_b,
                group_code=pair.group_code,
                gsubind=gsub_label,
                gamma=gamma,
                weight_a=w_a,
                weight_b=w_b,
                direction=open_direction,
                entry_signal_date=open_signal_date,
                entry_signal_z=open_signal_z,
                entry_date=open_entry_date,
                exit_date=str(trade_dates[exit_idx]),
                holding_days=holding_days,
                exit_reason=exit_reason,
                r_trade=r_trade,
                pnl_port=pnl_port,
                delisted_leg=delisted_leg,
                exit_day_ret_a=float(ret_a[exit_idx]) if has_row_a[exit_idx] else np.nan,
                exit_day_ret_b=float(ret_b[exit_idx]) if has_row_b[exit_idx] else np.nan,
            )
        )

    for idx in range(k_days):
        # Step 1: Book daily gross mark-to-market return from overnight position pos
        if pos != 0:
            if not (has_row_a[idx] and has_row_b[idx]):
                raise RuntimeError(
                    f"Missing return row while pos={pos} on {trade_dates[idx]} "
                    f"for Pair ({pair.permno_a}, {pair.permno_b})"
                )
            r_slot = float(pos) * (w_a * float(ret_a[idx]) - w_b * float(ret_b[idx]))
            active_mtm[idx] = True
        else:
            r_slot = 0.0

        # Step 2: Same-day Delisting Override (delisted_flag == True on either leg)
        is_del_a = bool(has_row_a[idx] and delist_a[idx])
        is_del_b = bool(has_row_b[idx] and delist_b[idx])
        if is_del_a or is_del_b:
            del_leg = "AB" if (is_del_a and is_del_b) else ("A" if is_del_a else "B")
            if pos != 0:
                r_slot -= cost_one_way
                slot_returns[idx] = r_slot
                _record_close(exit_idx=idx, exit_reason="delisting", delisted_leg=del_leg)
                pos = 0
                open_entry_idx = None
                open_entry_date = None
                open_signal_date = None
                open_signal_z = np.nan
                open_direction = 0
            else:
                slot_returns[idx] = r_slot

            pending_order = None
            pending_reason = None
            pending_retire = False
            queued_signal_z = np.nan
            retired = True
            continue

        # Step 3: Fill Queued t - 1 Order at close_t (GGR One-Day Execution Wait)
        if pending_order is not None:
            r_slot -= cost_one_way
            slot_returns[idx] = r_slot
            if pos == 0 and pending_order in (-1, 1):
                open_entry_idx = idx
                open_entry_date = str(trade_dates[idx])
                open_signal_date = str(trade_dates[idx - 1])
                open_signal_z = queued_signal_z
                open_direction = int(pending_order)
            elif pos != 0 and pending_order == 0:
                assert pending_reason is not None
                _record_close(exit_idx=idx, exit_reason=pending_reason)
                open_entry_idx = None
                open_entry_date = None
                open_signal_date = None
                open_signal_z = np.nan
                open_direction = 0

            pos = int(pending_order)
            pending_order = None
            pending_reason = None
            queued_signal_z = np.nan
            if pending_retire:
                retired = True
                pending_retire = False

        # Step 4: Same-Day Cohort-End Force-Close (idx == K - 1, i.e. t == trade_end)
        if idx == k_days - 1:
            if pos != 0:
                r_slot -= cost_one_way
                slot_returns[idx] = r_slot
                _record_close(exit_idx=idx, exit_reason="period_end")
                pos = 0
                open_entry_idx = None
                open_entry_date = None
                open_signal_date = None
                open_signal_z = np.nan
                open_direction = 0
            else:
                slot_returns[idx] = r_slot
            break

        # Record today's finalized slot return before Step 5 queues order for t+1
        slot_returns[idx] = r_slot

        # Step 5: Observe z_t at close_t to Queue Order for close_{t+1}
        if not retired:
            if not (has_row_a[idx] and has_row_b[idx]):
                raise RuntimeError(
                    f"Missing tr_index row for active non-retired Pair "
                    f"({pair.permno_a}, {pair.permno_b}) on {trade_dates[idx]}"
                )
            s_t = np.log(float(tr_a[idx])) - gamma * np.log(float(tr_b[idx])) - c_int
            z_t = float(s_t / sigma)

            if pos == 1:
                if z_t >= EXIT_Z:
                    pending_order = 0
                    pending_reason = "profit_exit"
                elif z_t <= -STOP_Z:
                    pending_order = 0
                    pending_reason = "stop_loss"
                    pending_retire = True
            elif pos == -1:
                if z_t <= EXIT_Z:
                    pending_order = 0
                    pending_reason = "profit_exit"
                elif z_t >= STOP_Z:
                    pending_order = 0
                    pending_reason = "stop_loss"
                    pending_retire = True
            else:  # pos == 0
                # Minimum 1-day holding guard: idx <= K - 3
                if idx <= k_days - 3:
                    if -STOP_Z < z_t <= -ENTRY_Z:
                        pending_order = 1
                        pending_reason = "entry"
                        queued_signal_z = z_t
                    elif ENTRY_Z <= z_t < STOP_Z:
                        pending_order = -1
                        pending_reason = "entry"
                        queued_signal_z = z_t

    return PairBookResult(
        slot_returns=slot_returns,
        active_mtm=active_mtm,
        closed_trades=closed_trades,
    )


def _screen_worker(
    args: Tuple[str, pd.DataFrame, Dict[int, np.ndarray], str],
) -> Tuple[str, List[Dict[str, object]], int, int]:
    """Top-level picklable worker for parallel Cohort Engle-Granger screening."""
    pid, u_cohort, form_tr_mat, grouping_col = args
    qualifying, n_cand, n_iso = screen_cohort_candidates(
        cohort_universe=u_cohort,
        form_tr_matrix=form_tr_mat,
        grouping_col=grouping_col,
    )
    return pid, qualifying, n_cand, n_iso


def filter_superset_screens_by_grouping(
    universe_df: pd.DataFrame,
    superset_screens: Dict[str, Tuple[List[Dict[str, object]], int, int]],
    grouping_col: str,
) -> Dict[str, Tuple[List[Dict[str, object]], int, int]]:
    """Project a broader GICS Cohort screen (e.g. gsector) onto a finer level (ggroup/gind/gsubind).

    Because gsubind <= gind <= ggroup <= gsector is a strict hierarchy on rank_date,
    every candidate Pair sharing `grouping_col` was already tested identically in `gsector`.
    """
    derived: Dict[str, Tuple[List[Dict[str, object]], int, int]] = {}
    for pid, u_grp in universe_df.groupby("period_id", sort=False):
        pid_s = str(pid)
        pm_to_code = dict(
            zip(u_grp["permno"].astype("int64"), u_grp[grouping_col].astype(str))
        )
        codes = u_grp[grouping_col].astype(str).to_numpy()
        _, counts = np.unique(codes, return_counts=True)
        n_isolated = int(np.sum(counts == 1))
        n_candidates = int(np.sum(counts * (counts - 1) // 2))

        super_qual, _, _ = superset_screens[pid_s]
        sub_qual: List[Dict[str, object]] = []
        for rec in super_qual:
            ca = pm_to_code[int(rec["permno_a"])]
            cb = pm_to_code[int(rec["permno_b"])]
            if ca == cb:
                rec_copy = dict(rec)
                rec_copy["group_code"] = ca
                sub_qual.append(rec_copy)
        derived[pid_s] = (sub_qual, n_candidates, n_isolated)
    return derived


def run_backtest(
    universe_df: pd.DataFrame,
    panel_df: pd.DataFrame,
    variant_name: str = "Headline (gsubind, 12m/6m, EG p-rank)",
    grouping_col: str = "gsubind",
    ranking_mode: str = "eg_pvalue",
    precomputed_screens: Optional[
        Dict[str, Tuple[List[Dict[str, object]], int, int]]
    ] = None,
    return_screens_cache: bool = False,
    max_workers: int = 1,
) -> BacktestResult | Tuple[BacktestResult, Dict[str, Tuple[List[Dict[str, object]], int, int]]]:
    """Run the complete multi-Cohort backtest across all trading days (Section 6)."""
    # Extract sorted calendar from panel_df
    all_cal_dates = np.array(sorted(panel_df["date"].unique()), dtype="U10")
    date_to_gidx = {str(d): i for i, d in enumerate(all_cal_dates)}
    n_cal = len(all_cal_dates)

    # Index panel series per permno onto global calendar array indices for O(1) slicing
    relevant_permnos = set(universe_df["permno"].unique())
    p_sub = panel_df.loc[
        panel_df["permno"].isin(relevant_permnos),
        ["date", "permno", "ret", "tr_index", "delisted_flag"],
    ].sort_values(["permno", "date"], kind="mergesort")

    pm_arr = p_sub["permno"].to_numpy(dtype="int64")
    gidx_arr = np.array([date_to_gidx[d] for d in p_sub["date"]], dtype="int64")
    ret_arr = p_sub["ret"].to_numpy(dtype="float64")
    tr_arr = p_sub["tr_index"].to_numpy(dtype="float64")
    del_arr = p_sub["delisted_flag"].to_numpy(dtype=bool)

    splits = np.flatnonzero(np.diff(pm_arr) != 0) + 1
    uniq_pms = pm_arr[np.r_[0, splits]]
    pm_gidx_list = np.split(gidx_arr, splits)
    pm_ret_list = np.split(ret_arr, splits)
    pm_tr_list = np.split(tr_arr, splits)
    pm_del_list = np.split(del_arr, splits)

    # Dense lookup arrays over [0 .. n_cal-1] per relevant permno (985 max, ~350 in universes)
    pm_has_row: Dict[int, np.ndarray] = {}
    pm_ret_dense: Dict[int, np.ndarray] = {}
    pm_tr_dense: Dict[int, np.ndarray] = {}
    pm_del_dense: Dict[int, np.ndarray] = {}

    for pm_val, g_idx, r_v, tr_v, d_v in zip(
        uniq_pms, pm_gidx_list, pm_ret_list, pm_tr_list, pm_del_list
    ):
        pm_int = int(pm_val)
        has_r = np.zeros(n_cal, dtype=bool)
        r_d = np.zeros(n_cal, dtype="float64")
        tr_d = np.zeros(n_cal, dtype="float64")
        del_d = np.zeros(n_cal, dtype=bool)
        has_r[g_idx] = True
        r_d[g_idx] = r_v
        tr_d[g_idx] = tr_v
        del_d[g_idx] = d_v
        pm_has_row[pm_int] = has_r
        pm_ret_dense[pm_int] = r_d
        pm_tr_dense[pm_int] = tr_d
        pm_del_dense[pm_int] = del_d

    # Ordered Cohort schedule
    cohort_meta = (
        universe_df[
            ["period_id", "form_start", "rank_date", "trade_start", "trade_end"]
        ]
        .drop_duplicates()
        .copy()
    )
    cohort_meta["form_start_s"] = pd.to_datetime(
        cohort_meta["form_start"]
    ).dt.strftime("%Y-%m-%d")
    cohort_meta["rank_date_s"] = pd.to_datetime(cohort_meta["rank_date"]).dt.strftime(
        "%Y-%m-%d"
    )
    cohort_meta["trade_start_s"] = pd.to_datetime(
        cohort_meta["trade_start"]
    ).dt.strftime("%Y-%m-%d")
    cohort_meta["trade_end_s"] = pd.to_datetime(cohort_meta["trade_end"]).dt.strftime(
        "%Y-%m-%d"
    )
    cohort_meta = cohort_meta.sort_values("trade_start_s").reset_index(drop=True)

    u_by_period: Dict[str, pd.DataFrame] = {
        str(pid): grp.copy()
        for pid, grp in universe_df.groupby("period_id", sort=False)
    }

    first_trade_gidx = date_to_gidx[str(cohort_meta["trade_start_s"].iloc[0])]
    last_trade_gidx = date_to_gidx[str(cohort_meta["trade_end_s"].iloc[-1])]
    total_trade_days = last_trade_gidx - first_trade_gidx + 1
    oos_dates = all_cal_dates[first_trade_gidx : last_trade_gidx + 1]

    slot_returns_full = np.zeros((total_trade_days, N_SLOTS), dtype="float64")
    slot_active_full = np.zeros((total_trade_days, N_SLOTS), dtype=bool)
    period_labels_full = np.empty(total_trade_days, dtype=object)
    covered_mask = np.zeros(total_trade_days, dtype=bool)

    all_closed_trades: List[ClosedTrade] = []
    all_selected_pairs: List[SelectedPair] = []
    cohort_summaries: List[Dict[str, object]] = []
    screens_cache: Dict[str, Tuple[List[Dict[str, object]], int, int]] = (
        dict(precomputed_screens) if precomputed_screens is not None else {}
    )

    missing_tasks: List[Tuple[str, pd.DataFrame, Dict[int, np.ndarray], str]] = []
    for crow in cohort_meta.itertuples(index=False):
        pid = str(crow.period_id)
        if pid not in screens_cache:
            fs_idx = date_to_gidx[str(crow.form_start_s)]
            rd_idx = date_to_gidx[str(crow.rank_date_s)]
            u_cohort = u_by_period[pid]
            form_tr_mat = {
                int(pm): pm_tr_dense[int(pm)][fs_idx : rd_idx + 1]
                for pm in u_cohort["permno"]
            }
            missing_tasks.append((pid, u_cohort, form_tr_mat, grouping_col))

    if missing_tasks:
        if max_workers > 1 and len(missing_tasks) >= 4:
            n_proc = min(max_workers, len(missing_tasks), os.cpu_count() or 4)
            with ProcessPoolExecutor(max_workers=n_proc) as pool:
                for pid_out, qual_out, ncand_out, niso_out in pool.map(
                    _screen_worker, missing_tasks
                ):
                    screens_cache[pid_out] = (qual_out, ncand_out, niso_out)
        else:
            for task in missing_tasks:
                pid_out, qual_out, ncand_out, niso_out = _screen_worker(task)
                screens_cache[pid_out] = (qual_out, ncand_out, niso_out)

    for crow in cohort_meta.itertuples(index=False):
        pid = str(crow.period_id)
        fs_idx = date_to_gidx[str(crow.form_start_s)]
        rd_idx = date_to_gidx[str(crow.rank_date_s)]
        ts_idx = date_to_gidx[str(crow.trade_start_s)]
        te_idx = date_to_gidx[str(crow.trade_end_s)]

        qualifying, n_candidates, n_isolated = screens_cache[pid]

        selected_pairs = rank_and_assign_slots(
            period_id=pid,
            qualifying_records=qualifying,
            ranking_mode=ranking_mode,
            max_slots=N_SLOTS,
        )
        all_selected_pairs.extend(selected_pairs)

        trade_dates_c = [str(d) for d in all_cal_dates[ts_idx : te_idx + 1]]
        k_days = len(trade_dates_c)
        out_start = ts_idx - first_trade_gidx
        out_end = out_start + k_days
        if covered_mask[out_start:out_end].any():
            raise RuntimeError(f"Overlapping trading dates detected in Cohort {pid}")
        covered_mask[out_start:out_end] = True
        period_labels_full[out_start:out_end] = pid

        cohort_trades: List[ClosedTrade] = []
        for sp in selected_pairs:
            s_col = sp.slot_id - 1
            pa, pb = sp.permno_a, sp.permno_b
            book_res = run_pair_trading_book(
                pair=sp,
                trade_dates=trade_dates_c,
                has_row_a=pm_has_row[pa][ts_idx : te_idx + 1],
                ret_a=pm_ret_dense[pa][ts_idx : te_idx + 1],
                tr_a=pm_tr_dense[pa][ts_idx : te_idx + 1],
                delist_a=pm_del_dense[pa][ts_idx : te_idx + 1],
                has_row_b=pm_has_row[pb][ts_idx : te_idx + 1],
                ret_b=pm_ret_dense[pb][ts_idx : te_idx + 1],
                tr_b=pm_tr_dense[pb][ts_idx : te_idx + 1],
                delist_b=pm_del_dense[pb][ts_idx : te_idx + 1],
            )
            slot_returns_full[out_start:out_end, s_col] = book_res.slot_returns
            slot_active_full[out_start:out_end, s_col] = book_res.active_mtm
            cohort_trades.extend(book_res.closed_trades)

        all_closed_trades.extend(cohort_trades)

        # Within-Cohort metrics for Cohort summary table (Section 7.5.2 & 7.3.4)
        c_slot_mat = slot_returns_full[out_start:out_end, :]
        c_port_ret = np.mean(c_slot_mat, axis=1)
        c_comp_ret = float(np.prod(1.0 + c_port_ret) - 1.0)
        c_std = float(np.std(c_port_ret, ddof=1))
        c_sharpe = (
            float(np.mean(c_port_ret) / c_std * np.sqrt(252.0)) if c_std > 0.0 else 0.0
        )

        # Within-Cohort active-Pair concentration rho_cohort (Section 7.3.4)
        m_sel = len(selected_pairs)
        active_cols = [
            col
            for col in range(m_sel)
            if float(np.std(c_slot_mat[:, col], ddof=1)) > 0.0
        ]
        if len(active_cols) >= 2:
            corr_c = np.corrcoef(c_slot_mat[:, active_cols], rowvar=False)
            iu = np.triu_indices(len(active_cols), k=1)
            rho_cohort = float(np.mean(corr_c[iu]))
        else:
            rho_cohort = np.nan

        n_stop = sum(1 for tr in cohort_trades if tr.exit_reason == "stop_loss")
        n_profit = sum(1 for tr in cohort_trades if tr.exit_reason == "profit_exit")
        n_pend = sum(1 for tr in cohort_trades if tr.exit_reason == "period_end")
        n_del = sum(1 for tr in cohort_trades if tr.exit_reason == "delisting")

        cohort_summaries.append(
            {
                "period_id": pid,
                "form_start": str(crow.form_start_s),
                "rank_date": str(crow.rank_date_s),
                "trade_start": str(crow.trade_start_s),
                "trade_end": str(crow.trade_end_s),
                "trading_days": k_days,
                "candidate_pairs": n_candidates,
                "isolated_companies": n_isolated,
                "qualifying_pairs": len(qualifying),
                "selected_pairs_m": m_sel,
                "active_traded_slots": len(active_cols),
                "closed_trades": len(cohort_trades),
                "profit_exit_count": n_profit,
                "stop_loss_count": n_stop,
                "period_end_count": n_pend,
                "delisting_count": n_del,
                "slot_utilization": float(
                    slot_active_full[out_start:out_end, :].mean()
                ),
                "cohort_excess_return": c_comp_ret,
                "cohort_ann_sharpe": c_sharpe,
                "within_cohort_active_corr": rho_cohort,
            }
        )

    if not covered_mask.all():
        uncovered = int((~covered_mask).sum())
        raise RuntimeError(f"Cohorts failed to partition trading calendar: {uncovered} gap days")

    portfolio_ret = np.mean(slot_returns_full, axis=1)
    daily_dict: Dict[str, object] = {
        "date": [str(d) for d in oos_dates],
        "period_id": [str(p) for p in period_labels_full],
        "portfolio_excess_ret": portfolio_ret,
    }
    for k in range(1, N_SLOTS + 1):
        daily_dict[f"slot_{k:02d}_ret"] = slot_returns_full[:, k - 1]
    daily_df = pd.DataFrame(daily_dict)

    trades_df = pd.DataFrame([t.__dict__ for t in all_closed_trades])
    if trades_df.empty:
        trades_df = pd.DataFrame(
            columns=[
                "period_id",
                "slot_id",
                "permno_a",
                "permno_b",
                "ticker_a",
                "ticker_b",
                "group_code",
                "gsubind",
                "gamma",
                "weight_a",
                "weight_b",
                "direction",
                "entry_signal_date",
                "entry_signal_z",
                "entry_date",
                "exit_date",
                "holding_days",
                "exit_reason",
                "r_trade",
                "pnl_port",
                "delisted_leg",
                "exit_day_ret_a",
                "exit_day_ret_b",
            ]
        )

    selected_pairs_df = pd.DataFrame([sp.__dict__ for sp in all_selected_pairs])
    cohort_summary_df = pd.DataFrame(cohort_summaries)

    # Structural accounting invariant assertion (Section 7.2)
    total_port_sum = float(np.sum(portfolio_ret))
    total_trade_pnl = (
        float(trades_df["pnl_port"].sum()) if not trades_df.empty else 0.0
    )
    assert abs(total_port_sum - total_trade_pnl) <= 1e-12, (
        f"Additive P&L invariant violated: sum(R_p,t)={total_port_sum:.15f} vs "
        f"sum(PnL_port)={total_trade_pnl:.15f}"
    )

    result = BacktestResult(
        variant_name=variant_name,
        grouping_col=grouping_col,
        ranking_mode=ranking_mode,
        daily_df=daily_df,
        slot_returns_matrix=slot_returns_full,
        slot_active_matrix=slot_active_full,
        trades_df=trades_df,
        cohort_summary_df=cohort_summary_df,
        selected_pairs_df=selected_pairs_df,
    )
    if return_screens_cache:
        return result, screens_cache
    return result
