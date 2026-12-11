"""Evaluation metrics, attribution tables, diversification diagnostics, and robustness suite (Spec Section 7)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import statsmodels.api as sm

from src.data_pipeline import (
    RawDataBundle,
    build_cohort_schedule,
    build_universe_and_panel_from_raw,
    prepare_clean_ccm,
    prepare_clean_hgic,
    select_cohort_universes,
)
from src.strategy import (
    N_SLOTS,
    BacktestResult,
    filter_superset_screens_by_grouping,
    run_backtest,
)


EXIT_REASON_ORDER = ["profit_exit", "stop_loss", "period_end", "delisting"]


@dataclass
class EvaluationReport:
    """Complete evaluation package for the headline backtest and 7 robustness rows."""

    headline_metrics: Dict[str, object]
    daily_enriched_df: pd.DataFrame
    trade_summary: Dict[str, object]
    exit_reason_df: pd.DataFrame
    top10_best_trades_df: pd.DataFrame
    top10_worst_trades_df: pd.DataFrame
    slot_sharpes_df: pd.DataFrame
    slot_corr_df: pd.DataFrame
    diversification_summary: Dict[str, float]
    delisting_trades_df: pd.DataFrame
    universe_delistings_df: pd.DataFrame
    secular_decay_df: pd.DataFrame
    cohort_table_df: pd.DataFrame
    crisis_regime_df: pd.DataFrame
    robustness_df: pd.DataFrame


def compute_drawdown_stats(
    returns: np.ndarray, dates: Sequence[str]
) -> Tuple[np.ndarray, np.ndarray, Dict[str, object]]:
    """Compute equity curve E_t, underwater drawdown DD_t, MaxDD, and peak/trough/recovery dates."""
    eq = np.cumprod(1.0 + returns)
    running_peak = np.maximum(1.0, np.maximum.accumulate(eq))
    dd = eq / running_peak - 1.0

    trough_idx = int(np.argmin(dd))
    max_dd = float(dd[trough_idx])
    trough_date = str(dates[trough_idx])
    peak_val = float(running_peak[trough_idx])

    # Identify peak date on or before trough_idx
    pre_trough_eq = eq[: trough_idx + 1]
    if float(np.max(pre_trough_eq)) >= 1.0 - 1e-15:
        peak_idx = int(np.argmax(pre_trough_eq))
        peak_date = str(dates[peak_idx])
    else:
        peak_date = f"Initial Base (< {dates[0]})"

    # Recovery date: first t > trough_idx with E_t >= E_peak
    post_trough = np.flatnonzero(eq[trough_idx + 1 :] >= peak_val - 1e-15)
    if len(post_trough) > 0:
        rec_idx = trough_idx + 1 + int(post_trough[0])
        recovery_date = str(dates[rec_idx])
    else:
        recovery_date = f"Unrecovered as of {dates[-1]}"

    return (
        eq,
        dd,
        {
            "max_dd": max_dd,
            "peak_date": peak_date,
            "trough_date": trough_date,
            "recovery_date": recovery_date,
            "final_equity": float(eq[-1]),
        },
    )


def compute_headline_metrics(
    bt: BacktestResult,
    spy_df: pd.DataFrame,
    ff_df: pd.DataFrame,
) -> Tuple[Dict[str, object], pd.DataFrame]:
    """Compute Section 7.1 portfolio metrics and SPY market-neutrality OLS regression."""
    daily = bt.daily_df.copy()
    t_days = len(daily)

    daily = daily.merge(ff_df[["date", "rf", "mktrf", "smb", "hml", "umd"]], on="date", how="left")
    daily = daily.merge(spy_df[["date", "spy_ret"]], on="date", how="left")

    assert daily["rf"].notna().all(), "Missing Fama-French rf dates in 2006-2025"
    assert daily["spy_ret"].notna().all(), "Missing SPY return dates in 2006-2025"

    r_p = daily["portfolio_excess_ret"].to_numpy(dtype="float64")
    rf = daily["rf"].to_numpy(dtype="float64")
    spy_ret = daily["spy_ret"].to_numpy(dtype="float64")
    spy_ex = spy_ret - rf
    dates = daily["date"].tolist()

    eq_ex, dd_ex, dd_info = compute_drawdown_stats(r_p, dates)
    cagr_ex = float(eq_ex[-1] ** (252.0 / t_days) - 1.0)
    std_d = float(np.std(r_p, ddof=1))
    vol_ann = float(std_d * np.sqrt(252.0))
    sharpe = float(np.mean(r_p) / std_d * np.sqrt(252.0)) if std_d > 0.0 else 0.0

    # Companion collateralized total return (R_{p,t} + rf_t)
    r_tot = r_p + rf
    eq_tot = np.cumprod(1.0 + r_tot)
    cagr_tot = float(eq_tot[-1] ** (252.0 / t_days) - 1.0)
    eq_rf = np.cumprod(1.0 + rf)
    cagr_rf = float(eq_rf[-1] ** (252.0 / t_days) - 1.0)

    # SPY benchmark metrics (excess & total) for context
    eq_spy_ex, dd_spy_ex, _ = compute_drawdown_stats(spy_ex, dates)
    spy_cagr_ex = float(eq_spy_ex[-1] ** (252.0 / t_days) - 1.0)
    spy_vol = float(np.std(spy_ex, ddof=1) * np.sqrt(252.0))
    spy_sharpe = float(np.mean(spy_ex) / np.std(spy_ex, ddof=1) * np.sqrt(252.0))
    spy_max_dd = float(np.min(dd_spy_ex))
    eq_spy_tot = np.cumprod(1.0 + spy_ret)
    spy_cagr_tot = float(eq_spy_tot[-1] ** (252.0 / t_days) - 1.0)

    # Market neutrality OLS: R_{p,t} = alpha_daily + beta_SPY * R_{SPY,t}^{ex} + u_t
    x_mat = sm.add_constant(spy_ex)
    ols_fit = sm.OLS(r_p, x_mat).fit()
    alpha_daily = float(ols_fit.params[0])
    beta_spy = float(ols_fit.params[1])
    alpha_ann = 252.0 * alpha_daily
    alpha_tstat = float(ols_fit.tvalues[0])
    alpha_pval = float(ols_fit.pvalues[0])
    beta_tstat = float(ols_fit.tvalues[1])
    beta_pval = float(ols_fit.pvalues[1])
    r2_spy = float(ols_fit.rsquared)
    corr_spy = float(np.corrcoef(r_p, spy_ex)[0, 1])

    daily["spy_excess_ret"] = spy_ex
    daily["portfolio_total_ret"] = r_tot
    daily["excess_equity"] = eq_ex
    daily["collateralized_equity"] = eq_tot
    daily["spy_excess_equity"] = eq_spy_ex
    daily["drawdown"] = dd_ex

    metrics = {
        "trading_days": t_days,
        "start_date": dates[0],
        "end_date": dates[-1],
        "final_excess_equity": float(eq_ex[-1]),
        "excess_cagr": cagr_ex,
        "ann_vol": vol_ann,
        "sharpe": sharpe,
        "max_dd": dd_info["max_dd"],
        "max_dd_peak_date": dd_info["peak_date"],
        "max_dd_trough_date": dd_info["trough_date"],
        "max_dd_recovery_date": dd_info["recovery_date"],
        "final_collateralized_equity": float(eq_tot[-1]),
        "collateralized_cagr": cagr_tot,
        "tbill_cagr": cagr_rf,
        "beta_spy": beta_spy,
        "beta_spy_tstat": beta_tstat,
        "beta_spy_pval": beta_pval,
        "alpha_daily": alpha_daily,
        "alpha_ann": alpha_ann,
        "alpha_tstat": alpha_tstat,
        "alpha_pval": alpha_pval,
        "corr_spy": corr_spy,
        "r2_spy": r2_spy,
        "spy_excess_cagr": spy_cagr_ex,
        "spy_total_cagr": spy_cagr_tot,
        "spy_ann_vol": spy_vol,
        "spy_sharpe": spy_sharpe,
        "spy_max_dd": spy_max_dd,
        "sum_daily_excess_ret": float(np.sum(r_p)),
    }
    return metrics, daily


def compute_trade_attribution(
    bt: BacktestResult,
) -> Tuple[Dict[str, object], pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compute Section 7.2 trade summary, exit-reason P&L breakdown, and Top-10 tail tables."""
    trades = bt.trades_df.copy()
    n_trades = len(trades)
    total_slot_days = bt.slot_active_matrix.size
    active_slot_days = int(bt.slot_active_matrix.sum())
    slot_util = float(active_slot_days / total_slot_days)
    sum_port_ret = float(bt.daily_df["portfolio_excess_ret"].sum())
    sum_pnl_port = float(trades["pnl_port"].sum()) if n_trades > 0 else 0.0

    assert abs(sum_port_ret - sum_pnl_port) <= 1e-12, (
        f"Trade P&L partition mismatch: {sum_port_ret} vs {sum_pnl_port}"
    )

    trade_summary = {
        "total_trades": n_trades,
        "avg_selected_pairs_m": float(bt.cohort_summary_df["selected_pairs_m"].mean()),
        "min_selected_pairs_m": int(bt.cohort_summary_df["selected_pairs_m"].min()),
        "max_selected_pairs_m": int(bt.cohort_summary_df["selected_pairs_m"].max()),
        "avg_candidate_pairs": float(bt.cohort_summary_df["candidate_pairs"].mean()),
        "median_candidate_pairs": float(bt.cohort_summary_df["candidate_pairs"].median()),
        "active_slot_days": active_slot_days,
        "total_slot_days": total_slot_days,
        "slot_utilization": slot_util,
        "hit_rate": float((trades["r_trade"] > 0.0).mean()) if n_trades > 0 else 0.0,
        "mean_r_trade": float(trades["r_trade"].mean()) if n_trades > 0 else 0.0,
        "median_r_trade": float(trades["r_trade"].median()) if n_trades > 0 else 0.0,
        "std_r_trade": float(trades["r_trade"].std(ddof=1)) if n_trades > 1 else 0.0,
        "mean_holding_days": float(trades["holding_days"].mean()) if n_trades > 0 else 0.0,
        "median_holding_days": float(trades["holding_days"].median()) if n_trades > 0 else 0.0,
        "sum_pnl_port": sum_pnl_port,
        "sum_daily_excess_ret": sum_port_ret,
    }

    # Exit-Reason Breakdown (4 mutually exclusive reasons)
    reason_rows: List[Dict[str, object]] = []
    for reason in EXIT_REASON_ORDER:
        sub = trades.loc[trades["exit_reason"] == reason]
        cnt = len(sub)
        reason_rows.append(
            {
                "exit_reason": reason,
                "trade_count": cnt,
                "pct_of_trades": float(cnt / n_trades) if n_trades > 0 else 0.0,
                "hit_rate": float((sub["r_trade"] > 0.0).mean()) if cnt > 0 else np.nan,
                "mean_r_trade": float(sub["r_trade"].mean()) if cnt > 0 else np.nan,
                "median_r_trade": float(sub["r_trade"].median()) if cnt > 0 else np.nan,
                "mean_holding_days": float(sub["holding_days"].mean()) if cnt > 0 else np.nan,
                "sum_pnl_port": float(sub["pnl_port"].sum()) if cnt > 0 else 0.0,
                "sum_pnl_port_pct_pts": float(100.0 * sub["pnl_port"].sum()) if cnt > 0 else 0.0,
            }
        )
    exit_reason_df = pd.DataFrame(reason_rows)
    assert abs(float(exit_reason_df["sum_pnl_port"].sum()) - sum_port_ret) <= 1e-12

    # Top 10 Best & Top 10 Worst Individual Trades ranked by R_trade(tau)
    tail_cols = [
        "period_id",
        "slot_id",
        "ticker_a",
        "ticker_b",
        "permno_a",
        "permno_b",
        "gsubind",
        "gamma",
        "direction",
        "entry_date",
        "exit_date",
        "holding_days",
        "exit_reason",
        "r_trade",
        "pnl_port",
    ]
    top10_best = (
        trades.sort_values(["r_trade", "pnl_port"], ascending=[False, False])[tail_cols]
        .head(10)
        .reset_index(drop=True)
    )
    top10_worst = (
        trades.sort_values(["r_trade", "pnl_port"], ascending=[True, True])[tail_cols]
        .head(10)
        .reset_index(drop=True)
    )
    return trade_summary, exit_reason_df, top10_best, top10_worst


def compute_slot_diversification(
    bt: BacktestResult,
    realized_portfolio_sharpe: float,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, float]]:
    """Compute Section 7.3 20-Slot Sharpe ratios, 20x20 correlation matrix, and SR_pred."""
    mat = bt.slot_returns_matrix  # (T, 20)
    act = bt.slot_active_matrix

    slot_records: List[Dict[str, object]] = []
    srs = np.zeros(N_SLOTS, dtype="float64")
    stds = np.zeros(N_SLOTS, dtype="float64")

    for k in range(N_SLOTS):
        col = mat[:, k]
        sd = float(np.std(col, ddof=1))
        mn = float(np.mean(col))
        sr_k = float(mn / sd * np.sqrt(252.0)) if sd > 0.0 else 0.0
        srs[k] = sr_k
        stds[k] = sd
        cagr_k = float(np.prod(1.0 + col) ** (252.0 / len(col)) - 1.0)
        slot_records.append(
            {
                "slot_id": k + 1,
                "slot_label": f"Slot {k + 1:02d}",
                "ann_excess_cagr": cagr_k,
                "ann_vol": float(sd * np.sqrt(252.0)),
                "sharpe": sr_k,
                "slot_utilization": float(act[:, k].mean()),
                "cohorts_selected": int((bt.cohort_summary_df["selected_pairs_m"] >= (k + 1)).sum()),
                "trade_count": int((bt.trades_df["slot_id"] == (k + 1)).sum()),
            }
        )
    slot_sharpes_df = pd.DataFrame(slot_records)

    # 20 x 20 correlation matrix treating zero-variance pairs as 0.0
    corr_mat = np.eye(N_SLOTS, dtype="float64")
    for j in range(N_SLOTS):
        for k in range(j + 1, N_SLOTS):
            if stds[j] > 0.0 and stds[k] > 0.0:
                c_jk = float(np.corrcoef(mat[:, j], mat[:, k])[0, 1])
                if not np.isfinite(c_jk):
                    c_jk = 0.0
            else:
                c_jk = 0.0
            corr_mat[j, k] = c_jk
            corr_mat[k, j] = c_jk

    labels = [f"Slot_{k:02d}" for k in range(1, N_SLOTS + 1)]
    slot_corr_df = pd.DataFrame(corr_mat, index=labels, columns=labels)

    iu = np.triu_indices(N_SLOTS, k=1)
    off_diag = corr_mat[iu]
    assert len(off_diag) == 190
    rho_bar = float(np.mean(off_diag))
    sr_bar = float(np.mean(srs))
    diversification_mult = float(np.sqrt(N_SLOTS / (1.0 + (N_SLOTS - 1) * rho_bar)))
    sr_pred = float(sr_bar * diversification_mult)
    rho_cohort_mean = float(
        bt.cohort_summary_df["within_cohort_active_corr"].dropna().mean()
    )

    div_summary = {
        "mean_slot_sharpe_sr_bar": sr_bar,
        "mean_off_diag_corr_rho_bar": rho_bar,
        "min_off_diag_corr": float(np.min(off_diag)),
        "max_off_diag_corr": float(np.max(off_diag)),
        "median_off_diag_corr": float(np.median(off_diag)),
        "diversification_multiplier": diversification_mult,
        "sr_predicted": sr_pred,
        "sr_realized": realized_portfolio_sharpe,
        "sr_pred_minus_realized": float(sr_pred - realized_portfolio_sharpe),
        "mean_within_cohort_active_corr": rho_cohort_mean,
    }
    return slot_sharpes_df, slot_corr_df, div_summary


def compute_delisting_tables(
    bt: BacktestResult,
    universe_df: pd.DataFrame,
    panel_df: pd.DataFrame,
    stkdelists_df: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Build Section 7.4 open-trade delisting table and 21 mid-Cohort Universe delistings list."""
    stk_meta = stkdelists_df[
        [
            "permno",
            "delistingdt",
            "deldlydt",
            "delactiontype",
            "delreasontype",
            "delpaymenttype",
            "delstatustype",
        ]
    ].copy()
    stk_meta["permno"] = stk_meta["permno"].astype("int64")

    del_trades = bt.trades_df.loc[bt.trades_df["exit_reason"] == "delisting"].copy()
    if not del_trades.empty:
        del_trades["delisted_permno"] = np.where(
            del_trades["delisted_leg"] == "A",
            del_trades["permno_a"],
            del_trades["permno_b"],
        ).astype("int64")
        del_trades = del_trades.merge(
            stk_meta,
            left_on="delisted_permno",
            right_on="permno",
            how="left",
        )
        out_cols = [
            "period_id",
            "slot_id",
            "ticker_a",
            "permno_a",
            "ticker_b",
            "permno_b",
            "delisted_leg",
            "delisted_permno",
            "direction",
            "entry_date",
            "exit_date",
            "holding_days",
            "delactiontype",
            "delreasontype",
            "delpaymenttype",
            "exit_day_ret_a",
            "exit_day_ret_b",
            "r_trade",
            "pnl_port",
        ]
        del_trades = del_trades[out_cols].sort_values(["exit_date", "slot_id"]).reset_index(drop=True)
    else:
        del_trades = pd.DataFrame(
            columns=[
                "period_id",
                "slot_id",
                "ticker_a",
                "permno_a",
                "ticker_b",
                "permno_b",
                "delisted_leg",
                "delisted_permno",
                "direction",
                "entry_date",
                "exit_date",
                "holding_days",
                "delactiontype",
                "delreasontype",
                "delpaymenttype",
                "exit_day_ret_a",
                "exit_day_ret_b",
                "r_trade",
                "pnl_port",
            ]
        )

    # Mid-Cohort Universe delistings across all 40 Cohorts
    u_sub = universe_df[
        ["period_id", "cap_rank", "permno", "ticker", "gsubind", "trade_start", "trade_end"]
    ].copy()
    u_sub["ts"] = pd.to_datetime(u_sub["trade_start"]).dt.strftime("%Y-%m-%d")
    u_sub["te"] = pd.to_datetime(u_sub["trade_end"]).dt.strftime("%Y-%m-%d")
    p_del = panel_df.loc[panel_df["delisted_flag"], ["permno", "date", "ret"]].rename(
        columns={"date": "delist_date", "ret": "delist_ret"}
    )
    m_udel = u_sub.merge(p_del, on="permno", how="inner")
    m_udel = m_udel.loc[
        (m_udel["ts"] <= m_udel["delist_date"]) & (m_udel["delist_date"] <= m_udel["te"])
    ].copy()
    m_udel = m_udel.merge(stk_meta, on="permno", how="left")
    m_udel = m_udel.sort_values(["delist_date", "cap_rank"]).reset_index(drop=True)
    return del_trades, m_udel


def compute_subperiod_and_regime_tables(
    bt: BacktestResult,
    daily_enriched: pd.DataFrame,
) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Section 7.5.1 Secular Decay table and Section 7.5.3 Crisis vs. Calm table."""
    trades = bt.trades_df
    act_mat = bt.slot_active_matrix

    # 1. Secular Decay Table: 2006-2015 vs 2016-2025
    halves = [
        ("2006-2015 (First Decade)", "2006-01-03", "2015-12-31"),
        ("2016-2025 (Second Decade)", "2016-01-04", "2025-12-31"),
    ]
    decay_rows: List[Dict[str, object]] = []
    for label, d_start, d_end in halves:
        mask = (daily_enriched["date"] >= d_start) & (daily_enriched["date"] <= d_end)
        d_sub = daily_enriched.loc[mask]
        r_sub = d_sub["portfolio_excess_ret"].to_numpy(dtype="float64")
        spy_ex_sub = d_sub["spy_excess_ret"].to_numpy(dtype="float64")
        dates_sub = d_sub["date"].tolist()
        t_sub = len(r_sub)

        eq_sub, _, dd_info = compute_drawdown_stats(r_sub, dates_sub)
        cagr_sub = float(eq_sub[-1] ** (252.0 / t_sub) - 1.0)
        sd_sub = float(np.std(r_sub, ddof=1))
        vol_sub = float(sd_sub * np.sqrt(252.0))
        sr_sub = float(np.mean(r_sub) / sd_sub * np.sqrt(252.0)) if sd_sub > 0.0 else 0.0

        ols_sub = sm.OLS(r_sub, sm.add_constant(spy_ex_sub)).fit()
        beta_sub = float(ols_sub.params[1])

        tr_sub = trades.loc[(trades["exit_date"] >= d_start) & (trades["exit_date"] <= d_end)]
        n_tr = len(tr_sub)
        util_sub = float(act_mat[mask.to_numpy(), :].mean())
        hit_sub = float((tr_sub["r_trade"] > 0.0).mean()) if n_tr > 0 else np.nan
        stop_sub = float((tr_sub["exit_reason"] == "stop_loss").mean()) if n_tr > 0 else np.nan

        decay_rows.append(
            {
                "subperiod": label,
                "start_date": dates_sub[0],
                "end_date": dates_sub[-1],
                "trading_days": t_sub,
                "excess_cagr": cagr_sub,
                "ann_vol": vol_sub,
                "sharpe": sr_sub,
                "max_dd": dd_info["max_dd"],
                "beta_spy": beta_sub,
                "trade_count": n_tr,
                "slot_utilization": util_sub,
                "hit_rate": hit_sub,
                "stop_loss_rate": stop_sub,
            }
        )
    secular_decay_df = pd.DataFrame(decay_rows)

    # 2. Crisis vs. Calm Regime Table (3 date subsets of R_{p,t})
    regime_defs = [
        ("GFC (2008-2009)", [("2008-01-01", "2009-12-31")]),
        ("COVID Shock (2020)", [("2020-01-01", "2020-12-31")]),
        (
            "All Other Years (Calm / Expansion)",
            [
                ("2006-01-01", "2007-12-31"),
                ("2010-01-01", "2019-12-31"),
                ("2021-01-01", "2025-12-31"),
            ],
        ),
    ]
    regime_rows: List[Dict[str, object]] = []
    for reg_label, intervals in regime_defs:
        reg_mask = np.zeros(len(daily_enriched), dtype=bool)
        tr_mask = np.zeros(len(trades), dtype=bool)
        block_max_dds: List[float] = []

        for b_start, b_end in intervals:
            b_m = (daily_enriched["date"] >= b_start) & (daily_enriched["date"] <= b_end)
            reg_mask |= b_m.to_numpy()
            b_sub = daily_enriched.loc[b_m]
            _, _, b_dd_info = compute_drawdown_stats(
                b_sub["portfolio_excess_ret"].to_numpy(dtype="float64"),
                b_sub["date"].tolist(),
            )
            block_max_dds.append(float(b_dd_info["max_dd"]))

            if len(trades) > 0:
                tr_b = (trades["exit_date"] >= b_start) & (trades["exit_date"] <= b_end)
                tr_mask |= tr_b.to_numpy()

        d_reg = daily_enriched.loc[reg_mask]
        r_reg = d_reg["portfolio_excess_ret"].to_numpy(dtype="float64")
        t_reg = len(r_reg)
        geom_ann_ret = float(np.prod(1.0 + r_reg) ** (252.0 / t_reg) - 1.0)
        sd_reg = float(np.std(r_reg, ddof=1))
        vol_reg = float(sd_reg * np.sqrt(252.0))
        sr_reg = float(np.mean(r_reg) / sd_reg * np.sqrt(252.0)) if sd_reg > 0.0 else 0.0
        within_max_dd = float(min(block_max_dds))

        tr_reg = trades.loc[tr_mask]
        n_tr_reg = len(tr_reg)
        hit_reg = float((tr_reg["r_trade"] > 0.0).mean()) if n_tr_reg > 0 else np.nan
        stop_reg = (
            float((tr_reg["exit_reason"] == "stop_loss").mean()) if n_tr_reg > 0 else np.nan
        )

        regime_rows.append(
            {
                "regime": reg_label,
                "trading_days": t_reg,
                "ann_geom_excess_ret": geom_ann_ret,
                "ann_vol": vol_reg,
                "sharpe": sr_reg,
                "within_regime_max_dd": within_max_dd,
                "exiting_trades": n_tr_reg,
                "slot_utilization": float(act_mat[reg_mask, :].mean()),
                "hit_rate": hit_reg,
                "stop_loss_rate": stop_reg,
            }
        )
    crisis_regime_df = pd.DataFrame(regime_rows)

    return secular_decay_df, crisis_regime_df


def summarize_variant_row(row_id: int, bt: BacktestResult) -> Dict[str, object]:
    """Summarize one BacktestResult into a Section 7.6 robustness comparison row."""
    r_p = bt.daily_df["portfolio_excess_ret"].to_numpy(dtype="float64")
    dates = bt.daily_df["date"].tolist()
    t_days = len(r_p)
    assert t_days == 5031, f"Variant {bt.variant_name} had T={t_days} != 5031"

    eq, _, dd_info = compute_drawdown_stats(r_p, dates)
    cagr = float(eq[-1] ** (252.0 / t_days) - 1.0)
    sd = float(np.std(r_p, ddof=1))
    vol = float(sd * np.sqrt(252.0))
    sr = float(np.mean(r_p) / sd * np.sqrt(252.0)) if sd > 0.0 else 0.0

    trades = bt.trades_df
    n_tr = len(trades)
    hit_rate = float((trades["r_trade"] > 0.0).mean()) if n_tr > 0 else 0.0
    stop_rate = float((trades["exit_reason"] == "stop_loss").mean()) if n_tr > 0 else 0.0

    return {
        "row_id": row_id,
        "variant_name": bt.variant_name,
        "cohorts": len(bt.cohort_summary_df),
        "avg_candidate_pairs": float(bt.cohort_summary_df["candidate_pairs"].mean()),
        "median_candidate_pairs": float(bt.cohort_summary_df["candidate_pairs"].median()),
        "avg_selected_m": float(bt.cohort_summary_df["selected_pairs_m"].mean()),
        "total_trades": n_tr,
        "slot_util_pct": float(100.0 * bt.slot_active_matrix.mean()),
        "hit_rate_pct": float(100.0 * hit_rate),
        "stop_rate_pct": float(100.0 * stop_rate),
        "excess_cagr": cagr,
        "ann_vol": vol,
        "sharpe": sr,
        "max_dd": dd_info["max_dd"],
    }


def run_robustness_suite(
    headline_bt: BacktestResult,
    headline_screens_cache: Dict[str, Tuple[List[Dict[str, object]], int, int]],
    universe_40_df: pd.DataFrame,
    panel_2005_2025_df: pd.DataFrame,
    raw_bundle: RawDataBundle,
    max_workers: int = 8,
) -> pd.DataFrame:
    """Execute all 6 pre-specified Section 7.6 single-change variants once at study end."""
    rows: List[Dict[str, object]] = []

    # Row 1: Headline
    rows.append(summarize_variant_row(1, headline_bt))

    # Screen broadest 2-digit GICS Sector (gsector) once in parallel across the 40 Cohorts,
    # then project onto ggroup (4-digit) and gind (6-digit) deterministically without
    # repeating identical Engle-Granger tests.
    bt_gsector, gsector_screens = run_backtest(
        universe_df=universe_40_df,
        panel_df=panel_2005_2025_df,
        variant_name="GICS Sector (gsector)",
        grouping_col="gsector",
        ranking_mode="eg_pvalue",
        return_screens_cache=True,
        max_workers=max_workers,
    )

    gind_screens = filter_superset_screens_by_grouping(
        universe_df=universe_40_df,
        superset_screens=gsector_screens,
        grouping_col="gind",
    )
    ggroup_screens = filter_superset_screens_by_grouping(
        universe_df=universe_40_df,
        superset_screens=gsector_screens,
        grouping_col="ggroup",
    )

    # Row 2: GICS Industry (6-digit gind)
    bt_gind = run_backtest(
        universe_df=universe_40_df,
        panel_df=panel_2005_2025_df,
        variant_name="GICS Industry (gind)",
        grouping_col="gind",
        ranking_mode="eg_pvalue",
        precomputed_screens=gind_screens,
    )
    rows.append(summarize_variant_row(2, bt_gind))

    # Row 3: GICS Industry Group (4-digit ggroup)
    bt_ggroup = run_backtest(
        universe_df=universe_40_df,
        panel_df=panel_2005_2025_df,
        variant_name="GICS Industry Group (ggroup)",
        grouping_col="ggroup",
        ranking_mode="eg_pvalue",
        precomputed_screens=ggroup_screens,
    )
    rows.append(summarize_variant_row(3, bt_ggroup))

    # Row 4: GICS Sector (2-digit gsector)
    rows.append(summarize_variant_row(4, bt_gsector))

    # Row 5: 24-Month Formation Period (in-memory 2004-2025 panel using exact Section 3.3-3.5 recipe)
    built_24m = build_universe_and_panel_from_raw(
        raw_bundle=raw_bundle,
        cadence="semi_annual",
        formation_months=24,
        panel_start_date="2004-01-02",
        panel_end_date="2025-12-31",
    )
    bt_24m = run_backtest(
        universe_df=built_24m.universe,
        panel_df=built_24m.panel,
        variant_name="24-Month Formation Period",
        grouping_col="gsubind",
        ranking_mode="eg_pvalue",
        max_workers=max_workers,
    )
    rows.append(summarize_variant_row(5, bt_24m))

    # Row 6: Quarterly Reselection (80 3-Month Cohorts 2006Q1 .. 2025Q4)
    cal_dates_05_25 = sorted(panel_2005_2025_df["date"].unique().tolist())
    sched_80q = build_cohort_schedule(
        calendar_dates=cal_dates_05_25,
        cadence="quarterly",
        formation_months=12,
        start_year=2006,
        end_year=2025,
    )
    clean_ccm = prepare_clean_ccm(raw_bundle.ccmxpf_linktable)
    clean_hgic = prepare_clean_hgic(raw_bundle.co_hgic)
    universe_80q, _ = select_cohort_universes(
        schedule_df=sched_80q,
        dsf_df=raw_bundle.dsf_v2,
        dsp500_df=raw_bundle.dsp500list,
        clean_ccm=clean_ccm,
        clean_hgic=clean_hgic,
    )
    bt_80q = run_backtest(
        universe_df=universe_80q,
        panel_df=panel_2005_2025_df,
        variant_name="Quarterly Reselection (80 3-Month Cohorts)",
        grouping_col="gsubind",
        ranking_mode="eg_pvalue",
        max_workers=max_workers,
    )
    rows.append(summarize_variant_row(6, bt_80q))

    # Row 7: RLF (2016) Distance-Ranked Cointegration (SSD rank on same 40 gsubind EG screens)
    bt_rlf = run_backtest(
        universe_df=universe_40_df,
        panel_df=panel_2005_2025_df,
        variant_name="RLF (2016) Distance-Ranked Cointegration",
        grouping_col="gsubind",
        ranking_mode="rlf_ssd",
        precomputed_screens=headline_screens_cache,
    )
    rows.append(summarize_variant_row(7, bt_rlf))

    return pd.DataFrame(rows)


def build_full_evaluation_report(
    headline_bt: BacktestResult,
    headline_screens_cache: Dict[str, Tuple[List[Dict[str, object]], int, int]],
    universe_40_df: pd.DataFrame,
    panel_2005_2025_df: pd.DataFrame,
    raw_bundle: RawDataBundle,
    max_workers: int = 8,
) -> EvaluationReport:
    """Assemble all Section 7 metrics, attribution tables, and robustness runs."""
    headline_metrics, daily_enriched = compute_headline_metrics(
        bt=headline_bt,
        spy_df=raw_bundle.spy,
        ff_df=raw_bundle.ff_factors,
    )
    trade_summary, exit_reason_df, top10_best, top10_worst = compute_trade_attribution(
        headline_bt
    )
    slot_sharpes_df, slot_corr_df, div_summary = compute_slot_diversification(
        bt=headline_bt,
        realized_portfolio_sharpe=float(headline_metrics["sharpe"]),
    )
    delisting_trades_df, universe_delistings_df = compute_delisting_tables(
        bt=headline_bt,
        universe_df=universe_40_df,
        panel_df=panel_2005_2025_df,
        stkdelists_df=raw_bundle.stkdelists,
    )
    secular_decay_df, crisis_regime_df = compute_subperiod_and_regime_tables(
        bt=headline_bt,
        daily_enriched=daily_enriched,
    )
    robustness_df = run_robustness_suite(
        headline_bt=headline_bt,
        headline_screens_cache=headline_screens_cache,
        universe_40_df=universe_40_df,
        panel_2005_2025_df=panel_2005_2025_df,
        raw_bundle=raw_bundle,
        max_workers=max_workers,
    )
    return EvaluationReport(
        headline_metrics=headline_metrics,
        daily_enriched_df=daily_enriched,
        trade_summary=trade_summary,
        exit_reason_df=exit_reason_df,
        top10_best_trades_df=top10_best,
        top10_worst_trades_df=top10_worst,
        slot_sharpes_df=slot_sharpes_df,
        slot_corr_df=slot_corr_df,
        diversification_summary=div_summary,
        delisting_trades_df=delisting_trades_df,
        universe_delistings_df=universe_delistings_df,
        secular_decay_df=secular_decay_df,
        cohort_table_df=headline_bt.cohort_summary_df.copy(),
        crisis_regime_df=crisis_regime_df,
        robustness_df=robustness_df,
    )
