# 7-Minute Talk Script: Is Pairs Trading Dead?

**Kevin Zhang & Wissal Barday** · goes with `presentation.html` (**10 main slides · ~6m 45s total**, plus **8 appendix slides `A1–A8`**)

- **Pacing:** ~45–50 seconds per content slide (Slides 2–9), ~15 seconds each for Cover (Slide 1) and Questions (Slide 10).
- **Suggested split:**
  - **Kevin (`~3m 15s`):** Slides **01–05** (Hook, Pepsi/Coke intuition, point-in-time backtest, S&P 100 failure, why zero-sum rivals break).
  - **Wissal (`~3m 30s`):** Slides **06–10** (21-backtest sweep, single-stock hub audit & Max-5 slot cap, energy supply chain, SPY overlay & takeaways).
- **Navigation shortcut:** Press **`A`** during Q&A to jump directly to **Appendix `A1`** (WRDS Parquet data, CSV logs, Python architecture & GitHub links, code snippets, `NVCR`/`AE`/`CLNE` cap-floor audit, `AAPL/DELL` vs. `HES/VLO`, and crash drawdowns).

---

## 01. Cover — Is pairs trading dead? (~15s) · *[Kevin]*

**Say:**
Hi everyone, I'm Kevin and this is Wissal. Classic pairs trading has been around since the 1980s, so we tested it across the last 20 years of point-in-time US stock data and 21 strategy variants to answer one honest question: **is equity pairs trading dead, or does anything survive strict data auditing?**

---

## 02. Pepsi and Coke (~35s) · *[Kevin]*

**Say:**
Here is the core idea in one real trade from our backtest. Pepsi and Coke face the same beverage demand and input costs, so over a 12-month formation window their prices move together around a stable equilibrium spread.

In January 2016, that spread stretched past **minus two sigma** — Pepsi got unusually cheap relative to Coke. We bought Pepsi and shorted Coke dollar-neutral, waited for the gap to close back to **zero** in April, and exited for a market-neutral profit.

---

## 03. How we tested (~50s) · *[Kevin]*

**Say:**
Because false edges are everywhere in backtests, our main focus was building a zero-look-ahead engine on WRDS CRSP and historical Compustat GICS data.

Every company is tracked point-in-time by permanent `PERMNO` and its historical GICS code *as of that date*, keeping every merger and bankruptcy — like Lehman's minus-60% delisting day — in the returns.

Every six months, we look back 12 months, run bidirectional Engle–Granger tests (`p < 0.05`), freeze the hedge ratio and spread volatility, and trade the top 20 pairs over the next six months across 40 non-overlapping cohorts from 2006 to 2025 — paying **5 bps per leg** and waiting **one full day** before filling any signal.

---

## 04. Attempt 1: S&P 100 rivals (~45s) · *[Kevin]*

**Say:**
Our baseline paired S&P 100 stocks within the same 8-digit GICS sub-industry — about 90 candidate pairs per half-year.

It lost money steadily for 16 years, finishing at a **−0.40 Sharpe** (still **−0.28** even before fees and execution delay). Look at the asymmetry: entry at 2 sigma is equidistant from convergence at 0 and our stop at 4 sigma, yet **51% of trades hit the 4-sigma stop** while only **31% converged**. Something actively pushed these pairs apart.

---

## 05. Why zero-sum rivals break (~50s) · *[Kevin]*

**Say:**
Breaking P&L down by sub-industry shows why. Seven innovation and patent-driven groups — Semiconductors, Aerospace, Pharma, Media, Software, Hardware, and Biotech — accounted for **more than 100% of 20-year losses**.

Direct competitors play a zero-sum game: when one firm wins a patent or launches the iPhone, it steals its rival's market share permanently. Nearly **1 in 4** Tech and Pharma pairs **flipped to a negative slope** out of sample, and **84%** of those stopped out. Meanwhile, shared-factor oil and medical equipment groups actually made money — handing it over to Wissal to test whether that edge is real.

---

## 06. 21 backtests, three apparent winners (~45s) · *[Wissal]*

**Say:**
Thanks Kevin. Motivated by that split, we expanded beyond the S&P 100 to the Top-20 and Top-50 companies per sub-industry across CRSP, tested 12- vs. 24-month formation, and compared pairing rivals against pairing across a supply chain — **21 backtests in total**.

Notice that stretching to Top-50 lost money (**−0.10 Sharpe**) from fragile small caps, while three Top-20 variants stood out at the top: Hospital Equipment, Friendly Core-4, and the Energy Value Chain. Whenever you run 21 tests, though, you have to audit for flukes.

---

## 07. Auditing hubs: max 5 slots per stock (~55s) · *[Wissal]*

**Say:**
When we audited the trade logs, we found a structural trap in unconstrained p-value ranking: **one volatile stock can pair against 17 to 19 partners at once**, turning a 20-pair book into one concentrated bet.

In Friendly Core-4, removing a single stock — **NovoCure**, which took 17 slots in early 2023 — flipped total return from **+17% to −13%**. Even in Energy, uncapped ranking let two small Refining & Marketing names (`AE` and `CLNE`) cluster across up to 18–19 slots in single periods.

Rather than cherry-picking tickers after the fact, the institutional fix is an ex-ante concentration rule: **capping every stock at Max 5 slots** (at most 5 of the 20 pairs). Under the **Max-5 cap**, single-period hubs disappear, worst drawdown improves to **−10.8%**, and Energy still delivers a **+0.33 Sharpe (+25% compounded)** — remaining positive down to Max-4 (**0.27**) and Max-3 (**0.21**), and even with a $250M micro-cap floor (in Appendix A6).

---

## 08. Pairing across the energy supply chain (~50s) · *[Wissal]*

**Say:**
Why does Energy survive when rival oil E&Ps paired with each other were flat (**−0.02 Sharpe**)? Because here we pair **across** the chain — Oilfield Services, Producers, Integrated Majors, and Refiners (`gsubind_A ≠ gsubind_B`).

Refiners buy the crude that producers pump. They ride shared energy demand without fighting over the same customers, and when crude-versus-product margins stretch too far, refinery runs and rig counts pull valuations back. **Five of the six** cross-chain links profited, **24 of 40** half-years were positive across both decades, and market beta was **0.01**.

---

## 09. Added on top of SPY (Max-5 capped) (~45s) · *[Wissal]*

**Say:**
Because every pair is dollar-neutral long/short, the book is self-financing and uncorrelated with equity crashes — dropping at most **10.8%** when the S&P 500 fell **56%** in 2008.

Using our **Max-5 slot-capped** Energy book on top of `SPY` lifts 20-year Sharpe from **0.55** (`SPY` alone) to **0.59 at 1×** and **0.62 at 2.5×** (or **0.66** uncapped).

---

## 10. Questions (~15s) · *[Kevin & Wissal]*

**Say:**
So, is pairs trading dead? Pairing head-to-head rivals mostly is — and unconstrained cointegration easily disguises single-stock bets as strategy alpha. Pairing supply-chain partners under strict per-stock slot caps is what actually held up across 20 years. Our full Parquet/CSV schema and Python engine are in the Appendix and on GitHub — happy to take questions!

---

## Q&A Cheat Sheet (Backed by Appendix `A1–A8`)

- **"Tell us about `AE` and `CLNE` / the 77% in unconstrained Energy?"** *(Jump to **`A6`**)*
  - In the *uncapped* run (`0.39` Sharpe), `AE` (Adams Resources, `$127M` median cap on AMEX) and `CLNE` (Clean Energy Fuels, `$670M` median cap on NASDAQ) entered because GICS Refining & Marketing (`10102030`) averages only **14.7 US public companies**, so "Top 20" with no dollar cap floor swept to the bottom of that sub-industry. `CLNE` took 19 slots in `2013H2` (`+13.7%`) and `AE` took up to 18 slots (`+16.6%`) — together **76% of uncapped net P&L** (and 29% of gross positive stock P&L).
  - **Capping slots at Max 5 (`0.33` Sharpe)** cuts `CLNE` from `+13.7%` down to `+2.2%`. Adding an ex-ante **`$250M` market-cap floor + Max-5 cap** removes micro-cap `AE` point-in-time too and *still* finishes positive (**`+11.6%`, `0.17` Sharpe**, vs. `−0.40` baseline and `−0.17` Core-4 ex-`NVCR`). Even deleting *both* `AE` and `CLNE` with walk-forward slot refill + Max-5 stays positive (**`+7.9%`, `0.13` Sharpe**).
- **"Show us your raw data / Parquet / CSVs / Python code."** *(Press **`A`** for **`A1–A5`**)*
  - **`A1`:** All 6 WRDS `.parquet` inputs + real `panel_2005_2025.parquet` rows showing Lehman Brothers (`PERMNO 80599`) delisting at `−60%` on `2008-09-18`.
  - **`A2`:** Exported `.csv` tables + actual closed-trade rows (`HAL/HES`, `EOG/SLB`, `XOM/VLO`, `HES/VLO`).
  - **`A3–A5`:** Architecture of all 4,686 lines across `run_backtest.py` and `src/`, key code snippets for point-in-time CCM/GICS joins, bidirectional Engle–Granger, and the 5-step execution loop, with direct clickable GitHub links (`github.com/awsomekevin12/SP100_Pairs_Trading/tree/Kevin`).
