"""Unit and accounting-invariant test suite for S&P 100 Pairs Backtest (unittest).

Covers:
  1. 1-day GGR execution lag (Long & Short Spread entries, profit exits, |z|>=4 non-entry).
  2. Same-day delisting override (Step 2 before Step 3: active open trade, queued exit
     override without double fee, queued entry cancellation without fee).
  3. Same-day `trade_end` force-close (Step 4) and interaction with Step 3 exit fill.
  4. Minimum 1-day holding guard (`idx <= K - 3`).
  5. `|z| >= 4` stop-loss permanent Cohort retirement.
  6. Independent per-Pair books when two active Pairs share a Security (`permno`).
  7. Exact additive P&L partition (`sum_tau PnL_port(tau) == sum_t R_{p,t}` within 1e-12).
  8. All 5 hard-fail data validation checks (passing on real cached data + raising on
     deliberate corruption) and Section 2.2 string-decimal dtype traps.
"""

from __future__ import annotations

import unittest
from typing import Sequence, Tuple

import numpy as np
import pandas as pd

from src.data_pipeline import DEFAULT_PROCESSED_DIR, DEFAULT_RAW_DIR, load_raw_bundle
from src.strategy import N_SLOTS, ONE_WAY_COST, SelectedPair, run_backtest, run_pair_trading_book
from src.validation import run_hard_fail_validations


def _make_pair(
    slot_id: int = 1,
    permno_a: int = 10001,
    permno_b: int = 10002,
    gamma: float = 1.0,
    intercept_c: float = 0.0,
    spread_sigma: float = 0.05,
    period_id: str = "2020H1",
) -> SelectedPair:
    w_a = 1.0 / (1.0 + gamma)
    w_b = gamma / (1.0 + gamma)
    return SelectedPair(
        period_id=period_id,
        slot_id=slot_id,
        permno_a=permno_a,
        permno_b=permno_b,
        ticker_a="AAA",
        ticker_b="BBB",
        group_code="45103010",
        gsubind_a="45103010",
        gsubind_b="45103010",
        eg_pvalue=0.005,
        rlf_ssd=0.10,
        gamma=gamma,
        intercept_c=intercept_c,
        spread_sigma=spread_sigma,
        weight_a=w_a,
        weight_b=w_b,
    )


def _series_from_z(
    z_targets: Sequence[float],
    sigma: float = 0.05,
    gamma: float = 1.0,
    c_int: float = 0.0,
    tr_b_vals: Sequence[float] | None = None,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Construct exact (ret_A, tr_A, ret_B, tr_B) hitting requested daily z_t values."""
    k = len(z_targets)
    if tr_b_vals is None:
        tr_b = np.ones(k, dtype="float64")
    else:
        tr_b = np.asarray(tr_b_vals, dtype="float64")
    # log(tr_A) = c + gamma * log(tr_B) + z * sigma
    log_tr_a = c_int + gamma * np.log(tr_b) + np.asarray(z_targets, dtype="float64") * sigma
    tr_a = np.exp(log_tr_a)

    ret_a = np.zeros(k, dtype="float64")
    ret_b = np.zeros(k, dtype="float64")
    ret_a[0] = tr_a[0] - 1.0
    ret_b[0] = tr_b[0] - 1.0
    for idx in range(1, k):
        ret_a[idx] = tr_a[idx] / tr_a[idx - 1] - 1.0
        ret_b[idx] = tr_b[idx] / tr_b[idx - 1] - 1.0
    return ret_a, tr_a, ret_b, tr_b


class TestFiveStepTradingEngine(unittest.TestCase):
    """Unit tests for Spec Section 6.4 five-step daily trading state machine."""

    def test_one_day_ggr_execution_lag_and_profit_exit(self) -> None:
        """Signal at close_t fills at close_{t+1}; MTM starts t+2; exit fills day after z>=0."""
        dates = [f"2020-01-{d:02d}" for d in range(2, 10)]  # K = 8 days (idx 0..7)
        # idx 0: z=-1.0 (flat)
        # idx 1: z=-2.5 -> queues Long Spread (+1) for idx 2
        # idx 2: z=-2.2 -> fills entry at close (-5 bps); pos becomes +1
        # idx 3: z=-1.0 -> holds pos=+1, books MTM
        # idx 4: z=+0.2 -> books MTM, sees z>=0 -> queues profit_exit for idx 5
        # idx 5: z=+0.4 -> books final MTM, fills exit (-5 bps), pos becomes 0
        # idx 6: z=+4.5 -> |z|>=4 while flat must NOT enter
        # idx 7: z=0.0  -> trade_end flat
        z_path = [-1.0, -2.5, -2.2, -1.0, 0.2, 0.4, 4.5, 0.0]
        pair = _make_pair(gamma=1.0, spread_sigma=0.05)
        ret_a, tr_a, ret_b, tr_b = _series_from_z(z_path, sigma=0.05)
        has_row = np.ones(len(dates), dtype=bool)
        no_delist = np.zeros(len(dates), dtype=bool)

        res = run_pair_trading_book(
            pair, dates, has_row, ret_a, tr_a, no_delist, has_row, ret_b, tr_b, no_delist
        )
        self.assertEqual(len(res.closed_trades), 1)
        tr = res.closed_trades[0]
        self.assertEqual(tr.direction, 1)
        self.assertEqual(tr.entry_signal_date, dates[1])
        self.assertEqual(tr.entry_date, dates[2])
        self.assertEqual(tr.exit_date, dates[5])
        self.assertEqual(tr.holding_days, 3)  # idx 5 - idx 2 = 3 MTM days (3, 4, 5)
        self.assertEqual(tr.exit_reason, "profit_exit")

        # Day-by-day return assertions
        self.assertEqual(res.slot_returns[0], 0.0)
        self.assertEqual(res.slot_returns[1], 0.0)  # signal day: zero fill
        self.assertAlmostEqual(res.slot_returns[2], -ONE_WAY_COST, places=15)  # entry fill day
        for hold_i in (3, 4):
            expected_mtm = 0.5 * ret_a[hold_i] - 0.5 * ret_b[hold_i]
            self.assertAlmostEqual(res.slot_returns[hold_i], expected_mtm, places=15)
        expected_exit_day = (0.5 * ret_a[5] - 0.5 * ret_b[5]) - ONE_WAY_COST
        self.assertAlmostEqual(res.slot_returns[5], expected_exit_day, places=15)
        self.assertEqual(res.slot_returns[6], 0.0)
        self.assertEqual(res.slot_returns[7], 0.0)

        # Active MTM mask strictly (entry_idx .. exit_idx] = {3, 4, 5}
        self.assertEqual(
            res.active_mtm.tolist(), [False, False, False, True, True, True, False, False]
        )
        self.assertAlmostEqual(tr.pnl_port, float(np.sum(res.slot_returns) / N_SLOTS), places=15)

    def test_same_day_delisting_override_before_step3(self) -> None:
        """Step 2 closes same-day on delisting, overriding queued Step 3 orders without double fee."""
        dates = [f"2020-02-{d:02d}" for d in range(1, 8)]  # K = 7
        pair = _make_pair(gamma=1.0, spread_sigma=0.05)

        # Case A: Open position queues profit_exit on idx 2 (z=+0.1), then Leg B delists on idx 3
        z_path = [-2.5, -2.0, 0.1, 0.1, -2.5, -2.5, 0.0]
        ret_a, tr_a, ret_b, tr_b = _series_from_z(z_path, sigma=0.05)
        ret_b[3] = 0.15  # +15% cash merger buyout return on delisting row
        has_row_a = np.ones(7, dtype=bool)
        has_row_b = np.array([True, True, True, True, False, False, False])
        del_a = np.zeros(7, dtype=bool)
        del_b = np.array([False, False, False, True, False, False, False])

        res_a = run_pair_trading_book(
            pair, dates, has_row_a, ret_a, tr_a, del_a, has_row_b, ret_b, tr_b, del_b
        )
        self.assertEqual(len(res_a.closed_trades), 1)
        tr_del = res_a.closed_trades[0]
        self.assertEqual(tr_del.entry_date, dates[1])
        self.assertEqual(tr_del.exit_date, dates[3])
        self.assertEqual(tr_del.exit_reason, "delisting")
        self.assertEqual(tr_del.delisted_leg, "B")
        # Charged -5 bps ONLY ONCE on idx 3 (Step 2), not twice!
        expected_idx3 = (0.5 * ret_a[3] - 0.5 * 0.15) - ONE_WAY_COST
        self.assertAlmostEqual(res_a.slot_returns[3], expected_idx3, places=15)
        self.assertTrue(np.all(res_a.slot_returns[4:] == 0.0))

        # Case B: Flat position queues entry on idx 0 (z=-2.5), then Leg A delists on idx 1
        del_a_early = np.array([False, True, False, False, False, False, False])
        has_a_early = np.array([True, True, False, False, False, False, False])
        res_b = run_pair_trading_book(
            pair, dates, has_a_early, ret_a, tr_a, del_a_early, has_row_a, ret_b, tr_b, del_a
        )
        self.assertEqual(len(res_b.closed_trades), 0)
        self.assertTrue(np.all(res_b.slot_returns == 0.0))

    def test_trade_end_force_close_and_queued_exit_interaction(self) -> None:
        """Open trade on K-1 force-closes same day; queued exit on K-2 fills once via Step 3."""
        dates = [f"2020-03-{d:02d}" for d in range(1, 7)]  # K = 6 (idx 0..5)
        pair = _make_pair(gamma=1.0, spread_sigma=0.05)
        has_row = np.ones(6, dtype=bool)
        no_del = np.zeros(6, dtype=bool)

        # Unconverged trade held into trade_end (idx 5)
        z_unconverged = [2.5, 2.4, 2.2, 1.8, 1.5, 1.2]
        ret_a, tr_a, ret_b, tr_b = _series_from_z(z_unconverged, sigma=0.05)
        res1 = run_pair_trading_book(
            pair, dates, has_row, ret_a, tr_a, no_del, has_row, ret_b, tr_b, no_del
        )
        self.assertEqual(len(res1.closed_trades), 1)
        self.assertEqual(res1.closed_trades[0].direction, -1)  # Short Spread
        self.assertEqual(res1.closed_trades[0].exit_date, dates[5])
        self.assertEqual(res1.closed_trades[0].exit_reason, "period_end")
        expected_last = (-1.0) * (0.5 * ret_a[5] - 0.5 * ret_b[5]) - ONE_WAY_COST
        self.assertAlmostEqual(res1.slot_returns[5], expected_last, places=15)

        # Trade converges on idx 4 (K-2, z=-0.1) -> Step 3 fills profit_exit on idx 5 (K-1) once
        z_converged_k2 = [2.5, 2.4, 1.5, 0.8, -0.1, -0.2]
        ret_a2, tr_a2, ret_b2, tr_b2 = _series_from_z(z_converged_k2, sigma=0.05)
        res2 = run_pair_trading_book(
            pair, dates, has_row, ret_a2, tr_a2, no_del, has_row, ret_b2, tr_b2, no_del
        )
        self.assertEqual(len(res2.closed_trades), 1)
        self.assertEqual(res2.closed_trades[0].exit_date, dates[5])
        self.assertEqual(res2.closed_trades[0].exit_reason, "profit_exit")
        expected_last2 = (-1.0) * (0.5 * ret_a2[5] - 0.5 * ret_b2[5]) - ONE_WAY_COST
        self.assertAlmostEqual(res2.slot_returns[5], expected_last2, places=15)

    def test_minimum_one_day_holding_guard(self) -> None:
        """New entries allowed on idx <= K - 3, blocked on idx == K - 2."""
        dates = [f"2020-04-{d:02d}" for d in range(1, 7)]  # K = 6 (K-3 = 3, K-2 = 4)
        pair = _make_pair(gamma=1.0, spread_sigma=0.05)
        has_row = np.ones(6, dtype=bool)
        no_del = np.zeros(6, dtype=bool)

        # Signal first appears at idx = 4 (K - 2): MUST BE BLOCKED
        z_late = [0.0, 0.0, 0.0, 0.0, -2.5, -2.5]
        ret_a, tr_a, ret_b, tr_b = _series_from_z(z_late, sigma=0.05)
        res_blocked = run_pair_trading_book(
            pair, dates, has_row, ret_a, tr_a, no_del, has_row, ret_b, tr_b, no_del
        )
        self.assertEqual(len(res_blocked.closed_trades), 0)
        self.assertTrue(np.all(res_blocked.slot_returns == 0.0))

        # Signal appears at idx = 3 (K - 3): ALLOWED -> fills idx 4, force-closes idx 5 (1 MTM day)
        z_ok = [0.0, 0.0, 0.0, -2.5, -2.2, -1.5]
        ret_a2, tr_a2, ret_b2, tr_b2 = _series_from_z(z_ok, sigma=0.05)
        res_allowed = run_pair_trading_book(
            pair, dates, has_row, ret_a2, tr_a2, no_del, has_row, ret_b2, tr_b2, no_del
        )
        self.assertEqual(len(res_allowed.closed_trades), 1)
        self.assertEqual(res_allowed.closed_trades[0].entry_date, dates[4])
        self.assertEqual(res_allowed.closed_trades[0].exit_date, dates[5])
        self.assertEqual(res_allowed.closed_trades[0].holding_days, 1)
        self.assertEqual(res_allowed.closed_trades[0].exit_reason, "period_end")

    def test_stop_loss_permanent_cohort_retirement(self) -> None:
        """Hitting |z| >= 4 exits next close via stop_loss and permanently retires Pair for Cohort."""
        dates = [f"2020-05-{d:02d}" for d in range(1, 10)]  # K = 9
        pair = _make_pair(gamma=1.0, spread_sigma=0.05)
        has_row = np.ones(9, dtype=bool)
        no_del = np.zeros(9, dtype=bool)

        # idx 0: z=-2.5 -> queues +1
        # idx 1: z=-3.0 -> fills +1
        # idx 2: z=-4.2 -> triggers stop_loss + pending_retire
        # idx 3: z=-2.5 -> fills stop_loss exit, retired=True (must NOT re-queue entry despite z=-2.5!)
        # idx 4..8: attractive z=-2.5 / +2.5 signals ignored because retired=True
        z_stop = [-2.5, -3.0, -4.2, -2.5, -2.5, 0.0, 2.5, 0.0, 0.0]
        ret_a, tr_a, ret_b, tr_b = _series_from_z(z_stop, sigma=0.05)
        res = run_pair_trading_book(
            pair, dates, has_row, ret_a, tr_a, no_del, has_row, ret_b, tr_b, no_del
        )
        self.assertEqual(len(res.closed_trades), 1)
        self.assertEqual(res.closed_trades[0].exit_reason, "stop_loss")
        self.assertEqual(res.closed_trades[0].exit_date, dates[3])
        self.assertTrue(np.all(res.slot_returns[4:] == 0.0))

    def test_shared_permno_independent_books_and_additive_pnl_partition(self) -> None:
        """Two active Pairs sharing a permno never collide, and sum(PnL_port) == sum(R_p,t)."""
        # Build synthetic 1-Cohort universe (3 Securities in same Sub-industry -> 3 Pairs sharing legs)
        form_dates = [f"2019-{m:02d}-{d:02d}" for m in range(1, 7) for d in range(1, 22)]  # 126d
        trade_dates = [f"2020-01-{d:02d}" for d in range(1, 21)]  # 20d
        all_dates = form_dates + trade_dates

        rng = np.random.default_rng(42)
        common_trend = np.cumsum(rng.normal(0.0004, 0.01, size=len(all_dates)))

        # Three securities strongly cointegrated in formation, diverging differently in trading
        e1 = np.zeros(len(all_dates))
        e2 = np.zeros(len(all_dates))
        e3 = np.zeros(len(all_dates))
        for t in range(1, len(form_dates)):
            e1[t] = 0.2 * e1[t - 1] + rng.normal(0, 0.004)
            e2[t] = 0.2 * e2[t - 1] + rng.normal(0, 0.004)
            e3[t] = 0.2 * e3[t - 1] + rng.normal(0, 0.004)

        # Induce trades during trade_dates:
        nf = len(form_dates)
        # Security 10001 dips then reverts (profit_exit vs 10002), while 10003 diverges to period_end
        e1[nf + 1] = -0.025
        e1[nf + 2] = -0.020
        e1[nf + 5] = 0.005
        e3[nf + 2] = 0.025
        e3[nf + 3 :] = 0.022

        panel_rows = []
        for pm, offset in [(10001, e1), (10002, e2), (10003, e3)]:
            tr = np.exp(common_trend + offset)
            rets = np.empty_like(tr)
            rets[0] = tr[0] - 1.0
            rets[1:] = tr[1:] / tr[:-1] - 1.0
            for d_str, r_val, tr_val in zip(all_dates, rets, tr):
                panel_rows.append(
                    {
                        "date": d_str,
                        "permno": pm,
                        "permco": pm + 50000,
                        "ticker": f"T{pm}",
                        "gsector": "45",
                        "ggroup": "4510",
                        "gind": "451030",
                        "gsubind": "45103010",
                        "ret": float(r_val),
                        "tr_index": float(tr_val),
                        "in_universe": d_str >= trade_dates[0],
                        "delisted_flag": False,
                    }
                )
        panel_df = pd.DataFrame(panel_rows).sort_values(["date", "permno"]).reset_index(drop=True)

        u_df = pd.DataFrame(
            [
                {
                    "period_id": "2020H1",
                    "cap_rank": rank,
                    "permno": pm,
                    "permco": pm + 50000,
                    "ticker": f"T{pm}",
                    "gvkey": f"0{pm}",
                    "gsector": "45",
                    "ggroup": "4510",
                    "gind": "451030",
                    "gsubind": "45103010",
                    "dlycap": 1e8 / rank,
                    "company_cap": 1e8 / rank,
                    "form_start": pd.to_datetime(form_dates[0]),
                    "rank_date": pd.to_datetime(form_dates[-1]),
                    "trade_start": pd.to_datetime(trade_dates[0]),
                    "trade_end": pd.to_datetime(trade_dates[-1]),
                }
                for rank, pm in enumerate([10001, 10002, 10003], start=1)
            ]
        )

        bt = run_backtest(u_df, panel_df)
        self.assertGreaterEqual(len(bt.selected_pairs_df), 2)
        self.assertGreaterEqual(len(bt.trades_df), 2)

        # Verify shared permno appears across multiple active Pairs and each Slot matches standalone run
        for sp_row in bt.selected_pairs_df.itertuples(index=False):
            sp = SelectedPair(
                period_id=sp_row.period_id,
                slot_id=sp_row.slot_id,
                permno_a=sp_row.permno_a,
                permno_b=sp_row.permno_b,
                ticker_a=sp_row.ticker_a,
                ticker_b=sp_row.ticker_b,
                group_code=sp_row.group_code,
                gsubind_a=sp_row.gsubind_a,
                gsubind_b=sp_row.gsubind_b,
                eg_pvalue=sp_row.eg_pvalue,
                rlf_ssd=sp_row.rlf_ssd,
                gamma=sp_row.gamma,
                intercept_c=sp_row.intercept_c,
                spread_sigma=sp_row.spread_sigma,
                weight_a=sp_row.weight_a,
                weight_b=sp_row.weight_b,
            )
            pa_trd = panel_df.loc[
                (panel_df["permno"] == sp.permno_a) & (panel_df["date"] >= trade_dates[0])
            ]
            pb_trd = panel_df.loc[
                (panel_df["permno"] == sp.permno_b) & (panel_df["date"] >= trade_dates[0])
            ]
            standalone = run_pair_trading_book(
                sp,
                trade_dates,
                np.ones(len(trade_dates), dtype=bool),
                pa_trd["ret"].to_numpy(),
                pa_trd["tr_index"].to_numpy(),
                np.zeros(len(trade_dates), dtype=bool),
                np.ones(len(trade_dates), dtype=bool),
                pb_trd["ret"].to_numpy(),
                pb_trd["tr_index"].to_numpy(),
                np.zeros(len(trade_dates), dtype=bool),
            )
            np.testing.assert_allclose(
                bt.slot_returns_matrix[:, sp.slot_id - 1],
                standalone.slot_returns,
                rtol=0.0,
                atol=1e-15,
            )

        # Exact additive P&L partition within 1e-12
        self.assertAlmostEqual(
            float(bt.trades_df["pnl_port"].sum()),
            float(bt.daily_df["portfolio_excess_ret"].sum()),
            delta=1e-12,
        )


class TestDataValidationsAndDtypeTraps(unittest.TestCase):
    """Tests for Spec Section 2.2 dtype traps and Section 4.2 five hard-fail assertions."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = load_raw_bundle(DEFAULT_RAW_DIR)
        cls.universe = pd.read_parquet(DEFAULT_RAW_DIR / "universe_40_periods.parquet")
        cls.panel = pd.read_parquet(DEFAULT_PROCESSED_DIR / "panel_2005_2025.parquet")

    def test_section_2_2_string_decimal_dtype_traps(self) -> None:
        """SPY dlyret and FF rf are cast to float64 decimals without dividing rf by 100."""
        self.assertEqual(self.raw.spy["spy_ret"].dtype, np.dtype("float64"))
        self.assertEqual(self.raw.ff_factors["rf"].dtype, np.dtype("float64"))
        # Daily T-bill rate in 2006-2025 averages ~0.00006 - 0.00008 (~1.5% - 2.0%/yr);
        # if erroneously divided by 100 it would be < 1e-6.
        ff_06_25 = self.raw.ff_factors.loc[
            (self.raw.ff_factors["date"] >= "2006-01-03")
            & (self.raw.ff_factors["date"] <= "2025-12-31")
        ]
        mean_rf = float(ff_06_25["rf"].mean())
        self.assertGreater(mean_rf, 2e-5)
        self.assertLess(mean_rf, 3e-4)

    def test_all_five_hard_fail_checks_pass_on_cached_data(self) -> None:
        """All 5 Section 4.2 hard-fail assertions succeed on cached dataset."""
        res = run_hard_fail_validations(
            universe_df=self.universe,
            panel_df=self.panel,
            dsf_df=self.raw.dsf_v2,
        )
        self.assertEqual(res["n_periods"], 40)
        self.assertEqual(res["panel_rows"], 3778445)
        self.assertEqual(res["delisting_count"], 344)
        self.assertEqual(res["active_normal_fill_count"], 3)
        self.assertEqual(res["active_nt_count"], 0)

    def test_hard_fail_checks_raise_on_violations(self) -> None:
        """Each of the 5 hard-fail checks raises AssertionError when violated."""
        # Check 1 violation: < 100 Companies in a Cohort
        bad_u = self.universe.iloc[1:].copy()
        with self.assertRaises(AssertionError):
            run_hard_fail_validations(bad_u, self.panel, self.raw.dsf_v2)

        # Check 2 violation: drop_ccm > 0 or non-YHOO GICS drop
        bad_drops = pd.DataFrame(
            [
                {
                    "period_id": "2006H1",
                    "drop_ipo": 2,
                    "drop_ccm": 1,
                    "drop_gics": 0,
                    "dropped_gics_permnos": "",
                }
            ]
        )
        with self.assertRaises(AssertionError):
            run_hard_fail_validations(
                self.universe, self.panel, self.raw.dsf_v2, drop_logs_df=bad_drops
            )

        # Check 3 violation: Lehman delisting return corrupted
        bad_p_leh = self.panel.copy()
        leh_mask = (bad_p_leh["permno"] == 80599) & (bad_p_leh["date"] == "2008-09-18")
        bad_p_leh.loc[leh_mask, "ret"] = -0.30
        with self.assertRaises(AssertionError):
            run_hard_fail_validations(self.universe, bad_p_leh, self.raw.dsf_v2)

        # Check 4 violation: Visa 2023 GICS restructuring corrupted
        bad_p_gics = self.panel.copy()
        v_mask = (bad_p_gics["permno"] == 92611) & (bad_p_gics["date"] == "2023-06-30")
        bad_p_gics.loc[v_mask, "gsector"] = "45"
        with self.assertRaises(AssertionError):
            run_hard_fail_validations(self.universe, bad_p_gics, self.raw.dsf_v2)

        # Check 5 violation: > 10 active-window 0% fills
        bad_fills = pd.DataFrame(
            [{"period_id": "2014H1", "date": "2013-01-02", "permno": 13721}] * 11
        )
        with self.assertRaises(AssertionError):
            run_hard_fail_validations(
                self.universe,
                self.panel,
                self.raw.dsf_v2,
                active_normal_fills_df=bad_fills,
            )


if __name__ == "__main__":
    unittest.main()
