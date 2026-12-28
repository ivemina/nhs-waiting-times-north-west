"""Clean NHS England RTT full-extract ZIPs -> data/processed/rtt_clean.csv.

Input: data/raw/rtt/*.zip (37 files, Oct 2023-Oct 2026), each one CSV with
105 weekly waiting bands. We keep Part_2 (incomplete pathways = still waiting)
only, sum across commissioners to provider level, and compute:
  total incomplete, waiting <=18 weeks (first 18 bands),
  waiting >52 weeks (bands from 52-53 weeks onward), interpolated median.
C_999 is the all-specialty total; other treatment functions are specialties.
Output keeps: every provider's C_999 total + local trusts' specialty rows.
"""
from pathlib import Path
import re, zipfile
import numpy as np
import pandas as pd
from common import LOCAL_TRUSTS, pct

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/rtt"
OUT = ROOT / "data/processed/rtt_clean.csv"
ID_COLS = ["Provider Parent Name", "Provider Org Code", "Provider Org Name",
           "RTT Part Type", "Treatment Function Code", "Treatment Function Name"]

def band_columns(columns):
    bands = [c for c in columns if re.match(r"Gt \d+ To \d+ Weeks SUM 1", str(c))]
    bands.sort(key=lambda c: int(re.search(r"Gt (\d+)", c).group(1)))
    return bands + (["Gt 104 Weeks SUM 1"] if "Gt 104 Weeks SUM 1" in columns else [])

def median_from_bands(counts: np.ndarray) -> float:
    """Interpolated median weeks waited from weekly band counts (band i = i to i+1 weeks)."""
    total = counts.sum()
    if total == 0:
        return float("nan")
    cum = np.cumsum(counts)
    idx = int(np.searchsorted(cum, total / 2))
    before = cum[idx - 1] if idx > 0 else 0
    if counts[idx] == 0:
        return float(idx)
    return idx + (total / 2 - before) / counts[idx]

def summarise_bands(counts: np.ndarray) -> dict:
    total = int(counts.sum())
    within18 = int(counts[:18].sum())
    over52 = int(counts[52:].sum())
    return {"incomplete_pathways": total, "within_18_weeks": within18,
            "over_52_weeks": over52, "pct_within_18_weeks": pct(within18, total),
            "median_weeks_waited": round(median_from_bands(counts), 2)}

def clean_zip(path: Path) -> pd.DataFrame:
    month = re.search(r"(\d{4})[-_]?(\d{2})", path.name)
    # filenames vary; period is read from inside the CSV instead
    with zipfile.ZipFile(path) as z:
        name = [n for n in z.namelist() if n.lower().endswith(".csv")][0]
        with z.open(name) as fh:
            header = pd.read_csv(fh, nrows=0).columns.tolist()
        bands = band_columns(header)
        with z.open(name) as fh:
            df = pd.read_csv(fh, usecols=["Period"] + ID_COLS + bands, low_memory=False)
    df = df[df["RTT Part Type"] == "Part_2"].copy()
    period = str(df["Period"].iloc[0])  # e.g. RTT-October-2026
    month_ts = pd.to_datetime(period.replace("RTT-", ""), format="%B-%Y")
    grouped = (df.groupby(ID_COLS, dropna=False)[bands].sum().reset_index())
    rows = []
    for _, r in grouped.iterrows():
        code = str(r["Provider Org Code"]).strip()
        tf = str(r["Treatment Function Code"]).strip()
        if tf != "C_999" and code not in LOCAL_TRUSTS:
            continue  # specialty detail only for local trusts
        stats = summarise_bands(r[bands].to_numpy(dtype=float))
        rows.append({
            "month": month_ts, "provider_code": code,
            "provider_name_raw": str(r["Provider Org Name"]).strip(),
            "provider_parent_org": str(r["Provider Parent Name"]).strip(),
            "treatment_function_code": tf,
            "treatment_function": str(r["Treatment Function Name"]).strip(),
            **stats})
    return pd.DataFrame(rows)

def main() -> None:
    files = sorted(RAW.glob("*.zip"))
    if not files:
        raise SystemExit(f"No RTT ZIPs in {RAW}. Run src/download_data.py first.")
    frames = []
    for f in files:
        frame = clean_zip(f)
        frames.append(frame)
        print(f"{f.name}: {len(frame):,} provider/specialty rows")
    df = pd.concat(frames, ignore_index=True)
    df["provider_name"] = df["provider_code"].map(LOCAL_TRUSTS).fillna(df["provider_name_raw"])
    df["is_local"] = df["provider_code"].isin(LOCAL_TRUSTS)
    nw_icbs = ["CHESHIRE AND MERSEYSIDE", "GREATER MANCHESTER", "LANCASHIRE AND SOUTH CUMBRIA"]
    df["is_north_west"] = df["provider_parent_org"].str.upper().apply(
        lambda x: any(icb in x for icb in nw_icbs))
    df = df.sort_values(["month", "provider_code", "treatment_function_code"]).reset_index(drop=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} rows, {df['month'].min():%Y-%m} to {df['month'].max():%Y-%m}, to {OUT}")

if __name__ == "__main__":
    main()
