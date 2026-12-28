"""Clean NHS England monthly A&E provider CSVs -> data/processed/ae_clean.csv.

Input: data/raw/ae/ae_YYYY-MM_provider.csv (95 files, Jan 2019-Nov 2026).
Key handling, all documented in README:
- Three historical column-name eras are mapped to one schema.
- Booked appointments (added Aug 2020) are included in Type 1 attendances
  and over-4-hour counts, matching NHS England headline performance.
- Within-4-hours is derived: attendances - attendances over 4 hours.
- TOTAL rows (inconsistent casing) and blank-code rows are dropped; England
  and North West aggregates are computed from provider rows in analysis.
- Liverpool: REM (Aintree, then Liverpool University Hospitals from Oct 2019)
  plus RQ6 (Royal Liverpool) before Oct 2019 are combined into REM so the
  local series has no artificial jump at the merger.
"""
from pathlib import Path
import re
import pandas as pd
from common import LOCAL_TRUSTS, pct

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw/ae"
OUT = ROOT / "data/processed/ae_clean.csv"

ALIASES = {
    "attendances_type1_core": ["A&E attendances Type 1", "Number of A&E attendances Type 1"],
    "attendances_type2": ["A&E attendances Type 2", "Number of A&E attendances Type 2"],
    "attendances_other": ["A&E attendances Other A&E Department", "Number of A&E attendances Other A&E Department"],
    "over4_type1_core": ["Attendances over 4hrs Type 1", "Number of attendances over 4hrs Type 1"],
    "over4_type2": ["Attendances over 4hrs Type 2", "Number of attendances over 4hrs Type 2"],
    "over4_other": ["Attendances over 4hrs Other Department", "Number of attendances over 4hrs Other Department"],
    "booked_type1": ["A&E attendances Booked Appointments Type 1"],
    "booked_over4_type1": ["Attendances over 4hrs Booked Appointments Type 1"],
    "waits_4_12_dta": ["Patients who have waited 4-12 hs from DTA to admission"],
    "waits_12plus_dta": ["Patients who have waited 12+ hrs from DTA to admission"],
    "emerg_adm_type1": ["Emergency admissions via A&E - Type 1"],
    "emerg_adm_type2": ["Emergency admissions via A&E - Type 2"],
    "emerg_adm_other": ["Emergency admissions via A&E - Other A&E department"],
    "other_emerg_adm": ["Other emergency admissions"],
}

def pick(df, names):
    for n in names:
        if n in df.columns:
            return pd.to_numeric(df[n], errors="coerce").fillna(0)
    return pd.Series(0, index=df.index, dtype=float)

def clean_frame(df: pd.DataFrame, month: str) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]
    code = df["Org Code"].astype(str).str.strip()
    keep = code.notna() & (code != "") & (code.str.upper() != "TOTAL") & (code.str.lower() != "nan")
    df, code = df[keep], code[keep]
    out = pd.DataFrame({
        "month": pd.Period(month, freq="M").to_timestamp(),
        "provider_code": code.values,
        "provider_name_raw": df["Org name"].astype(str).str.strip().values,
        "parent_org": df["Parent Org"].astype(str).str.strip().values,
    })
    for field, names in ALIASES.items():
        out[field] = pick(df, names).values
    out["attendances_type1"] = out["attendances_type1_core"] + out["booked_type1"]
    out["over_4h_type1"] = out["over4_type1_core"] + out["booked_over4_type1"]
    out["within_4h_type1"] = out["attendances_type1"] - out["over_4h_type1"]
    out["attendances_all_types"] = (out["attendances_type1"] + out["attendances_type2"] + out["attendances_other"])
    out["emergency_admissions"] = (out["emerg_adm_type1"] + out["emerg_adm_type2"] + out["emerg_adm_other"] + out["other_emerg_adm"])
    return out

def combine_liverpool(df: pd.DataFrame) -> pd.DataFrame:
    """Merge RQ6 into REM for months before Oct 2019 (merger)."""
    numeric = df.select_dtypes("number").columns.tolist()
    df[numeric] = df[numeric].astype(float)
    pre = df["month"] < "2019-10-01"
    rq6 = df[pre & (df["provider_code"] == "RQ6")]
    if rq6.empty:
        return df
    df = df[~(pre & (df["provider_code"] == "RQ6"))].copy()
    for _, row in rq6.iterrows():
        mask = (df["month"] == row["month"]) & (df["provider_code"] == "REM")
        if mask.any():
            df.loc[mask, numeric] = df.loc[mask, numeric].values + row[numeric].values
    return df

def is_north_west(parent: str) -> bool:
    p = str(parent).upper()
    return ("NORTH WEST" in p or "CHESHIRE AND MERSEYSIDE" in p
            or "GREATER MANCHESTER" in p or "LANCASHIRE AND SOUTH CUMBRIA" in p)

def main() -> None:
    files = sorted(RAW.glob("ae_*_provider.csv"))
    if not files:
        raise SystemExit(f"No A&E CSVs in {RAW}. Run src/download_data.py first.")
    frames = []
    for f in files:
        month = re.search(r"(\d{4}-\d{2})", f.name).group(1)
        frames.append(clean_frame(pd.read_csv(f, low_memory=False), month))
    df = combine_liverpool(pd.concat(frames, ignore_index=True))
    df["provider_name"] = df["provider_code"].map(LOCAL_TRUSTS).fillna(df["provider_name_raw"])
    df["is_local"] = df["provider_code"].isin(LOCAL_TRUSTS)
    df["is_north_west"] = df["parent_org"].map(is_north_west)
    df["pct_within_4h_type1"] = [pct(w, a) for w, a in zip(df["within_4h_type1"], df["attendances_type1"])]
    df = df.sort_values(["month", "provider_code"]).reset_index(drop=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(f"Wrote {len(df):,} rows, {df['month'].min():%Y-%m} to {df['month'].max():%Y-%m}, to {OUT}")

if __name__ == "__main__":
    main()
