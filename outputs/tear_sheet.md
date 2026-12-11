# Tear Sheet: Point-in-Time Top-100 Pairs-Trading Backtest (2006–2025)

**Specification:** Locked pre-test rulebook (`spec.md`) | **Out-of-Sample Evaluation:** `2006-01-03` – `2025-12-31` (`40` non-overlapping 6-month **Cohorts**, `5,031` trading days)  
**Universe & Pairing:** Top `100` **Eligible** S&P 500 **Companies** (`PERMCO`) on `rank_date`, paired within frozen 8-digit GICS **Sub-industry** (`gsubind`), bidirectional Engle–Granger `p < 0.05` & `γ > 0`, allocated across `20` committed-capital **Slots** (`5%` each, `5 bps`/leg one-way cost, 1-day GGR execution wait).

---

## 1. Headline Portfolio Performance & Market Neutrality

| Metric | Strategy (Self-Financing Excess `R_{p,t}`) | Collateralized Total (`R_{p,t} + rf_t`) | SPY Benchmark (Excess / Total) |
|---|---:|---:|---:|
| **Compound Annual Growth Rate (CAGR)** | `-0.59%` | `+1.09%` | `+9.09%` / `+10.93%` |
| **Annualized Volatility (`σ_ann`)** | `1.45%` | `1.45%` | `19.39%` |
| **Annualized Sharpe Ratio (`SR`)** | `-0.400` | *Evaluated strictly on `R_{p,t}`* | `+0.546` |
| **Maximum Drawdown (`MaxDD`)** | `-13.46%` | — | `-56.38%` |
| **Final Cumulative Wealth (`$1.00` Base)** | `$0.889` | `$1.242` | — |
| **MaxDD Peak / Trough / Recovery** | `2009-01-28` → `2025-02-12` | Recovery: `Unrecovered as of 2025-12-31` | — |

### Market-Neutrality Regression (`R_{p,t} = α_daily + β_SPY · R_{SPY,t}^{ex} + u_t`)

| Parameter | Estimate | OLS *t*-stat (*p*-value) | Interpretation |
|---|---:|---:|---|
| **Market Beta (`β_SPY`)** | `-0.0013` | `-1.26` (`p = 0.206`) | Near-zero directional equity exposure |
| **Annualized Alpha (`252 · α_daily`)** | `-0.57%` | `-1.74` (`p = 0.082`) | Net of `5 bps`/leg transaction costs & 1-day execution lag |
| **Daily Correlation with SPY (`corr`)** | `-0.0178` | `R² = 0.03%` | Orthogonal to broad market fluctuations |

![Cumulative Equity and Drawdown](figures/01_equity_and_drawdown.png)

---

## 2. Trade-Level Accounting & Exit-Reason P&L Attribution

- **Closed Trades:** `461` across `40` **Cohorts** | **Selected Pairs per Cohort (`M̄`):** `9.72` (range `2`–`20`, out of `89.6` avg / `91.5` median **Sub-industry** candidates)  
- **Active Slot Utilization:** `13.96%` (`14,051` of `100,620` total **Slot**-days with mark-to-market exposure)  
- **Overall Hit Rate (`R_trade > 0`):** `44.03%` | **Mean / Median Trade Return:** `-0.50%` / `-0.88%` | **Mean / Median Holding Period:** `30.5` / `23.0` trading days  
- **Exact Additive P&L Partition Check:** `Σ_τ PnL_port(τ) = -11.5730%` `≡ Σ_t R_{p,t} = -11.5730%` (discrepancy `< 10⁻¹⁵`).

### Exit-Reason Breakdown (4 Mutually Exclusive Outcomes)

| Exit Reason | Trades | Share of Trades | Hit Rate (`R_trade > 0`) | Mean `R_trade` | Median `R_trade` | Mean Hold (Days) | Additive Portfolio P&L (`Σ PnL_port`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Convergence Exit (z crosses 0)** (`profit_exit`) | `142` | `30.8%` | `100.0%` | `+5.04%` | `+4.24%` | `30.0` | `+35.57% pts` |
| **Stop-Loss & Retire (|z| >= 4)** (`stop_loss`) | `236` | `51.2%` | `4.2%` | `-4.31%` | `-3.75%` | `23.1` | `-51.05% pts` |
| **Cohort-End Force-Close** (`period_end`) | `81` | `17.6%` | `61.7%` | `+0.83%` | `+0.53%` | `52.6` | `+3.71% pts` |
| **Same-Day Security Delisting** (`delisting`) | `2` | `0.4%` | `50.0%` | `+2.06%` | `+2.06%` | `38.5` | `+0.21% pts` |

![Exit Reason Attribution](figures/04_exit_reason_attribution.png)

### Top 10 Best Individual Trades (by Compounded Slot Return `R_trade`)

| Cohort | Slot | Pair (`Security A / B`) | Sub-industry | `γ` | Dir | Entry Date | Exit Date | Hold | Exit Reason | `R_trade` | `PnL_port` |
|---|---:|---|---|---:|---:|---|---|---:|---|---:|---:|
| `2025H2` | `11` | `LLY/MRK` (`50876/22752`) | `35202010` | `0.342` | Long | `2025-08-08` | `2025-10-02` | `38d` | `profit_exit` | `+19.10%` | `+0.892%` |
| `2009H1` | `2` | `JPM/C` (`47896/70519`) | `40201020` | `0.285` | Short | `2009-03-02` | `2009-03-06` | `4d` | `profit_exit` | `+18.63%` | `+0.880%` |
| `2009H1` | `3` | `JPM/BAC` (`47896/59408`) | `40201020` | `0.357` | Short | `2009-01-29` | `2009-03-06` | `25d` | `profit_exit` | `+15.02%` | `+0.761%` |
| `2022H2` | `5` | `MA/PYPL` (`91233/15488`) | `45102020` | `0.036` | Long | `2022-09-22` | `2022-11-21` | `42d` | `profit_exit` | `+13.28%` | `+0.665%` |
| `2006H2` | `7` | `TXN/INTC` (`15579/59328`) | `45301020` | `0.048` | Long | `2006-07-14` | `2006-08-16` | `23d` | `profit_exit` | `+13.23%` | `+0.642%` |
| `2021H1` | `12` | `ABT/ISRG` (`20482/88352`) | `35101010` | `0.661` | Short | `2021-02-01` | `2021-06-02` | `84d` | `profit_exit` | `+11.99%` | `+0.585%` |
| `2022H1` | `5` | `GE/MMM` (`12060/22592`) | `20105010` | `0.728` | Short | `2022-02-16` | `2022-04-27` | `48d` | `profit_exit` | `+11.74%` | `+0.570%` |
| `2019H2` | `1` | `AGN/BMY` (`78916/19393`) | `35202010` | `1.165` | Short | `2019-07-02` | `2019-10-31` | `85d` | `profit_exit` | `+10.60%` | `+0.512%` |
| `2012H1` | `15` | `APC/APA` (`70332/39490`) | `10102020` | `0.263` | Short | `2012-02-03` | `2012-04-20` | `53d` | `profit_exit` | `+10.28%` | `+0.506%` |
| `2020H2` | `3` | `AMGN/ABBV` (`14008/13721`) | `35201010` | `0.598` | Short | `2020-10-01` | `2020-11-02` | `22d` | `profit_exit` | `+10.27%` | `+0.498%` |

### Top 10 Worst Individual Trades (by Compounded Slot Return `R_trade`)

| Cohort | Slot | Pair (`Security A / B`) | Sub-industry | `γ` | Dir | Entry Date | Exit Date | Hold | Exit Reason | `R_trade` | `PnL_port` |
|---|---:|---|---|---:|---:|---|---|---:|---|---:|---:|
| `2021H2` | `9` | `AMD/MU` (`61241/53613`) | `45301020` | `0.157` | Short | `2021-08-02` | `2021-11-04` | `67d` | `stop_loss` | `-21.38%` | `-1.142%` |
| `2009H1` | `2` | `JPM/C` (`47896/70519`) | `40201020` | `0.285` | Short | `2009-03-13` | `2009-04-13` | `20d` | `stop_loss` | `-15.52%` | `-0.662%` |
| `2009H1` | `12` | `SGP/LLY` (`25013/50876`) | `35202010` | `0.755` | Short | `2009-02-10` | `2009-03-10` | `19d` | `stop_loss` | `-14.12%` | `-0.735%` |
| `2012H1` | `4` | `NWSA/DIS` (`90441/26403`) | `25401030` | `0.138` | Short | `2012-01-12` | `2012-06-27` | `115d` | `stop_loss` | `-13.93%` | `-0.693%` |
| `2012H1` | `7` | `EBAY/GOOG` (`86356/90319`) | `45101010` | `0.151` | Short | `2012-02-21` | `2012-04-20` | `42d` | `stop_loss` | `-13.53%` | `-0.673%` |
| `2014H2` | `4` | `FOXA/TWX` (`90441/77418`) | `25401030` | `0.843` | Long | `2014-07-14` | `2014-07-17` | `3d` | `stop_loss` | `-13.16%` | `-0.671%` |
| `2020H1` | `5` | `AVGO/INTC` (`93002/59328`) | `45301020` | `0.668` | Long | `2020-02-26` | `2020-03-16` | `13d` | `stop_loss` | `-12.70%` | `-0.667%` |
| `2025H2` | `9` | `LLY/JNJ` (`50876/22111`) | `35202010` | `0.886` | Long | `2025-07-22` | `2025-08-08` | `13d` | `stop_loss` | `-11.94%` | `-0.615%` |
| `2025H1` | `1` | `INTU/ADBE` (`78975/75510`) | `45103010` | `0.116` | Short | `2025-05-13` | `2025-05-27` | `9d` | `stop_loss` | `-11.84%` | `-0.611%` |
| `2007H2` | `13` | `AAPL/DELL` (`14593/11081`) | `45202010` | `1.880` | Short | `2007-07-30` | `2007-11-21` | `81d` | `stop_loss` | `-11.65%` | `-0.595%` |

---

## 3. 20-Slot Diversification Check (`SR_pred = SR̄ · √(20 / (1 + 19ρ̄))`)

| Diagnostic | Value | Notes |
|---|---:|---|
| **Cross-Slot Average Sharpe (`SR̄`)** | `-0.1396` | Arithmetic mean across continuous `Slot 01` .. `Slot 20` daily series |
| **Mean Off-Diagonal Slot Correlation (`ρ̄`)** | `+0.0139` | Across all `190` distinct **Slot** pairs (range `-0.171` to `+0.353`) |
| **Diversification Multiplier (`√(20/(1+19ρ̄))`)** | `3.979×` | Effective independent-bet scaling across `20` committed **Slots** |
| **Predicted vs. Realized Portfolio Sharpe** | `-0.555` vs. `-0.400` | Gap reflects lower utilization & volatility in higher-numbered **Slots** (`M_c < 20`) |
| **Within-Cohort Active-Slot Correlation (`ρ̄_cohort`)** | `+0.0307` | Average pairwise correlation among actively traded **Slots** inside each **Cohort** |

![20-Slot Diversification](figures/03_slot_diversification.png)

---

## 4. Delisting Hygiene & "The Lehman Story"

### Open Trades Closed by Mid-Cohort Security Delisting (`exit_reason == 'delisting'`)

| Cohort | Slot | Pair (`A / B`) | Delisted Leg | Exit Date (`Y`-Row) | Action / Reason / Payment | Exit-Day `ret_A` | Exit-Day `ret_B` | Full-Trade `R_trade` | `PnL_port` |
|---|---:|---|---:|---|---|---:|---:|---:|---:|
| `2010H1` | `7` | `XTO (79212) / DVN (87137)` | Leg `A` (`79212`) | `2010-06-28` | `MER` / `UNAV` / `STK` | `-0.74%` | `-1.16%` | `+5.24%` | `+0.261%` |
| `2015H1` | `19` | `MRK (22752) / AGN (75646)` | Leg `B` (`75646`) | `2015-03-17` | `MER` / `UNAV` / `CST` | `-1.14%` | `+0.94%` | `-1.13%` | `-0.056%` |

### Point-in-Time Empirical Context: Lehman Brothers vs. Merrill Lynch & Wachovia

- **21 Mid-Cohort Universe Delistings Captured Cleanly:** Across all 40 top-100 **Universes**, exactly **`21` mid-Cohort delistings** occur among selected **Universe** members (including `BUD`, `MER`, `WYE`, `SGP`, `BNI`, `XTO`, `AGN`, `KRFT`, `TWC`, `EMC`, `RAI`, `MON`, `TWX`, `AET`, `FOXA`, `CELG`, `DWDP`, `RTN`, `AGN`, `ATVI`, `PXD`), all carrying non-NULL CRSP CIZ `DlyRet` payouts (zero fallback imputations required inside the top-100 **Universe**).
- **Why Lehman Brothers (`LEH`, `PERMNO 80599`) Exits on `2008-06-30` Rather Than `2008-09-18`:** `LEH` enters our point-in-time top-100 **Universe** for 5 consecutive **Cohorts** (`2006H1` through `2008H1`, peaking at market-cap rank `#70`). By the `2008H2` ranking date (`2008-06-30`), `LEH`'s pre-bankruptcy share-price collapse had already pushed its corporate market cap below the top-100 cutoff, and under self-contained 6-month **Cohorts** any `2008H1` position closes on `2008-06-30` prior to `LEH`'s `2008-09-18` (`-60.00%`) OTC bankruptcy delisting row (which is verified in full-panel Check 3). By contrast, **Merrill Lynch (`MER`, `PERMNO 52919`)** and **Wachovia (`WB`, `PERMNO 36469`)** remain inside the top-100 **Universe** through `2008H2`, and `MER` delists mid-**Cohort** on `2009-01-02` (`+5.81%` Bank of America stock merger payout in `2009H1`).

---

## 5. Sub-Periods, Secular Decay & Crisis Regime Splits

### Secular Decay Split (`2006–2015` vs. `2016–2025`)

| Sub-Period | Days | Excess CAGR | Ann. Vol | Sharpe | MaxDD | `β_SPY` | Trades | Slot Util | Hit Rate | Stop-Loss Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **2006-2015 (First Decade)** | `2,517` | `-0.53%` | `1.36%` | `-0.384` | `-7.91%` | `-0.0092` | `229` | `14.23%` | `45.9%` | `48.5%` |
| **2016-2025 (Second Decade)** | `2,514` | `-0.65%` | `1.54%` | `-0.415` | `-6.86%` | `+0.0090` | `232` | `13.70%` | `42.2%` | `53.9%` |

### Crisis vs. Calm Regime Performance (Evaluated Without Ad-Hoc VIX Shutoffs)

| Regime | Days | Ann. Geom. Excess Return | Ann. Vol | Sharpe | Within-Regime MaxDD | Exiting Trades | Slot Util | Hit Rate | Stop-Loss Rate |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **GFC (2008-2009)** | `505` | `-0.72%` | `1.94%` | `-0.363` | `-3.48%` | `51` | `13.50%` | `47.1%` | `47.1%` |
| **COVID Shock (2020)** | `253` | `+0.72%` | `1.51%` | `+0.482` | `-1.22%` | `27` | `13.50%` | `44.4%` | `51.9%` |
| **All Other Years (Calm / Expansion)** | `4,273` | `-0.65%` | `1.38%` | `-0.466` | `-11.23%` | `383` | `14.05%` | `43.6%` | `51.7%` |

![40-Cohort Excess Returns](figures/02_cohort_returns.png)

### Complete 40-Cohort Time-Series Table (`2006H1`–`2025H2`)

| Cohort | Trading Dates | Candidates | Selected `M_c` | Closed Trades | `stop_loss` | Slot Util | 6m Excess Return | Within-Cohort SR |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `2006H1` | `2006-01-03` .. `2006-06-30` | `98` | `5` | `5` | `3` | `5.4%` | `-0.19%` | `-0.88` |
| `2006H2` | `2006-07-03` .. `2006-12-29` | `98` | `8` | `10` | `4` | `15.5%` | `+0.49%` | `+0.93` |
| `2007H1` | `2007-01-03` .. `2007-06-29` | `104` | `10` | `11` | `6` | `15.4%` | `-0.12%` | `-0.29` |
| `2007H2` | `2007-07-02` .. `2007-12-31` | `100` | `14` | `20` | `6` | `23.7%` | `+1.06%` | `+1.40` |
| `2008H1` | `2008-01-02` .. `2008-06-30` | `98` | `6` | `10` | `4` | `6.9%` | `-0.06%` | `-0.17` |
| `2008H2` | `2008-07-01` .. `2008-12-31` | `112` | `4` | `5` | `3` | `2.9%` | `-0.09%` | `-0.32` |
| `2009H1` | `2009-01-02` .. `2009-06-30` | `101` | `16` | `24` | `12` | `18.3%` | `-0.83%` | `-0.49` |
| `2009H2` | `2009-07-01` .. `2009-12-31` | `92` | `14` | `12` | `5` | `25.9%` | `-0.46%` | `-0.49` |
| `2010H1` | `2010-01-04` .. `2010-06-30` | `81` | `20` | `17` | `5` | `30.2%` | `+0.51%` | `+0.80` |
| `2010H2` | `2010-07-01` .. `2010-12-31` | `69` | `5` | `4` | `3` | `4.8%` | `-0.49%` | `-2.31` |
| `2011H1` | `2011-01-03` .. `2011-06-30` | `65` | `4` | `6` | `1` | `6.6%` | `+0.64%` | `+1.70` |
| `2011H2` | `2011-07-01` .. `2011-12-30` | `72` | `10` | `12` | `9` | `13.3%` | `-0.79%` | `-1.52` |
| `2012H1` | `2012-01-03` .. `2012-06-29` | `76` | `17` | `19` | `12` | `26.2%` | `-2.27%` | `-1.78` |
| `2012H2` | `2012-07-02` .. `2012-12-31` | `69` | `8` | `7` | `4` | `16.8%` | `-0.45%` | `-0.83` |
| `2013H1` | `2013-01-02` .. `2013-06-28` | `67` | `2` | `2` | `1` | `2.9%` | `-0.11%` | `-0.61` |
| `2013H2` | `2013-07-01` .. `2013-12-31` | `65` | `6` | `6` | `2` | `10.6%` | `+0.24%` | `+0.95` |
| `2014H1` | `2014-01-02` .. `2014-06-30` | `68` | `8` | `8` | `4` | `6.9%` | `+0.14%` | `+0.47` |
| `2014H2` | `2014-07-01` .. `2014-12-31` | `83` | `13` | `19` | `11` | `18.6%` | `-1.33%` | `-2.00` |
| `2015H1` | `2015-01-02` .. `2015-06-30` | `88` | `20` | `21` | `13` | `21.5%` | `-1.60%` | `-2.22` |
| `2015H2` | `2015-07-01` .. `2015-12-31` | `83` | `6` | `11` | `3` | `12.1%` | `+0.47%` | `+0.73` |
| `2016H1` | `2016-01-04` .. `2016-06-30` | `85` | `14` | `17` | `10` | `19.8%` | `-1.34%` | `-1.61` |
| `2016H2` | `2016-07-01` .. `2016-12-30` | `85` | `10` | `12` | `6` | `16.5%` | `-0.21%` | `-0.41` |
| `2017H1` | `2017-01-03` .. `2017-06-30` | `90` | `14` | `14` | `5` | `25.6%` | `+0.03%` | `+0.08` |
| `2017H2` | `2017-07-03` .. `2017-12-29` | `91` | `11` | `13` | `6` | `17.3%` | `-0.36%` | `-0.40` |
| `2018H1` | `2018-01-02` .. `2018-06-29` | `95` | `13` | `20` | `10` | `13.0%` | `+0.33%` | `+0.49` |
| `2018H2` | `2018-07-02` .. `2018-12-31` | `100` | `7` | `7` | `5` | `7.3%` | `-0.53%` | `-1.49` |
| `2019H1` | `2019-01-02` .. `2019-06-28` | `91` | `17` | `19` | `13` | `27.9%` | `-3.17%` | `-2.57` |
| `2019H2` | `2019-07-01` .. `2019-12-31` | `100` | `4` | `5` | `1` | `10.6%` | `+0.66%` | `+1.90` |
| `2020H1` | `2020-01-02` .. `2020-06-30` | `104` | `11` | `14` | `10` | `7.2%` | `+0.04%` | `+0.05` |
| `2020H2` | `2020-07-01` .. `2020-12-31` | `108` | `11` | `13` | `4` | `19.6%` | `+0.69%` | `+1.04` |
| `2021H1` | `2021-01-04` .. `2021-06-30` | `105` | `15` | `16` | `8` | `22.4%` | `-0.20%` | `-0.28` |
| `2021H2` | `2021-07-01` .. `2021-12-31` | `100` | `10` | `12` | `7` | `14.5%` | `-1.63%` | `-2.17` |
| `2022H1` | `2022-01-03` .. `2022-06-30` | `96` | `11` | `14` | `9` | `12.3%` | `-0.37%` | `-0.31` |
| `2022H2` | `2022-07-01` .. `2022-12-30` | `95` | `6` | `8` | `3` | `11.0%` | `+1.46%` | `+2.11` |
| `2023H1` | `2023-01-03` .. `2023-06-30` | `89` | `2` | `3` | `1` | `5.9%` | `-0.04%` | `-0.17` |
| `2023H2` | `2023-07-03` .. `2023-12-29` | `89` | `6` | `6` | `4` | `9.8%` | `-1.10%` | `-1.67` |
| `2024H1` | `2024-01-02` .. `2024-06-28` | `91` | `6` | `7` | `4` | `7.7%` | `-0.42%` | `-0.74` |
| `2024H2` | `2024-07-01` .. `2024-12-31` | `94` | `4` | `5` | `3` | `4.1%` | `-0.10%` | `-0.37` |
| `2025H1` | `2025-01-02` .. `2025-06-30` | `93` | `10` | `13` | `7` | `10.3%` | `+0.88%` | `+0.63` |
| `2025H2` | `2025-07-01` .. `2025-12-31` | `95` | `11` | `14` | `9` | `11.6%` | `-1.00%` | `-1.17` |

---

## 6. End-of-Study Single-Change Robustness Table (Pre-Specified, Never Tuned)

| Row | Variant | Cohorts | Avg Candidates | Avg `M` | Trades | Slot Util | Hit Rate | Stop Rate | Excess CAGR | Ann. Vol | Sharpe | MaxDD |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `1` | **Headline (gsubind, 12m/6m, EG p-rank)** | `40` | `89.6` | `9.72` | `461` | `14.0%` | `44.0%` | `51.2%` | `-0.59%` | `1.45%` | `-0.400` | `-13.46%` |
| `2` | **GICS Industry (gind)** | `40` | `134.6` | `13.75` | `674` | `20.5%` | `45.4%` | `50.7%` | `-0.53%` | `2.13%` | `-0.241` | `-16.06%` |
| `3` | **GICS Industry Group (ggroup)** | `40` | `280.9` | `19.77` | `964` | `27.9%` | `44.4%` | `49.9%` | `-0.43%` | `2.63%` | `-0.152` | `-14.38%` |
| `4` | **GICS Sector (gsector)** | `40` | `624.1` | `20.00` | `1059` | `29.2%` | `44.5%` | `50.0%` | `-0.12%` | `3.39%` | `-0.020` | `-18.95%` |
| `5` | **24-Month Formation Period** | `40` | `89.7` | `9.25` | `373` | `15.2%` | `41.8%` | `35.7%` | `-0.37%` | `1.73%` | `-0.207` | `-10.97%` |
| `6` | **Quarterly Reselection (80 3-Month Cohorts)** | `80` | `90.0` | `9.45` | `660` | `14.3%` | `42.0%` | `39.7%` | `-0.62%` | `1.58%` | `-0.384` | `-16.30%` |
| `7` | **RLF (2016) Distance-Ranked Cointegration** | `40` | `89.6` | `9.72` | `461` | `14.0%` | `44.0%` | `51.2%` | `-0.59%` | `1.45%` | `-0.400` | `-13.46%` |

*Note on Row 7 vs. Row 1:* Under 8-digit GICS **Sub-industry** (`gsubind`), the number of qualifying Engle–Granger **Pairs** (`p < 0.05`, `γ > 0`, `σ > 0`) never exceeds the `N_max = 20` **Slot** cap across all `40` **Cohorts** (`max = 20` in `2010H1` and `2015H1`; `2`–`17` in the remaining `38` **Cohorts**). Consequently, ranking qualifying **Pairs** by ascending RLF Sum of Squared Deviations (`SSD`) permutes individual **Slot** indices `1 .. M_c` while admitting the exact same set of active **Pairs** into the equal-weighted `(1/20) Σ_{k=1}^{20} r_{slot,k,t}` portfolio.

![Single-Change Robustness Variants](figures/05_robustness_variants.png)

---

## 7. Data Hygiene Verification & 10 Documented Shortcuts

### Startup Hard-Fail Validation Summary (All 5 Assertions Passed)
- **Check 1 (Shape & Dense Active Histories):** `40` **Cohorts** × `100` distinct **Companies** (`PERMCO`) & `100` **Securities** (`PERMNO`); `3,778,445` panel rows across `5,283` trading days (`2005–2025`), `0` duplicate keys, `0` missing active trading days.
- **Check 2 (Bounded Eligibility Drops):** `drop_ccm = 0` on all 40 ranking dates; `drop_gics = 1` (`YHOO`, `PERMNO 83435`) in `2006H1..2017H1` and `0` thereafter; `drop_ipo ∈ [0, 6]` per ranking date.
- **Check 3 (Zero Lost Delistings & Benchmarks):** `344 / 344` CRSP `DlyDelFlg = 'Y'` delistings preserved; verified Lehman (`-60.00%`), Anheuser-Busch (`+2.07%`), SVB Financial (`-98.98%`), and Signature Bank (`-99.81%`).
- **Check 4 (Point-in-Time Historical GICS):** `0` NULL GICS codes in active windows; verified 2016 Real Estate (`SPG`, `AMT`: `40 → 60`), 2018 Communication Services (`META`, `GOOGL`, `NFLX`, `DIS`: `→ 50`), and 2023 Payments (`V`, `MA`: `45 → 40`).
- **Check 5 (Missing-Return & Halt Ceiling):** `0` active-window trading halts (`NT`); only `3` normal-day `0%`-filled stock-Cohort rows (`ABBV` `2013-01-02`, `REGN` `2015-06-09`) and `2` full-panel price-implied delisting fills (`SIVB`, `SBNY`, both outside top-100).

### Ten Explicit Assumptions & Documented Shortcuts (Spec Section 8)
1. **Top-100-by-Cap S&P 500 Fallback Universe (`≠` Official S&P 100 Index):** Uses point-in-time CRSP `dsp500list_v2` ranked by summed corporate `PERMCO` market cap because WRDS Compustat/CIQ S&P 100 tables lack historical end dates.
2. **8-Digit GICS Sub-industry (`gsubind`) Headline Pairing:** Enforces close economic peer matching (`~92` vs. `~623` candidates per **Cohort**); `gind`, `ggroup`, and `gsector` are reported in Section 6 above.
3. **Single Company (`YHOO`, `gvkey 062634`) Excluded for Overwritten Pre-2017 Compustat GICS:** Automated GICS **Eligible** screen drops `YHOO` in `2006H1..2017H1` rather than hand-patching external metadata.
4. **`0%` Normal-Day Missing-Return Fill:** Carries `tr_index` flat without future leakage (`2` unique security-dates across 20 years of active top-100 windows).
5. **NULL Delisting-Return Fallback (`abs(Y-row DlyPrc)/abs(last close) - 1`, else `0%` Merger / `-30%` Shumway):** Zero imputations fire inside the top-100 **Universe**; accurately prices `SIVB` and `SBNY` in the broader S&P 500 panel.
6. **Same-Day Close on Delisting Without Following Into Acquirer Shares:** Books CRSP's date-`D` delisting return on the `'Y'` row, deducts `5 bps` exit cost, and closes permanently.
7. **Constant Formation Leg Weights Within an Open Trade:** Daily return `pos · (w_A · ret_A - w_B · ret_B)` at fixed `w_A = 1/(1+γ)`, `w_B = γ/(1+γ)` without daily micro-rebalancing fees.
8. **Flat `5 bps` One-Way Transaction Cost & `0 bps` Short-Borrow Fee:** Institutional general-collateral mega-cap baseline (`10 bps` round-trip per **Slot**) plus GGR 1-day execution delay.
9. **Zero Financing Spread on Net-Dollar Imbalance When `γ ≠ 1`:** Any net dollar residual `±(1 - γ)/(1 + γ)` borrows or lends at `rf_t`.
10. **Single Non-Overlapping Cohort Chain:** Runs 40 self-contained 6-month **Cohorts** (`2006H1`–`2025H2`) with zero cross-**Cohort** position overlap.
