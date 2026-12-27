from pathlib import Path
import argparse
import numpy as np
import pandas as pd


def recommend_funds(risk_appetite: str, top_n: int = 3, scorecard_path: str = "reports/analytics/fund_scorecard.csv", fund_master_path: str = "data/processed/clean_fund_master.csv") -> pd.DataFrame:
    level = risk_appetite.strip().lower()
    mapping = {
        "low": {"Low", "Conservative", "Low to Moderate", "1", "2"},
        "moderate": {"Moderate", "Moderately High", "Medium", "3", "4"},
        "high": {"High", "Very High", "Aggressive", "5", "6"},
    }
    if level not in mapping:
        raise ValueError("risk_appetite must be one of: Low, Moderate, High")

    sc = pd.read_csv(scorecard_path)
    sc["amfi_code"] = sc["amfi_code"].astype(str).str.strip()

    fm_path = Path(fund_master_path)
    if fm_path.exists():
        fm = pd.read_csv(fm_path)
        fm["amfi_code"] = fm["amfi_code"].astype(str).str.strip()
        risk_col = next((c for c in fm.columns if "risk" in c.lower()), None)
        if risk_col:
            sc = sc.merge(fm[["amfi_code", risk_col]].drop_duplicates("amfi_code"), on="amfi_code", how="left")
            allowed = {x.lower() for x in mapping[level]}
            mask = sc[risk_col].astype(str).str.strip().str.lower().isin(allowed)
            filtered = sc[mask].copy()
            if len(filtered) >= top_n:
                sc = filtered

    if "sharpe_ratio" not in sc.columns:
        raise KeyError("sharpe_ratio column missing from fund_scorecard.csv")

    recs = sc.sort_values(["sharpe_ratio", "fund_score_0_100"], ascending=[False, False]).head(top_n)
    cols = [c for c in ["amfi_code", "scheme_name", "fund_house", "sharpe_ratio", "fund_score_0_100", "max_drawdown"] if c in recs.columns]
    return recs[cols].reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser(description="Recommend top mutual funds by Sharpe ratio within risk appetite.")
    parser.add_argument("--risk", required=True, choices=["Low", "Moderate", "High", "low", "moderate", "high"])
    parser.add_argument("--top-n", type=int, default=3)
    args = parser.parse_args()

    table = recommend_funds(args.risk, top_n=args.top_n)
    print(f"\nTop {args.top_n} Funds for Risk Appetite = {args.risk.title()}:")
    print(table.to_string(index=False))


if __name__ == "__main__":
    main()
