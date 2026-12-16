"""Export every series the deck charts need into one parquet, so chart styling can iterate without re-running backtests."""
from __future__ import annotations

import importlib.util
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / ".scratch"))

from src.data_pipeline import DEFAULT_PROCESSED_DIR  # noqa: E402
from src.strategy import filter_superset_screens_by_grouping, fit_ols_spread, run_backtest  # noqa: E402
from collections import Counter  # noqa: E402
from src.strategy import N_SLOTS  # noqa: E402


def cap_screens_per_permno(screens, max_per_ticker):
    """Keep best-p pairs in order, skipping any pair whose ticker already fills max_per_ticker slots."""
    sort_key = lambda r: (r["eg_pvalue"], r["min_permno"], r["max_permno"])
    out = {}
    for pid, (quals, n_cand, n_iso) in screens.items():
        counts, kept = Counter(), []
        for rec in sorted(quals, key=sort_key):
            pa, pb = int(rec["permno_a"]), int(rec["permno_b"])
            if counts[pa] < max_per_ticker and counts[pb] < max_per_ticker:
                kept.append(rec)
                counts[pa] += 1
                counts[pb] += 1
                if len(kept) == N_SLOTS:
                    break
        out[pid] = (kept, n_cand, n_iso)
    return out


def main() -> None:  # guarded: run_backtest(max_workers=10) spawns processes that re-import this file
    spec = importlib.util.spec_from_file_location("exp", str(ROOT / ".scratch" / "run_friendly_and_cross_experiments.py"))
    exp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(exp)

    # Cache of the Top-20 universe, panel and gsector screens. Needs pandas 2.2 + numpy < 2.3 (numpy 2.4 segfaults on its datetimes).
    with open(ROOT / ".scratch" / "top20_screens_cache.pkl", "rb") as f:
        u_top20, panel, scr_gsec = pickle.load(f)
    scr_gsub = filter_superset_screens_by_grouping(u_top20, scr_gsec, "gsubind")

    base = pd.read_csv(ROOT / "outputs" / "tables" / "daily_returns.csv")
    out = pd.DataFrame({"date": base["date"].astype(str),
                        "sp100": base["portfolio_excess_ret"], "spy": base["spy_excess_ret"]})


    def sub(u, scr, grp):
        return exp.filter_universe_subset_screens(u, scr, grp)


    u_core4 = u_top20[u_top20["gsubind"].isin(exp.CORE4_FRIENDLY)].copy()
    u_core4_x = u_core4[u_core4["permno"] != 15789].copy()  # NVCR
    u_hce = u_top20[u_top20["gsubind"] == "35101010"].copy()
    u_oil4 = u_top20[u_top20["gsubind"].isin(exp.OIL_ALL4)].copy()
    scr_en = exp.filter_cross_subindustry_screens(u_oil4, sub(u_oil4, scr_gsec, "gsector"))

    runs = {
        "core4": (u_core4, "gsubind", sub(u_core4, scr_gsub, "gsubind")),
        "core4_ex_nvcr": (u_core4_x, "gsubind", sub(u_core4_x, scr_gsub, "gsubind")),
        "hce": (u_hce, "gsubind", sub(u_hce, scr_gsub, "gsubind")),
        "en_unc": (u_oil4, "gsector", scr_en),
        "en_m5": (u_oil4, "gsector", cap_screens_per_permno(scr_en, 5)),
        "en_m4": (u_oil4, "gsector", cap_screens_per_permno(scr_en, 4)),
        "en_m3": (u_oil4, "gsector", cap_screens_per_permno(scr_en, 3)),
    }
    for name, (u, grp, scr) in runs.items():
        bt = run_backtest(u, panel, name, grp, precomputed_screens=scr)
        r = bt.daily_df["portfolio_excess_ret"].to_numpy(dtype="float64")
        assert len(r) == len(out), (name, len(r), len(out))
        out[name] = r
        print(name, f"SR={np.mean(r) / np.std(r, ddof=1) * np.sqrt(252):+.3f}", flush=True)
    out.to_parquet(ROOT / ".scratch" / "deck_series.parquet")

    # Price paths for the three single-trade stories (total-return indices)
    p = pd.read_parquet(DEFAULT_PROCESSED_DIR / "panel_2005_2025.parquet", columns=["date", "permno", "tr_index"])
    legs = {"PEP": 13856, "KO": 11308, "AAPL": 14593, "DELL": 11081}
    px = p[p["permno"].isin(legs.values())].pivot(index="date", columns="permno", values="tr_index")
    px.columns = [{v: k for k, v in legs.items()}[c] for c in px.columns]
    hv = panel[panel["permno"].isin([28484, 85269])].pivot(index="date", columns="permno", values="tr_index")
    hv.columns = ["HES" if c == 28484 else "VLO" for c in hv.columns]
    px = px.join(hv, how="outer")
    px.index = px.index.astype(str)
    px.to_parquet(ROOT / ".scratch" / "deck_prices.parquet")
    # HES/VLO frozen 2019 spread fit, saved for the trade chart
    f = px.loc["2019-01-02":"2019-12-30", ["HES", "VLO"]].dropna()
    g, c, s = fit_ols_spread(np.log(f["HES"].to_numpy()), np.log(f["VLO"].to_numpy()))
    pd.Series({"gamma": g, "c": c, "sigma": s}).to_json(ROOT / ".scratch" / "deck_hesvlo_fit.json")
    print("done")


if __name__ == "__main__":
    main()
