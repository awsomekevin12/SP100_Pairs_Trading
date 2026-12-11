# Talk script: Is pairs trading dead?

Kevin Zhang & Wissal Barday · goes with `presentation.html` (17 slides, about 12 minutes)

This is a rough guide, not something to read word for word. The **Say** part is mostly your own words, cleaned up a bit. The **Notes** part is background, so you can answer questions or go off script without getting lost.

Suggested split: Kevin does slides 1 to 9 (the idea, the method, why the first try failed, the new ideas). Wissal does 10 to 16 (the backtests, the audit, the energy chain, the results). Change it however you like.

---

## 1. Is pairs trading dead?

**Say:**
Hey, I'm Kevin, and this is Wissal. Pairs trading is an idea that's been around for decades, so we wanted to test it on the last twenty years of data and see if it still works.

**Notes:**
- Pairs trading started at Morgan Stanley in the mid-1980s. The well-known academic paper is Gatev, Goetzmann and Rouwenhorst (2006). They found it made good money up to the early 2000s, but the profits were shrinking. That's the "is it dead?" question.
- Our sample is 2006 to 2025: 40 half-year periods, US stocks.

---

## 2. Pepsi and Coke

**Say:**
So what is pairs trading? You take two companies that face roughly the same economic forces. If one does well, the other usually does well too, and if one does badly, so does the other. They get hit by the same shocks. Their prices aren't identical, but they're clearly related.

Pepsi and Coke are the classic example. If sugar prices go up, both of their margins get squeezed, and both stocks probably go down together.

But sometimes the relationship slips. The two drift further apart than they normally are. When that gap gets too big, we buy the cheap one and short the expensive one, and we bet the gap closes. When it does, we get out and keep the difference.

The top chart is the two prices. The bottom chart is the spread, which is basically the gap between them, measured in standard deviations. In January 2016 the spread dropped below minus two sigma. Pepsi was cheap compared to Coke, so we went long Pepsi and short Coke, which is the green bar. At the end of April the spread came back to zero and we closed the trade.

Before any of that, we run a test to check that the two stocks really are cointegrated, meaning the gap actually tends to come back.

**Notes (Engle–Granger test):**
1. Use the 12-month formation window. Regress log(Pepsi) on log(Coke) with ordinary least squares. That gives the hedge ratio γ and an intercept.
2. The leftovers from that regression (the residuals) are the spread.
3. Run an Augmented Dickey–Fuller test on the spread. If it is stationary, meaning it keeps pulling back toward its average instead of wandering off, the pair is cointegrated. We need p < 0.05.
4. Because the spread is estimated and not observed, the test uses Engle–Granger critical values, which are stricter than the plain Dickey–Fuller ones.
5. Then freeze γ, the intercept and the spread's σ. The z-score in the bottom chart = (spread − mean) / σ, all computed with the frozen formation numbers. No peeking.

Correlation is not the same as cointegration. Two stocks can both go up, so they are correlated, while the gap between them keeps growing. Cointegration is about the gap staying put.

Fun fact if anyone asks: Pepsi and Coke only passed the test in 3 of our 40 periods. The most famous pair is mostly arbitraged away.

---

## 3. How we tested

**Say:**
This is probably the most important slide for the professor, because he wants to see that the experiment is well thought out.

For every possible pair, we take 12 months of data. We estimate the ratio between the two stocks and how volatile their spread is, and we run the cointegration test. Then we freeze those numbers. Of all the pairs with a p-value under 0.05, we keep the best 20. If fewer than 20 pass, we just trade fewer; anything over 0.05 is thrown out.

Then for the next six months we trade those pairs. We open a trade when the spread hits two sigma, close it when it gets back to zero, and stop out if it reaches four sigma. Every trade pays 5 basis points per leg, so 0.05%. We also wait one day: when the signal fires, we trade at the next day's close, not the same day's.

Then we roll forward. Every six months we look back at the previous 12 months and trade the next six. We did that 40 times, from 2006 to 2025.

The data is from WRDS, which is Wharton's database. Real data is messy: companies get delisted, they merge, they get bought, some have several share classes, and so on. Luckily CRSP handles most of that. The prices are already adjusted, it flags delistings and mergers, and it gives you the final return when a company disappears, so a bankruptcy shows up as a real loss. The hard part was linking companies across databases. One company has a different ID in each place, and the IDs change over time. We had to tie all of them to one name.

**Notes:**
- The three IDs: **PERMNO** (CRSP's ID for one share class), **PERMCO** (CRSP's ID for the company), and **GVKEY** (Compustat's ID, which is where the industry codes come from). The CCM link table joins PERMNO to GVKEY, with dates for when each link is valid. Industry codes are taken **as of that date** (historical), not today's.
- Stocks are picked from the S&P 500 list as it stood at each date, so companies that later died are still in. No survivorship bias.
- Each 6-month period has 20 slots worth 5% of capital each. Each trade is dollar-neutral: the same dollars long and short.
- Each period is 18 months end to end (12 to test, 6 to trade). The test windows overlap, but the trading windows don't, so each day is traded by exactly one period.
- Hitting the stop retires the pair for the rest of that period, so we don't jump back into a broken pair.
- Data is stored as parquet files, a compressed column format that loads fast.

---

## 4. Which companies we pair

**Say:**
So how do we choose which pairs to even test? We use GICS, the Global Industry Classification Standard. Analysts sort every company into a sector, like financials or health care. Each sector splits into industry groups, then industries, then sub-industries.

For our first attempt we took the 100 biggest companies, the S&P 100, and only paired companies in the same sub-industry. The idea is that Pepsi and Coke are in the same sub-industry, and so are JPMorgan and Citi, so those prices should be related. That gives about 90 pairs to test every six months.

**Notes:**
- GICS was built by MSCI and S&P in 1999. It has 4 levels: 11 sectors, 25 industry groups, 74 industries and about 163 sub-industries. The code is 8 digits, 2 digits per level. Soft Drinks is 30201030.
- JPMorgan and Citi are both Diversified Banks (Financials → Banks → Banks → Diversified Banks).

---

## 5. Attempt 1: S&P 100 rivals

**Say:**
It turns out it did really badly. A Sharpe ratio of minus 0.4. More than half the trades hit the stop loss.

Here's why that's weird. You open at two sigma, close at zero and stop at four. Zero and four are both two sigma away. So even if our thesis is completely wrong and nothing is cointegrated, a coin flip says you should hit the stop about as often as you converge. Instead, 51% stopped out and only 31% converged. So something is pushing these pairs apart. Why does that asymmetry exist?

**Notes:**
- The other ~18% were still open when the six months ran out and got closed at whatever price they were at.
- With zero costs and no one-day wait, the Sharpe is still −0.28. So fees aren't the reason it fails.
- It worked a little in 2006–2008, then lost money slowly for 16 years. Worst drawdown about −13.5%.
- It made money in shock years like 2020 and 2022 and lost in calm bull markets, so a "turn it off when VIX is high" filter would make it worse.

---

## 6. Where the losses came from

**Say:**
My thesis was that these companies are competitors, and competition is close to zero-sum. If Morgan Stanley wins a big deal, JPMorgan doesn't. If one drug company gets a patent, another company loses that market. If one tech company lands a contract, the other doesn't. So a big move often means one company actually beat the other. That's real news, and the gap doesn't come back.

The data backs this up. These bars show profit and loss by sub-industry over the full 20 years. Semiconductors lost the most. Then aerospace and defense, pharma, movies and media, software, hardware, biotech. Those are all head-to-head, winner-takes-the-contract businesses.

On the other side, the oil groups made money, and health care equipment did best.

**Notes:**
- These are sub-industries, the most detailed GICS level, not industries.
- **Integrated oil & gas** means Exxon and Chevron. They do everything: drill, refine, run gas stations, make chemicals. **Oil & gas E&P** (exploration and production) means EOG, ConocoPhillips and Hess. They only find and pump oil and gas, so they're a purer bet on the oil price. Both mostly move with crude, which is one big shared factor, and neither can easily steal the other's oil.
- **Why health care equipment works:** companies like Stryker (knees), STERIS (sterilizing tools), Becton Dickinson (needles) and Baxter (IV bags) all rise and fall with how many surgeries hospitals do, but they don't sell the same product. They're also locked into long hospital contracts. Pharma is the opposite: one or two drugs make most of the value, and one trial result can move a stock 20% overnight.
- The red sub-industries together lost more than 100% of the total loss. The good ones offset part of it.

---

## 7. Why rivals break

**Say:**
Here's a real trade from our backtest. Apple and Dell passed the cointegration test in 2006. Then the iPhone came out in 2007, Apple doubled, and the spread never came back.

We measured this across the whole sample. In tech and pharma, almost one in four pairs completely flipped once we started trading them: they went from moving together to moving in opposite directions. For the friendlier groups it was about one in ten.

**Notes:**
- "Flipped" means we re-ran the regression on the 6 months of trading, and the hedge ratio went from positive to negative.
- Pairs that flipped hit the stop about 80% of the time.
- Other examples of flipped pairs: Oracle and ServiceNow, Broadcom and Intel, Micron and Texas Instruments.

---

## 8. Three ideas to fix it

**Say:**
So we came up with three ideas.

First, friendly groups. Only trade the four sub-industries that made money and aren't zero-sum: the two oil groups, home improvement, and hospital equipment.

Second, a deeper bench. The S&P 100 only gives us a handful of pairs in each group, so take the 20 biggest companies in each group out of the whole market. More pairs to choose from means we're less likely to pick a pair whose relationship is just a coincidence.

Third, pair across the chain. Instead of pairing competitors, pair companies that do business with each other.

**Notes:**
- Home improvement means Home Depot and Lowe's, which honestly are rivals. They just happened to work. Be upfront about that if asked.
- **Be honest about this one:** we picked the "friendly" groups after seeing Attempt 1's results over the same 20 years. That's a form of looking ahead. It's part of why we audit the winners on slide 11 and don't just trust the Sharpe.
- We also tried the top 50 per group instead of the top 20. It was worse (Sharpe −0.10). The smaller companies are fragile, with more buyouts, FDA surprises and single-basin drillers, and 3.5 times more delistings mid-trade. The top 20 is the sweet spot.

---

## 9. The energy chain

**Say:**
Here's what we mean by the chain, using energy. Oilfield services companies like Schlumberger and Halliburton get paid to drill. Producers like EOG, Conoco and Hess pump the crude. Refiners like Valero, Marathon and Phillips 66 buy that crude and turn it into gasoline and diesel.

They all move with oil and energy demand, but they aren't fighting over the same customers. They're each other's customers. So when the gap between them stretches, there's no "one of them won" story keeping it apart.

It's kind of like the crack spread, which is the gap between what crude costs and what refined products sell for. When that margin gets too wide or too narrow, refiners change how much they run and drillers change how many rigs they use, and things get pulled back. Pairing a producer against a refiner is a bit like trading that spread through the stocks. We didn't actually test how closely our returns follow the real crack spread, so it's an analogy, not a result.

**Notes:**
- Crack spread: the common "3-2-1" version is 3 barrels of crude → 2 of gasoline + 1 of diesel. The refiner's margin is the product price minus the crude cost. You can trade it with oil futures.
- Integrated majors (Exxon, Chevron) do every step, so they sit in the middle of the chain.
- Rule used: both stocks from the 4 energy sub-industries (services, integrated, E&P, refining), top 20 each, and the two must be from **different** sub-industries.
- The counterargument, in case someone raises it: when crude spikes, producers win and refiners pay more for their input, so in the short run they're partly opposite bets. What holds them together over time is overall energy demand, plus margins that can't stay extreme forever.

---

## 10. 21 backtests, three apparent winners

**Say:**
We ran 21 versions in total: different universes, S&P 100 against S&P 500 against our top-20 lists, 12-month against 24-month formation, and different ways of grouping companies. This chart shows the main ones.

Most of them hover around zero or lose money. Three look like winners at the top: hospital equipment, the friendly core four, and the energy chain.

But when you run 21 tests, something is going to look good just by luck. So before believing any of them, we dug in.

**Notes:**
- The S&P 500 cross-sub-industry version across all sectors was terrible (−0.31). Most sectors are catch-alls with no shared driver. Materials pairs gold miners with cardboard box makers and paint stores, so the test just finds coincidences.
- Oil rivals only, within the same sub-industry: −0.02. The energy chain across sub-industries: +0.39. Same companies, different pairing rule. That's the key contrast.
- 24-month formation made things worse on the big pools. The frozen hedge ratio gets stale.
- The S&P 100 core-4 version actually had a +0.47 Sharpe, but on about 1.5 pairs per period. Too few trades to mean anything, so it's not on the chart.

---

## 11. Two of them were one stock

**Say:**
I always like to look at the ten best and ten worst trades, to see whether they make sense or whether something broke. Two of our three winners turned out to be mostly one stock: NovoCure.

NovoCure is a cancer-treatment device company. In the first half of 2023 it got paired with a lot of other medical device companies at once: Teleflex, Abbott, Medtronic, Intuitive Surgical and more. Its price fell away from the others, so we went long NovoCure in all of those pairs. Then it bounced back hard and every one of them paid off together. All ten of the core four's best trades were NovoCure in that one half-year.

Take NovoCure out and the core four drops from plus 17% to minus 13%. Hospital equipment goes negative too. So that wasn't a strategy, it was one lucky bet copied 17 times.

Does energy have the same problem? No. We took out its biggest single stock, and it still made 21%.

**Notes:**
- NovoCure was in 17 slots at the same time and made +32% for the whole portfolio in one half-year.
- Hospital equipment: +12.7% → −16.6% without NovoCure.
- In the audit we removed the top stock and refilled the slots with the next-best pairs, keeping everything else the same.
- Energy without its top stock: +21.5%, Sharpe 0.23, still over 1,000 trades.
- Correction to the rough version: we were **long** NovoCure in most of those trades (it was the cheap leg), not short.

---

## 12. Capping any one stock

**Say:**
To be really sure no single oil stock was carrying everything, we limited how many pairs one stock can be in at the same time: at most five, four, or three.

Performance comes down a bit as the limit gets tighter, which you'd expect. But it doesn't collapse, and every version still clearly beats the S&P 100 baseline. It still works. And notice it isn't oil companies paired with each other that work. It's companies across the chain: a supplier paired with its customer.

**Notes:**
- Sharpe: no cap 0.39, max 5 → 0.33, max 4 → 0.27, max 3 → 0.21.
- Worst drawdown actually gets a little better with a cap: −11.9% → about −10.2%.

---

## 13. Inside the energy chain

**Say:**
This breaks the energy chain into its links. The best one is oilfield services paired with refiners, then producers with refiners. Five of the six links made money.

And it didn't fade over time. It made about 22% in the first decade and 18% in the second, and 24 of the 40 half-years were positive.

**Notes:**
- By link: services–refiners +20.4%, producers–refiners +13.7%, integrated–refiners +4.8%, integrated–producers +2.8%, services–integrated +2.4%, services–producers −4.4%.
- The one loser, services against producers, is also a supplier and customer, so the story isn't perfect. Our guess: drilling budgets swing harder than producer stock prices, so that gap is noisier. That's a guess, not something we tested.
- Refiners show up in all three of the top links. Refiners are the "other side" of crude.
- 1,059 trades across 649 different pairs.

---

## 14. Hess and Valero, March 2020

**Say:**
Here's a real energy trade. Hess, a producer, and Valero, a refiner. They were cointegrated through 2019. Then COVID hit in March 2020 and oil crashed. The spread went past minus two sigma twice, so we went long Hess and short Valero.

Unlike Apple and Dell, this one came back both times. The first trade made 8% in about two weeks, the second made 20% over about seven weeks.

**Notes:**
- The grey part of the bottom line is the 2019 test window. The dark part is the trading window.
- Holding periods: 10 trading days and 48 trading days.
- These returns are on the pair itself, not the whole portfolio. Each pair is one 5% slot.

---

## 15. Through three crashes

**Say:**
Here's the drawdown compared to just holding the S&P 500. The market fell 56% in 2008, about a third in COVID, and about a quarter in 2022. The energy chain's worst drop over the whole 20 years was 12%. Its beta to the market is basically zero, 0.01. It just doesn't care what the market is doing.

**Notes:**
- SPY drawdowns: −56.4% (2008), −33.7% (2020), −24.5% (2022).
- Beta 0.011 on daily returns. That makes sense, since every trade is long one stock and short another for the same dollars.

---

## 16. Added on top of SPY

**Say:**
Last thing. Since every pair is long and short the same dollar amount, it takes very little cash, so you can keep your money in the S&P 500 and run the pairs on top.

1x means adding the strategy as it is. 2.5x means running the pairs book two and a half times bigger. On its own the strategy is pretty calm, about 5% volatility a year against roughly 19% for the market, so scaling it up makes it matter more next to SPY.

Because it's uncorrelated with the market, adding it raises the Sharpe: from 0.55 for SPY alone to 0.62 with 1x, and 0.66 with 2.5x. In real life you'd run this as one sleeve next to other strategies, not by itself. But even this one strategy adds about 0.1 Sharpe. Not bad.

**Notes:**
- Caveat if asked: "self-financing" is the idealized version. In reality shorting needs margin and has borrow costs, and 2.5x means more gross exposure. So the 2.5x line is a best case.
- Using the more conservative max-4 capped version, SPY's Sharpe still goes up to 0.60.

---

## 17. Questions

**Say (optional wrap-up before questions):**
So, is pairs trading dead? Pairing rivals mostly is. But pairing companies across a supply chain still worked for us over 20 years. The other big lesson: always look inside your best results, because two of our three winners were one stock. Thanks, happy to take questions.

**Likely questions:**
- *Isn't this just data mining?* Partly a fair point. We ran 21 tests and chose the friendly groups after seeing data. That's why we did the single-stock audit and the caps, and why we're only confident in the one that survived both. It's also economically intuitive, and it worked in both decades.
- *What would you do next?* Check the energy returns against the real crack spread, size positions by volatility, and look for other supply chains, like chipmakers and chip equipment, or airlines and jet fuel.
- *Why 2 / 0 / 4 sigma?* They're the standard thresholds from the literature, chosen before we saw results. We tried other levels on the baseline and none of them made it positive.
- *Transaction costs realistic?* 5 bps per leg is fair for large caps. With zero costs the baseline still loses, so costs aren't driving the conclusion either way.
