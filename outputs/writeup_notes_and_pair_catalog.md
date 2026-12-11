# Post-Backtest Diagnostic Analysis, Complete Pair Catalog & Write-Up Notes

Generated from the locked headline backtest (`outputs/tear_sheet.md` and `outputs/tables/*.csv`, `2006-01-03` – `2025-12-31`, `40` Cohorts, `461` closed trades across `183` unique traded pairs and `45` 8-digit GICS Sub-Industries).

---

## 1. Executive Summary of Your Hypotheses vs. What the Data Shows

### H1. "Even within the same 8-digit Sub-Industry, companies decouple — either because they aren't truly related or because one competitor crushes the other."
- **Verdict: Strongly supported — and this is the #1 driver of losses.**
- Across `183` distinct traded pairs, **`71` pairs were net profitable (`+39%`)** and **`112` pairs were net losers (`61%`)**.
- Losses are heavily concentrated in **innovation / IP / winner-take-all or heterogeneous-product sub-industries**:
  - **`45301020` Semiconductors (`-3.05%` port P&L, `60.0%` stop rate, Active SR `-0.77`):** GICS lumps together AI GPUs (`NVDA`), x86 CPUs (`AMD`, `INTC`), DRAM memory (`MU`), RF/custom ASICs (`AVGO`), and industrial analog chips (`TXN`, `ADI`). Even worse, when `AMD` and `INTC` compete directly, market-share shifts are *zero-sum* (`AMD ↑` causes `INTC ↓`), producing permanent divergence rather than mean reversion.
  - **`20101010` Aerospace & Defense (`-2.82%` port P&L, `63.6%` stop rate, Active SR `-1.09`):** Commercial aviation cyclicals (`BA`, `GE`, `UTX/RTX`) are paired against pure Pentagon defense primes (`LMT`, `GD`, `RTN`). Boeing's 737 MAX crisis and commercial air-travel swings decouple from F-35/submarine budgets.
  - **`35202010` Pharmaceuticals (`-2.57%` port P&L, `76` trades = `16.5%` of all trades, `55.3%` stop rate, Active SR `-0.47`):** Binary FDA trial readouts, patent cliffs, and Eli Lilly's (`LLY`) GLP-1 obesity boom (`Mounjaro`/`Zepbound`) permanently re-rate one pharma giant relative to peers (`JNJ`, `MRK`, `PFE`, `SGP`).
  - **`25401030` Movies & Entertainment (`-2.00%`), `45103020` Systems Software (`-1.64%`, e.g. `ORCL/NOW`), `45202010` Computer Hardware (`-1.60%`, e.g. `AAPL/DELL`), `35201010` Biotech (`-1.00%`, e.g. `BIIB/GILD`):** Combined with Semis, Aero/Defense, and Pharma, these 7 innovation/media sub-industries account for **`-14.68%` of portfolio P&L** (more than 125% of the entire 20-year `-11.57%` cumulative excess loss!).
- Conversely, **homogeneous commodity / shared-macro-factor sub-industries** actually *worked* out of sample:
  - **`10102010` Integrated Oil & Gas (`+1.15%` port P&L, Active SR `+1.36`; `XOM/CVX` alone earned `+0.82%` at Active SR `+1.97`)**
  - **`10102020` Oil & Gas E&P (`+1.02%` port P&L, Active SR `+0.76`)**
  - **`25504030` Home Improvement Retail (`HD/LOW`: `+0.53%` port P&L, `60.0%` convergence, only `20.0%` stop rate, Active SR `+0.52`)**
  - **`15101020` Diversified Chemicals (`DD/DOW`: `+0.51%`, Active SR `+0.94`) & `30101040` Hypermarkets (`COST/WMT`: `+0.41%`, Active SR `+0.73`)**
  - **`35101010` Health Care Equipment (`+2.51%` port P&L, `45.5%` convergence, `30.3%` stop rate, Active SR `+0.69`)**

### H2. "Why is convergence only `30.8%` while stop-loss is `51.2%`? Shouldn't symmetric barriers (`0` vs `4` from entry `2`) be 50/50 even by pure chance?"
- **Verdict: Exact right question — and it reveals two statistical biases in 12-month Engle–Granger screening.**
- Under a **driftless random walk** starting at `|z| = 2.0` with symmetric barriers at `0.0` (`-2σ` away) and `4.0` (`+2σ` away) and `17.6%` expiring at the 6-month clock (`period_end`), first-passage symmetry predicts `~41.2%` convergence vs. `~41.2%` stop-loss.
- Why do we observe **`30.8%` convergence vs. `51.2%` stop-loss** instead?
  1. **Selection / Overfitting Bias on Frozen Formation `σ`:** Selecting pairs with `p < 0.05` over 252 trading days picks pairs whose in-sample OLS residual standard deviation `σ` was unusually tight. Out-of-sample spread volatility expands sharply, making `2σ_form` and `4σ_form` much narrower in true out-of-sample units.
  2. **Adverse Selection Conditional on Entry (`|z| >= 2`):** Out of `389` selected cohort-pairs, `26` stable pairs never diverged to `|z| >= 2`. Conditioning on crossing `|z| >= 2` disproportionately selects pairs currently undergoing a **structural break / fundamental regime shift** (nonzero drift `μ != 0` away from `0`).
  3. **Confirming Evidence from Row 5 (`24-Month Formation`):** Extending formation from 12m to 24m forces pairs to stay cointegrated over 504 days (estimating a truer `σ`). In `tear_sheet.md` Section 6, **24-month formation slashes the stop-loss rate from `51.2%` down to `35.7%` and nearly halves the negative Sharpe from `-0.400` to `-0.207` (MaxDD `-10.97%`)**.
- *Why did `4.2%` (`10 / 236`) of `stop_loss` trades have a positive return (`R_trade > 0`)?*
  - Two mechanical reasons verified in the trade log: (a) **GGR 1-day execution wait**: `z_t` breaches `±4` at `close_t`, queuing an exit for `close_{t+1}`, and on `t+1` the spread snaps violently back in our favor (e.g. `INTU/PLTR` and `INTU/CRM` on `2025-02-26`, when `INTU` jumped `+12.6%` on earnings the day the stop filled!); and (b) when `γ` is far from `1` (e.g. `GILD/ABBV` `γ = 0.083`), fixed dollar weights `w_A = 1/(1+γ)` vs log-spread `ln A - γ ln B` can diverge slightly over large moves.

### H3. "Is our `|z| >= 4` stop-loss too tight (stopping out right before convergence) or too loose? And are 6-month cohorts too short?"
- **Verdict: Tracking all `236` stopped-out spreads after retirement proves most were genuinely broken — removing or tightening the stop still leaves negative Sharpe.**
- **Post-Stop-Loss Tracking (`236` stopped-out trades followed to `trade_end`):**
  - Only **`45 / 236` (`19.1%`)** ever crossed back to `z = 0` later in that 6-month cohort.
  - **`126 / 236` (`53.4%`)** diverged even further past **`|z| >= 6.0`**, and **`50 / 236` (`21.2%`)** blew past **`|z| >= 8.0`** (median end-of-cohort `|z| = 4.51`, mean `4.80`).
  - Allowing re-entry without retiring after a `|z| >= 4` stop (`retire_on_stop = False`) balloons trades to `1,054` (`67.1%` stops) and worsens cumulative P&L from **`-11.57%` to `-16.68%`** (`SR = -0.442`) — confirming retirement protects against broken spreads.
- **Counterfactual Stop-Loss & Entry Sensitivity (Diagnostic check on the 389 Headline pairs):**
  - **Tighter stop `|z| >= 2.5` or `3.0`:** Gets whipsawed by daily noise (`81.6%` and `71.0%` stop-out rates; Sharpe worsens to `-0.467` and `-0.419`).
  - **Wider stop `|z| >= 5.0` / `6.0` / No Stop (`∞`):** Convergence rises from `30.8%` to `39.4%` (`60.0%` held to `period_end`), shifting cumulative P&L to `-7.71%` (`SR = -0.151`), still unprofitable and exposing individual trades to huge tail losses.
  - **Higher entry bar `|z| >= 2.5` (stop `4.5`) or `|z| >= 3.0` (stop `5.0`):** Cuts cumulative losses to `-3.72%` (`SR = -0.131`) and `-3.66%` (`SR = -0.125`) simply by trading less often, **never turning Sharpe positive**.
- **Are 6-month cohorts too short (`period_end` force-close)?**
  - `period_end` trades (`81` trades, `17.6%` share) actually had a **`61.7%` hit rate and `+3.71%` net portfolio P&L** (mean hold `52.6` days). Shortening cohorts to **Quarterly Reselection (`3m`, Row 6)** hurt (`CAGR = -0.62%`, `MaxDD = -16.30%`) because forcing unconverged trades closed at 63 days crystallizes mid-flight drawdowns and extra fees.

### H4. "Did transaction costs (`5 bps`/leg) or the 1-day execution delay cause the negative Sharpe?"
- **Verdict: No — friction accounts for only ~20% of the loss; the underlying daily spread alpha is negative.**
- **Zero fees (`0 bps`, 1-day wait):** Cumulative P&L improves by `+2.30%` (`461 trades × 10 bps / 20 slots`), from **`-11.57%` (`SR -0.400`) to `-9.27%` (`SR -0.320`)**.
- **Zero execution lag (`same-day close_t fill`, `5 bps` fees):** Cumulative P&L moves only slightly from **`-11.57%` (`SR -0.400`) to `-10.32%` (`SR -0.357`)** (`-8.00%`, `SR -0.277` with *both* `0 bps` fees and `0-day` lag). Moreover, same-day close fills in real markets suffer bid-ask bounce (which is why GGR 2006 mandates the 1-day wait). Daily data granularity / `5 bps` institutional mega-cap costs are **not** what killed the strategy.

### H5. "Pre-2008 looked near zero/slightly positive, post-2010 decayed; calm bull markets (`2012`, `2015`, `2019`, `2021`) were awful while COVID (`2020`) was positive. Why doesn't a VIX filter make sense?"
- **Verdict: Spot-on empirical reading — and this is a flagship finding for your paper.**
- **Pre-2009 vs. Post-2010 Crowding / Secular Decay:**
  - **`2006–2008` (`2006-01-03` .. `2008-12-31`):** Excess Cum Return **`+1.10%`**, **Sharpe `+0.404`** (peaking on `2009-01-28` at **`+2.08%`, Sharpe `+0.696`**! `2006` was `+0.31% / SR +0.38`, `2007` was `+0.94% / SR +0.79`, and `2008` lost only `-0.15%` while SPY lost `-38.0%`).
  - **`2011–2025` (Post-2010):** Excess Cum Return **`-10.95%`**, **Sharpe `-0.527`** (`-12.92%` / `SR -0.531` from the `2009-01-28` peak). Consistent with Do & Faff (2010, 2012), mega-cap S&P 100 statistical arbitrage became heavily crowded by HFT/quant desks post-GFC, leaving only toxic fundamental-break signals at the daily horizon.
- **Why Crisis/Shock Years Outperformed Calm Bull Years (and Why VIX Shutoffs Backfire):**
  - **Best post-2008 years:** **`2020` COVID (`+0.72%`, `SR +0.48`)** and **`2022` Fed Rate Bear Market (`+1.09%`, `SR +0.59`, `2022H2 SR +2.11`)**.
  - **Worst years:** **`2012` (`-2.71%`, `SR -1.39`)**, **`2019` (`-2.53%`, `SR -1.37`)**, **`2021` (`-1.82%`, `SR -1.27`)**, **`2016` (`-1.54%`, `SR -1.12`)**, **`2014` (`-1.19%`, `SR -1.15`)**, **`2023` (`-1.14%`, `SR -1.16`)**, **`2015` (`-1.13%`, `SR -0.82`)** — almost all strong, low-VIX equity bull years!
  - **Economic mechanism:** Macro panics (`2007H2`, `2020`, `2022`) trigger **liquidity-driven overshoots** where fundamentally similar stocks temporarily dislocate and snap back when liquidity returns. Calm bull markets (`2012`, `2019`, `2021`, `2023`) are driven by **secular fundamental dispersion** (mobile/cloud/streaming/AI winners smoothly pulling away from legacy peers). A high-VIX shutoff turns off the strategy during its *only profitable liquidity-reversion regimes* while keeping it active during calm secular-divergence bleeds.

### H6. "Why did 2-digit GICS Sector (`gsector`) have almost zero loss (`SR = -0.020`, `CAGR = -0.12%`) while 8-digit Sub-Industry (`gsubind`) performed the worst (`SR = -0.400`, `CAGR = -0.59%`)? Are we effectively factor/PCA trading in `gsector`?"
- **Verdict: Brilliant hypothesis — we ran a decomposition of all `800` selected `gsector` cohort-pairs (`1,059` trades) and confirmed it directly!**
- *(Quick table note for your write-up: `gsector` has the best **Excess CAGR `-0.12%`** and **Sharpe `-0.020`** — near-zero 20-year drift — though its **MaxDD is `-18.95%`** vs. `gsubind`'s `-13.46%` because `gsector` fills all `20` slots every cohort [`29.2%` vs `14.0%` utilization] and runs at `2.3×` higher volatility [`3.39%` vs `1.45%`].)*
- **Decomposing `gsector`'s `1,059` trades into Cross-Sub-Industry vs. Same-Sub-Industry pairs:**
  - **Cross-Sub-Industry pairs inside the same 2-digit Sector (`83.9%` of `gsector` selections, `894` trades):** `35.8%` convergence, `49.4%` stop-loss, **`+0.03%` mean trade return, and `+1.72%` POSITIVE net portfolio P&L (after `5 bps` fees and 1-day lag!)**.
  - **Same-Sub-Industry pairs selected inside `gsector` (`16.1%` of selections, `165` trades):** `32.7%` convergence, `53.3%` stop-loss, **`-0.38%` mean trade return, and `-3.08%` net portfolio P&L**!
- **Three structural reasons why broad 2-digit Sector beats tight 8-digit Sub-Industry:**
  1. **Factor Co-Movement Without Customer Cannibalization (Your Factor/PCA Insight):** Two companies in different sub-industries of the same sector (e.g. `ANET` switches vs `AVGO` chips in Tech `+15.8%`; `LLY` pharma vs `TMO` lab tools in Health Care `+20.1%`; `CI` insurer vs `JNJ` pharma `+12.5%`) load on the **same sector/macro risk factors** (AI capex, healthcare policy, interest rates) *without* fighting zero-sum battles for the exact same customer! Direct 8-digit rivals (`AMD` vs `INTC`, `AAPL` vs `DELL`) cannibalize each other, turning idiosyncratic shocks into permanent divergence.
  2. **6.9× Deeper Candidate Pool (`624.1` vs `89.6` candidates) Enforces 4.6× Stricter Cointegration:** Because `gsector` caps selection at the top `20` out of `~624` candidates, its **median Engle–Granger *p*-value is `0.0049`** (max `0.035`), whereas `gsubind` (`avg M = 9.72` passing `p < 0.05`) accepts marginal pairs right up to `p = 0.0498` (median `0.0225`), admitting far more Type-I false cointegrations per active trade.
  3. **Less Single-Cluster Concentration:** `gsubind` heavily concentrates slots into Pharma (`76` trades) and Aero/Defense (`44` trades) because those sub-industries happen to have 8–12 mega-caps in the top 100 (`C(10,2) = 45` candidate pairs each).

### H7. "Could walk-forward dynamic threshold tuning (training entry/stop over trailing 1–2 years), directional fundamental/momentum overlays, or zero-Sharpe diversification rescue the strategy?"
- **Zero-Sharpe Diversification Math:** Adding a strategy to `SPY` (`SR_SPY = +0.546`) improves portfolio Sharpe iff `SR_strat > corr(strat, SPY) × SR_SPY`. Since `corr = -0.0178`, the hurdle is **`SR_strat > -0.010`**. Thus a truly `0.00` Sharpe market-neutral sleeve (`β = -0.0013`) *does* slightly improve a 60/40 or equity portfolio's risk-adjusted return (and `gsector` at `SR = -0.020` is within `0.01` of that break-even!), whereas `gsubind` at `SR = -0.400` (`-0.59%` excess CAGR, `+1.09%` collateralized CAGR = losing to inflation) destroys risk-adjusted return.
- **Walk-Forward Dynamic `z`-Tuning Caveat:** While strictly rolling 1–2 year parameter optimization avoids look-ahead bias, each 6-month cohort averages only `~11` closed trades (`~23`/year) — far too small a sample to estimate optimal barrier levels `(z_entry, z_stop)` reliably without fitting noise (indeed, across the entire 20-year sample *no* static `(z_entry, z_stop)` combination achieves `SR > 0` on `gsubind`). However, **longer formation windows (`24m`, Row 5)** achieve much of what dynamic tuning aims for (cutting stops from `51.2%` to `35.7%`) with zero extra free parameters.
- **Sitting on the Right Side of Decoupling (Fundamental / NLP / Momentum Filter):** In plain pairs trading, "undervalued" means `z <= -2` purely in backward-looking price levels. When a stock drops `-2σ` *because* its earnings or drug trial failed, shorting the winner and longing the loser fights **earnings/news momentum**. That directly motivates the assignment email's final discussion question: *plain price-only cointegration on S&P 100 mega-caps no longer generates positive alpha on its own; surviving decoupling requires conditioning entries on fundamental/news catalysts (NLP news filter or earnings-revision veto) so you do not step in front of genuine structural repricings.*

---

## 2. Top 10 Best & Top 10 Worst Individual Trades (With Company Names, Blurbs & Competitor Assessment)

### Top 10 Best Trades

| Cohort | Pair (`A / B`) | Company A & What It Does | Company B & What It Does | GICS Sub-Industry | Dir | Hold | Exit | `R_trade` | `PnL_port` |
|---|---|---|---|---|---|---:|---|---:|---:|
| `2025H2` | **`LLY / MRK`** | **Eli Lilly and Co.** — Pharma leader in diabetes and GLP-1 obesity drugs (Mounjaro, Zepbound) | **Merck & Co. Inc.** — Global research pharma led by immuno-oncology blockbuster Keytruda and Gardasil vaccines | `35202010` Pharmaceuticals | Long A / Short B | `38d` | `profit_exit` | `+19.10%` | `+0.892%` |
| `2009H1` | **`JPM / C`** | **JPMorgan Chase & Co.** — Largest US universal bank (commercial/consumer banking, investment banking, asset mgmt) | **Citigroup Inc.** — Global institutional/transaction bank, credit-card lender, and international consumer bank | `40201020` Other Diversified Financial Services (Universal Banks pre-reclass) | Short A / Long B | `4d` | `profit_exit` | `+18.63%` | `+0.880%` |
| `2009H1` | **`JPM / BAC`** | **JPMorgan Chase & Co.** — Largest US universal bank (commercial/consumer banking, investment banking, asset mgmt) | **Bank of America Corp.** — US universal consumer bank, corporate lender, and Merrill wealth/IB franchise | `40201020` Other Diversified Financial Services (Universal Banks pre-reclass) | Short A / Long B | `25d` | `profit_exit` | `+15.02%` | `+0.761%` |
| `2022H2` | **`MA / PYPL`** | **Mastercard Inc.** — Global open-loop credit and debit card payment network (#2 globally) | **PayPal Holdings Inc.** — Online checkout digital wallet, Braintree merchant processing, and Venmo | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | Long A / Short B | `42d` | `profit_exit` | `+13.28%` | `+0.665%` |
| `2006H2` | **`TXN / INTC`** | **Texas Instruments Inc.** — Analog and embedded-processing semiconductors for industrial/auto markets | **Intel Corp.** — x86 PC/server CPUs and integrated semiconductor foundry | `45301020` Semiconductors | Long A / Short B | `23d` | `profit_exit` | `+13.23%` | `+0.642%` |
| `2021H1` | **`ABT / ISRG`** | **Abbott Laboratories** — Diversified medical devices (FreeStyle Libre CGM), diagnostics, and nutrition | **Intuitive Surgical Inc.** — Robotic-assisted minimally invasive surgery monopoly (da Vinci surgical systems) | `35101010` Health Care Equipment | Short A / Long B | `84d` | `profit_exit` | `+11.99%` | `+0.585%` |
| `2022H1` | **`GE / MMM`** | **General Electric Co. (GE Aerospace)** — Jet engines, power turbines, and former industrial/financial conglomerate | **3M Co.** — Diversified industrial abrasives, adhesives, safety gear, and electronics films | `20105010` Industrial Conglomerates | Short A / Long B | `48d` | `profit_exit` | `+11.74%` | `+0.570%` |
| `2019H2` | **`AGN / BMY`** | **Allergan plc (fka Actavis plc)** — Specialty/generics roll-up pharma that bought original Allergan in 2015 (bought by AbbVie in 2020) | **Bristol-Myers Squibb Co.** — Biopharma focused on oncology (Opdivo, Revlimid) and cardiovascular (Eliquis) | `35202010` Pharmaceuticals | Short A / Long B | `85d` | `profit_exit` | `+10.60%` | `+0.512%` |
| `2012H1` | **`APC / APA`** | **Anadarko Petroleum Corp.** — Independent oil & gas E&P in Permian, Gulf of Mexico, and Africa (bought by OXY in 2019) | **APA Corp. (fka Apache Corp.)** — Independent oil & gas exploration and production (Permian, Egypt, North Sea) | `10102020` Oil & Gas Exploration & Production | Short A / Long B | `53d` | `profit_exit` | `+10.28%` | `+0.506%` |
| `2020H2` | **`AMGN / ABBV`** | **Amgen Inc.** — Large-cap biotechnology drugs across oncology, bone, inflammation, and cardio | **AbbVie Inc.** — Immunology and oncology biopharma (Humira, Skyrizi, Rinvoq; spun off from Abbott) | `35201010` Biotechnology | Short A / Long B | `22d` | `profit_exit` | `+10.27%` | `+0.498%` |

### Top 10 Worst Trades

| Cohort | Pair (`A / B`) | Company A & What It Does | Company B & What It Does | GICS Sub-Industry | Dir | Hold | Exit | `R_trade` | `PnL_port` |
|---|---|---|---|---|---|---:|---|---:|---:|
| `2021H2` | **`AMD / MU`** | **Advanced Micro Devices Inc. (AMD)** — x86 PC/server CPUs (EPYC, Ryzen) and data-center/gaming GPUs | **Micron Technology Inc.** — Commodity and high-bandwidth memory chips (DRAM and NAND flash) | `45301020` Semiconductors | Short A / Long B | `67d` | `stop_loss` | `-21.38%` | `-1.142%` |
| `2009H1` | **`JPM / C`** | **JPMorgan Chase & Co.** — Largest US universal bank (commercial/consumer banking, investment banking, asset mgmt) | **Citigroup Inc.** — Global institutional/transaction bank, credit-card lender, and international consumer bank | `40201020` Other Diversified Financial Services (Universal Banks pre-reclass) | Short A / Long B | `20d` | `stop_loss` | `-15.52%` | `-0.662%` |
| `2009H1` | **`SGP / LLY`** | **Schering-Plough Corp.** — Allergy, respiratory, and cholesterol pharma (Claritin, Zetia; acquired by Merck in 2009) | **Eli Lilly and Co.** — Pharma leader in diabetes and GLP-1 obesity drugs (Mounjaro, Zepbound) | `35202010` Pharmaceuticals | Short A / Long B | `19d` | `stop_loss` | `-14.12%` | `-0.735%` |
| `2012H1` | **`NWSA / DIS`** | **Twenty-First Century Fox (fka News Corp)** — Fox broadcast/cable news & sports and 20th Century Fox studios (Disney bought studios in 2019) | **The Walt Disney Co.** — Theme parks, film studios, ESPN/ABC television networks, and Disney+ streaming | `25401030` Movies & Entertainment (pre-2018 GICS) | Short A / Long B | `115d` | `stop_loss` | `-13.93%` | `-0.693%` |
| `2012H1` | **`EBAY / GOOG`** | **eBay Inc.** — Online consumer-to-consumer auction and e-commerce marketplace (owned PayPal pre-2015) | **Alphabet Inc. (Google)** — Internet search, YouTube video ads, Android, and Google Cloud | `45101010` Internet Software & Services (pre-2018 GICS) | Short A / Long B | `42d` | `stop_loss` | `-13.53%` | `-0.673%` |
| `2014H2` | **`FOXA / TWX`** | **Twenty-First Century Fox (fka News Corp)** — Fox broadcast/cable news & sports and 20th Century Fox studios (Disney bought studios in 2019) | **Time Warner Inc.** — HBO, Warner Bros. studios, and Turner cable networks (acquired by AT&T in 2018) | `25401030` Movies & Entertainment (pre-2018 GICS) | Long A / Short B | `3d` | `stop_loss` | `-13.16%` | `-0.671%` |
| `2020H1` | **`AVGO / INTC`** | **Broadcom Inc. (fka Avago)** — Custom AI ASICs, networking switches, RF chips, and enterprise infrastructure software (VMware) | **Intel Corp.** — x86 PC/server CPUs and integrated semiconductor foundry | `45301020` Semiconductors | Long A / Short B | `13d` | `stop_loss` | `-12.70%` | `-0.667%` |
| `2025H2` | **`LLY / JNJ`** | **Eli Lilly and Co.** — Pharma leader in diabetes and GLP-1 obesity drugs (Mounjaro, Zepbound) | **Johnson & Johnson** — Diversified pharmaceuticals, medtech/surgical devices, and former consumer health | `35202010` Pharmaceuticals | Long A / Short B | `13d` | `stop_loss` | `-11.94%` | `-0.615%` |
| `2025H1` | **`INTU / ADBE`** | **Intuit Inc.** — Consumer tax software (TurboTax) and small-business accounting (QuickBooks) | **Adobe Inc.** — Creative design SaaS (Photoshop, Acrobat) and digital marketing software | `45103010` Application Software | Short A / Long B | `9d` | `stop_loss` | `-11.84%` | `-0.611%` |
| `2007H2` | **`AAPL / DELL`** | **Apple Inc.** — Consumer hardware ecosystem (iPhone, Mac, iPad) and digital services | **Dell Inc.** — PCs, servers, and enterprise IT hardware (went private in 2013) | `45202010` Computer Hardware / Technology Hardware, Storage & Peripherals | Short A / Long B | `81d` | `stop_loss` | `-11.65%` | `-0.595%` |

### Economic Sanity Check on Notable Top/Worst Pairs you Flagged
- **`JPM` (JPMorgan Chase) vs. `C` (Citigroup Inc.) [`2009H1`, `40201020` Universal Banks]:** Both #2 best (`+18.63%` in 4 days, `2009-03-02` → `2009-03-06`, right at the S&P 666 GFC trough when Citi bounced violently off `$1.00`) *and* #2 worst (`-15.52%`, `2009-03-13` → `2009-04-13`, stopped out when Citi's government-dilution overhang decoupled from fortress JPM). Direct universal-bank peers, extreme GFC regime kurtosis.
- **`LLY` (Eli Lilly) vs. `MRK` (Merck & Co.) [`+19.10%`] & `LLY` vs. `JNJ` (Johnson & Johnson) [`-11.94%`] [`2025H2`, `35202010` Pharmaceuticals]:** `MRK` is dominated by oncology blockbuster Keytruda; `LLY` is dominated by GLP-1 obesity/diabetes drugs Mounjaro & Zepbound; `JNJ` is diversified pharma + surgical medtech. Same 8-digit GICS, completely different therapeutic catalysts (`LLY` dropped in Aug 2025 on oral GLP-1 trial readout, triggering stop-loss vs `JNJ`, then rebounded `+19%` vs `MRK`).
- **`ABT` (Abbott Labs) vs. `ISRG` (Intuitive Surgical) [`2021H1`, `+11.99%`, `35101010` Health Care Equipment]:** **Not direct competitors** despite sharing `35101010`. `ISRG` has a near-monopoly on da Vinci robotic surgery capital equipment; `ABT` sells glucose monitors (FreeStyle Libre), COVID diagnostic tests, cardiovascular stents, and nutrition. In early 2021 COVID testing vs elective-surgery reopening rotated back and forth, yielding a lucky convergence.
- **`AMD` vs. `MU` (Micron) [`2021H2`, `-21.38%`, `45301020` Semiconductors]:** **Not competitors.** `AMD` designs x86 server/PC CPUs & GPUs; `MU` manufactures cyclical commodity DRAM/NAND memory chips. In late 2021 `AMD` surged on datacenter EPYC share gains while memory pricing rolled over.
- **`AVGO` (Broadcom) vs. `INTC` (Intel) [`2020H1`, `-12.70%`] & `TXN` (Texas Instruments) vs. `INTC` [`2006H2`, `+13.23%`] [`45301020` Semiconductors]:** Analog chips (`TXN`) and networking/RF/custom silicon (`AVGO`) do not compete directly with Intel's x86 PC/server CPUs.
- **`EBAY` vs. `GOOG` (Alphabet) [`2012H1`, `-13.53%`, `45101010` Internet Software & Services]:** Pre-2018 GICS threw every consumer internet company into `45101010` — pairing an online auction marketplace (+ PayPal) against Google search advertising.
- **`AAPL` (Apple) vs. `DELL` [`2007H2`, `-11.65%`, `45202010` Computer Hardware]:** Classic structural break — July–Nov 2007 was literally the launch of the first iPhone (`AAPL` transforming from PC maker to smartphone juggernaut while `DELL` remained stuck in commodity Windows PCs; short `AAPL` / long `DELL` hit `|z| >= 4`).
- **`KO` (Coca-Cola) vs. `PEP` (PepsiCo) [`30201030` Soft Drinks]:** Exactly as you guessed — only passed cointegration and traded in **3 cohorts out of 40** (`3` trades total across 20 years: `1` convergence, `0` stop-losses, `2` unconverged `period_end` closes, adding just `+0.074%` / `7.4 bps` to portfolio P&L, `Active SR +0.26`) — virtually dead/arbitraged flat!

---

## 3. All 45 Traded GICS Sub-Industries (Ranked Best to Worst by Portfolio P&L)

| GICS `gsubind` | 2-Digit Sector | Sub-Industry Name | Distinct Pairs | Cohort-Slots | Closed Trades | Conv % | Stop % | Period-End % | Hit Rate | Total `PnL_port` | Active-Days SR | Full 20y SR |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `35101010` | 35 Health Care | **Health Care Equipment** | 15 | 23 | 33 | 45.5% | 30.3% | 24.2% | 69.7% | `+2.512%` | `+0.69` | `+0.28` |
| `40201020` | 40 Financials | **Other Diversified Financial Services (Universal Banks pre-reclass)** | 2 | 5 | 9 | 55.6% | 33.3% | 11.1% | 55.6% | `+1.182%` | `+0.56` | `+0.12` |
| `10102010` | 10 Energy | **Integrated Oil & Gas** | 5 | 15 | 21 | 47.6% | 33.3% | 19.0% | 57.1% | `+1.145%` | `+1.36` | `+0.36` |
| `10102020` | 10 Energy | **Oil & Gas Exploration & Production** | 7 | 13 | 15 | 33.3% | 40.0% | 20.0% | 60.0% | `+1.018%` | `+0.76` | `+0.22` |
| `25504030` | 25 Consumer Discretionary | **Home Improvement Retail** | 1 | 9 | 15 | 60.0% | 20.0% | 20.0% | 73.3% | `+0.535%` | `+0.52` | `+0.16` |
| `15101020` | 15 Materials | **Diversified Chemicals** | 1 | 5 | 5 | 40.0% | 20.0% | 40.0% | 80.0% | `+0.508%` | `+0.94` | `+0.24` |
| `40203010` | 40 Financials | **Asset Management & Custody Banks** | 3 | 4 | 3 | 33.3% | 33.3% | 33.3% | 66.7% | `+0.424%` | `+1.20` | `+0.17` |
| `30101040` | 30 Consumer Staples | **Consumer Staples Merchandise Retail / Hypermarkets** | 1 | 5 | 5 | 40.0% | 20.0% | 40.0% | 60.0% | `+0.408%` | `+0.73` | `+0.19` |
| `25102010` | 25 Consumer Discretionary | **Automobile Manufacturers** | 1 | 1 | 1 | 0.0% | 0.0% | 100.0% | 100.0% | `+0.317%` | `+2.05` | `+0.25` |
| `30101010` | 30 Consumer Staples | **Drug Retail** | 1 | 2 | 4 | 50.0% | 25.0% | 25.0% | 50.0% | `+0.247%` | `+1.29` | `+0.18` |
| `20105010` | 20 Industrials | **Industrial Conglomerates** | 4 | 12 | 16 | 43.8% | 43.8% | 12.5% | 50.0% | `+0.204%` | `+0.19` | `+0.05` |
| `35102015` | 35 Health Care | **Health Care Services** | 1 | 1 | 1 | 0.0% | 0.0% | 100.0% | 100.0% | `+0.095%` | `+0.31` | `+0.05` |
| `30203010` | 30 Consumer Staples | **Tobacco** | 1 | 4 | 4 | 25.0% | 50.0% | 25.0% | 25.0% | `+0.093%` | `+0.21` | `+0.03` |
| `10101020` | 10 Energy | **Oil & Gas Equipment & Services** | 2 | 3 | 4 | 50.0% | 50.0% | 0.0% | 50.0% | `+0.077%` | `+0.27` | `+0.04` |
| `30201030` | 30 Consumer Staples | **Soft Drinks & Non-alcoholic Beverages** | 1 | 3 | 3 | 33.3% | 0.0% | 66.7% | 66.7% | `+0.074%` | `+0.26` | `+0.06` |
| `45103010` | 45 Information Technology | **Application Software** | 4 | 8 | 12 | 33.3% | 66.7% | 0.0% | 50.0% | `+0.069%` | `+0.04` | `+0.01` |
| `30202030` | 30 Consumer Staples | **Packaged Foods & Meats** | 1 | 2 | 2 | 50.0% | 0.0% | 50.0% | 50.0% | `+0.054%` | `+5.57` | `+0.26` |
| `40203020` | 40 Financials | **Investment Banking & Brokerage** | 3 | 5 | 5 | 40.0% | 60.0% | 0.0% | 40.0% | `+0.043%` | `+0.21` | `+0.04` |
| `40301020` | 40 Financials | **Life & Health Insurance** | 1 | 2 | 3 | 33.3% | 33.3% | 33.3% | 66.7% | `+0.001%` | `+0.01` | `+0.00` |
| `20301010` | 20 Industrials | **Air Freight & Logistics** | 1 | 3 | 3 | 33.3% | 66.7% | 0.0% | 33.3% | `-0.025%` | `-0.38` | `-0.04` |
| `25301040` | 25 Consumer Discretionary | **Restaurants** | 1 | 4 | 7 | 42.9% | 42.9% | 14.3% | 57.1% | `-0.047%` | `-0.08` | `-0.02` |
| `30301010` | 30 Consumer Staples | **Household Products** | 3 | 4 | 5 | 20.0% | 40.0% | 40.0% | 40.0% | `-0.100%` | `-0.25` | `-0.06` |
| `50101020` | 50 Communication Services | **Integrated Telecommunication Services** | 1 | 1 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.102%` | `-3.75` | `-0.24` |
| `40102010` | 40 Financials | **Thrifts & Mortgage Finance** | 1 | 1 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.134%` | `-1.23` | `-0.16` |
| `20304010` | 20 Industrials | **Rail Transportation** | 1 | 1 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.167%` | `-4.44` | `-0.22` |
| `50201030` | 50 Communication Services | **Cable & Satellite** | 1 | 1 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.175%` | `-2.58` | `-0.21` |
| `35102030` | 35 Health Care | **Managed Health Care** | 2 | 6 | 5 | 20.0% | 40.0% | 40.0% | 20.0% | `-0.186%` | `-0.28` | `-0.07` |
| `25401025` | 25 Consumer Discretionary | **Cable & Satellite (pre-2018 GICS)** | 1 | 2 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.199%` | `-12.67` | `-0.30` |
| `40101010` | 40 Financials | **Diversified Banks** | 10 | 25 | 31 | 38.7% | 51.6% | 9.7% | 48.4% | `-0.264%` | `-0.23` | `-0.08` |
| `45202030` | 45 Information Technology | **Technology Hardware, Storage & Peripherals** | 2 | 2 | 2 | 0.0% | 50.0% | 50.0% | 50.0% | `-0.268%` | `-2.34` | `-0.20` |
| `60101080` | 60 Real Estate | **Specialized REITs (Telecom Tower & Data Center REITs)** | 2 | 2 | 2 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.292%` | `-1.99` | `-0.24` |
| `55101010` | 55 Utilities | **Electric Utilities** | 4 | 5 | 5 | 0.0% | 60.0% | 40.0% | 20.0% | `-0.329%` | `-1.35` | `-0.24` |
| `40202010` | 40 Financials | **Consumer Finance** | 1 | 2 | 2 | 0.0% | 50.0% | 50.0% | 50.0% | `-0.350%` | `-1.43` | `-0.15` |
| `40301040` | 40 Financials | **Property & Casualty Insurance** | 2 | 2 | 2 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.416%` | `-3.21` | `-0.31` |
| `50202010` | 50 Communication Services | **Movies & Entertainment** | 1 | 1 | 1 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.463%` | `-3.88` | `-0.27` |
| `45102020` | 45 Information Technology | **Data Processing & Outsourced Services (pre-2023 Payments)** | 9 | 15 | 17 | 23.5% | 58.8% | 17.6% | 29.4% | `-0.647%` | `-0.43` | `-0.13` |
| `45201020` | 45 Information Technology | **Communications Equipment** | 2 | 2 | 2 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.771%` | `-6.75` | `-0.54` |
| `45101010` | 45 Information Technology | **Internet Software & Services (pre-2018 GICS)** | 2 | 2 | 2 | 0.0% | 100.0% | 0.0% | 0.0% | `-0.953%` | `-1.85` | `-0.27` |
| `35201010` | 35 Health Care | **Biotechnology** | 12 | 28 | 31 | 22.6% | 54.8% | 22.6% | 38.7% | `-1.005%` | `-0.30` | `-0.11` |
| `45202010` | 45 Information Technology | **Computer Hardware / Technology Hardware, Storage & Peripherals** | 4 | 6 | 6 | 16.7% | 83.3% | 0.0% | 16.7% | `-1.603%` | `-3.32` | `-0.53` |
| `45103020` | 45 Information Technology | **Systems Software** | 4 | 7 | 7 | 14.3% | 85.7% | 0.0% | 14.3% | `-1.642%` | `-2.23` | `-0.46` |
| `25401030` | 25 Consumer Discretionary | **Movies & Entertainment (pre-2018 GICS)** | 3 | 10 | 10 | 10.0% | 70.0% | 20.0% | 30.0% | `-1.999%` | `-1.40` | `-0.31` |
| `35202010` | 35 Health Care | **Pharmaceuticals** | 32 | 69 | 76 | 23.7% | 55.3% | 19.7% | 39.5% | `-2.571%` | `-0.47` | `-0.28` |
| `20101010` | 20 Industrials | **Aerospace & Defense** | 11 | 38 | 44 | 29.5% | 63.6% | 6.8% | 34.1% | `-2.823%` | `-1.09` | `-0.45` |
| `45301020` | 45 Information Technology | **Semiconductors** | 18 | 28 | 35 | 25.7% | 60.0% | 14.3% | 37.1% | `-3.047%` | `-0.77` | `-0.28` |

---

## 4. Complete One-by-One Catalog of All 183 Traded Pairs (+ 7 Selected Untraded Pairs)

*Note on Sharpe Columns:* **`Active SR`** is the annualized Sharpe ratio (`mean/std × √252`) across all active mark-to-market trading days of that pair; **`Cohort-Slot SR`** is the annualized Sharpe across all trading days (including flat waiting/retired days) in the cohorts where that pair occupied a portfolio Slot.

### 4A. All 183 Traded Pairs (Sorted by Sub-Industry, Then Total Portfolio P&L)

| # | Tickers (`1 / 2`) | Company 1 (`PERMNO`) | Company 2 (`PERMNO`) | Sub-Industry (`gsubind`) | Cohorts | Trades | Conv | Stop | End/Del | Hit % | Mean `R_trade` | Total `PnL_port` | Active SR | Cohort-Slot SR |
|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | **`SLB / HAL`** | SLB (fka Schlumberger) (`14277`) | Halliburton Co. (`23819`) | `10101020` Oil & Gas Equipment & Services | 2 | 3 | 2 | 1 | 0 | 67% | `+2.77%` | `+0.404%` | `+1.92` | `+1.10` |
| 2 | **`SLB / NOV`** | SLB (fka Schlumberger) (`14277`) | NOV Inc. (fka National Oilwell Varco) (`84032`) | `10101020` Oil & Gas Equipment & Services | 1 | 1 | 0 | 1 | 0 | 0% | `-6.42%` | `-0.328%` | `-4.85` | `-2.31` |
| 3 | **`XOM / CVX`** | Exxon Mobil Corp. (`11850`) | Chevron Corp. (`14541`) | `10102010` Integrated Oil & Gas | 6 | 9 | 5 | 2 | 2 | 67% | `+1.83%` | `+0.822%` | `+1.97` | `+1.07` |
| 4 | **`COP / CVX`** | ConocoPhillips (`13928`) | Chevron Corp. (`14541`) | `10102010` Integrated Oil & Gas | 4 | 6 | 3 | 1 | 2 | 67% | `+1.17%` | `+0.352%` | `+1.59` | `+0.80` |
| 5 | **`XOM / OXY`** | Exxon Mobil Corp. (`11850`) | Occidental Petroleum Corp. (`34833`) | `10102010` Integrated Oil & Gas | 2 | 3 | 1 | 2 | 0 | 33% | `+0.43%` | `+0.060%` | `+0.98` | `+0.23` |
| 6 | **`XOM / COP`** | Exxon Mobil Corp. (`11850`) | ConocoPhillips (`13928`) | `10102010` Integrated Oil & Gas | 2 | 2 | 1 | 1 | 0 | 50% | `-0.11%` | `-0.014%` | `-0.30` | `-0.10` |
| 7 | **`COP / OXY`** | ConocoPhillips (`13928`) | Occidental Petroleum Corp. (`34833`) | `10102010` Integrated Oil & Gas | 1 | 1 | 0 | 1 | 0 | 0% | `-1.51%` | `-0.076%` | `-9.99` | `-1.81` |
| 8 | **`APA / APC`** | APA Corp. (fka Apache Corp.) (`39490`) | Anadarko Petroleum Corp. (`70332`) | `10102020` Oil & Gas Exploration & Production | 2 | 3 | 1 | 1 | 1 | 67% | `+2.85%` | `+0.443%` | `+1.15` | `+0.68` |
| 9 | **`XTO / DVN`** | XTO Energy Inc. (`79212`) | Devon Energy Corp. (`87137`) | `10102020` Oil & Gas Exploration & Production | 1 | 1 | 0 | 0 | 1 | 100% | `+5.24%` | `+0.261%` | `+2.11` | `+1.61` |
| 10 | **`APA / DVN`** | APA Corp. (fka Apache Corp.) (`39490`) | Devon Energy Corp. (`87137`) | `10102020` Oil & Gas Exploration & Production | 2 | 2 | 1 | 1 | 0 | 50% | `+2.28%` | `+0.219%` | `+1.79` | `+0.87` |
| 11 | **`COP / EOG`** | ConocoPhillips (`13928`) | EOG Resources Inc. (`75825`) | `10102020` Oil & Gas Exploration & Production | 4 | 4 | 1 | 1 | 2 | 75% | `+0.96%` | `+0.202%` | `+0.54` | `+0.35` |
| 12 | **`APC / EOG`** | Anadarko Petroleum Corp. (`70332`) | EOG Resources Inc. (`75825`) | `10102020` Oil & Gas Exploration & Production | 1 | 2 | 1 | 1 | 0 | 50% | `+1.53%` | `+0.149%` | `+1.31` | `+0.78` |
| 13 | **`APA / EOG`** | APA Corp. (fka Apache Corp.) (`39490`) | EOG Resources Inc. (`75825`) | `10102020` Oil & Gas Exploration & Production | 1 | 2 | 1 | 1 | 0 | 50% | `-0.02%` | `+0.000%` | `+0.00` | `+0.00` |
| 14 | **`APC / DVN`** | Anadarko Petroleum Corp. (`70332`) | Devon Energy Corp. (`87137`) | `10102020` Oil & Gas Exploration & Production | 1 | 1 | 0 | 1 | 0 | 0% | `-5.09%` | `-0.256%` | `-3.41` | `-1.59` |
| 15 | **`DD / DOW`** | E.I. du Pont de Nemours / DuPont (`11703`) | The Dow Chemical Co. (`20626`) | `15101020` Diversified Chemicals | 5 | 5 | 2 | 1 | 2 | 80% | `+2.01%` | `+0.508%` | `+0.94` | `+0.69` |
| 16 | **`GD / RTX/UTX`** | General Dynamics Corp. (`12052`) | RTX Corp. (fka United Technologies) (`17830`) | `20101010` Aerospace & Defense | 2 | 1 | 1 | 0 | 0 | 100% | `+4.20%` | `+0.214%` | `+1.32` | `+0.75` |
| 17 | **`GD / BA`** | General Dynamics Corp. (`12052`) | The Boeing Co. (`19561`) | `20101010` Aerospace & Defense | 4 | 5 | 2 | 3 | 0 | 40% | `+0.76%` | `+0.191%` | `+0.37` | `+0.26` |
| 18 | **`RTX/UTX / RTN`** | RTX Corp. (fka United Technologies) (`17830`) | Raytheon Co. (`24942`) | `20101010` Aerospace & Defense | 1 | 2 | 1 | 1 | 0 | 50% | `+0.99%` | `+0.094%` | `+0.77` | `+0.40` |
| 19 | **`GD / LMT`** | General Dynamics Corp. (`12052`) | Lockheed Martin Corp. (`21178`) | `20101010` Aerospace & Defense | 2 | 3 | 2 | 1 | 0 | 67% | `+0.19%` | `+0.032%` | `+0.18` | `+0.10` |
| 20 | **`GE / RTX/UTX`** | General Electric Co. (GE Aerospace) (`12060`) | RTX Corp. (fka United Technologies) (`17830`) | `20101010` Aerospace & Defense | 1 | 1 | 0 | 0 | 1 | 0% | `-1.55%` | `-0.074%` | `-0.82` | `-0.50` |
| 21 | **`HON / BA`** | Honeywell International Inc. (`10145`) | The Boeing Co. (`19561`) | `20101010` Aerospace & Defense | 3 | 3 | 0 | 3 | 0 | 33% | `-1.25%` | `-0.187%` | `-2.92` | `-0.96` |
| 22 | **`BA / LMT`** | The Boeing Co. (`19561`) | Lockheed Martin Corp. (`21178`) | `20101010` Aerospace & Defense | 3 | 6 | 3 | 3 | 0 | 50% | `-1.14%` | `-0.357%` | `-1.32` | `-0.60` |
| 23 | **`RTX/UTX / BA`** | RTX Corp. (fka United Technologies) (`17830`) | The Boeing Co. (`19561`) | `20101010` Aerospace & Defense | 5 | 5 | 1 | 4 | 0 | 20% | `-2.18%` | `-0.540%` | `-1.55` | `-0.70` |
| 24 | **`HON / RTX/UTX`** | Honeywell International Inc. (`10145`) | RTX Corp. (fka United Technologies) (`17830`) | `20101010` Aerospace & Defense | 6 | 6 | 0 | 4 | 2 | 17% | `-1.95%` | `-0.568%` | `-1.17` | `-0.60` |
| 25 | **`HON / LMT`** | Honeywell International Inc. (`10145`) | Lockheed Martin Corp. (`21178`) | `20101010` Aerospace & Defense | 5 | 6 | 2 | 4 | 0 | 33% | `-2.26%` | `-0.693%` | `-2.51` | `-1.20` |
| 26 | **`RTX/UTX / LMT`** | RTX Corp. (fka United Technologies) (`17830`) | Lockheed Martin Corp. (`21178`) | `20101010` Aerospace & Defense | 6 | 6 | 1 | 5 | 0 | 17% | `-3.04%` | `-0.934%` | `-4.35` | `-1.64` |
| 27 | **`GE / MMM`** | General Electric Co. (GE Aerospace) (`12060`) | 3M Co. (`22592`) | `20105010` Industrial Conglomerates | 5 | 7 | 4 | 2 | 1 | 57% | `+1.30%` | `+0.442%` | `+0.75` | `+0.44` |
| 28 | **`HON / MMM`** | Honeywell International Inc. (`10145`) | 3M Co. (`22592`) | `20105010` Industrial Conglomerates | 4 | 5 | 2 | 2 | 1 | 60% | `-0.15%` | `-0.040%` | `-0.17` | `-0.10` |
| 29 | **`GE / TYC`** | General Electric Co. (GE Aerospace) (`12060`) | Tyco International Ltd. (`45356`) | `20105010` Industrial Conglomerates | 1 | 1 | 0 | 1 | 0 | 0% | `-1.91%` | `-0.094%` | `-1.28` | `-0.82` |
| 30 | **`HON / GE`** | Honeywell International Inc. (`10145`) | General Electric Co. (GE Aerospace) (`12060`) | `20105010` Industrial Conglomerates | 2 | 3 | 1 | 2 | 0 | 33% | `-0.66%` | `-0.104%` | `-0.81` | `-0.37` |
| 31 | **`FDX / UPS`** | FedEx Corp. (`60628`) | United Parcel Service Inc. (UPS) (`87447`) | `20301010` Air Freight & Logistics | 3 | 3 | 1 | 2 | 0 | 33% | `-0.13%` | `-0.025%` | `-0.38` | `-0.14` |
| 32 | **`UNP / CSX`** | Union Pacific Corp. (`48725`) | CSX Corp. (`62148`) | `20304010` Rail Transportation | 1 | 1 | 0 | 1 | 0 | 0% | `-3.35%` | `-0.167%` | `-4.44` | `-1.38` |
| 33 | **`GM / F`** | General Motors Co. (`12369`) | Ford Motor Co. (`25785`) | `25102010` Automobile Manufacturers | 1 | 1 | 0 | 0 | 1 | 100% | `+6.39%` | `+0.317%` | `+2.05` | `+1.62` |
| 34 | **`MCD / SBUX`** | McDonald's Corp. (`43449`) | Starbucks Corp. (`77702`) | `25301040` Restaurants | 4 | 7 | 3 | 3 | 1 | 57% | `-0.12%` | `-0.047%` | `-0.08` | `-0.05` |
| 35 | **`CMCSA / DTV`** | Comcast Corp. (`89525`) | DIRECTV (`89954`) | `25401025` Cable & Satellite (pre-2018 GICS) | 2 | 1 | 0 | 1 | 0 | 0% | `-3.94%` | `-0.199%` | `-12.67` | `-1.37` |
| 36 | **`DIS / TWX`** | The Walt Disney Co. (`26403`) | Time Warner Inc. (`77418`) | `25401030` Movies & Entertainment (pre-2018 GICS) | 3 | 2 | 0 | 2 | 0 | 0% | `-3.28%` | `-0.325%` | `-3.77` | `-0.87` |
| 37 | **`DIS / FOXA/NWS/NWSA`** | The Walt Disney Co. (`26403`) | Twenty-First Century Fox (fka News Corp) (`90441`) | `25401030` Movies & Entertainment (pre-2018 GICS) | 4 | 4 | 0 | 2 | 2 | 25% | `-4.22%` | `-0.832%` | `-1.13` | `-0.71` |
| 38 | **`TWX / FOXA/NWS/NWSA`** | Time Warner Inc. (`77418`) | Twenty-First Century Fox (fka News Corp) (`90441`) | `25401030` Movies & Entertainment (pre-2018 GICS) | 3 | 4 | 1 | 3 | 0 | 50% | `-4.15%` | `-0.843%` | `-1.44` | `-0.87` |
| 39 | **`LOW / HD`** | Lowe's Companies Inc. (`61399`) | The Home Depot Inc. (`66181`) | `25504030` Home Improvement Retail | 9 | 15 | 9 | 3 | 3 | 73% | `+0.73%` | `+0.535%` | `+0.52` | `+0.34` |
| 40 | **`CVS / WAG/WBA`** | CVS Health Corp. (`17005`) | Walgreens Boots Alliance (fka Walgreen) (`19502`) | `30101010` Drug Retail | 2 | 4 | 2 | 1 | 1 | 50% | `+1.28%` | `+0.247%` | `+1.29` | `+0.81` |
| 41 | **`WMT / COST`** | Walmart Inc. (`55976`) | Costco Wholesale Corp. (`87055`) | `30101040` Consumer Staples Merchandise Retail / Hypermarkets | 5 | 5 | 2 | 1 | 2 | 60% | `+1.65%` | `+0.408%` | `+0.73` | `+0.52` |
| 42 | **`KO / PEP`** | The Coca-Cola Co. (`11308`) | PepsiCo Inc. (`13856`) | `30201030` Soft Drinks & Non-alcoholic Beverages | 3 | 3 | 1 | 0 | 2 | 67% | `+0.46%` | `+0.074%` | `+0.26` | `+0.22` |
| 43 | **`KHC / MDLZ`** | The Kraft Heinz Co. (`15408`) | Mondelez International (fka Kraft Foods) (`89006`) | `30202030` Packaged Foods & Meats | 2 | 2 | 1 | 0 | 1 | 50% | `+0.54%` | `+0.054%` | `+5.57` | `+1.15` |
| 44 | **`MO / PM`** | Altria Group Inc. (`13901`) | Philip Morris International Inc. (`92602`) | `30203010` Tobacco | 4 | 4 | 1 | 2 | 1 | 25% | `+0.40%` | `+0.093%` | `+0.21` | `+0.11` |
| 45 | **`PG / CL`** | The Procter & Gamble Co. (`18163`) | Colgate-Palmolive Co. (`18729`) | `30301010` Household Products | 1 | 2 | 1 | 0 | 1 | 50% | `+0.12%` | `+0.017%` | `+0.10` | `+0.08` |
| 46 | **`KMB / CL`** | Kimberly-Clark Corp. (`17750`) | Colgate-Palmolive Co. (`18729`) | `30301010` Household Products | 1 | 1 | 0 | 1 | 0 | 0% | `-0.80%` | `-0.040%` | `-2.32` | `-0.78` |
| 47 | **`KMB / PG`** | Kimberly-Clark Corp. (`17750`) | The Procter & Gamble Co. (`18163`) | `30301010` Household Products | 2 | 2 | 0 | 1 | 1 | 50% | `-0.75%` | `-0.077%` | `-0.36` | `-0.27` |
| 48 | **`BDX / SYK`** | Becton, Dickinson and Co. (BD) (`39642`) | Stryker Corp. (`73139`) | `35101010` Health Care Equipment | 2 | 4 | 3 | 0 | 1 | 100% | `+4.52%` | `+0.916%` | `+1.95` | `+1.46` |
| 49 | **`BDX / MDT`** | Becton, Dickinson and Co. (BD) (`39642`) | Medtronic plc (`60097`) | `35101010` Health Care Equipment | 2 | 4 | 2 | 2 | 0 | 75% | `+3.60%` | `+0.728%` | `+2.14` | `+1.01` |
| 50 | **`ABT / ISRG`** | Abbott Laboratories (`20482`) | Intuitive Surgical Inc. (`88352`) | `35101010` Health Care Equipment | 1 | 1 | 1 | 0 | 0 | 100% | `+11.99%` | `+0.585%` | `+2.33` | `+1.92` |
| 51 | **`BDX / ISRG`** | Becton, Dickinson and Co. (BD) (`39642`) | Intuitive Surgical Inc. (`88352`) | `35101010` Health Care Equipment | 1 | 2 | 2 | 0 | 0 | 100% | `+4.10%` | `+0.409%` | `+2.84` | `+2.06` |
| 52 | **`BAX / COV`** | Baxter International Inc. (`27887`) | Covidien plc (`92156`) | `35101010` Health Care Equipment | 1 | 2 | 1 | 0 | 1 | 100% | `+3.75%` | `+0.397%` | `+1.35` | `+1.05` |
| 53 | **`MDT / ISRG`** | Medtronic plc (`60097`) | Intuitive Surgical Inc. (`88352`) | `35101010` Health Care Equipment | 1 | 2 | 1 | 0 | 1 | 100% | `+2.64%` | `+0.272%` | `+1.20` | `+1.11` |
| 54 | **`DHR / ISRG`** | Danaher Corp. (`49680`) | Intuitive Surgical Inc. (`88352`) | `35101010` Health Care Equipment | 2 | 3 | 2 | 1 | 0 | 67% | `+1.57%` | `+0.221%` | `+1.14` | `+0.49` |
| 55 | **`ABT / MDT`** | Abbott Laboratories (`20482`) | Medtronic plc (`60097`) | `35101010` Health Care Equipment | 1 | 2 | 1 | 0 | 1 | 100% | `+1.77%` | `+0.177%` | `+2.26` | `+1.66` |
| 56 | **`DHR / SYK`** | Danaher Corp. (`49680`) | Stryker Corp. (`73139`) | `35101010` Health Care Equipment | 2 | 3 | 1 | 1 | 1 | 67% | `+0.02%` | `+0.003%` | `+0.02` | `+0.01` |
| 57 | **`SYK / BSX`** | Stryker Corp. (`73139`) | Boston Scientific Corp. (`77605`) | `35101010` Health Care Equipment | 1 | 1 | 0 | 0 | 1 | 0% | `-1.03%` | `-0.047%` | `-0.36` | `-0.30` |
| 58 | **`BDX / BSX`** | Becton, Dickinson and Co. (BD) (`39642`) | Boston Scientific Corp. (`77605`) | `35101010` Health Care Equipment | 1 | 1 | 0 | 1 | 0 | 0% | `-1.97%` | `-0.099%` | `-4.28` | `-1.48` |
| 59 | **`MDT / SYK`** | Medtronic plc (`60097`) | Stryker Corp. (`73139`) | `35101010` Health Care Equipment | 2 | 2 | 0 | 1 | 1 | 50% | `-1.21%` | `-0.117%` | `-1.44` | `-0.48` |
| 60 | **`SYK / ISRG`** | Stryker Corp. (`73139`) | Intuitive Surgical Inc. (`88352`) | `35101010` Health Care Equipment | 1 | 1 | 0 | 1 | 0 | 0% | `-2.88%` | `-0.144%` | `-4.46` | `-1.59` |
| 61 | **`ABT / DHR`** | Abbott Laboratories (`20482`) | Danaher Corp. (`49680`) | `35101010` Health Care Equipment | 3 | 4 | 1 | 2 | 1 | 50% | `-1.37%` | `-0.272%` | `-0.67` | `-0.44` |
| 62 | **`DHR / MDT`** | Danaher Corp. (`49680`) | Medtronic plc (`60097`) | `35101010` Health Care Equipment | 1 | 1 | 0 | 1 | 0 | 0% | `-10.13%` | `-0.517%` | `-3.82` | `-1.86` |
| 63 | **`CVS / CI`** | CVS Health Corp. (`17005`) | The Cigna Group (`64186`) | `35102015` Health Care Services | 1 | 1 | 0 | 0 | 1 | 100% | `+1.48%` | `+0.095%` | `+0.31` | `+0.29` |
| 64 | **`AET / ANTM/WLP`** | Aetna Inc. (`88845`) | Elevance Health (fka Anthem / WellPoint) (`89179`) | `35102030` Managed Health Care | 2 | 1 | 0 | 0 | 1 | 0% | `-0.54%` | `-0.014%` | `-0.05` | `-0.04` |
| 65 | **`ANTM/WLP / UNH`** | Elevance Health (fka Anthem / WellPoint) (`89179`) | UnitedHealth Group Inc. (`92655`) | `35102030` Managed Health Care | 4 | 4 | 1 | 2 | 1 | 25% | `-0.94%` | `-0.172%` | `-0.42` | `-0.28` |
| 66 | **`ABBV / AMGN`** | AbbVie Inc. (`13721`) | Amgen Inc. (`14008`) | `35201010` Biotechnology | 2 | 4 | 2 | 0 | 2 | 100% | `+6.02%` | `+1.186%` | `+2.84` | `+2.18` |
| 67 | **`CELG / AMGN`** | Celgene Corp. (`11552`) | Amgen Inc. (`14008`) | `35201010` Biotechnology | 3 | 4 | 3 | 0 | 1 | 100% | `+5.95%` | `+1.178%` | `+2.72` | `+1.79` |
| 68 | **`CELG / BIIB`** | Celgene Corp. (`11552`) | Biogen Inc. (`76841`) | `35201010` Biotechnology | 2 | 2 | 1 | 1 | 0 | 50% | `+0.69%` | `+0.062%` | `+0.29` | `+0.17` |
| 69 | **`ABBV / BIIB`** | AbbVie Inc. (`13721`) | Biogen Inc. (`76841`) | `35201010` Biotechnology | 1 | 1 | 0 | 0 | 1 | 0% | `-0.06%` | `+0.030%` | `+0.09` | `+0.07` |
| 70 | **`AMGN / VRTX`** | Amgen Inc. (`14008`) | Vertex Pharmaceuticals Inc. (`76744`) | `35201010` Biotechnology | 1 | 1 | 0 | 1 | 0 | 0% | `-0.47%` | `-0.023%` | `-14.27` | `-1.56` |
| 71 | **`ABBV / GILD`** | AbbVie Inc. (`13721`) | Gilead Sciences Inc. (`77274`) | `35201010` Biotechnology | 2 | 2 | 0 | 2 | 0 | 50% | `-0.38%` | `-0.037%` | `-0.59` | `-0.13` |
| 72 | **`AMGN / BIIB`** | Amgen Inc. (`14008`) | Biogen Inc. (`76841`) | `35201010` Biotechnology | 2 | 2 | 0 | 1 | 1 | 0% | `-2.39%` | `-0.223%` | `-0.77` | `-0.50` |
| 73 | **`ABBV / VRTX`** | AbbVie Inc. (`13721`) | Vertex Pharmaceuticals Inc. (`76744`) | `35201010` Biotechnology | 1 | 1 | 0 | 1 | 0 | 0% | `-6.82%` | `-0.349%` | `-5.47` | `-2.43` |
| 74 | **`AMGN / GILD`** | Amgen Inc. (`14008`) | Gilead Sciences Inc. (`77274`) | `35201010` Biotechnology | 6 | 6 | 1 | 3 | 2 | 33% | `-1.22%` | `-0.366%` | `-0.79` | `-0.36` |
| 75 | **`CELG / ABBV`** | Celgene Corp. (`11552`) | AbbVie Inc. (`13721`) | `35201010` Biotechnology | 1 | 1 | 0 | 1 | 0 | 0% | `-10.49%` | `-0.489%` | `-0.89` | `-0.86` |
| 76 | **`CELG / GILD`** | Celgene Corp. (`11552`) | Gilead Sciences Inc. (`77274`) | `35201010` Biotechnology | 3 | 3 | 0 | 3 | 0 | 0% | `-4.87%` | `-0.742%` | `-13.23` | `-2.28` |
| 77 | **`BIIB / GILD`** | Biogen Inc. (`76841`) | Gilead Sciences Inc. (`77274`) | `35201010` Biotechnology | 4 | 4 | 0 | 4 | 0 | 0% | `-6.10%` | `-1.230%` | `-4.24` | `-1.61` |
| 78 | **`BMY / ACT/AGN`** | Bristol-Myers Squibb Co. (`19393`) | Allergan plc (fka Actavis plc) (`78916`) | `35202010` Pharmaceuticals | 2 | 3 | 3 | 0 | 0 | 100% | `+7.10%` | `+1.044%` | `+3.20` | `+2.35` |
| 79 | **`PFE / ACT/AGN`** | Pfizer Inc. (`21936`) | Allergan plc (fka Actavis plc) (`78916`) | `35202010` Pharmaceuticals | 1 | 4 | 3 | 0 | 1 | 100% | `+2.88%` | `+0.576%` | `+3.20` | `+2.49` |
| 80 | **`ZTS / MRK`** | Zoetis Inc. (`13788`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 0 | 1 | 100% | `+6.22%` | `+0.321%` | `+1.19` | `+1.05` |
| 81 | **`ABT / SGP`** | Abbott Laboratories (`20482`) | Schering-Plough Corp. (`25013`) | `35202010` Pharmaceuticals | 1 | 1 | 1 | 0 | 0 | 100% | `+6.03%` | `+0.303%` | `+2.40` | `+1.33` |
| 82 | **`BMY / MRK`** | Bristol-Myers Squibb Co. (`19393`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | 1 | 2 | 1 | 0 | 1 | 100% | `+2.91%` | `+0.289%` | `+2.57` | `+1.75` |
| 83 | **`JNJ / SGP`** | Johnson & Johnson (`22111`) | Schering-Plough Corp. (`25013`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 0 | 1 | 100% | `+2.52%` | `+0.130%` | `+0.91` | `+0.79` |
| 84 | **`MRK / SGP`** | Merck & Co. Inc. (`22752`) | Schering-Plough Corp. (`25013`) | `35202010` Pharmaceuticals | 2 | 4 | 2 | 2 | 0 | 50% | `+0.59%` | `+0.115%` | `+0.66` | `+0.32` |
| 85 | **`LLY / AGN`** | Eli Lilly and Co. (`50876`) | Allergan Inc. (original) (`75646`) | `35202010` Pharmaceuticals | 1 | 1 | 1 | 0 | 0 | 100% | `+2.07%` | `+0.105%` | `+2.04` | `+0.90` |
| 86 | **`BMY / JNJ`** | Bristol-Myers Squibb Co. (`19393`) | Johnson & Johnson (`22111`) | `35202010` Pharmaceuticals | 3 | 3 | 1 | 2 | 0 | 33% | `+0.39%` | `+0.060%` | `+0.20` | `+0.12` |
| 87 | **`ABT / LLY`** | Abbott Laboratories (`20482`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 0 | 1 | 100% | `+0.80%` | `+0.041%` | `+0.60` | `+0.46` |
| 88 | **`MRK / LLY`** | Merck & Co. Inc. (`22752`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 4 | 6 | 2 | 4 | 0 | 33% | `+0.33%` | `+0.019%` | `+0.03` | `+0.02` |
| 89 | **`MRK / AGN`** | Merck & Co. Inc. (`22752`) | Allergan Inc. (original) (`75646`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 0 | 1 | 0% | `-1.13%` | `-0.056%` | `-2.92` | `-0.73` |
| 90 | **`ABT / AGN`** | Abbott Laboratories (`20482`) | Allergan Inc. (original) (`75646`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-1.44%` | `-0.072%` | `-3.60` | `-1.13` |
| 91 | **`PFE / LLY`** | Pfizer Inc. (`21936`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 5 | 5 | 0 | 4 | 1 | 40% | `-0.33%` | `-0.088%` | `-0.30` | `-0.13` |
| 92 | **`WYE / SGP`** | Wyeth (`15667`) | Schering-Plough Corp. (`25013`) | `35202010` Pharmaceuticals | 3 | 2 | 0 | 1 | 1 | 0% | `-1.52%` | `-0.145%` | `-0.82` | `-0.42` |
| 93 | **`BMY / PFE`** | Bristol-Myers Squibb Co. (`19393`) | Pfizer Inc. (`21936`) | `35202010` Pharmaceuticals | 5 | 7 | 2 | 4 | 1 | 43% | `-0.45%` | `-0.163%` | `-0.40` | `-0.23` |
| 94 | **`ABT / MRK`** | Abbott Laboratories (`20482`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-3.25%` | `-0.163%` | `-3.56` | `-1.62` |
| 95 | **`LLY / ACT/AGN`** | Eli Lilly and Co. (`50876`) | Allergan plc (fka Actavis plc) (`78916`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-3.45%` | `-0.175%` | `-7.33` | `-2.62` |
| 96 | **`ABT / JNJ`** | Abbott Laboratories (`20482`) | Johnson & Johnson (`22111`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-3.62%` | `-0.183%` | `-5.75` | `-2.59` |
| 97 | **`ZTS / LLY`** | Zoetis Inc. (`13788`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-4.01%` | `-0.202%` | `-4.87` | `-1.67` |
| 98 | **`ABBV / LLY`** | AbbVie Inc. (`13721`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-4.15%` | `-0.204%` | `-1.92` | `-1.04` |
| 99 | **`ZTS / BMY`** | Zoetis Inc. (`13788`) | Bristol-Myers Squibb Co. (`19393`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-4.12%` | `-0.210%` | `-11.91` | `-3.04` |
| 100 | **`JNJ / MRK`** | Johnson & Johnson (`22111`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | 5 | 6 | 1 | 3 | 2 | 50% | `-0.75%` | `-0.221%` | `-0.50` | `-0.33` |
| 101 | **`JNJ / AGN`** | Johnson & Johnson (`22111`) | Allergan Inc. (original) (`75646`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-4.44%` | `-0.223%` | `-3.72` | `-1.49` |
| 102 | **`ABBV / ACT/AGN`** | AbbVie Inc. (`13721`) | Allergan plc (fka Actavis plc) (`78916`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-4.93%` | `-0.248%` | `-5.27` | `-1.68` |
| 103 | **`PFE / MRK`** | Pfizer Inc. (`21936`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | 5 | 6 | 1 | 3 | 2 | 50% | `-0.86%` | `-0.253%` | `-0.50` | `-0.28` |
| 104 | **`BMY / SGP`** | Bristol-Myers Squibb Co. (`19393`) | Schering-Plough Corp. (`25013`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-6.52%` | `-0.328%` | `-2.79` | `-1.54` |
| 105 | **`ZTS / PFE`** | Zoetis Inc. (`13788`) | Pfizer Inc. (`21936`) | `35202010` Pharmaceuticals | 2 | 1 | 0 | 1 | 0 | 0% | `-6.53%` | `-0.333%` | `-6.96` | `-1.62` |
| 106 | **`BMY / LLY`** | Bristol-Myers Squibb Co. (`19393`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 3 | 3 | 0 | 3 | 0 | 0% | `-2.62%` | `-0.393%` | `-4.15` | `-1.37` |
| 107 | **`PFE / JNJ`** | Pfizer Inc. (`21936`) | Johnson & Johnson (`22111`) | `35202010` Pharmaceuticals | 3 | 3 | 0 | 2 | 1 | 0% | `-3.26%` | `-0.486%` | `-1.79` | `-1.13` |
| 108 | **`JNJ / LLY`** | Johnson & Johnson (`22111`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 6 | 4 | 0 | 2 | 2 | 0% | `-3.46%` | `-0.696%` | `-1.33` | `-0.68` |
| 109 | **`SGP / LLY`** | Schering-Plough Corp. (`25013`) | Eli Lilly and Co. (`50876`) | `35202010` Pharmaceuticals | 1 | 1 | 0 | 1 | 0 | 0% | `-14.12%` | `-0.735%` | `-5.43` | `-2.12` |
| 110 | **`JPM / USB`** | JPMorgan Chase & Co. (`47896`) | U.S. Bancorp (`66157`) | `40101010` Diversified Banks | 2 | 4 | 4 | 0 | 0 | 100% | `+1.83%` | `+0.364%` | `+4.84` | `+2.92` |
| 111 | **`WFC / BAC`** | Wells Fargo & Co. (`38703`) | Bank of America Corp. (`59408`) | `40101010` Diversified Banks | 2 | 3 | 2 | 1 | 0 | 67% | `+1.21%` | `+0.178%` | `+0.97` | `+0.63` |
| 112 | **`WFC / USB`** | Wells Fargo & Co. (`38703`) | U.S. Bancorp (`66157`) | `40101010` Diversified Banks | 3 | 5 | 2 | 2 | 1 | 60% | `+0.27%` | `+0.068%` | `+0.47` | `+0.28` |
| 113 | **`WB / WFC`** | Wachovia Corp. (`36469`) | Wells Fargo & Co. (`38703`) | `40101010` Diversified Banks | 1 | 1 | 0 | 1 | 0 | 100% | `+1.04%` | `+0.052%` | `+10.24` | `+1.34` |
| 114 | **`WFC / C`** | Wells Fargo & Co. (`38703`) | Citigroup Inc. (`70519`) | `40101010` Diversified Banks | 3 | 5 | 2 | 3 | 0 | 40% | `+0.10%` | `+0.017%` | `+0.08` | `+0.04` |
| 115 | **`BAC / C`** | Bank of America Corp. (`59408`) | Citigroup Inc. (`70519`) | `40101010` Diversified Banks | 1 | 1 | 0 | 1 | 0 | 0% | `-1.18%` | `-0.059%` | `-17.21` | `-1.97` |
| 116 | **`WFC / JPM`** | Wells Fargo & Co. (`38703`) | JPMorgan Chase & Co. (`47896`) | `40101010` Diversified Banks | 1 | 1 | 0 | 1 | 0 | 0% | `-2.94%` | `-0.147%` | `-3.80` | `-1.46` |
| 117 | **`USB / C`** | U.S. Bancorp (`66157`) | Citigroup Inc. (`70519`) | `40101010` Diversified Banks | 2 | 3 | 1 | 1 | 1 | 33% | `-1.22%` | `-0.187%` | `-1.02` | `-0.73` |
| 118 | **`JPM / C`** | JPMorgan Chase & Co. (`47896`) | Citigroup Inc. (`70519`) | `40101010/40201020` Diversified Banks / Other Diversified Financial Services (Universal Banks pre-reclass) | 5 | 7 | 3 | 3 | 1 | 57% | `+1.06%` | `+0.417%` | `+0.34` | `+0.18` |
| 119 | **`JPM / BAC`** | JPMorgan Chase & Co. (`47896`) | Bank of America Corp. (`59408`) | `40101010/40201020` Diversified Banks / Other Diversified Financial Services (Universal Banks pre-reclass) | 9 | 10 | 3 | 6 | 1 | 30% | `+0.37%` | `+0.214%` | `+0.14` | `+0.08` |
| 120 | **`FNM / FRE`** | Fannie Mae (Federal National Mortgage) (`51043`) | Freddie Mac (Federal Home Loan Mtg) (`75789`) | `40102010` Thrifts & Mortgage Finance | 1 | 1 | 0 | 1 | 0 | 0% | `-2.72%` | `-0.134%` | `-1.23` | `-1.03` |
| 121 | **`AXP / COF`** | American Express Co. (`59176`) | Capital One Financial Corp. (`81055`) | `40202010` Consumer Finance | 2 | 2 | 0 | 1 | 1 | 50% | `-3.52%` | `-0.350%` | `-1.43` | `-0.69` |
| 122 | **`BK / STT`** | The Bank of New York Mellon (BNY) (`49656`) | State Street Corp. (`72726`) | `40203010` Asset Management & Custody Banks | 1 | 1 | 0 | 0 | 1 | 100% | `+6.96%` | `+0.359%` | `+1.64` | `+1.05` |
| 123 | **`BK / BLK`** | The Bank of New York Mellon (BNY) (`49656`) | BlackRock Inc. (`87267`) | `40203010` Asset Management & Custody Banks | 1 | 1 | 1 | 0 | 0 | 100% | `+3.30%` | `+0.164%` | `+4.45` | `+1.76` |
| 124 | **`BLK / BX`** | BlackRock Inc. (`87267`) | Blackstone Inc. (`92108`) | `40203010` Asset Management & Custody Banks | 1 | 1 | 0 | 1 | 0 | 0% | `-2.06%` | `-0.099%` | `-1.21` | `-0.64` |
| 125 | **`MS / SCHW`** | Morgan Stanley (`69032`) | The Charles Schwab Corp. (`75186`) | `40203020` Investment Banking & Brokerage | 2 | 3 | 2 | 1 | 0 | 67% | `+1.41%` | `+0.211%` | `+2.14` | `+1.18` |
| 126 | **`MER / LEH`** | Merrill Lynch & Co. Inc. (`52919`) | Lehman Brothers Holdings Inc. (`80599`) | `40203020` Investment Banking & Brokerage | 1 | 1 | 0 | 1 | 0 | 0% | `-1.21%` | `-0.059%` | `-1.96` | `-0.60` |
| 127 | **`MS / GS`** | Morgan Stanley (`69032`) | The Goldman Sachs Group Inc. (`86868`) | `40203020` Investment Banking & Brokerage | 2 | 1 | 0 | 1 | 0 | 0% | `-2.19%` | `-0.109%` | `-1.67` | `-0.80` |
| 128 | **`MET / PRU`** | MetLife Inc. (`87842`) | Prudential Financial Inc. (`89258`) | `40301020` Life & Health Insurance | 2 | 3 | 1 | 1 | 1 | 67% | `-0.01%` | `+0.001%` | `+0.01` | `+0.00` |
| 129 | **`PGR / CB`** | The Progressive Corp. (`64390`) | Chubb Ltd. (fka ACE Ltd.) (`79057`) | `40301040` Property & Casualty Insurance | 1 | 1 | 0 | 1 | 0 | 0% | `-2.68%` | `-0.134%` | `-3.05` | `-1.38` |
| 130 | **`CB / TRV`** | Chubb Corp. (pre-2016) (`59192`) | The Travelers Companies Inc. (`59459`) | `40301040` Property & Casualty Insurance | 1 | 1 | 0 | 1 | 0 | 0% | `-5.63%` | `-0.283%` | `-3.53` | `-1.52` |
| 131 | **`FB / EBAY`** | Meta Platforms Inc. (fka Facebook) (`13407`) | eBay Inc. (`86356`) | `45101010` Internet Software & Services (pre-2018 GICS) | 1 | 1 | 0 | 1 | 0 | 0% | `-5.67%` | `-0.280%` | `-1.58` | `-1.11` |
| 132 | **`EBAY / GOOG`** | eBay Inc. (`86356`) | Alphabet Inc. (Google) (`90319`) | `45101010` Internet Software & Services (pre-2018 GICS) | 1 | 1 | 0 | 1 | 0 | 0% | `-13.53%` | `-0.673%` | `-2.28` | `-1.34` |
| 133 | **`PYPL / MA`** | PayPal Holdings Inc. (`15488`) | Mastercard Inc. (`91233`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 2 | 2 | 1 | 1 | 0 | 50% | `+4.18%` | `+0.418%` | `+1.27` | `+0.61` |
| 134 | **`FIS / V`** | Fidelity National Information Services (FIS) (`89003`) | Visa Inc. (`92611`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 1 | 0 | 1 | 0 | 0% | `-0.40%` | `-0.019%` | `-0.86` | `-0.23` |
| 135 | **`MA / V`** | Mastercard Inc. (`91233`) | Visa Inc. (`92611`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 5 | 6 | 2 | 2 | 2 | 50% | `-0.15%` | `-0.043%` | `-0.08` | `-0.05` |
| 136 | **`ADP / MA`** | Automatic Data Processing (ADP) (`44644`) | Mastercard Inc. (`91233`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 1 | 0 | 0 | 1 | 0% | `-1.26%` | `-0.061%` | `-0.91` | `-0.53` |
| 137 | **`FISV / ADP`** | Fiserv Inc. (`10696`) | Automatic Data Processing (ADP) (`44644`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 2 | 1 | 1 | 0 | 50% | `-0.97%` | `-0.103%` | `-1.31` | `-0.76` |
| 138 | **`FIS / MA`** | Fidelity National Information Services (FIS) (`89003`) | Mastercard Inc. (`91233`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 1 | 0 | 1 | 0 | 0% | `-2.17%` | `-0.109%` | `-7.47` | `-1.79` |
| 139 | **`ADP / V`** | Automatic Data Processing (ADP) (`44644`) | Visa Inc. (`92611`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 1 | 0 | 1 | 0 | 0% | `-2.21%` | `-0.110%` | `-2.59` | `-1.32` |
| 140 | **`PYPL / ADP`** | PayPal Holdings Inc. (`15488`) | Automatic Data Processing (ADP) (`44644`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 1 | 1 | 0 | 1 | 0 | 0% | `-5.60%` | `-0.280%` | `-2.03` | `-1.42` |
| 141 | **`PYPL / V`** | PayPal Holdings Inc. (`15488`) | Visa Inc. (`92611`) | `45102020` Data Processing & Outsourced Services (pre-2023 Payments) | 2 | 2 | 0 | 2 | 0 | 0% | `-3.42%` | `-0.340%` | `-2.23` | `-1.17` |
| 142 | **`PLTR / INTU`** | Palantir Technologies Inc. (`19788`) | Intuit Inc. (`78975`) | `45103010` Application Software | 1 | 1 | 0 | 1 | 0 | 100% | `+3.82%` | `+0.230%` | `+1.11` | `+0.49` |
| 143 | **`INTU / CRM`** | Intuit Inc. (`78975`) | Salesforce Inc. (`90215`) | `45103010` Application Software | 3 | 4 | 1 | 3 | 0 | 50% | `-0.20%` | `+0.003%` | `+0.01` | `+0.00` |
| 144 | **`ADBE / CRM`** | Adobe Inc. (`75510`) | Salesforce Inc. (`90215`) | `45103010` Application Software | 3 | 4 | 1 | 3 | 0 | 25% | `-0.53%` | `-0.059%` | `-0.12` | `-0.06` |
| 145 | **`ADBE / INTU`** | Adobe Inc. (`75510`) | Intuit Inc. (`78975`) | `45103010` Application Software | 1 | 3 | 2 | 1 | 0 | 67% | `-0.77%` | `-0.104%` | `-0.40` | `-0.19` |
| 146 | **`ORCL / MSFT`** | Oracle Corp. (`10104`) | Microsoft Corp. (`10107`) | `45103020` Systems Software | 1 | 1 | 0 | 1 | 0 | 0% | `-4.17%` | `-0.208%` | `-1.99` | `-1.28` |
| 147 | **`MSFT / NOW`** | Microsoft Corp. (`10107`) | ServiceNow Inc. (`13447`) | `45103020` Systems Software | 2 | 3 | 1 | 2 | 0 | 33% | `-1.65%` | `-0.250%` | `-1.09` | `-0.63` |
| 148 | **`ORCL / PANW`** | Oracle Corp. (`10104`) | Palo Alto Networks Inc. (`13511`) | `45103020` Systems Software | 1 | 1 | 0 | 1 | 0 | 0% | `-7.97%` | `-0.402%` | `-4.57` | `-1.55` |
| 149 | **`ORCL / NOW`** | Oracle Corp. (`10104`) | ServiceNow Inc. (`13447`) | `45103020` Systems Software | 2 | 2 | 0 | 2 | 0 | 0% | `-7.71%` | `-0.782%` | `-2.81` | `-1.45` |
| 150 | **`GLW / QCOM`** | Corning Inc. (`22293`) | Qualcomm Inc. (`77178`) | `45201020` Communications Equipment | 1 | 1 | 0 | 1 | 0 | 0% | `-6.79%` | `-0.345%` | `-11.28` | `-1.96` |
| 151 | **`CSCO / QCOM`** | Cisco Systems Inc. (`76076`) | Qualcomm Inc. (`77178`) | `45201020` Communications Equipment | 1 | 1 | 0 | 1 | 0 | 0% | `-8.23%` | `-0.425%` | `-6.26` | `-3.03` |
| 152 | **`IBM / AAPL`** | International Business Machines (IBM) (`12490`) | Apple Inc. (`14593`) | `45202010` Computer Hardware / Technology Hardware, Storage & Peripherals | 1 | 1 | 0 | 1 | 0 | 0% | `-3.65%` | `-0.183%` | `-2.93` | `-1.46` |
| 153 | **`IBM / HPQ`** | International Business Machines (IBM) (`12490`) | HP Inc. (fka Hewlett-Packard Co.) (`27828`) | `45202010` Computer Hardware / Technology Hardware, Storage & Peripherals | 3 | 3 | 1 | 2 | 0 | 33% | `-2.91%` | `-0.454%` | `-3.60` | `-1.07` |
| 154 | **`DELL / AAPL`** | Dell Inc. (`11081`) | Apple Inc. (`14593`) | `45202010` Computer Hardware / Technology Hardware, Storage & Peripherals | 1 | 1 | 0 | 1 | 0 | 0% | `-11.65%` | `-0.595%` | `-2.13` | `-1.71` |
| 155 | **`AAPL / HPQ`** | Apple Inc. (`14593`) | HP Inc. (fka Hewlett-Packard Co.) (`27828`) | `45202010/45202030` Computer Hardware / Technology Hardware, Storage & Peripherals / Technology Hardware, Storage & Peripherals | 2 | 2 | 0 | 2 | 0 | 0% | `-7.09%` | `-0.722%` | `-18.32` | `-2.09` |
| 156 | **`EMC / AAPL`** | EMC Corp. (`10147`) | Apple Inc. (`14593`) | `45202030` Technology Hardware, Storage & Peripherals | 1 | 1 | 0 | 0 | 1 | 100% | `+1.67%` | `+0.084%` | `+1.94` | `+1.00` |
| 157 | **`TXN / INTC`** | Texas Instruments Inc. (`15579`) | Intel Corp. (`59328`) | `45301020` Semiconductors | 3 | 3 | 1 | 1 | 1 | 67% | `+6.51%` | `+0.966%` | `+2.59` | `+1.21` |
| 158 | **`AMD / NVDA`** | Advanced Micro Devices Inc. (AMD) (`61241`) | NVIDIA Corp. (`86580`) | `45301020` Semiconductors | 1 | 2 | 1 | 0 | 1 | 100% | `+6.48%` | `+0.633%` | `+5.95` | `+3.25` |
| 159 | **`TXN / QCOM`** | Texas Instruments Inc. (`15579`) | Qualcomm Inc. (`77178`) | `45301020` Semiconductors | 2 | 3 | 1 | 1 | 1 | 67% | `+3.16%` | `+0.471%` | `+2.03` | `+1.04` |
| 160 | **`ADI / AMD`** | Analog Devices Inc. (`60871`) | Advanced Micro Devices Inc. (AMD) (`61241`) | `45301020` Semiconductors | 2 | 3 | 2 | 1 | 0 | 67% | `+2.89%` | `+0.461%` | `+0.99` | `+0.64` |
| 161 | **`TXN / AMD`** | Texas Instruments Inc. (`15579`) | Advanced Micro Devices Inc. (AMD) (`61241`) | `45301020` Semiconductors | 2 | 3 | 1 | 1 | 1 | 33% | `+0.61%` | `+0.087%` | `+0.33` | `+0.17` |
| 162 | **`MU / ADI`** | Micron Technology Inc. (`53613`) | Analog Devices Inc. (`60871`) | `45301020` Semiconductors | 1 | 2 | 1 | 1 | 0 | 50% | `+0.29%` | `+0.021%` | `+0.16` | `+0.07` |
| 163 | **`MU / INTC`** | Micron Technology Inc. (`53613`) | Intel Corp. (`59328`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-2.51%` | `-0.117%` | `-1.20` | `-0.52` |
| 164 | **`ADI / NVDA`** | Analog Devices Inc. (`60871`) | NVIDIA Corp. (`86580`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-4.09%` | `-0.197%` | `-2.08` | `-0.83` |
| 165 | **`TXN / ADI`** | Texas Instruments Inc. (`15579`) | Analog Devices Inc. (`60871`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-4.44%` | `-0.225%` | `-5.57` | `-2.25` |
| 166 | **`MU / AVGO`** | Micron Technology Inc. (`53613`) | Broadcom Inc. (fka Avago) (`93002`) | `45301020` Semiconductors | 1 | 2 | 1 | 1 | 0 | 50% | `-2.49%` | `-0.259%` | `-1.21` | `-0.69` |
| 167 | **`INTC / QCOM`** | Intel Corp. (`59328`) | Qualcomm Inc. (`77178`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-5.48%` | `-0.279%` | `-11.01` | `-2.67` |
| 168 | **`TXN / AVGO`** | Texas Instruments Inc. (`15579`) | Broadcom Inc. (fka Avago) (`93002`) | `45301020` Semiconductors | 2 | 2 | 0 | 1 | 1 | 50% | `-3.27%` | `-0.334%` | `-1.91` | `-1.11` |
| 169 | **`INTC / NVDA`** | Intel Corp. (`59328`) | NVIDIA Corp. (`86580`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-6.60%` | `-0.336%` | `-4.54` | `-2.07` |
| 170 | **`QCOM / AVGO`** | Qualcomm Inc. (`77178`) | Broadcom Inc. (fka Avago) (`93002`) | `45301020` Semiconductors | 2 | 2 | 0 | 2 | 0 | 0% | `-3.97%` | `-0.394%` | `-2.85` | `-1.12` |
| 171 | **`TXN / MU`** | Texas Instruments Inc. (`15579`) | Micron Technology Inc. (`53613`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-8.52%` | `-0.428%` | `-3.47` | `-1.47` |
| 172 | **`INTC / AVGO`** | Intel Corp. (`59328`) | Broadcom Inc. (fka Avago) (`93002`) | `45301020` Semiconductors | 2 | 2 | 0 | 2 | 0 | 0% | `-8.94%` | `-0.930%` | `-6.71` | `-2.46` |
| 173 | **`TXN / NVDA`** | Texas Instruments Inc. (`15579`) | NVIDIA Corp. (`86580`) | `45301020` Semiconductors | 3 | 4 | 1 | 3 | 0 | 25% | `-5.31%` | `-1.045%` | `-2.25` | `-1.05` |
| 174 | **`MU / AMD`** | Micron Technology Inc. (`53613`) | Advanced Micro Devices Inc. (AMD) (`61241`) | `45301020` Semiconductors | 1 | 1 | 0 | 1 | 0 | 0% | `-21.38%` | `-1.142%` | `-2.84` | `-2.06` |
| 175 | **`VZ / T`** | Verizon Communications Inc. (`65875`) | AT&T Inc. (`66093`) | `50101020` Integrated Telecommunication Services | 1 | 1 | 0 | 1 | 0 | 0% | `-2.04%` | `-0.102%` | `-3.75` | `-1.50` |
| 176 | **`CHTR / CMCSA`** | Charter Communications Inc. (`12308`) | Comcast Corp. (`89525`) | `50201030` Cable & Satellite | 1 | 1 | 0 | 1 | 0 | 0% | `-3.52%` | `-0.175%` | `-2.58` | `-1.29` |
| 177 | **`DIS / NFLX`** | The Walt Disney Co. (`26403`) | Netflix Inc. (`89393`) | `50202010` Movies & Entertainment | 1 | 1 | 0 | 1 | 0 | 0% | `-9.11%` | `-0.463%` | `-3.88` | `-1.70` |
| 178 | **`NEE / DUK`** | NextEra Energy Inc. (fka FPL Group) (`24205`) | Duke Energy Corp. (`27959`) | `55101010` Electric Utilities | 1 | 1 | 0 | 0 | 1 | 100% | `+1.81%` | `+0.092%` | `+1.22` | `+0.82` |
| 179 | **`EXC / DUK`** | Exelon Corp. (`21776`) | Duke Energy Corp. (`27959`) | `55101010` Electric Utilities | 1 | 1 | 0 | 1 | 0 | 0% | `-2.63%` | `-0.133%` | `-10.87` | `-2.39` |
| 180 | **`SO / NEE`** | The Southern Co. (`18411`) | NextEra Energy Inc. (fka FPL Group) (`24205`) | `55101010` Electric Utilities | 2 | 2 | 0 | 1 | 1 | 0% | `-1.46%` | `-0.143%` | `-1.12` | `-0.70` |
| 181 | **`SO / EXC`** | The Southern Co. (`18411`) | Exelon Corp. (`21776`) | `55101010` Electric Utilities | 1 | 1 | 0 | 1 | 0 | 0% | `-2.89%` | `-0.146%` | `-12.45` | `-2.45` |
| 182 | **`AMT / CCI`** | American Tower Corp. (`86111`) | Crown Castle Inc. (`86339`) | `60101080` Specialized REITs (Telecom Tower & Data Center REITs) | 1 | 1 | 0 | 1 | 0 | 0% | `-1.60%` | `-0.078%` | `-1.25` | `-0.69` |
| 183 | **`AMT / EQIX`** | American Tower Corp. (`86111`) | Equinix Inc. (`89617`) | `60101080` Specialized REITs (Telecom Tower & Data Center REITs) | 1 | 1 | 0 | 1 | 0 | 0% | `-4.29%` | `-0.214%` | `-2.26` | `-1.34` |

### 4B. 7 Selected Pairs That Never Crossed `|z| >= 2.0` Out-of-Sample (`0` Trades)

| # | Tickers (`1 / 2`) | Company 1 (`PERMNO`) | Company 2 (`PERMNO`) | Sub-Industry (`gsubind`) | Cohorts Selected |
|---:|---|---|---|---|---|
| 1 | **`APA / XTO`** | APA Corp. (fka Apache Corp.) (`39490`) | XTO Energy Inc. (`79212`) | `10102020` Oil & Gas Exploration & Production | `2009H2` |
| 2 | **`ABT / COV`** | Abbott Laboratories (`20482`) | Covidien plc (`92156`) | `35101010` Health Care Equipment | `2015H1` |
| 3 | **`ABBV / MRK`** | AbbVie Inc. (`13721`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | `2015H1` |
| 4 | **`WYE / MRK`** | Wyeth (`15667`) | Merck & Co. Inc. (`22752`) | `35202010` Pharmaceuticals | `2007H2` |
| 5 | **`BAC / USB`** | Bank of America Corp. (`59408`) | U.S. Bancorp (`66157`) | `40101010` Diversified Banks | `2017H1` |
| 6 | **`KKR / BX`** | KKR & Co. Inc. (`11990`) | Blackstone Inc. (`92108`) | `40203010` Asset Management & Custody Banks | `2025H1` |
| 7 | **`NOW / PANW`** | ServiceNow Inc. (`13447`) | Palo Alto Networks Inc. (`13511`) | `45103020` Systems Software | `2024H2` |

---

## 5. Complete Glossary of All 149 Selected Companies (Tickers, PERMNOs & Business Blurbs)

| PERMNO | Ticker(s) in Sample | Company Name | What the Company Does |
|---:|---|---|---|
| `10104` | **`ORCL`** | **Oracle Corp.** | Enterprise database software and cloud infrastructure |
| `10107` | **`MSFT`** | **Microsoft Corp.** | Enterprise/consumer OS, Office software, and Azure cloud |
| `10145` | **`HON`** | **Honeywell International Inc.** | Aerospace avionics, building controls, and industrial automation |
| `10147` | **`EMC`** | **EMC Corp.** | Enterprise data storage hardware/software (acquired by Dell in 2016) |
| `10696` | **`FISV`** | **Fiserv Inc.** | Core banking ledger software and merchant payment processing |
| `11081` | **`DELL`** | **Dell Inc.** | PCs, servers, and enterprise IT hardware (went private in 2013) |
| `11308` | **`KO`** | **The Coca-Cola Co.** | Global non-alcoholic beverage concentrates and syrups |
| `11552` | **`CELG`** | **Celgene Corp.** | Oncology/immunology biotech, maker of Revlimid (acquired by BMY in 2019) |
| `11703` | **`DD`** | **E.I. du Pont de Nemours / DuPont** | Specialty chemicals, polymers, and agricultural science |
| `11850` | **`XOM`** | **Exxon Mobil Corp.** | Integrated oil & gas supermajor (upstream, refining, chemicals) |
| `11990` | **`KKR`** | **KKR & Co. Inc.** | Global private equity, credit, and alternative asset manager |
| `12052` | **`GD`** | **General Dynamics Corp.** | Defense prime contractor (nuclear submarines, land combat, Gulfstream jets) |
| `12060` | **`GE`** | **General Electric Co. (GE Aerospace)** | Jet engines, power turbines, and former industrial/financial conglomerate |
| `12308` | **`CHTR`** | **Charter Communications Inc.** | US broadband cable and video operator (Spectrum) |
| `12369` | **`GM`** | **General Motors Co.** | Mass-market North American/global automaker (trucks, SUVs, EVs) |
| `12490` | **`IBM`** | **International Business Machines (IBM)** | Mainframes, enterprise IT consulting, and hybrid cloud software |
| `13407` | **`FB`** | **Meta Platforms Inc. (fka Facebook)** | Social media networks (Facebook, Instagram, WhatsApp) and digital ads |
| `13447` | **`NOW`** | **ServiceNow Inc.** | Cloud enterprise IT service and workflow automation SaaS |
| `13511` | **`PANW`** | **Palo Alto Networks Inc.** | Enterprise network firewalls and cloud cybersecurity |
| `13721` | **`ABBV`** | **AbbVie Inc.** | Immunology and oncology biopharma (Humira, Skyrizi, Rinvoq; spun off from Abbott) |
| `13788` | **`ZTS`** | **Zoetis Inc.** | Livestock and companion-animal vaccines and medicines (spun off from Pfizer) |
| `13856` | **`PEP`** | **PepsiCo Inc.** | Global beverages (Pepsi, Gatorade) and salty snacks (Frito-Lay) |
| `13901` | **`MO`** | **Altria Group Inc.** | US domestic cigarettes (Marlboro) and smokeless tobacco |
| `13928` | **`COP`** | **ConocoPhillips** | Major oil & gas producer (integrated until 2012 Phillips 66 spin-off, then pure E&P) |
| `14008` | **`AMGN`** | **Amgen Inc.** | Large-cap biotechnology drugs across oncology, bone, inflammation, and cardio |
| `14277` | **`SLB`** | **SLB (fka Schlumberger)** | Global offshore/international oilfield services, drilling, and reservoir tech |
| `14541` | **`CVX`** | **Chevron Corp.** | Integrated oil & gas supermajor (upstream production and refining) |
| `14593` | **`AAPL`** | **Apple Inc.** | Consumer hardware ecosystem (iPhone, Mac, iPad) and digital services |
| `15408` | **`KHC`** | **The Kraft Heinz Co.** | Packaged shelf-stable foods and condiments |
| `15488` | **`PYPL`** | **PayPal Holdings Inc.** | Online checkout digital wallet, Braintree merchant processing, and Venmo |
| `15579` | **`TXN`** | **Texas Instruments Inc.** | Analog and embedded-processing semiconductors for industrial/auto markets |
| `15667` | **`WYE`** | **Wyeth** | Pharmaceuticals and vaccines maker (Advil, Prevnar; acquired by Pfizer in 2009) |
| `17005` | **`CVS`** | **CVS Health Corp.** | Retail pharmacy chain, Caremark PBM, and Aetna health insurance |
| `17750` | **`KMB`** | **Kimberly-Clark Corp.** | Paper-based personal care products (Huggies diapers, Kleenex, Scott) |
| `17830` | **`RTX, UTX`** | **RTX Corp. (fka United Technologies)** | Pratt & Whitney jet engines, Collins Aerospace, and Raytheon missiles |
| `18163` | **`PG`** | **The Procter & Gamble Co.** | Global household and personal care consumer staples (Tide, Gillette, Pampers) |
| `18411` | **`SO`** | **The Southern Co.** | Regulated electric and gas utility serving the US Southeast |
| `18729` | **`CL`** | **Colgate-Palmolive Co.** | Oral care (Colgate), personal/home care, and Hill's pet nutrition |
| `19393` | **`BMY`** | **Bristol-Myers Squibb Co.** | Biopharma focused on oncology (Opdivo, Revlimid) and cardiovascular (Eliquis) |
| `19502` | **`WAG, WBA`** | **Walgreens Boots Alliance (fka Walgreen)** | US and UK retail drugstore chains |
| `19561` | **`BA`** | **The Boeing Co.** | Commercial jetliners, military aircraft, and space/defense systems |
| `19788` | **`PLTR`** | **Palantir Technologies Inc.** | Government intelligence and commercial AI/data-analytics software platforms |
| `20482` | **`ABT`** | **Abbott Laboratories** | Diversified medical devices (FreeStyle Libre CGM), diagnostics, and nutrition |
| `20626` | **`DOW`** | **The Dow Chemical Co.** | Commodity plastics, industrial chemicals, and agricultural inputs (pre-DowDuPont) |
| `21178` | **`LMT`** | **Lockheed Martin Corp.** | Defense prime contractor (F-35 fighter jets, missiles, space systems) |
| `21776` | **`EXC`** | **Exelon Corp.** | Regulated electric transmission/distribution utility (and former nuclear fleet operator) |
| `21936` | **`PFE`** | **Pfizer Inc.** | Global pharmaceuticals and vaccines (Lipitor, Eliquis, COVID-19 products) |
| `22111` | **`JNJ`** | **Johnson & Johnson** | Diversified pharmaceuticals, medtech/surgical devices, and former consumer health |
| `22293` | **`GLW`** | **Corning Inc.** | Specialty glass for fiber-optic telecom cables, LCD displays, and Gorilla Glass |
| `22592` | **`MMM`** | **3M Co.** | Diversified industrial abrasives, adhesives, safety gear, and electronics films |
| `22752` | **`MRK`** | **Merck & Co. Inc.** | Global research pharma led by immuno-oncology blockbuster Keytruda and Gardasil vaccines |
| `23819` | **`HAL`** | **Halliburton Co.** | North American hydraulic fracturing, pressure pumping, and oilfield services |
| `24205` | **`NEE`** | **NextEra Energy Inc. (fka FPL Group)** | Florida regulated electric utility (FPL) plus largest US wind/solar developer |
| `24942` | **`RTN`** | **Raytheon Co.** | Defense electronics, radar, and Patriot missile systems (merged into RTX in 2020) |
| `25013` | **`SGP`** | **Schering-Plough Corp.** | Allergy, respiratory, and cholesterol pharma (Claritin, Zetia; acquired by Merck in 2009) |
| `25785` | **`F`** | **Ford Motor Co.** | Mass-market automaker led by F-Series pickup trucks and commercial vans |
| `26403` | **`DIS`** | **The Walt Disney Co.** | Theme parks, film studios, ESPN/ABC television networks, and Disney+ streaming |
| `27828` | **`HPQ`** | **HP Inc. (fka Hewlett-Packard Co.)** | PCs, printers/ink supplies, and pre-2015 enterprise servers/services |
| `27887` | **`BAX`** | **Baxter International Inc.** | Hospital IV solutions, infusion pumps, renal dialysis, and clinical care gear |
| `27959` | **`DUK`** | **Duke Energy Corp.** | Regulated electric and gas utility in the Carolinas, Midwest, and Florida |
| `34833` | **`OXY`** | **Occidental Petroleum Corp.** | Permian Basin / international oil & gas producer and chemical manufacturer |
| `36469` | **`WB`** | **Wachovia Corp.** | Major US commercial/retail bank felled by Golden West mortgages (bought by WFC late 2008) |
| `38703` | **`WFC`** | **Wells Fargo & Co.** | US retail, commercial, and mortgage banking giant |
| `39490` | **`APA`** | **APA Corp. (fka Apache Corp.)** | Independent oil & gas exploration and production (Permian, Egypt, North Sea) |
| `39642` | **`BDX`** | **Becton, Dickinson and Co. (BD)** | Medical consumables (syringes, catheters, needles) and lab diagnostic instruments |
| `43449` | **`MCD`** | **McDonald's Corp.** | Global franchised quick-service burger restaurant chain |
| `44644` | **`ADP`** | **Automatic Data Processing (ADP)** | Outsourced corporate payroll processing and HR management software |
| `45356` | **`TYC`** | **Tyco International Ltd.** | Fire protection, security systems, and industrial valves conglomerate |
| `47896` | **`JPM`** | **JPMorgan Chase & Co.** | Largest US universal bank (commercial/consumer banking, investment banking, asset mgmt) |
| `48725` | **`UNP`** | **Union Pacific Corp.** | Class I freight railroad network across the western two-thirds of the US |
| `49656` | **`BK`** | **The Bank of New York Mellon (BNY)** | Global institutional asset custody, clearing, and securities servicing bank |
| `49680` | **`DHR`** | **Danaher Corp.** | Life-sciences bioprocessing tools, diagnostics, and former industrial instrumentation |
| `50876` | **`LLY`** | **Eli Lilly and Co.** | Pharma leader in diabetes and GLP-1 obesity drugs (Mounjaro, Zepbound) |
| `51043` | **`FNM`** | **Fannie Mae (Federal National Mortgage)** | Government-sponsored enterprise securitizing US residential mortgages (2008 conservatorship) |
| `52919` | **`MER`** | **Merrill Lynch & Co. Inc.** | Global investment bank and wealth brokerage (acquired by Bank of America Jan 2009) |
| `53613` | **`MU`** | **Micron Technology Inc.** | Commodity and high-bandwidth memory chips (DRAM and NAND flash) |
| `55976` | **`WMT`** | **Walmart Inc.** | Largest global discount supercenter and grocery retailer |
| `59176` | **`AXP`** | **American Express Co.** | Closed-loop charge/credit card network and affluent consumer/corporate lender |
| `59192` | **`CB`** | **Chubb Corp. (pre-2016)** | Commercial and high-net-worth property & casualty insurer (merged with ACE in 2016) |
| `59328` | **`INTC`** | **Intel Corp.** | x86 PC/server CPUs and integrated semiconductor foundry |
| `59408` | **`BAC`** | **Bank of America Corp.** | US universal consumer bank, corporate lender, and Merrill wealth/IB franchise |
| `59459` | **`TRV`** | **The Travelers Companies Inc.** | Commercial, specialty, and personal property & casualty insurer |
| `60097` | **`MDT`** | **Medtronic plc** | Implantable medical devices (pacemakers, spinal, surgical, insulin pumps) |
| `60628` | **`FDX`** | **FedEx Corp.** | Global express air cargo and ground parcel delivery network |
| `60871` | **`ADI`** | **Analog Devices Inc.** | High-performance analog, mixed-signal, and DSP chips |
| `61241` | **`AMD`** | **Advanced Micro Devices Inc. (AMD)** | x86 PC/server CPUs (EPYC, Ryzen) and data-center/gaming GPUs |
| `61399` | **`LOW`** | **Lowe's Companies Inc.** | Big-box home improvement and hardware retail chain (#2 behind Home Depot) |
| `62148` | **`CSX`** | **CSX Corp.** | Class I freight railroad network serving the eastern US |
| `64186` | **`CI`** | **The Cigna Group** | Employer commercial health insurer and Express Scripts pharmacy benefit manager |
| `64390` | **`PGR`** | **The Progressive Corp.** | Direct-to-consumer and agency personal/commercial auto insurer |
| `65875` | **`VZ`** | **Verizon Communications Inc.** | US wireless carrier and FiOS fiber broadband telecom |
| `66093` | **`T`** | **AT&T Inc.** | US wireless carrier and wireline/fiber broadband telecom |
| `66157` | **`USB`** | **U.S. Bancorp** | Super-regional US commercial bank and payments processor |
| `66181` | **`HD`** | **The Home Depot Inc.** | Largest US home improvement and contractor building-supply retailer |
| `69032` | **`MS`** | **Morgan Stanley** | Global investment bank, institutional trading house, and wealth manager |
| `70332` | **`APC`** | **Anadarko Petroleum Corp.** | Independent oil & gas E&P in Permian, Gulf of Mexico, and Africa (bought by OXY in 2019) |
| `70519` | **`C`** | **Citigroup Inc.** | Global institutional/transaction bank, credit-card lender, and international consumer bank |
| `72726` | **`STT`** | **State Street Corp.** | Institutional custody bank and SPDR ETF asset manager |
| `73139` | **`SYK`** | **Stryker Corp.** | Orthopedic joint implants, surgical equipment, and neurotechnology devices |
| `75186` | **`SCHW`** | **The Charles Schwab Corp.** | Retail discount brokerage, RIA custodian, and sweep-deposit bank |
| `75510` | **`ADBE`** | **Adobe Inc.** | Creative design SaaS (Photoshop, Acrobat) and digital marketing software |
| `75646` | **`AGN`** | **Allergan Inc. (original)** | Eye-care and medical aesthetics pharma, maker of Botox (acquired by Actavis in Mar 2015) |
| `75789` | **`FRE`** | **Freddie Mac (Federal Home Loan Mtg)** | Government-sponsored enterprise guaranteeing US mortgages (2008 conservatorship) |
| `75825` | **`EOG`** | **EOG Resources Inc.** | Low-cost US shale oil and gas exploration & production leader |
| `76076` | **`CSCO`** | **Cisco Systems Inc.** | Enterprise Ethernet switches, routers, and networking/security software |
| `76744` | **`VRTX`** | **Vertex Pharmaceuticals Inc.** | Biotech holding near-monopoly in cystic fibrosis therapies |
| `76841` | **`BIIB`** | **Biogen Inc.** | Neurology biotech focused on multiple sclerosis and Alzheimer's drugs |
| `77178` | **`QCOM`** | **Qualcomm Inc.** |  cellular baseband modems, Snapdragon mobile processors, and wireless IP licensing |
| `77274` | **`GILD`** | **Gilead Sciences Inc.** | Antiviral biotech dominating HIV and Hepatitis C treatments |
| `77418` | **`TWX`** | **Time Warner Inc.** | HBO, Warner Bros. studios, and Turner cable networks (acquired by AT&T in 2018) |
| `77605` | **`BSX`** | **Boston Scientific Corp.** | Minimally invasive cardiovascular stents, electrophysiology, and endoscopy devices |
| `77702` | **`SBUX`** | **Starbucks Corp.** | Global specialty coffeehouse chain |
| `78916` | **`ACT, AGN`** | **Allergan plc (fka Actavis plc)** | Specialty/generics roll-up pharma that bought original Allergan in 2015 (bought by AbbVie in 2020) |
| `78975` | **`INTU`** | **Intuit Inc.** | Consumer tax software (TurboTax) and small-business accounting (QuickBooks) |
| `79057` | **`CB`** | **Chubb Ltd. (fka ACE Ltd.)** | Global commercial and personal property & casualty insurer |
| `79212` | **`XTO`** | **XTO Energy Inc.** | US unconventional natural gas producer (acquired by ExxonMobil in June 2010) |
| `80599` | **`LEH`** | **Lehman Brothers Holdings Inc.** | Bulge-bracket investment bank and fixed-income house (filed Chapter 11 Sept 2008) |
| `81055` | **`COF`** | **Capital One Financial Corp.** | Consumer credit-card issuer, auto lender, and digital bank |
| `84032` | **`NOV`** | **NOV Inc. (fka National Oilwell Varco)** | Manufacturer of oil/gas drilling rig equipment and downhole tools |
| `86111` | **`AMT`** | **American Tower Corp.** | Global wireless communications cell-tower REIT |
| `86339` | **`CCI`** | **Crown Castle Inc.** | US wireless cell-tower, small-cell, and fiber infrastructure REIT |
| `86356` | **`EBAY`** | **eBay Inc.** | Online consumer-to-consumer auction and e-commerce marketplace (owned PayPal pre-2015) |
| `86580` | **`NVDA`** | **NVIDIA Corp.** | GPUs and AI accelerated computing hardware/CUDA software platform |
| `86868` | **`GS`** | **The Goldman Sachs Group Inc.** | Premier global investment banking, trading, and institutional advisory firm |
| `87055` | **`COST`** | **Costco Wholesale Corp.** | Membership-only warehouse club retailer |
| `87137` | **`DVN`** | **Devon Energy Corp.** | US onshore shale oil and natural gas exploration & production |
| `87267` | **`BLK`** | **BlackRock Inc.** | World's largest asset manager (iShares ETFs, institutional index/active funds, Aladdin) |
| `87447` | **`UPS`** | **United Parcel Service Inc. (UPS)** | Global integrated parcel delivery and supply-chain logistics network |
| `87842` | **`MET`** | **MetLife Inc.** | Group employee benefits, life insurance, and annuities carrier |
| `88352` | **`ISRG`** | **Intuitive Surgical Inc.** | Robotic-assisted minimally invasive surgery monopoly (da Vinci surgical systems) |
| `88845` | **`AET`** | **Aetna Inc.** | US managed healthcare and commercial medical insurer (acquired by CVS late 2018) |
| `89003` | **`FIS`** | **Fidelity National Information Services (FIS)** | Core banking software and capital-markets processing technology |
| `89006` | **`MDLZ`** | **Mondelez International (fka Kraft Foods)** | Global biscuits, chocolate, and snacks maker (Oreo, Cadbury) |
| `89179` | **`ANTM, WLP`** | **Elevance Health (fka Anthem / WellPoint)** | Largest for-profit Blue Cross Blue Shield health insurance operator |
| `89258` | **`PRU`** | **Prudential Financial Inc.** | US/Japanese life insurance, retirement annuities, and PGIM asset management |
| `89393` | **`NFLX`** | **Netflix Inc.** | Global subscription video-on-demand streaming platform |
| `89525` | **`CMCSA`** | **Comcast Corp.** | Xfinity US cable broadband, NBCUniversal media/parks, and Sky |
| `89617` | **`EQIX`** | **Equinix Inc.** | Global carrier-neutral colocation data-center REIT |
| `89954` | **`DTV`** | **DIRECTV** | Satellite pay-TV broadcaster across the US and Latin America (bought by AT&T in 2015) |
| `90215` | **`CRM`** | **Salesforce Inc.** | Cloud customer-relationship-management (CRM) enterprise SaaS |
| `90319` | **`GOOG`** | **Alphabet Inc. (Google)** | Internet search, YouTube video ads, Android, and Google Cloud |
| `90441` | **`FOXA, NWS, NWSA`** | **Twenty-First Century Fox (fka News Corp)** | Fox broadcast/cable news & sports and 20th Century Fox studios (Disney bought studios in 2019) |
| `91233` | **`MA`** | **Mastercard Inc.** | Global open-loop credit and debit card payment network (#2 globally) |
| `92108` | **`BX`** | **Blackstone Inc.** | World's largest alternative asset manager (real estate, private equity, private credit) |
| `92156` | **`COV`** | **Covidien plc** | Surgical staplers, energy devices, and respiratory gear (acquired by Medtronic in Jan 2015) |
| `92602` | **`PM`** | **Philip Morris International Inc.** | International cigarettes (Marlboro ex-US) and smoke-free IQOS/Zyn products |
| `92611` | **`V`** | **Visa Inc.** | World's largest open-loop electronic credit and debit payment network |
| `92655` | **`UNH`** | **UnitedHealth Group Inc.** | Largest US managed health insurer (UnitedHealthcare) and care/PBM platform (Optum) |
| `93002` | **`AVGO`** | **Broadcom Inc. (fka Avago)** | Custom AI ASICs, networking switches, RF chips, and enterprise infrastructure software (VMware) |
