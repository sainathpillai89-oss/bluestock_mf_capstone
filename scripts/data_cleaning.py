from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")

def find_csv(pattern: str) -> Path:
    matches = [p for p in RAW_DIR.glob("*.csv") if not p.name.startswith("mfapi_") and pattern in p.name]
    if not matches:
        raise FileNotFoundError(f"Missing CSV matching '{pattern}' in {RAW_DIR}")
    return sorted(matches)[0]

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Fund Master
    fm = pd.read_csv(find_csv("01_fund_master.csv")).drop_duplicates()
    fm["amfi_code"] = fm["amfi_code"].astype(str).str.strip()
    fm["launch_date"] = pd.to_datetime(fm["launch_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    fm.to_csv(OUT_DIR / "clean_fund_master.csv", index=False)

    # 2. NAV History
    nh = pd.read_csv(find_csv("02_nav_history.csv")).drop_duplicates()
    nh["amfi_code"] = nh["amfi_code"].astype(str).str.strip()
    nh["date"] = pd.to_datetime(nh["date"], errors="coerce")
    nh["nav"] = pd.to_numeric(nh["nav"], errors="coerce")
    nh = nh.dropna(subset=["amfi_code", "date"]).sort_values(["amfi_code", "date"])
    nh = nh[nh["nav"].isna() | (nh["nav"] > 0)]
    nh["nav"] = nh.groupby("amfi_code")["nav"].ffill()
    nh = nh.dropna(subset=["nav"])
    nh["daily_return_pct"] = nh.groupby("amfi_code")["nav"].pct_change() * 100
    nh["date"] = nh["date"].dt.strftime("%Y-%m-%d")
    nh.to_csv(OUT_DIR / "clean_nav.csv", index=False)

    # 3. AUM by Fund House
    aum = pd.read_csv(find_csv("03_aum_by_fund_house.csv")).drop_duplicates()
    aum["date"] = pd.to_datetime(aum["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    aum.to_csv(OUT_DIR / "clean_aum_by_fund_house.csv", index=False)

    # 4. Monthly SIP Inflows
    sip = pd.read_csv(find_csv("04_monthly_sip_inflows.csv")).drop_duplicates()
    sip.to_csv(OUT_DIR / "clean_monthly_sip_inflows.csv", index=False)

    # 5. Category Inflows
    cat = pd.read_csv(find_csv("05_category_inflows.csv")).drop_duplicates()
    cat.to_csv(OUT_DIR / "clean_category_inflows.csv", index=False)

    # 6. Industry Folio Count
    fol = pd.read_csv(find_csv("06_industry_folio_count.csv")).drop_duplicates()
    fol.to_csv(OUT_DIR / "clean_industry_folio_count.csv", index=False)

    # 7. Scheme Performance
    perf = pd.read_csv(find_csv("07_scheme_performance.csv")).drop_duplicates()
    perf["amfi_code"] = perf["amfi_code"].astype(str).str.strip()
    for col in perf.columns:
        if col not in {"amfi_code", "scheme_name", "fund_house", "category"}:
            perf[col] = pd.to_numeric(perf[col], errors="coerce")
    if "sharpe_ratio" in perf.columns:
        perf["negative_sharpe_flag"] = perf["sharpe_ratio"] < 0
    if "expense_ratio_pct" in perf.columns:
        perf["expense_ratio_out_of_range"] = ~perf["expense_ratio_pct"].between(0.1, 2.5)
    perf.to_csv(OUT_DIR / "clean_performance.csv", index=False)

    # 8. Investor Transactions
    tx = pd.read_csv(find_csv("08_investor_transactions.csv")).drop_duplicates()
    tx["amfi_code"] = tx["amfi_code"].astype(str).str.strip()
    tx["transaction_date"] = pd.to_datetime(tx["transaction_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    tx["transaction_type"] = tx["transaction_type"].astype(str).str.strip().str.title()
    tx["transaction_type"] = tx["transaction_type"].replace({"Sip": "SIP"})
    tx["amount_inr"] = pd.to_numeric(tx["amount_inr"], errors="coerce")
    tx = tx[tx["amount_inr"] > 0]
    tx.to_csv(OUT_DIR / "clean_transactions.csv", index=False)

    # 9. Portfolio Holdings
    hold = pd.read_csv(find_csv("09_portfolio_holdings.csv")).drop_duplicates()
    hold["amfi_code"] = hold["amfi_code"].astype(str).str.strip()
    hold["portfolio_date"] = pd.to_datetime(hold["portfolio_date"], errors="coerce").dt.strftime("%Y-%m-%d")
    hold.to_csv(OUT_DIR / "clean_portfolio_holdings.csv", index=False)

    # 10. Benchmark Indices
    bench = pd.read_csv(find_csv("10_benchmark_indices.csv")).drop_duplicates()
    bench["date"] = pd.to_datetime(bench["date"], errors="coerce").dt.strftime("%Y-%m-%d")
    bench.to_csv(OUT_DIR / "clean_benchmark_indices.csv", index=False)

    print("Cleaned all 10 datasets into data/processed/")

if __name__ == "__main__":
    main()
