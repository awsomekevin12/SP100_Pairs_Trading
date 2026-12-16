# 15-Slide Visual Presentation Outline: From S&P 100 Failure to Thesis-Driven Friendly Pairs (2006–2025)

**Design Rules for This Professor:**
- **15 slides total**, **1 core visual per slide**, **max 3 short bullets (`6–10` words each)** — no dense walls of text or giant 15-column tables.
- Narrative arc: **Rigorous Backtest Hygiene → S&P 100 Failure (`SR -0.40`) → Diagnosis (Narrow Pool + Predatory Zero-Sum Rivals) → Economic Thesis (Complementary / Shared-Factor Friendly Pairs, Top-20 Cap Filter) → Out-of-Sample Proof + SPY Portfolio Overlay.**

---

## Act I — The Setup & Rigorous Point-in-Time Engine (Slides 1–3)

### Slide 1: Title & Core Research Question
- **Visual:** Clean 2-panel teaser graphic — Left: S&P 100 naive pairs equity curve bleeding (`SR -0.40`); Right: Energy Value-Chain & Friendly Top-20 pairs climbing steadily (`SR +0.39`).
- **Bullets:**
  - *Does classic cointegration pairs trading still work (2006–2025)?*
  - *Blindly pairing mega-cap sub-industry rivals fails (`SR -0.40`).*
  - *Economic structure — non-competing, shared-factor pairs — rescues mean reversion.*

### Slide 2: Zero-Look-Ahead Backtest Architecture (Data Hygiene)
- **Visual:** Horizontal timeline diagram (`12m Formation` → `Rank Date` → `6m Trading Cohort` × `40` cohorts, `2006–2025`, `20` committed slots, `1-day` execution lag, `5 bps`/leg). Callout badges on **Lehman / Merrill / Wachovia** captured point-in-time via CRSP `PERMNO` + delisting payouts.
- **Bullets:**
  - *Point-in-time CRSP `PERMNO` + historical Compustat GICS (`0` survivorship bias).*
  - *Bidirectional Engle–Granger (`p < 0.05`), `|z| ≥ 2` entry, `z = 0` exit, `|z| ≥ 4` stop & retire.*
  - *Institutional realism: 1-day GGR execution wait + `5 bps`/leg transaction costs.*

### Slide 3: Attempt 1 — S&P 100 Sub-Industry Pairs Fail (`SR = -0.40`)
- **Visual:** Cumulative Excess Equity & Underwater Drawdown chart of Headline S&P 100 (`2006–2025`), highlighting the `2006–2008` positive blip (`SR +0.40`) followed by a 16-year steady bleed (`-13.5%` MaxDD).
- **Bullets:**
  - *`-0.59%` annual excess return (`SR -0.40`); costs explain only ~20% of loss.*
  - *Only `30.8%` of trades converge; `51.2%` hit the `|z| ≥ 4` stop-loss.*
  - *Calm bull markets (`2012`, `2019`, `2021`) bleed worst; macro shocks (`2020`, `2022`) profit.*

---

## Act II — The Post-Mortem: Why Did S&P 100 Pairs Break? (Slides 4–7)

### Slide 4: Flaw #1 — The S&P 100 Double-Filter Traps Us in Marginal Pairs
- **Visual:** Simple bar/funnel comparison of **Candidate Pool Size** & **Median Selected `p`-value**: S&P 100 Sub-Industry (`~90` candidates → only `9.7 / 20` slots filled, `median p = 0.0225`, accepting right up to `0.0498`) vs. Expanded Top-20 (`418–1,424` candidates → `20 / 20` slots filled, `median p = 0.0027–0.0080`).
- **Bullets:**
  - *Top-100 cap cut + 8-digit sub-industry leaves too few candidate pairs.*
  - *Half the 20 slots sit empty; accepted pairs hug the arbitrary `p = 0.05` border.*
  - *High Type-I false cointegration rate → spurious spreads break out of sample.*

### Slide 5: Flaw #2 — Sub-Industry Rivals Are Predatory (Zero-Sum), Not Mean-Reverting
- **Visual:** Horizontal bar chart of **S&P 100 P&L by Sub-Industry** — Bottom 5 losers in red (`Semiconductors`, `Aerospace/Defense`, `Pharmaceuticals`, `Movies`, `Software`, `Biotech` = `-14.7%` loss) vs. Top 4 winners in green (`Health Care Equipment`, `Integrated Oil`, `Oil E&P`, `Home Improvement`).
- **Bullets:**
  - *Direct competitors fight for the same pie: Winner ↑ causes Loser ↓.*
  - *Patents (Pharma/Biotech) and rapid tech shifts (Semis/Software) cause permanent breaks.*
  - *Homogeneous commodity & complementary device sub-industries actually made money.*

### Slide 6: Empirical Proof of "Negative Cointegration" (Post-Formation Sign Flips)
- **Visual:** Paired bar chart + 1 real stock-spread callout (`ORCL vs. NOW` or `AAPL vs. DELL`): % of formation-cointegrated pairs (`γ_form > 0`) that **flip to negative slope (`γ_oos < 0`)** out of sample — **`23.3%` in Zero-Sum IP/Tech/Pharma** (`84%` stop-out rate!) vs. **`10.0%` in Friendly Sub-Industries**.
- **Bullets:**
  - *Rivals drift together in calm formation periods (`γ > 0`), passing Engle–Granger.*
  - *An innovation, patent, or competitor shock flips their correlation negative out of sample.*
  - *Nearly 1 in 4 Tech/Pharma pairs flips negative (`84%` stop out).*

### Slide 7: Why Hospital Equipment Worked While Pharma Failed
- **Visual:** Clean 2-column ecosystem diagram:
  - **Pharma/Biotech (Zero-Sum Substitutes):** 1 blockbuster patent (`LLY` GLP-1 / `MRK` Keytruda) grabs 100% of market share → permanent divergence.
  - **Health Care Equipment `35101010` (Surgical Complements):** Syringes/IV bags (`BDX`, `BAX`) + Sterilization (`STE`) + Knee Implants/Robots (`SYK`, `ISRG`) all ride **the same hospital surgery volume** without cannibalizing each other.
- **Bullets:**
  - *Syringe makers don't steal market share from robotic surgery or knee implants.*
  - *Every elective surgery consumes all three together (shared hospital-volume factor).*
  - *Multi-year hospital contracts & thousands of SKUs prevent overnight patent cliffs.*

---

## Act III — Refining the Thesis: Top-20 Friendly & Value-Chain Pairs (Slides 8–12)

### Slide 8: The Oil Value-Chain Thesis (Equity Analog of the Crack Spread)
- **Visual:** Simple 3-node flow diagram: **Upstream E&P & Services (`EOG`, `COP`, `SLB`, `HAL`)** → *[Crude Oil Input]* → **Downstream Refiners (`VLO`, `MPC`, `PSX`)** → *[Gasoline / Diesel Output]*, with a rubber-band spread arrow between Upstream and Downstream margins.
- **Bullets:**
  - *Upstream profits when raw crude spikes; Refiners face crude as an input cost.*
  - *When crude vs. refined fuel margins stretch (`|z| ≥ 2`), refinery runs & rig counts pull them back.*
  - *Non-competing partners along one physical commodity chain (`gsubind_A ≠ gsubind_B`).*

### Slide 9: Universe Design — Why WRDS Top-20 Beats Both S&P 100 and Top-50
- **Visual:** "Goldilocks" 3-bar comparison on Core-4 Friendly Sub-Industries (`Excess CAGR`, `Stop-Loss %`, `Mid-Cohort Delistings`):
  - **S&P 100 (`1a`):** Too empty (`1.5` pairs/cohort, `2.3%` utilization).
  - **WRDS Top-20 (`1d`):** Sweet spot (`20` slots filled, `SR +0.19`, `+0.80%` Excess CAGR, `2` delistings).
  - **WRDS Top-50 (`1e`):** Toxic small-cap tail (`SR -0.10`, `-0.61%` CAGR, `-33.4%` MaxDD, `7` delistings despite `p = 0.0008`).
- **Bullets:**
  - *Dropping the S&P 100 cap filter fills all 20 slots with `p < 0.008` pairs.*
  - *Stopping at Top-20 per sub-industry keeps diversified, liquid operators.*
  - *Ranks `#21–#50` pull in volatile single-device medtechs and leveraged drillers (`3.5×` delistings).*

### Slide 10: Head-to-Head Equity Curves (4 Strategies, 2006–2025)
- **Visual:** Clean 4-line Cumulative Excess Return chart (`2006–2025`):
  1. **S&P 100 Baseline (`gsubind`)** — `SR -0.40` (`-11.6%` bleed)
  2. **WRDS Top-20 Health Care Equipment Only (`35101010`)** — `SR +0.13` (`+12.7%`)
  3. **WRDS Top-20 Friendly Core-4 (`Oil, E&P, Home Imp, HC Equip`)** — `SR +0.19` (`+18.1%`)
  4. **WRDS Top-20 Energy Cross-Sub-Industry (`Upstream ↔ Services ↔ Refining`)** — `SR +0.39` (`+44.8%` compounded)
- **Bullets:**
  - *+0.59 to +0.79 Sharpe improvement purely from economic pair selection.*
  - *Energy Cross-Sub-Industry (`SR +0.39`) profits in both decades (`2006–2015` & `2016–2025`).*
  - *Friendly Core-4 & Hospital Equipment surge `+27.5%` in `2016–2025` while S&P 100 bleeds.*

### Slide 11: Underwater Drawdown & Risk Control Comparison
- **Visual:** Underwater Drawdown (`DD_t`) plot comparing the same 4 strategies across 2006–2025 (with shaded gray bands for 2008 GFC, 2020 COVID, and 2022 Bear Market).
- **Bullets:**
  - *Energy Cross-Sub-Industry caps 20-year MaxDD at `-11.9%` (smaller than S&P 100's `-13.5%`).*
  - *Market beta is virtually zero across all three winners (`β_SPY ≈ +0.007` to `+0.011`).*
  - *Positive returns during 2020 COVID and 2022 Equity/Bond selloff.*

### Slide 12: Inside the Energy Winner — Value-Chain Pair Attribution
- **Visual:** Clean horizontal bar chart of the 6 cross-sub-industry Energy pairings (`Services ↔ Refining +20.4%`, `E&P ↔ Refining +13.7%`, `Integrated ↔ Refining +4.8%`, `Integrated ↔ E&P +2.8%`, `Services ↔ Integrated +2.4%`, `Services ↔ E&P -4.4%`).
- **Bullets:**
  - *5 of 6 cross-sub-industry value-chain links are net profitable across 1,059 trades.*
  - *Upstream/Services paired against Downstream Refiners generates `+38.9%` excess P&L.*
  - *Compare with Within-Sub-Industry Oil (`SR -0.02`): value-chain complementarity is the edge.*

---

## Act IV — Portfolio Value & Conclusions (Slides 13–15)

### Slide 13: Why a Zero-Beta `+0.20` to `+0.39` Sharpe Sleeve Matters (SPY + Stat-Arb Overlay)
- **Visual:** Cumulative Wealth / Risk-Return chart comparing **100% SPY Alone (`SR +0.55`, `-56.4%` MaxDD)** vs. **SPY + Self-Financing 3-Strategy Friendly Stat-Arb Overlay (at `1×` and `2.5×` sleeve sizing)**.
- **Bullets:**
  - *Pairs trading is self-financing (dollar-neutral long/short) with `β_SPY ≈ 0.01`.*
  - *Overlaying the 3 friendly sleeves onto SPY lifts total portfolio Sharpe from `+0.55` to `~+0.64+`.*
  - *Adds uncorrelated crisis alpha when equities crash (`2008`, `2020`, `2022`).*

### Slide 14: Minimal Summary Scorecard (4 Rows × 5 Numbers Only)
- **Visual:** Ultra-clean, large-font 4-row visual scorecard (no clutter):
  - `S&P 100 Sub-Industry Baseline` | `461` trades | `51%` stops | `-0.59%` CAGR | **`-0.40` SR**
  - `WRDS Top-20 Health Care Equip` | `712` trades | `46%` stops | `+0.52%` CAGR | **`+0.13` SR**
  - `WRDS Top-20 Friendly Core-4` | `995` trades | `47%` stops | `+0.80%` CAGR | **`+0.19` SR**
  - `WRDS Top-20 Energy Value-Chain` | `1,059` trades | `46%` stops | `+1.87%` CAGR | **`+0.39` SR**
- **Bullets:**
  - *More trades (`~1,000` vs. `461`), `3–8×` stricter p-values, and lower stop-loss rates.*
  - *Zero extra indicator tuning — exact same `2σ / 0σ / 4σ` trading rules throughout.*

### Slide 15: Key Lessons Learned
- **Visual:** 3-icon visual takeaway banner (`1. Data Hygiene` → `2. Economic Complementarity` → `3. Goldilocks Universe`).
- **Bullets:**
  - *Statistical cointegration (`p < 0.05`) without an economic thesis buys future structural breaks.*
  - *Avoid zero-sum patent/tech rivals; pair complements and upstream-downstream value chains.*
  - *Universe sweet spot: wide enough for strict `p`-values, capped (Top-20) to exclude fragile small caps.*
