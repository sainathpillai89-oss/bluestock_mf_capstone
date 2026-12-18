from pathlib import Path
import sqlite3
import pandas as pd

DB_PATH = Path("bluestock_mf.db")
SCHEMA_PATH = Path("sql/schema.sql")
PROC_DIR = Path("data/processed")

def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

    loads = [
        ("clean_fund_master.csv", "dim_fund"),
        ("clean_nav.csv", "fact_nav"),
        ("clean_transactions.csv", "fact_transactions"),
        ("clean_aum_by_fund_house.csv", "fact_aum"),
        ("clean_monthly_sip_inflows.csv", "fact_sip_industry"),
        ("clean_portfolio_holdings.csv", "fact_portfolio"),
        ("clean_performance.csv", "fact_performance"),
    ]

    for csv_name, table_name in loads:
        df = pd.read_csv(PROC_DIR / csv_name)
        table_cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table_name})").fetchall()]
        keep_cols = [c for c in df.columns if c in table_cols]
        df[keep_cols].to_sql(table_name, conn, if_exists="append", index=False)
        print(f"Loaded {len(df)} rows into {table_name}")

    conn.commit()
    conn.close()
    print(f"Database ready: {DB_PATH}")

if __name__ == "__main__":
    main()
