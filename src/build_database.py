"""Load cleaned CSVs into SQLite (data/nhs_waiting_times.db)."""
from pathlib import Path
import sqlite3
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data/nhs_waiting_times.db"
def main():
    DB.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DB) as con:
        for csv, table in [("ae_clean.csv", "ae_monthly"), ("rtt_clean.csv", "rtt_monthly")]:
            df = pd.read_csv(ROOT / "data/processed" / csv)
            df.to_sql(table, con, if_exists="replace", index=False)
            print(f"Loaded {len(df):,} rows into {table}")
    print(f"Database: {DB}")
if __name__ == "__main__":
    main()
