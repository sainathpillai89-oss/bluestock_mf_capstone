from pathlib import Path
import pandas as pd

PROC = Path("data/processed")
tx = pd.read_csv(PROC / "clean_transactions.csv")
nh = pd.read_csv(PROC / "clean_nav.csv")
sip = pd.read_csv(PROC / "clean_monthly_sip_inflows.csv")
hold = pd.read_csv(PROC / "clean_portfolio_holdings.csv")

top_states = tx.groupby("state")["amount_inr"].sum().sort_values(ascending=False).head(5).to_dict()
tx_split = tx["transaction_type"].value_counts().to_dict()
top_sectors = hold.groupby("sector")["weight_pct"].sum().sort_values(ascending=False).head(5).to_dict()

lines = [
    "# Day 3 — EDA Findings Summary",
    f"- NAV rows (cleaned): {len(nh)} across {nh['amfi_code'].nunique()} schemes",
    f"- Transaction rows (cleaned): {len(tx)} | Total volume (INR): {tx['amount_inr'].sum():,.2f}",
    f"- Transaction split: {tx_split}",
    f"- Top 5 states by volume (INR): {top_states}",
    f"- SIP months covered: {sip['month'].min()} to {sip['month'].max()} (latest inflow: {sip['sip_inflow_crore'].iloc[-1]})",
    f"- Top 5 portfolio sectors (sum of weights %): {top_sectors}",
]
Path("reports/EDA_Findings.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(Path("reports/EDA_Findings.md").read_text())
