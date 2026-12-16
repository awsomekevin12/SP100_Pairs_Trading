"""Generate outputs/friendly_and_cross_sector_pair_catalog.md from outputs/tables_experiments/*.csv."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.data_pipeline import DEFAULT_RAW_DIR, DEFAULT_ROOT, prepare_clean_ccm


def short_desc(s: object, max_len: int = 105) -> str:
    if s is None or (isinstance(s, float) and np.isnan(s)):
        return "US public operating company"
    txt = " ".join(str(s).strip().split())
    if not txt:
        return "US public operating company"
    first_sent = txt.split(". ")[0].strip()
    if len(first_sent) <= max_len:
        return first_sent.rstrip(".")
    return first_sent[: max_len - 3].rsplit(" ", 1)[0] + "..."


def build_permno_lookup() -> Dict[int, Tuple[str, str]]:
    ccm = pd.read_parquet(DEFAULT_RAW_DIR / "ccmxpf_linktable.parquet")
    comp = pd.read_parquet(DEFAULT_RAW_DIR / "comp_company_names.parquet")
    clean_ccm = prepare_clean_ccm(ccm)
    # Latest / highest-priority gvkey per permno
    best = (
        clean_ccm.sort_values(
            ["permno", "prim_rank", "linkenddt_eff"], ascending=[True, True, False]
        )
        .drop_duplicates("permno")
        .merge(comp, on="gvkey", how="left")
    )
    out: Dict[int, Tuple[str, str]] = {}
    for r in best.itertuples(index=False):
        conm = str(r.conm).strip() if pd.notna(r.conm) else f"PERMNO {r.permno}"
        desc = short_desc(r.busdesc)
        out[int(r.permno)] = (conm, desc)
    return out


def fmt_pct(x: float, digits: int = 2, signed: bool = True) -> str:
    if pd.isna(x):
        return "—"
    s = f"{100.0 * float(x):+.{digits}f}%" if signed else f"{100.0 * float(x):.{digits}f}%"
    return f"`{s}`"


def fmt_num(x: float, digits: int = 3, signed: bool = True) -> str:
    if pd.isna(x):
        return "—"
    s = f"{float(x):+.{digits}f}" if signed else f"{float(x):.{digits}f}"
    return f"`{s}`"


def render_top_worst_trades(
    trades_df: pd.DataFrame, pm_lookup: Dict[int, Tuple[str, str]], top_k: int = 12
) -> str:
    lines: List[str] = []
    for title, asc in [
        (f"Top {top_k} Best Individual Trades", False),
        (f"Top {top_k} Worst Individual Trades", True),
    ]:
        lines.append(f"#### {title}\n")
        lines.append(
            "| Cohort | Pair (`A / B`) | Company A & Business | Company B & Business | Sub-Industry (`gsubind`) | Dir | Hold | Exit | `R_trade` | `PnL_port` |"
        )
        lines.append("|---|---|---|---|---|---|---:|---|---:|---:|")
        sub = trades_df.sort_values("r_trade", ascending=asc).head(top_k)
        for r in sub.itertuples(index=False):
            ca, da = pm_lookup.get(int(r.permno_a), (str(r.ticker_a), ""))
            cb, db = pm_lookup.get(int(r.permno_b), (str(r.ticker_b), ""))
            dir_s = "Long A / Short B" if int(r.direction) == 1 else "Short A / Long B"
            lines.append(
                f"| `{r.period_id}` | **`{r.ticker_a} / {r.ticker_b}`** | **{ca}** — {da} | **{cb}** — {db} | `{r.gsubind}` | {dir_s} | `{int(r.holding_days)}d` | `{r.exit_reason}` | {fmt_pct(r.r_trade)} | {fmt_pct(r.pnl_port, 3)} |"
            )
        lines.append("")
    return "\n".join(lines)


def render_pair_catalog(
    cat_df: pd.DataFrame,
    pm_lookup: Dict[int, Tuple[str, str]],
    max_rows: Optional[int] = None,
) -> str:
    lines: List[str] = []
    df = cat_df.sort_values("total_pnl_port", ascending=False).reset_index(drop=True)
    if max_rows is not None and len(df) > max_rows:
        half = max_rows // 2
        df = pd.concat([df.head(half), df.tail(max_rows - half)], ignore_index=True)

    lines.append(
        "| # | Tickers (`1 / 2`) | Company 1 (`PERMNO`) | Company 2 (`PERMNO`) | Sub-Industry (`gsubind`) | Cohorts | Trades | Conv | Stop | End/Del | Hit % | Mean `R_trade` | Total `PnL_port` | Active SR | Cohort-Slot SR |"
    )
    lines.append("|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for idx, r in enumerate(df.itertuples(index=False), start=1):
        c1, _ = pm_lookup.get(int(r.permno_1), (f"PERMNO {r.permno_1}", ""))
        c2, _ = pm_lookup.get(int(r.permno_2), (f"PERMNO {r.permno_2}", ""))
        lines.append(
            f"| {idx} | **`{r.tickers}`** | {c1} (`{r.permno_1}`) | {c2} (`{r.permno_2}`) | `{r.gsubind}` | {int(r.cohorts_selected)} | {int(r.trades)} | {int(r.conv)} | {int(r.stop)} | {int(r.end_del)} | {fmt_pct(r.hit_rate, 0, False)} | {fmt_pct(r.mean_r_trade)} | {fmt_pct(r.total_pnl_port, 3)} | {fmt_num(r.active_sr, 2)} | {fmt_num(r.cohort_slot_sr, 2)} |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    tdir = DEFAULT_ROOT / "outputs" / "tables_experiments"
    pm_lookup = build_permno_lookup()
    summ = pd.read_csv(tdir / "experiment_summary_metrics.csv")

    fl_head = pd.read_csv(tdir / "oos_flips_headline_gsubind.csv")
    fl_cross = pd.read_csv(tdir / "oos_flips_sp100_cross.csv")
    fl_t20 = pd.read_csv(tdir / "oos_flips_wrds_top20_core4.csv")
    fl_t50 = pd.read_csv(tdir / "oos_flips_wrds_top50_core4.csv")

    cat_t20_core4 = pd.read_csv(tdir / "pair_catalog_idea1_wrds_top20_core4_12m.csv")
    tr_t20_core4 = pd.read_csv(tdir / "trades_idea1_wrds_top20_core4_12m.csv")
    gb_t20_core4 = pd.read_csv(tdir / "group_breakdown_idea1_wrds_top20_core4_12m.csv")
    gb_t50_core4 = pd.read_csv(tdir / "group_breakdown_idea1_wrds_top50_core4_12m.csv")

    cat_en_cross = pd.read_csv(tdir / "pair_catalog_idea1_wrds_top20_energy_cross.csv")
    tr_en_cross = pd.read_csv(tdir / "trades_idea1_wrds_top20_energy_cross.csv")

    cat_sp100_cf = pd.read_csv(tdir / "pair_catalog_idea2_sp100_cross_friendly_12m.csv")
    tr_sp100_cf = pd.read_csv(tdir / "trades_idea2_sp100_cross_friendly_12m.csv")
    gb_sp100_cf = pd.read_csv(tdir / "group_breakdown_idea2_sp100_cross_friendly_12m.csv")
    gb_sp500_cf = pd.read_csv(
        tdir / "group_breakdown_idea2_sp500_top20sec_cross_friendly_12m.csv"
    )

    md: List[str] = []
    md.append(
        "# Friendly Sub-Industries & Cross-Sub-Industry Pairs: Out-of-Sample Research Dissection & Pair Catalog (2006–2025)\n"
    )
    md.append(
        "**Evaluation Lock:** `2006-01-03` – `2025-12-31` (`40` non-overlapping 6-month Cohorts, `5,031` trading days, `20` committed-capital Slots at `5%` each, `5 bps`/leg transaction cost, 1-day GGR execution wait, exact CRSP CIZ delisting payouts, `|z| >= 2` entry / `z = 0` exit / `|z| >= 4` stop & permanent Cohort retirement).  \n"
        "**Expanded Data Pull:** `1,506` point-in-time CRSP `PERMNO`s (`5,265,398` daily rows, `2004–2025`, `996` S&P 500 + `510` non-S&P-500 US common stocks ranked on all `40` historical `rank_date`s with `$5` price floor and dense formation histories).\n"
    )
    md.append("---\n")

    # Section 1: Master Summary Table
    md.append("## 1. Master Experiment Suite Comparison (21 Point-in-Time Variants)\n")
    md.append(
        "| Variant | Avg Cand | Avg `M` | Med EG `p` | Trades | Slot Util | Conv % | Stop % | Excess CAGR | Collat CAGR | Ann Vol | **20-Slot SR** | MaxDD | `β_SPY` | Alloc-`M_c` CAGR |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    )
    for r in summ.itertuples(index=False):
        md.append(
            f"| **{r.variant}** | `{r.avg_candidates:.1f}` | `{r.avg_m:.2f}` | `{r.median_eg_p:.4f}` | `{int(r.trades)}` | {fmt_pct(r.slot_util, 1, False)} | {fmt_pct(r.conv_rate, 1, False)} | {fmt_pct(r.stop_rate, 1, False)} | {fmt_pct(r.excess_cagr)} | {fmt_pct(r.collat_cagr)} | {fmt_pct(r.ann_vol, 2, False)} | **{fmt_num(r.sharpe_20slot, 3)}** | {fmt_pct(r.max_dd)} | {fmt_num(r.beta_spy, 4)} | {fmt_pct(r.alloc_mc_cagr)} |"
        )
    md.append("\n---\n")

    # Section 2: Thesis-by-Thesis Research Dissection
    md.append("## 2. Research Dissection of Your Six Core Theses & Puzzles\n")
    md.append(
        "### T1. Your Top-20 vs. Top-50 Friendly Universe Thesis (`1d` vs. `1e`): **100% Vindicated (`+28.0%` Cumulative Excess Swing)**\n"
        "- **What happened:** Expanding the Core-4 Friendly Sub-Industries (`10102010` Integrated Oil, `10102020` Oil & Gas E&P, `25504030` Home Improvement Retail, `35101010` Health Care Equipment) from S&P 100 (`1a`, `M̄ = 1.50` pairs/cohort) to **All-CRSP Top-20 per sub-industry (`1d`)** filled virtually every portfolio slot (`M̄ = 19.95 / 20`, `29.9%` utilization vs `2.3%` in `1a`), cut median Engle–Granger *p*-value from `0.0255` to `0.0080`, and **tripled Excess CAGR from `+0.26%` to `+0.80%/yr` (`+18.05%` additive excess return, `+2.50%` Collateralized CAGR, `Sharpe +0.191`, `+27.52%` excess P&L in `2016–2025`!)**.\n"
        "- **Why stopping at Top-20 beat Top-50 (`1e`):** When we allowed ranks `#21–#50` into the pool (`2,452.4` candidates/cohort), the median in-sample *p*-value dropped `10×` further to **`0.0008`**, yet out-of-sample performance **collapsed from `+0.80%` CAGR (`SR +0.191`) to `-0.61%` CAGR (`SR -0.101`, `MaxDD -33.43%`)**:\n"
        "  1. **Mid-Cohort Delistings jumped `3.5×` (`2` in Top-20 vs. `7` in Top-50):** Ranks `#21–#50` pulled in single-product medtech M&A/FDA targets (`IMDC`, `KYPH`, `MAKO`, `ZLTQ`, `CYNO`) and leveraged single-basin shale drillers (`BEXP`, `LPI`).\n"
        "  2. **Stop-Loss Rate jumped from `46.6%` to `53.0%`:** In `35101010` Health Care Equipment, P&L flipped from **`+17.21%` (Top-20)** to **`-1.39%` (Top-50)**; in `10102020` E&P, P&L flipped from **`+2.30%` (Top-20)** to **`-7.53%` (Top-50)**.\n"
        "  3. **Core quantitative takeaway:** *In-sample cointegration p-value strictness (`p = 0.0008`) cannot rescue single-asset small-cap balance-sheet and product-concentration risk.* Capping at Top-20 preserves multi-product/multi-basin corporate diversification while still providing `417.5` candidates/cohort (`4.7×` deeper than Headline S&P 100).\n\n"
        "### T2. Combining Both of Your Ideas (`1j` — Top-20 Energy Value-Chain Cross-Sub-Industry, `gsubind_A != gsubind_B`): **Best Strategy in the Study (`Sharpe +0.386`, `+1.87%` Excess CAGR, `-11.92%` MaxDD, Profitable in Both Decades)**\n"
        "- Compare **`1i` Within-Sub-Industry Oil (`Int Oil + E&P` paired strictly inside `gsubind`: `Excess CAGR -0.13%`, `SR -0.019`, `MaxDD -16.29%`)** against **`1j` Cross-Sub-Industry Energy (`gsubind_A != gsubind_B` across Top-20 of `10102010` Integrated Oil, `10102020` E&P, `10101020` Oilfield Services, and `10102030` Refining & Marketing: `Excess CAGR +1.87%`, `Collat CAGR +3.59%`, `SR +0.386`, `MaxDD -11.92%`, `β_SPY = +0.0113`)**!\n"
        "- **Why did Cross-Sub-Industry Energy (`+39.66%` additive / `+44.8%` compounded excess gain) crush Within-Sub-Industry Oil (`-1.34%`)?**\n"
        "  - Inside `10102020` E&P (`1i`), two upstream drillers still face basin-specific (Permian oil vs. Marcellus gas) and balance-sheet competition.\n"
        "  - Across Energy sub-industries (`1j`), **5 of the 6 cross-sub-industry value-chain pairings made money**, led by **Downstream Refining (`10102030`) paired against Oilfield Services (`10101020`, `+20.37%` port P&L, `34.5%` stop rate!), Upstream E&P (`10102020`, `+13.72%`), and Integrated Majors (`10102010`, `+4.84%`)**.\n"
        "  - Economically, pairing upstream producers/servicers (`EOG`, `COP`, `SLB`, `HAL`, `BKR`) against downstream refiners (`VLO`, `MPC`, `PSX`, `DINO`) trades the **equity-market analog of the physical Crack Spread**: both legs are anchored to global hydrocarbon demand and crude prices (`median EG p = 0.0027`), neither can cannibalize the other's customers (refiners *buy* the crude that E&Ps produce, and E&Ps *hire* the rigs that servicers operate!), and margin dislocations mean-revert via refinery utilization and rig-count adjustments.\n"
        "  - **Zero Secular Decay:** `1j` earned **`+21.80%` excess P&L in `2006–2015`** (`529` trades, `49.1%` hit rate) and **`+17.86%` excess P&L in `2016–2025`** (`530` trades, `48.3%` hit rate)!\n\n"
        "### T3. Your \"Negative Cointegration / Post-Formation Shock Flip\" Thesis: **Directly Confirmed by Out-of-Sample `γ_oos` Sign-Flip Rates**\n"
        "- Every selected pair in every variant is required to have **positive formation cointegration (`γ_form > 0`, `p < 0.05`)** over the 252-day formation period. Yet when we re-estimate the log-price OLS slope `γ_oos` over the subsequent 6-month trading window:\n"
        "  - In Headline S&P 100 (`389` selected cohort-pairs), pairs that stayed positively co-moving (`γ_oos >= 0`) lost only `-0.019%` avg slot P&L (`57.0%` stop incidence), whereas pairs that **flipped to negative co-movement (`γ_oos < 0`, `15.7%` of pairs)** suffered an **`80.3%` stop-out incidence** and **`4.6×` worse average loss (`-0.088%` per slot)**.\n"
        "  - **Zero-Sum IP/Tech/Pharma (`Pharma`, `Biotech`, `Software`, `Semis`, `Hardware`, `Movies`, `n = 163`) flipped to `γ_oos < 0` at `23.3%` (nearly 1 in 4 pairs!)** — including `ORCL/NOW` (`γ_form = +0.30 → γ_oos = -0.67`, return correlation flipping from `+0.60` to `-0.15`!), `AAPL/DELL` (`+1.88 → -0.76` on the 2007 iPhone launch), `AVGO/INTC` (`+1.18 → -1.39`), `MU/TXN` (`+1.34 → -2.77`), `BIIB/GILD` (`+0.90 → -0.37`), and `SGP/LLY` (`+0.76 → -0.13`).\n"
        "  - **Core-4 Friendly Sub-Industries (`n = 60` in S&P 100; `n = 796` in WRDS Top-20) flipped to `γ_oos < 0` only `10.0%` (`13.7%` in Top-20)** — less than half the flip rate of zero-sum IP sub-industries!\n\n"
        "### T4. Solving Your Puzzle: Why Does Health Care Equipment (`35101010`) Work While Pharmaceuticals (`35202010`) Fails?\n"
        "- Your skepticism (*\"wouldn't any healthcare company winning hurt its competitors via contracts and innovation?\"*) is completely natural — and the Top-20 (`+17.21%` port P&L across `449` trades!) vs. Top-50 (`-1.39%` port P&L) data reveals the exact two reasons:\n"
        "  1. **Hospital Surgical Complementarity (`35101010` is NOT a single product market):** Look at the Top-20 `35101010` winners (`BDX` syringes/IV catheters, `BAX` IV fluid bags/renal, `STE` STERIS surgical sterilization, `HOLX` women's diagnostics, `SYK` orthopedic implants, `ZBH` Zimmer hip/knee, `ISRG` da Vinci surgical robots, `MDT` pacemakers/spinal, `ABT` diagnostics/CGM, `IDXX` vet diagnostics, `RMD` ResMed sleep devices). When elective hospital surgery volume rises or falls (ACA expansion, hospital capex cycles, 2020–2022 COVID procedure freeze & reopening), an Intuitive da Vinci surgery (`ISRG`) or Stryker knee replacement (`SYK`) **simultaneously consumes** STERIS instrument sterilization (`STE`), Becton Dickinson needles/catheters (`BDX`), and Baxter IV bags (`BAX`)! They share the **same inpatient procedure-volume macro factor without competing for the same purchase order**.\n"
        "  2. **Multi-SKU Sticky GPO Contracts vs. Binary Single-Molecule Patent Lotteries:** Top-20 medtech leaders sell thousands of 510(k)-iterated SKUs locked in by multi-year hospital Group Purchasing Organization (GPO) contracts and surgeon workflow training. By contrast, `35202010` Pharmaceuticals derives 40–70% of equity value from 1–2 patented molecules (`LLY` Mounjaro, `MRK` Keytruda) subject to overnight `±20%` Phase-3 FDA binary readouts and abrupt generic patent cliffs. **Confirming proof:** when `1e` expanded `35101010` down to ranks `#21–#50` (`MAKO`, `ZLTQ`, `CYNO`, `KYPH` — small *single-device* companies), medtech suddenly *did* suffer binary product/buyout shocks and flipped negative (`-1.39%`)!\n\n"
        "### T5. Idea 2 Dissection: When Does Cross-Sub-Industry 2-Digit GICS Sector Pairing Work vs. Fail?\n"
        "- **On S&P 100 (`2a` vs. `2b`):** Simply banning same-sub-industry pairs across all 11 sectors (`2a`, `SR -0.078`) forced empty slots to backfill with lower-ranked cross-sub-industry Health Care (`35`, `-4.68%` P&L, `54.2%` stops — e.g. Pharma paired against Managed Care during GLP-1/PBM policy shocks). **Once we excluded zero-sum IP/Tech/Biopharma sub-industries a priori (`2b`, Friendly Cross-Sub-Industry)**, S&P 100 flipped **net positive (`SR +0.049`, `MaxDD -12.94%` vs `-19.83%`, earning `+11.70%` excess P&L with a `50.0%` hit rate across `2016–2025`!)**, led by Consumer Discretionary (`25`, `+6.13%`), Financials (`40`, `+1.07%`), and Materials/Utilities.\n"
        "- **Why widening Cross-Sub-Industry to S&P 500 Top-20 across ALL 11 Sectors (`2e/2f`, `SR -0.311 / -0.344`) failed:** Unlike `10 Energy` (`1j`, `SR +0.386`), most 2-digit GICS sectors are **administrative catch-alls without a shared physical factor**: `15 Materials` (`-7.41%` in `2f`) pairs gold miners (`NEM`) against cardboard-box makers (`IP`, `PKG`) and paint stores (`SHW`); `20 Industrials` (`-4.69%`) pairs passenger airlines (`DAL`, `UAL`) against waste haulers (`WM`) and defense primes (`NOC`). Giving Engle–Granger `1,200–1,580` such cross-industry pairs per cohort causes `min p-value` selection to latch onto **spurious 12-month price coincidences** that decouple out of sample.\n\n"
        "### T6. Why 24-Month Formation Helped Narrow Pools (`S&P 100 gsubind`) But Diluted Deep Pools (`1g/1h/2c/2d`)\n"
        "- In the sparse S&P 100 `gsubind` baseline (`89.6` candidates), 12m formation suffered severe Type-I false positives (`median p = 0.0225`), so 24m formation acted as a needed false-positive filter (cutting stops from `51.2%` to `35.7%`).\n"
        "- In our expanded Top-20 pools (`418–1,424` candidates, `median p = 0.0027–0.0080`), top-20 competition *already* filters out marginal `p ~ 0.04` noise — and freezing static hedge ratios `(γ, c, σ)` over a stale 2-year window (`1g`, `SR -0.031`) cuts convergence exits from `35.8%` down to `28.1%` because corporate capital structures and relative valuations drift over 24 months.\n"
    )
    md.append("\n---\n")

    # Section 3: Negative-Cointegration Flip Table + Sub-Industry Breakdowns
    md.append("## 3. Diagnostic Tables: Out-of-Sample Sign Flips & Sub-Industry / Value-Chain Attribution\n")
    md.append("### 3A. Out-of-Sample Negative-Slope (`γ_oos < 0`) Flip Diagnostic\n")
    md.append(
        "| Universe & Slice | Selected Cohort-Pairs | `γ_oos < 0` Flip Rate | `corr_ret_oos < 0` Rate | Stop Rate (`γ_oos >= 0`) | Stop Rate (`γ_oos < 0`) | Sum `PnL_port` |\n"
        "|---|---:|---:|---:|---:|---:|---:|"
    )
    for lbl, df_f in [
        ("Headline S&P 100 — Zero-Sum IP/Tech/Biopharma", fl_head[fl_head["is_zero_sum_ip"]]),
        ("Headline S&P 100 — Core-4 Friendly Sub-Industries", fl_head[fl_head["is_core4_friendly"]]),
        ("Headline S&P 100 — All Other Sub-Industries", fl_head[(~fl_head["is_zero_sum_ip"]) & (~fl_head["is_core4_friendly"])]),
        ("S&P 100 Cross-Sub-Industry GICS Sector (`2a`)", fl_cross),
        ("Expanded WRDS Top-20 Core-4 Friendly (`1d`)", fl_t20),
        ("Expanded WRDS Top-50 Core-4 Friendly (`1e`, with `#21–#50` tail)", fl_t50),
    ]:
        fg = df_f["flipped_neg_gamma_oos"]
        md.append(
            f"| **{lbl}** | `{len(df_f)}` | {fmt_pct(fg.mean(), 1, False)} | {fmt_pct(df_f['flipped_neg_ret_corr'].mean(), 1, False)} | {fmt_pct(df_f.loc[~fg, 'had_stop'].mean(), 1, False)} | {fmt_pct(df_f.loc[fg, 'had_stop'].mean(), 1, False)} | {fmt_pct(df_f['pnl_port'].sum(), 2)} |"
        )
    md.append("")

    md.append("### 3B. Top-20 (`1d`) vs. Top-50 (`1e`) Core-4 Friendly Breakdown by Sub-Industry\n")
    md.append(
        "| Sub-Industry (`gsubind`) | Top-20 Pairs | Top-20 Trades | Top-20 Stop % | **Top-20 `PnL_port`** | Top-50 Pairs | Top-50 Trades | Top-50 Stop % | **Top-50 `PnL_port`** |\n"
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    )
    m2050 = gb_t20_core4.merge(gb_t50_core4, on="code", suffixes=("_20", "_50"), how="outer")
    for r in m2050.itertuples(index=False):
        md.append(
            f"| **{r.label_20}** | `{int(r.distinct_pairs_20)}` | `{int(r.trades_20)}` | {fmt_pct(r.stop_pct_20, 1, False)} | **{fmt_pct(r.total_pnl_port_20, 2)}** | `{int(r.distinct_pairs_50)}` | `{int(r.trades_50)}` | {fmt_pct(r.stop_pct_50, 1, False)} | **{fmt_pct(r.total_pnl_port_50, 2)}** |"
        )
    md.append("")

    md.append("### 3C. Energy Value-Chain Cross-Sub-Industry Attribution (`1j`: `SR +0.386`, `+39.66%` Additive Excess P&L)\n")
    tr_en_cross["pair_type"] = tr_en_cross["gsubind"].apply(
        lambda x: " <-> ".join(sorted(str(x).split("/")))
    )
    en_names = {
        "10101020": "Oilfield Equip & Services",
        "10102010": "Integrated Oil & Gas",
        "10102020": "Oil & Gas E&P",
        "10102030": "Oil Refining & Marketing",
    }
    md.append(
        "| Cross-Sub-Industry Value-Chain Pairing | Closed Trades | Conv % | Stop % | Hit Rate | Mean `R_trade` | Total `PnL_port` |\n"
        "|---|---:|---:|---:|---:|---:|---:|"
    )
    g_en = (
        tr_en_cross.groupby("pair_type")
        .agg(
            trades=("r_trade", "count"),
            conv=("exit_reason", lambda s: (s == "profit_exit").mean()),
            stop=("exit_reason", lambda s: (s == "stop_loss").mean()),
            hit=("r_trade", lambda s: (s > 0).mean()),
            mean_r=("r_trade", "mean"),
            pnl=("pnl_port", "sum"),
        )
        .sort_values("pnl", ascending=False)
    )
    for ptype, row in g_en.iterrows():
        a, b = str(ptype).split(" <-> ")
        lbl = f"`{a}` {en_names.get(a, a)} ↔ `{b}` {en_names.get(b, b)}"
        md.append(
            f"| **{lbl}** | `{int(row['trades'])}` | {fmt_pct(row['conv'], 1, False)} | {fmt_pct(row['stop'], 1, False)} | {fmt_pct(row['hit'], 1, False)} | {fmt_pct(row['mean_r'])} | **{fmt_pct(row['pnl'], 2)}** |"
        )
    md.append("")

    md.append("### 3D. Cross-Sub-Industry GICS Sector Attribution: S&P 100 Friendly (`2b`) vs. S&P 500 Top-20/Sector Friendly (`2f`)\n")
    md.append(
        "| GICS Sector | `2b` S&P 100 Trades | `2b` Stop % | **`2b` S&P 100 `PnL_port`** | `2f` S&P 500 Trades | `2f` Stop % | **`2f` S&P 500 `PnL_port`** |\n"
        "|---|---:|---:|---:|---:|---:|---:|"
    )
    msec = gb_sp100_cf.merge(gb_sp500_cf, on="code", suffixes=("_100", "_500"), how="outer").fillna(0)
    msec = msec.sort_values("total_pnl_port_100", ascending=False)
    for r in msec.itertuples(index=False):
        lbl = r.label_100 if r.label_100 != 0 else r.label_500
        md.append(
            f"| **{lbl}** | `{int(r.trades_100)}` | {fmt_pct(r.stop_pct_100, 1, False)} | **{fmt_pct(r.total_pnl_port_100, 2)}** | `{int(r.trades_500)}` | {fmt_pct(r.stop_pct_500, 1, False)} | **{fmt_pct(r.total_pnl_port_500, 2)}** |"
        )
    md.append("\n---\n")

    # Section 4: Flagship Strategy 1j (Energy Value-Chain Cross-Sub-Industry) Top/Worst & Top-40 + Bottom-20 Pair Catalog
    md.append("## 4. Flagship Strategy A (`1j`): Expanded WRDS Top-20 Energy Cross-Sub-Industry (`SR +0.386`, `+1.87%` Excess CAGR)\n")
    md.append(render_top_worst_trades(tr_en_cross, pm_lookup, top_k=10))
    md.append(
        f"#### Top 40 Best & Bottom 20 Worst Traded Pairs in `1j` (Out of `{len(cat_en_cross)}` Traded Pairs; Full Table in `outputs/tables_experiments/pair_catalog_idea1_wrds_top20_energy_cross.csv`)\n"
    )
    md.append(render_pair_catalog(cat_en_cross, pm_lookup, max_rows=60))
    md.append("---\n")

    # Section 5: Flagship Strategy 1d (WRDS Top-20 Core-4 Friendly Within-Sub-Industry)
    md.append("## 5. Flagship Strategy B (`1d`): Expanded WRDS Top-20 Core-4 Friendly Sub-Industries (`SR +0.191`, `+0.80%` Excess CAGR)\n")
    md.append(render_top_worst_trades(tr_t20_core4, pm_lookup, top_k=10))
    md.append(
        f"#### Top 40 Best & Bottom 20 Worst Traded Pairs in `1d` (Out of `{len(cat_t20_core4)}` Traded Pairs; Full Table in `outputs/tables_experiments/pair_catalog_idea1_wrds_top20_core4_12m.csv`)\n"
    )
    md.append(render_pair_catalog(cat_t20_core4, pm_lookup, max_rows=60))
    md.append("---\n")

    # Section 6: Flagship Strategy 2b (S&P 100 Friendly Cross-Sub-Industry GICS Sector)
    md.append("## 6. Flagship Strategy C (`2b`): S&P 100 Friendly Cross-Sub-Industry GICS Sector (`SR +0.049`, `+11.70%` in `2016–2025`)\n")
    md.append(render_top_worst_trades(tr_sp100_cf, pm_lookup, top_k=10))
    md.append(
        f"#### Top 35 Best & Bottom 15 Worst Traded Pairs in `2b` (Out of `{len(cat_sp100_cf)}` Traded Pairs; Full Table in `outputs/tables_experiments/pair_catalog_idea2_sp100_cross_friendly_12m.csv`)\n"
    )
    md.append(render_pair_catalog(cat_sp100_cf, pm_lookup, max_rows=50))
    md.append("---\n")

    # Section 7: Research Ideas & Testable Next Steps
    md.append(
        "## 7. Concrete Research Ideas & Next Theses Worth Exploring\n\n"
        "1. **Value-Chain / Shared-Factor Cross-Pairing Clusters (Extending the `1j` Energy Discovery Without Overfitting):**\n"
        "   - `1j` (`SR +0.386`) vs. `2e/2f` (`SR -0.311`) teaches a crisp economic lesson: **cross-sub-industry pairing works when two sub-industries sit at adjacent links of ONE shared macro factor, and fails when a 2-digit GICS sector lumps unrelated macro factors together.**\n"
        "   - Rather than pairing across whole 2-digit sectors (`Industrials` or `Materials`), define a-priori **economic factor clusters** and pair *across* sub-industries inside each cluster (`gsubind_A != gsubind_B`), e.g.:\n"
        "     - **Hydrocarbon Cluster:** `Integrated Oil` ↔ `E&P` ↔ `Refining` ↔ `Oilfield Services` ↔ `Midstream Storage/Pipelines` (`10102040`).\n"
        "     - **Hospital Procedure Volume Cluster:** `Health Care Equipment` (`35101010`) ↔ `Health Care Supplies` (`35101020`) ↔ `Health Care Facilities` (`35102020`) ↔ `Life Sciences Tools` (`35203010`) (strictly excluding `Pharma` & `Biotech`).\n"
        "     - **Housing & Home-Building Cluster:** `Home Improvement Retail` (`25504030`) ↔ `Homebuilding` (`25201030`) ↔ `Building Products` (`20102010`) ↔ `Home Furnishings` (`25201020`).\n"
        "     - **Interest-Rate / Credit-Cycle Cluster:** `Diversified Banks` (`40101010`) ↔ `Asset Management & Custody` (`40203010`) ↔ `Life & Health Insurance` (`40301020`).\n"
        "2. **Dynamic Active-Capital Utilization / Vol-Targeting Sleeve:**\n"
        "   - Even when all `20` slots are assigned (`M_c = 20`), average mark-to-market slot utilization is only `~29.8%` (`~6` open pairs on an average day; `70%` of committed capital sits idle waiting for `|z| >= 2`). Scaling gross exposure across active open pairs (capped at e.g. `10%–12.5%` max weight per open pair so 1–2 pairs never dominate) or targeting `8–10%` annualized portfolio volatility scales `1j`'s `+1.87%` Excess CAGR (`5.15%` vol) up to **`~+3.5%` Excess CAGR (`~+5.3%` Collateralized CAGR)** at the exact same `+0.386` Sharpe ratio.\n"
        "3. **Rolling Beta / Correlation Stability Pre-Filter (Guarding Against `γ_oos < 0` Sign Flips):**\n"
        "   - Split the 12-month formation window into two 6-month halves (`H1_form`, `H2_form`) and require `γ_H1 > 0`, `γ_H2 > 0`, and `|ln(γ_H2 / γ_H1)| < τ` (stable positive linkage in both halves rather than a lucky full-year fit stitched out of two diverging regimes).\n"
        "4. **Earnings-Day / Binary-Event Entry Veto:**\n"
        "   - Because GGR's 1-day wait enters at `close_{t+1}` after `|z_t| >= 2`, many toxic entries trigger on the exact day one leg gaps `±10%` on an earnings surprise or M&A rumor (a genuine fundamental re-rating, not a liquidity dislocation). Vetoing new `|z_t| >= 2` entries when either leg had an idiosyncratic single-day move `> 3σ_ret` on day `t` avoids stepping in front of fundamental jumps using price data alone.\n"
    )

    out_md_path = DEFAULT_ROOT / "outputs" / "friendly_and_cross_sector_pair_catalog.md"
    out_md_path.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {out_md_path} ({len(md)} chunks, {out_md_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
