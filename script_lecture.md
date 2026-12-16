# Speaker Script: Is Pairs Trading Dead? (~6.5 Minutes)

**Kevin Zhang & Wissal Barday** · Aligned slide-by-slide with `presentation.html`, `HFS_Final_Presentation_updated.html` / `.pdf`, and `HFS_Final.pptx` (Slides `01 / 16` – `16 / 16`, plus Appendix `A1` – `A6`)

- **Timing & Split:** **Kevin** — Slides 1–7 (~2m 50s, ~395 words) · **Wissal** — Slides 8–16 (~3m 35s, ~485 words) → **~6m 25s total** (~880 spoken words).
- **Delivery tip:** Hit the core numbers, gesture to the chart, and keep moving. Press **`A`** during Q&A to jump to Appendix `A1`.

---

## Part 1 · Kevin (Slides 01 – 07 · ~2m 50s)

### 01 / 16 — Cover: *Is pairs trading dead?* (12s)
Hi everyone, I'm Kevin and this is Wissal. Pairs trading has been around since the 1980s. We tested it across 20 years of US stocks, from 2006 to 2025, to ask: **does it still work, or is it dead?**

### 02 / 16 — Overview: *What we did and what we found* (35s)
The idea is simple: when two similar stocks diverge, buy the cheap one, short the expensive one, and wait for the gap to close.

Because similar firms share **market, sector, size, and value-growth exposures**, going long-short offsets systematic risk and isolates **idiosyncratic risk**—our capped oil and gas pairs had a **0.01 market beta**, gaining **2.6% in 2008** when SPY lost **38%**.

On the chart, pairing direct S&P 100 rivals **lost 11% (Sharpe −0.40)**, whereas pairing oil and gas firms along the supply chain **made 25% (Sharpe 0.33, exploratory)**. Why did changing the economic relationship make such a difference?

### 03 / 16 — Data: *Building our historical stock universe* (25s)
First, we built a survivorship-free WRDS dataset, reconstructing the 100 largest S&P 500 stocks on each selection date. We track 3.97 million daily CRSP rows by permanent **PERMNO**, link them via CCM to Compustat **GVKEYs** for historical **GICS** codes, and close any of the **344 delistings** on the day they occur.

Because broad sectors aren't specific enough, our baseline matches stocks by 8-digit **GICS sub-industry**.

### 04 / 16 — Grouping the stocks: *What we mean by a sub-industry* (15s)
Level-4 sub-industries give us true economic peers. Pfizer and UnitedHealth are both Health Care, yet one makes drugs and the other sells insurance—sub-industry matching pairs Pfizer with Merck, and splits Energy into Services, Integrated majors, Producers, and Refiners.

### 05 / 16 — Mechanics: *The strategy, step by step* (25s)
From there, selection is **100% systematic—zero hand-picking**. Among our 100 stocks—4,950 pairs—sub-industry filtering leaves ~90 candidates. We run a 12-month cointegration test (~10 qualify), keep up to the **20 lowest p-values**, trade for 6 months, and roll forward across **40 cohorts**.

### 06 / 16 — Mechanics: *Testing whether two stocks belong together* (25s)
We filter with **cointegration** rather than correlation, so the price gap actually pulls back toward equilibrium. We run the **Engle–Granger test** both ways on log total-return indices (**p < 0.05**, **γ > 0**), freeze the parameters for 6 months, and standardize the residual into a **z-score**—like Pepsi and Coke in 2015 (**γ = 0.81**, **p = 0.0005**).

### 07 / 16 — Mechanics: *One trade: Pepsi and Coke, 2016* (23s)
In January 2016, **z** crossed **−2**, so we went long Pepsi and short Coke at the next close (**5 bps** per leg). When **z** hit **0** in April, we closed for **+0.95%** net on the pair. At **±4σ**, we stop out and retire the pair. Late 2015 stayed untouched because Pepsi and Coke failed that cohort's screen (**p = 0.07**). Over to Wissal.

---

## Part 2 · Wissal (Slides 08 – 16 · ~3m 35s)

### 08 / 16 — First test: *Our first results (not looking too good)* (15s)
Thanks Kevin. Our baseline S&P 100 rivals strategy **lost 11%** over 20 years—a **−0.40 Sharpe** across **461 trades** (44% winners), holding flat until 2011 and bleeding steadily after. Let's break down why.

### 09 / 16 — First test: *Breaking it down: why rivals lost money* (35s)
Sub-industry filtering left only ~90 candidates and ~10 qualifying pairs per cohort—yet even relaxing to full sectors still gave a **−0.02 Sharpe**.

The core failure was that **mean reversion broke during trading**: **51%** of trades hit the 4σ stop versus **31%** converging, close to a random walk. Our thesis is **zero-sum rivalry**: a patent, drug approval, or tech breakthrough helps one firm *at its competitor's expense*. In tech, media, and drugs, **23%** of pairs diverged in opposite directions once traded, versus **10%** elsewhere.

### 10 / 16 — First test: *Where the rivals lost money, by sub-industry* (15s)
That split shows up clearly here: the seven biggest losers on top—semiconductors, aerospace, pharma, media, software, hardware, and biotech—are innovation rivals, while medical equipment, financials, and oil and gas made money.

### 11 / 16 — Second test: *Now let’s look at friendly industries* (25s)
So we looked at **friendly industries** driven by shared external shocks like oil prices, expanding to the **Top 20 US stocks per sub-industry**. We compared pairing **inside** each sub-industry in red—still competitors like Exxon and Chevron—versus **across** related sub-industries in green, like Valero with Hess.

### 12 / 16 — Second test: *It looked good, but it was one stock* (25s)
Pairing *inside* four friendly sub-industries initially gained **+17%**. Then we audited our top trades: **all 10 best trades were NovoCure**, sitting in **17 of 20 pairs** in early 2023. Excluding NovoCure flipped **+17% to −13%**—twenty pairs weren't twenty independent bets. Our fix: cap each stock at **at most 5 of the 20 pairs**.

### 13 / 16 — Third test: *Pairing along the oil and gas supply chain* (35s)
What held up under that 5-pair cap was pairing **across the oil and gas supply chain**—about 63 companies across services, producers, majors, and refiners, linked like an assembly line or the **crack spread**.

Pairing those *same 63 companies* **inside** their sub-industry gave **−0.35 Sharpe**, versus **+0.33 across**. Two honest caveats: matching candidate pool size down to 500 pairs trims average Sharpe to **+0.07**, and excluding two small-cap hubs, `AE` and `CLNE`, drops capped Sharpe from **0.33 to 0.13**.

### 14 / 16 — Third test: *Which links in the supply chain made money* (15s)
Under the 5-pair cap, **refiners** drove most of the 20-year gains—paired with **oilfield services (+10.2%)** and **producers (+9.6%)**—while services with producers was the only losing link (−2.5%).

### 15 / 16 — Results: *Oil and gas supply-chain pairs, 2006–2025* (20s)
Over 20 years and **1,068 trades**, capped supply-chain pairs earned **+25.0% cumulative excess return** (**0.33 Sharpe**, `t = 1.5`), **−10.8% max drawdown**, and **0.01 market beta**, stepping down smoothly at tighter caps of 4 or 3.

### 16 / 16 — Conclusion: *So, is pairs trading dead?* (30s)
So, is pairs trading dead?
- **Direct S&P 100 rivals** lost **11%** as historical relationships decoupled out-of-sample.
- **Friendly inside-industry pairs** proved why you must audit trade concentration so one stock like **NovoCure** doesn't fool you.
- **Oil and gas supply-chain pairs** made **25% (Sharpe 0.33)**—**possibly alive, not proven**: `t = 1.5` fails multiple-testing across 51 variants, a $250M cap floor trims Sharpe to **0.17**, and short-borrow fees aren't included. Our next step is testing these frozen rules on unseen data. Thank you!

---

## Appendix Q&A Notes (`A1` – `A6`)

- **A1 · Concentration Audit (`NVCR`, `AE`, `CLNE` & cap-floor tests):** Core-4 uncapped earned +17.1% (Sharpe +0.19) with `NVCR` in 17/20 slots in 2023H1; reselecting without `NVCR` flips to −13.5% (Sharpe −0.17). GICS Refining (`10102030`) averages only ~14.7 US stocks, pulling small-caps `AE` ($127M) and `CLNE` into Top-20 (76% of uncapped net P&L by mechanical attribution). Greedy Max-5 selection cap gives +25.0% (Sharpe 0.33); Max-5 + $250M cap floor gives +11.6% (Sharpe 0.17); reselecting ex-`AE` & ex-`CLNE` with Max-5 gives +7.9% (Sharpe 0.13). All caps/floors were chosen ex post.
- **A2 · Case Studies (Apple/Dell vs. Hess/Valero):** Apple–Dell passed 2006 cointegration, diverged permanently around the 2007 iPhone launch, and stopped out at `4σ`. Upstream Hess vs. downstream Valero diverged in the March 2020 COVID oil crash and reverted twice (+8.2% and +20.5% pair returns). Illustrative examples, not proof of causality.
- **A3 · Crisis Risk (Through three market crashes):** Over 2006–2025, SPY fell up to −56% (2008 excess return −38%), while capped energy pairs had a −10.8% worst drawdown (+2.6% in 2008) and 0.01 daily beta. Historical low beta is measured, not guaranteed protection against future correlation breaks, short squeezes, or liquidity shocks.
- **A4 · All 22 Uncapped Backtests & Multiple Testing:** Shows all 22 pre-cap specifications across universes (S&P 100 proxy, S&P 500, Top 20 / Top 50 per sub-industry), 12m vs. 24m formation, and within- vs. cross-sub-industry rules. Relaxing baseline rivals to full sectors filled all 20 slots at −0.02 Sharpe (row 2). Across all 51 tested variants (including cap/floor checks), none survives Bonferroni or Holm multiple-testing corrections (`t = 1.5` on capped supply-chain).
- **A5 · Adding to SPY (Idealized Overlay):** Adding `k × r_pairs` (Max-5 capped, daily excess return) onto SPY excess return lifts historical Sharpe from 0.55 (SPY alone, −56% max DD) to 0.59 at `1×` (−55% DD) and 0.62 at `2.5×` (−53% DD) due to near-zero covariance. Illustrative leveraged overlay assuming T-bill financing and omitting margin, borrow fees, and capacity limits.
- **A6 · Accompanying Materials:** Package includes presentation files (`.html` / `.pptx` / `.pdf`), supporting documentation, Python backtest engine (`src/`, `run_backtest.py`, 26 unit tests), Excel/CSV result workbooks (`SP100_Pairs_Supporting_Results.xlsx`, `Concentration_AE_CLNE.xlsx`, 48 CSVs), data inventory/licensing docs, and AI usage disclosure. Raw WRDS CRSP/Compustat data require a WRDS license to rebuild via `src/data_pipeline.py`.
