from pathlib import Path
import pandas as pd

PROC = Path("data/processed")
tx = pd.read_csv(PROC / "clean_transactions.csv")
perf = pd.read_csv(PROC / "clean_performance.csv")

allowed_kyc = {"Verified", "Pending", "Rejected", "Kyc Verified", "Completed"}
kyc_norm = tx["kyc_status"].astype(str).str.strip().str.title()
bad_kyc = tx[~kyc_norm.isin(allowed_kyc)]

lines = [
    "# Day 2 Cleaning & SQL Audit",
    f"- Transactions rows: {len(tx)}",
    f"- Unexpected KYC rows: {len(bad_kyc)}",
    f"- KYC distribution: {kyc_norm.value_counts().to_dict()}",
    f"- Performance rows: {len(perf)}",
]
if "negative_sharpe_flag" in perf.columns:
    lines.append(f"- Negative Sharpe flags: {int(perf['negative_sharpe_flag'].sum())}")
if "expense_ratio_out_of_range" in perf.columns:
    lines.append(f"- Expense ratio out-of-range (outside 0.1-2.5%): {int(perf['expense_ratio_out_of_range'].sum())}")

report = "\n".join(lines) + "\n"
Path("reports/day2_cleaning_audit.md").write_text(report, encoding="utf-8")
print(report)
