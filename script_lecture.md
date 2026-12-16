# Speaker Script: Hunting for Real Alpha in Pairs Trading (12 Minutes Total)

**Presenters:** Kevin Zhang & Wissal Barday  
**Deck:** `presentation.html` (`15` slides, ~45–50 seconds per slide → **~12.0 minutes** total, leaving 3 minutes for Q&A inside a 15-minute slot)  
**Suggested Split:** **Kevin** (Slides 1–7: Investigative Hook, Pairs Intuition, Zero-Look-Ahead Engine, S&P 100 Failure & 21-Test Sweep) · **Wissal** (Slides 8–15: `NVCR` Mirage Audit, Energy Value-Chain Thesis, Slot-Cap Stress Tests, Real `HES/VLO` Trade, Crisis Drawdown, `SPY` Overlay & Takeaways)

---

### Slide 01 — Title & Investigative Hook (~45s) · *[Kevin]*
- "Hi everyone, I'm Kevin, and with Wissal we spent this project asking an honest empirical question across 20 years of point-in-time US equity data from 2006 to 2025: **is statistical pairs trading completely dead, or does real alpha still exist?**"
- "What we found is that getting *true* alpha in pairs trading is remarkably hard. We ran **21 different strategy variants**: naive S&P 100 rivals bled money at a **-0.40 Sharpe**, and even strategies that initially looked profitable — like Medical Technology — turned out under deep data auditing to be driven over 100% by a single outlier stock (`NVCR`)."
- "After knocking down those false positives, **one economic thesis survived every stress test**: pairing upstream and downstream partners across the **Top-20 Energy Value Chain (+0.39 Sharpe unconstrained, and +0.21 to +0.33 Sharpe under strict per-ticker slot caps)**."

---

### Slide 02 — Pairs Trading in One Picture: Pepsi vs. Coca-Cola (~45s) · *[Kevin]*
- "First, to ground the intuition in 30 seconds: pairs trading dates back to the 1980s. Take **Pepsi and Coca-Cola** — this chart is an actual 2016 trade from our backtest."
- "Because both firms face the same economic forces — consumer beverage demand, sugar and aluminum costs, interest rates — their prices track a stable gap over the 12-month gray formation window."
- "When one stock temporarily stretches past **±2 sigma** — here Pepsi became unusually cheap relative to Coke — we **long the cheap leg and short the expensive leg** dollar-neutral, wait for the spread to snap back to the mean (`z = 0`), exit, and collect cash regardless of market direction."

---

### Slide 03 — A Survivorship-Free, Point-in-Time Backtest Engine (~45s) · *[Kevin]*
- "Because false edges are everywhere in backtests, we first locked down every data leak and friction."
- "Every company is tracked point-in-time by permanent CRSP `PERMNO` and historical Compustat GICS dates — capturing 2008 bankruptcies like **Lehman Brothers (-60% delisting payout)**, Merrill Lynch, and Wachovia accurately."
- "Across **40 six-month walk-forward cohorts**, we run bidirectional Engle–Granger (`p < 0.05`) on 12-month formation windows, trade 20 equal 5% slots (`|z| ≥ 2` entry, `z = 0` exit, `|z| ≥ 4` stop & permanent retirement), and enforce **5 bps per leg** costs plus a **1-day execution wait**."

---

### Slide 04 — Attempt 1: Naive S&P 100 Sub-Industry Pairs Bleed Money (~45s) · *[Kevin]*
- "Our baseline test on S&P 100 8-digit sub-industries worked briefly in 2006–2008 (+2.1%), then bled steadily for 16 straight years to a **-13.5% max drawdown (`SR = -0.40`)**."
- "With symmetric ±2-sigma barriers from entry, coin-flips would converge roughly half the time — instead **51.2% hit the 4-sigma stop** while only **30.8% converged**."
- "Removing all fees and lag still leaves Sharpe at **-0.28**, and shock years like **2020 COVID** and **2022** actually *profited* while calm bull markets bled — so VIX shutoff filters only make things worse."

---

### Slide 05 — Why It Failed: Narrow Pool + Zero-Sum Rivals (~50s) · *[Kevin]*
- "Dissecting the trade log revealed two structural flaws. First, filtering to Top-100 market cap and slicing into sub-industries leaves only **~90 candidate pairs per cohort** — filling fewer than 10 of 20 slots right near the arbitrary `p = 0.05` threshold."
- "Second, look at the red bars on the left: **seven innovation and patent-driven sub-industries** — Semiconductors, Pharma, Biotech, Software, Hardware, Media, and Aerospace — account for **more than 100% of 20-year losses**."
- "Direct rivals in those fields play a zero-sum game where one firm's patent or breakthrough steals the other's market share. Meanwhile, commodity pockets like **Oil & E&P** and cross-sub-industry sector pairs actually made money."

---

### Slide 06 — "Negative Cointegration": Post-Formation Sign Flips (~45s) · *[Kevin]*
- "We measured that competitive break directly. Every traded pair started with a positive formation slope (`γ > 0`) and `p < 0.05`. Yet out-of-sample, **23.3% — nearly 1 in 4 — of Tech and Pharma pairs flipped to a negative slope**, and **84%** stopped out."
- "Think of **Nvidia and AMD** when a rival stumbles or faces a sudden leadership shock — one surges *because* the competitor lost. On the right is an actual trade from our log: **Apple vs. Dell** passed cointegration in 2006, entered right into the **2007 iPhone launch**, and diverged permanently. Non-competing commodity pairs flip **2.3x less often**."

---

### Slide 07 — 21 Strategy Tests — and Guarding Against Grid-Search Overfitting (~50s) · *[Kevin]*
- "Motivated by those clues, we expanded beyond the S&P 100 to 1,506 WRDS CRSP securities and ran **21 systematic tests** across universes (`S&P 100`, `S&P 500`, `WRDS Top-20` vs. `Top-50`), horizons (`12m` vs. `24m`), and GICS groupings."
- "Notice two immediate lessons on this chart: stretching to **WRDS Top-50** had 10x lower in-sample p-values (`0.0008`) yet lost money (**-0.10 SR**) with **3.5x more delistings** from fragile small caps in ranks `#21–#50` — confirming **Top-20** is the stability sweet spot."
- "More importantly, whenever you run 21 tests, you risk **grid-search overfitting**. Three strategies posted positive Sharpe at the top — MedTech, Friendly Core-4, and Energy Value-Chain — so Wissal will show what happened when we audited their trade logs."

---

### Slide 08 — Deep-Data Audit: Exposing the MedTech `NVCR` Mirage (~55s) · *[Wissal]*
- "Thanks Kevin. At first glance, **Hospital Equipment (+12.7%)** and **Extended WRDS Friendly Core-4 (+18.1%)** looked like solid winners."
- "Then we ran a single-ticker deletion audit — removing each strategy's #1 contributing stock and refilling its slots walk-forward with the next-best cointegrated pairs. Look at the red bars on the left and the equity curve on the right."
- "In `2023H1`, one volatile oncology-device company — **NovoCure (`NVCR`)** — paired across **17 medtech slots simultaneously**, generating **+32.3% portfolio P&L** in a single six-month window. Once you remove `NVCR`, both strategies collapse into losses (**-16.6% and -13.1%**)."
- "We ran the **exact same audit on Energy Value-Chain** (which of course has zero `NVCR` since it's pure Energy): even after deleting *its* #1 contributor, it still earns **+21.5% (+0.23 Sharpe)** across 1,048 trades."

---

### Slide 09 — Why Energy Value-Chain Works: An Equity Crack Spread (~50s) · *[Wissal]*
- "Why does the **Energy Value Chain** survive when almost everything else failed? Because we pair *across* upstream and downstream links (`gsubind_A ≠ gsubind_B`) rather than pairing direct rivals."
- "On the left, **Upstream E&Ps and Oilfield Services** (`EOG`, `COP`, `HES`, `SLB`, `HAL`) benefit when raw crude prices and drilling budgets rise. On the right, **Downstream Refiners** (`VLO`, `MPC`, `PSX`) pay raw crude as an *input cost* and earn the refined gasoline and diesel crack margin."
- "Notice that pairing rival E&Ps *within* the same sub-industry was flat (**-0.02 SR**). Pairing *across* the chain (**+0.39 SR**) works because refiners buy what producers pump — when crude-versus-product margins stretch past 2 sigma, refinery utilization and rig counts adjust and pull valuations back together."

---

### Slide 10 — Stress-Testing Concentration: Unconstrained vs. Max 5, 4 & 3 Slot Caps (~50s) · *[Wissal]*
- "To make sure no single energy ticker was quietly acting as a hub, we re-ran the full 20-year walk-forward backtest capping how many slots any one ticker can appear in per cohort — at **Max 5, Max 4, and Max 3 slots per ticker**."
- "**Unconstrained Energy Value-Chain** (top emerald curve) earns **+44.8% compounded excess wealth (+0.39 SR)** across 1,059 trades."
- "As we tighten the cap to **Max 5 (+0.33 SR)**, **Max 4 (+0.27 SR)**, and **Max 3 (+0.21 SR)**, P&L steps down smoothly rather than collapsing, worst-case drawdown actually *improves* from **-11.9% down to -10.2%**, and every single variant easily beats the dashed red S&P 100 baseline — which we drop from the remaining slides."

---

### Slide 11 — Inside Unconstrained Energy Value-Chain: 5 of 6 Cross-Links Profit (~45s) · *[Wissal]*
- "Breaking down all **1,059 unconstrained trades** across **649 distinct pairs**, **five of the six** cross-sub-industry value-chain links made money — led by **Oilfield Services paired with Refining (+20.4%, only 34.5% stop-outs)** and **Upstream E&P paired with Refining (+13.7%)**."
- "Crucially, there is **zero secular decay**: it earned **+21.8%** in 2006–2015 and **+17.9%** in 2016–2025, finishing positive in **24 of 40 cohorts (60%)**."

---

### Slide 12 — Unconstrained Trade in Action: Upstream Hess (`HES`) vs. Valero (`VLO`) (~45s) · *[Wissal]*
- "Here is a concrete unconstrained example from our 2020H1 trade log: upstream producer **Hess (`HES`)** paired against downstream refiner **Valero (`VLO`)**."
- "They tracked a tight cointegrated equilibrium across 2019 (`p < 0.01`). When the March 2020 COVID oil shock hit, panic swings pushed their frozen spread past **-2 sigma twice**."
- "Instead of breaking permanently like Apple and Dell, the physical crude-to-refining linkage pulled the spread right back to `z = 0` both times — booking **+8.2% in 10 days** and **+20.5% in 48 days**."

---

### Slide 13 — Crisis Protection: Equity Market Crashes (`SPY`) vs. Energy Value-Chain (~40s) · *[Wissal]*
- "Comparing underwater drawdowns directly against the **S&P 500 equity market (`SPY`, dashed gray)** highlights why market neutrality matters."
- "When `SPY` plunged **-56.4%** in 2008, **-33.7%** in COVID, and **-24.5%** in 2022, Energy Value-Chain capped its 20-year worst drawdown at **-11.9% unconstrained (-10.8% with Max-4 cap)** at a daily market beta of **0.011**."

---

### Slide 14 — Portfolio Impact: Stacking Energy Value-Chain Pairs onto `SPY` (~45s) · *[Wissal]*
- "Finally, because pairs trading is **self-financing (dollar-neutral)**, your short leg funds your long leg while 100% of your cash stays invested in **`SPY`**."
- "Stacking our zero-beta Energy Value-Chain return stream onto `SPY` lifts 20-year annualized Sharpe from **0.55 to 0.62 at 1x** and **0.66 at 2.5x** (and still lifts Sharpe to **0.60** using the conservative Max-4 capped book)."

---

### Slide 15 — Conclusion: Three Lessons From 20 Years & 21 Backtests (~40s) · *[Kevin & Wissal]*
- "Three takeaways to wrap up: **First**, always look deeper into your data — running 21 tests can mimic a grid search, and auditing trade concentration saved us from mistaking a single-stock `NVCR` jump for medtech alpha."
- "**Second**, cointegration needs a non-zero-sum supply-chain thesis: pairing upstream versus downstream **Top-20 Energy Value-Chain** partners delivers durable mean reversion across both decades and across 3-to-5 slot caps."
- "**Third**, zero-beta value-chain alpha stacks cleanly onto `SPY`, and we see clear ways to refine this further — such as conditioning entries on physical NYMEX crack-spread regimes and dynamic volatility sizing. Thank you, and we'd love your questions!"
