"""Pull non-S&P500 CRSP dsf_v2 (2004-2025) for Top-60 companies per friendly GICS sub-industry."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import time
import pandas as pd
import requests

from src.data_pipeline import (
    DEFAULT_RAW_DIR,
    join_ccm_and_gics_on_keys,
    load_raw_bundle,
    prepare_clean_ccm,
    prepare_clean_hgic,
)

FRIENDLY_SUBS = [
    "10102010",  # Integrated Oil & Gas
    "10102020",  # Oil & Gas Exploration & Production
    "25504030",  # Home Improvement Retail
    "35101010",  # Health Care Equipment
    "10101020",  # Oil & Gas Equipment & Services
    "10102030",  # Oil & Gas Refining & Marketing
    "15101020",  # Diversified Chemicals
    "30101040",  # Consumer Staples Merchandise Retail / Hypermarkets
]

COLS = [
    "permno",
    "permco",
    "dlycaldt",
    "ticker",
    "dlyprc",
    "dlyret",
    "dlyretmissflg",
    "dlycap",
    "dlydelflg",
]


def main() -> None:
    t0 = time.time()
    raw = load_raw_bundle()
    snap = pd.read_parquet(DEFAULT_RAW_DIR / "crsp_rank_dates_2005_2025.parquet")
    clean_ccm = prepare_clean_ccm(raw.ccmxpf_linktable)
    clean_hgic = prepare_clean_hgic(raw.co_hgic)

    eq = snap[
        (snap["dlydelflg"] == "N")
        & (snap["securitytype"] == "EQTY")
        & (snap["sharetype"] == "NS")
        & (snap["issuertype"] == "CORP")
        & (snap["primaryexch"].isin(["N", "Q", "A"]))
        & (snap["dlycap"] > 0.0)
        & (snap["dlyprc"] >= 5.0)
    ].copy()

    keys = (
        eq[["permno", "dlycaldt"]]
        .drop_duplicates()
        .rename(columns={"dlycaldt": "d_eff"})
    )
    meta = join_ccm_and_gics_on_keys(keys, clean_ccm, clean_hgic).rename(
        columns={"d_eff": "dlycaldt"}
    )
    eq = eq.merge(meta, on=["permno", "dlycaldt"], how="left")
    sub_eq = eq[eq["gsubind"].isin(FRIENDLY_SUBS)].copy()

    ccap = (
        sub_eq.groupby(["dlycaldt", "permco"], as_index=False)["dlycap"]
        .sum()
        .rename(columns={"dlycap": "company_cap"})
    )
    sub_eq = sub_eq.merge(ccap, on=["dlycaldt", "permco"], how="left")
    reps = sub_eq.sort_values(
        ["dlycaldt", "permco", "dlycap", "permno"],
        ascending=[True, True, False, True],
    ).drop_duplicates(["dlycaldt", "permco"])

    # Top 60 per (rank_date, gsubind) leaves room for IPO/form_start drops when taking Top 50
    top60_permcos = set(
        reps.sort_values(
            ["dlycaldt", "gsubind", "company_cap", "permco"],
            ascending=[True, True, False, True],
        )
        .groupby(["dlycaldt", "gsubind"])
        .head(60)["permco"]
        .unique()
    )
    candidate_pms = sorted(
        set(sub_eq.loc[sub_eq["permco"].isin(top60_permcos), "permno"].unique())
    )
    sp500_pms = set(raw.dsf_v2["permno"].unique())
    to_pull = [int(p) for p in candidate_pms if int(p) not in sp500_pms]
    print(
        f"Identified {len(candidate_pms)} candidate PERMNOs ({len(sp500_pms & set(candidate_pms))} in S&P500 cache, {len(to_pull)} new to pull)."
    )

    env = dict(
        line.strip().split("=", 1)
        for line in open(".env", encoding="utf-8")
        if "=" in line and not line.startswith("#")
    )
    token = env["WRDS_TOKEN"].strip()
    tls = threading.local()

    def get_session() -> requests.Session:
        if not hasattr(tls, "session"):
            s = requests.Session()
            s.headers.update({"Authorization": f"Token {token}"})
            tls.session = s
        return tls.session

    def fetch_permno(pm: int) -> pd.DataFrame:
        url = f"https://wrds-api.wharton.upenn.edu/data/crsp.dsf_v2/?permno={pm}&limit=50000"
        for attempt in range(4):
            try:
                r = get_session().get(url, timeout=45)
                r.raise_for_status()
                rows = r.json()["results"]
                assert len(rows) < 50000, f"PERMNO {pm} hit 50k limit ({len(rows)})"
                if not rows:
                    return pd.DataFrame(columns=COLS)
                df = pd.DataFrame(rows)[COLS]
                df = df[
                    (df["dlycaldt"] >= "2004-01-02") & (df["dlycaldt"] <= "2025-12-31")
                ].copy()
                return df
            except Exception:
                if attempt == 3:
                    raise
                time.sleep(1.5 * (attempt + 1))
        raise RuntimeError(f"Unreachable for {pm}")

    chunks = []
    done = 0
    with ThreadPoolExecutor(max_workers=10) as pool:
        futs = {pool.submit(fetch_permno, pm): pm for pm in to_pull}
        for fut in as_completed(futs):
            df_pm = fut.result()
            if not df_pm.empty:
                chunks.append(df_pm)
            done += 1
            if done % 50 == 0 or done == len(to_pull):
                print(f"  Pulled {done}/{len(to_pull)} PERMNOs ({time.time() - t0:.1f}s)")

    out = pd.concat(chunks, ignore_index=True)
    out["permno"] = out["permno"].astype("int64")
    out["permco"] = out["permco"].astype("int64")
    out["dlycaldt"] = out["dlycaldt"].astype(str)
    out["ticker"] = out["ticker"].where(out["ticker"].notna(), None)
    out["dlyprc"] = pd.to_numeric(out["dlyprc"], errors="coerce").astype("float64")
    out["dlyret"] = pd.to_numeric(out["dlyret"], errors="coerce").astype("float64")
    out["dlyretmissflg"] = out["dlyretmissflg"].where(out["dlyretmissflg"].notna(), None)
    out["dlycap"] = pd.to_numeric(out["dlycap"], errors="coerce").astype("float64")
    out["dlydelflg"] = out["dlydelflg"].astype(str)

    out = out.sort_values(["permno", "dlycaldt"]).reset_index(drop=True)
    assert not out.duplicated(subset=["permno", "dlycaldt"]).any(), "Duplicate (permno, dlycaldt)"
    out_path = DEFAULT_RAW_DIR / "dsf_v2_friendly_extra_2004_2025.parquet"
    out.to_parquet(out_path, index=False)
    print(
        f"Saved {len(out):,} rows across {out['permno'].nunique()} PERMNOs -> {out_path} in {time.time() - t0:.1f}s"
    )


if __name__ == "__main__":
    main()
