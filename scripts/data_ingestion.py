from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
REPORT_FILE = Path("reports/day1_data_quality_summary.md")

def find_table(tables: dict[str, pd.DataFrame], suffix: str) -> pd.DataFrame:
    for name, df in tables.items():
        if name.endswith(suffix) or suffix in name:
            return df
    raise FileNotFoundError(f"Missing CSV matching '{suffix}' in {RAW_DIR}. Found: {list(tables.keys())}")

def main() -> None:
    REPORT_FILE.parent.mkdir(parents=True, exist_ok=True)
    csv_files = sorted(p for p in RAW_DIR.glob("*.csv") if not p.name.startswith("mfapi_"))

    if not csv_files:
        raise FileNotFoundError(f"No CSV files in {RAW_DIR}. Move your CSVs there first.")

    tables = {}
    report_lines = ["# Day 1 Data Quality Summary", "", "## Files Checked"]

    for path in csv_files:
        df = pd.read_csv(path, low_memory=False)
        tables[path.name] = df
        nulls = df.isna().sum()[lambda s: s > 0].to_dict()
        dups = int(df.duplicated().sum())

        print(f"\n=== {path.name} | shape={df.shape} | duplicates={dups} ===")
        print(df.dtypes)
        print(df.head(2))

        report_lines.append(f"- `{path.name}`: rows/cols `{df.shape}`, duplicates `{dups}`, nulls `{nulls}`")

    master = find_table(tables, "01_fund_master.csv")
    nav = find_table(tables, "02_nav_history.csv")
    tx = find_table(tables, "08_investor_transactions.csv")

    master_codes = set(master["amfi_code"].astype(str).str.strip())
    nav_codes = set(nav["amfi_code"].astype(str).str.strip())
    tx_codes = set(tx["amfi_code"].astype(str).str.strip())

    report_lines += [
        "",
        "## Fund Master Summary",
        f"- Unique fund houses: {master['fund_house'].nunique()}",
        f"- Categories: {sorted(master['category'].dropna().unique().tolist())}",
        f"- Sub-categories: {sorted(master['sub_category'].dropna().unique().tolist())}",
        f"- Risk categories: {sorted(master['risk_category'].dropna().unique().tolist())}",
        "",
        "## Code Validation",
        f"- Master codes missing in nav_history: {sorted(master_codes - nav_codes)}",
        f"- Transaction codes missing in fund_master: {sorted(tx_codes - master_codes)}",
    ]

    REPORT_FILE.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    print(f"\nSaved report to {REPORT_FILE}")

if __name__ == "__main__":
    main()
