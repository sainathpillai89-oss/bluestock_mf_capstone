from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

PROC = Path("data/processed")
OUT_ANALYTICS = Path("reports/analytics")
OUT_CHARTS = Path("reports/charts")
OUT_ANALYTICS.mkdir(parents=True, exist_ok=True)
OUT_CHARTS.mkdir(parents=True, exist_ok=True)

RF_DAILY = 0.065 / 252.0
ANN_FACTOR = np.sqrt(252)

def pick_col(df, candidates):
    cols_lower = {c.lower(): c for c in df.columns}
    for cand in candidates:
        if cand.lower() in cols_lower:
            return cols_lower[cand.lower()]
    for c in df.columns:
        if any(cand.lower() in c.lower() for cand in candidates):
            return c
    return None

fm = pd.read_csv(PROC / "clean_fund_master.csv")
fm["amfi_code"] = fm["amfi_code"].astype(str).str.strip()

nav = pd.read_csv(PROC / "clean_nav.csv")
nav["amfi_code"] = nav["amfi_code"].astype(str).str.strip()
nav["date"] = pd.to_datetime(nav["date"])
nav = nav.sort_values(["amfi_code", "date"]).drop_duplicates(subset=["amfi_code", "date"])
nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()

# 1. Historical VaR (95%) & CVaR across all schemes
var_rows = []
rolling_series = {}

for code, grp in nav.groupby("amfi_code"):
    r = grp["daily_return"].dropna()
    if len(r) < 10:
        continue
    var_95 = float(np.percentile(r, 5))  # 5th percentile
    tail = r[r <= var_95]
    cvar_95 = float(tail.mean()) if len(tail) > 0 else var_95

    meta = fm[fm["amfi_code"] == code]
    name = meta["scheme_name"].iloc[0] if len(meta) else code
    var_rows.append({
        "amfi_code": code,
        "scheme_name": name,
        "obs_days": int(len(r)),
        "var_95_daily": var_95,
        "cvar_95_daily": cvar_95,
        "var_95_pct": round(var_95 * 100, 3),
        "cvar_95_pct": round(cvar_95 * 100, 3),
    })

    # Rolling 90-day Sharpe
    g = grp.dropna(subset=["daily_return"]).set_index("date")["daily_return"]
    roll_mean = g.rolling(90).mean()
    roll_std = g.rolling(90).std(ddof=1)
    roll_sharpe = ((roll_mean - RF_DAILY) / roll_std.replace(0, np.nan)) * ANN_FACTOR
    rolling_series[code] = roll_sharpe

df_var = pd.DataFrame(var_rows).sort_values("var_95_daily")
df_var.to_csv(OUT_ANALYTICS / "var_cvar_report.csv", index=False)
df_var.to_csv("var_cvar_report.csv", index=False)

# 2. Rolling 90-day Sharpe chart for 5 key funds
key_codes = df_var["amfi_code"].tail(5).tolist()
sc_path = OUT_ANALYTICS / "fund_scorecard.csv"
if sc_path.exists():
    sc = pd.read_csv(sc_path)
    sc["amfi_code"] = sc["amfi_code"].astype(str).str.strip()
    top_sc = sc.head(5)["amfi_code"].tolist()
    if len(top_sc) == 5:
        key_codes = top_sc

plt.figure(figsize=(12, 5.5))
for code in key_codes:
    s = rolling_series.get(code)
    if s is not None and not s.dropna().empty:
        label = fm.loc[fm["amfi_code"] == code, "scheme_name"].iloc[0][:28] if (fm["amfi_code"] == code).any() else code
        plt.plot(s.index, s.values, linewidth=1.8, label=f"{code} - {label}")
plt.axhline(0, color="black", linestyle="--", linewidth=1, alpha=0.6)
plt.title("Rolling 90-Day Annualized Sharpe Ratio (5 Key Funds)")
plt.xlabel("Date")
plt.ylabel("Rolling Sharpe")
plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(OUT_CHARTS / "rolling_sharpe_chart.png", dpi=160)
plt.savefig("rolling_sharpe_chart.png", dpi=160)
plt.close()

# 3. Investor cohort analysis + SIP continuity
tx = pd.read_csv(PROC / "clean_transactions.csv")
date_col = pick_col(tx, ["date", "transaction_date", "txn_date"])
inv_col = pick_col(tx, ["investor_id", "client_id", "user_id", "folio_id"])
amt_col = pick_col(tx, ["amount_inr", "amount"])
type_col = pick_col(tx, ["transaction_type", "type"])
scheme_col = pick_col(tx, ["amfi_code", "scheme_code", "fund_code"])

cohort_summary = pd.DataFrame()
continuity_summary = {}

if date_col and amt_col:
    tx[date_col] = pd.to_datetime(tx[date_col])
    tx["txn_year"] = tx[date_col].dt.year
    if inv_col:
        first_yr = tx.groupby(inv_col)["txn_year"].transform("min")
        tx["cohort_year"] = first_yr
        sip_tx = tx[tx[type_col].astype(str).str.upper() == "SIP"] if type_col else tx
        top_fund = (
            tx.groupby(["cohort_year", scheme_col])[amt_col].sum().reset_index().sort_values(amt_col, ascending=False).groupby("cohort_year").first()[scheme_col]
            if scheme_col else pd.Series(dtype=str)
        )
        cohort_summary = tx.groupby("cohort_year").agg(
            investors=(inv_col, "nunique"),
            total_invested_inr=(amt_col, "sum"),
            avg_sip_inr=(amt_col, lambda s: sip_tx.loc[s.index, amt_col].mean() if len(sip_tx.index.intersection(s.index)) else np.nan),
        ).reset_index()
        if not top_fund.empty:
            cohort_summary["top_fund_code"] = cohort_summary["cohort_year"].map(top_fund)
        cohort_summary.to_csv(OUT_ANALYTICS / "cohort_analysis.csv", index=False)

        # SIP continuity for investors with 6+ SIP transactions
        if len(sip_tx) > 0:
            sip_sorted = sip_tx.sort_values([inv_col, date_col])
            counts = sip_sorted.groupby(inv_col)[date_col].count()
            eligible = counts[counts >= 6].index
            sub_sip = sip_sorted[sip_sorted[inv_col].isin(eligible)].copy()
            sub_sip["gap_days"] = sub_sip.groupby(inv_col)[date_col].diff().dt.days
            avg_gaps = sub_sip.groupby(inv_col)["gap_days"].mean().dropna()
            at_risk = avg_gaps[avg_gaps > 35]
            continuity_summary = {
                "eligible_investors_6plus_sip": int(len(eligible)),
                "at_risk_gap_gt_35d": int(len(at_risk)),
                "continuity_rate_pct": round((1 - len(at_risk) / max(len(avg_gaps), 1)) * 100, 2),
                "median_gap_days": round(float(avg_gaps.median()), 1) if len(avg_gaps) else np.nan,
            }
            pd.DataFrame([continuity_summary]).to_csv(OUT_ANALYTICS / "sip_continuity.csv", index=False)

# 4. Sector HHI concentration across equity funds
hold = pd.read_csv(PROC / "clean_portfolio_holdings.csv")
code_col = pick_col(hold, ["amfi_code", "scheme_code", "fund_code"])
wt_col = pick_col(hold, ["weight_pct", "weight"])
hhi_df = pd.DataFrame()
if code_col and wt_col:
    h = hold.copy()
    h[code_col] = h[code_col].astype(str).str.strip()
    h["share"] = h[wt_col] / 100.0
    hhi_df = h.groupby(code_col)["share"].apply(lambda s: float((s ** 2).sum())).reset_index(name="sector_hhi")
    hhi_df = hhi_df.sort_values("sector_hhi", ascending=False)
    hhi_df.to_csv(OUT_ANALYTICS / "sector_hhi.csv", index=False)

    plt.figure(figsize=(10, 5))
    plt.hist(hhi_df["sector_hhi"], bins=15, edgecolor="black", alpha=0.8)
    plt.title("Sector HHI Concentration Across Funds")
    plt.xlabel("HHI (Sum of Squared Weights)")
    plt.ylabel("Fund Count")
    plt.tight_layout()
    plt.savefig(OUT_CHARTS / "sector_hhi_hist.png", dpi=150)
    plt.close()

print("Saved reports/analytics/var_cvar_report.csv (and root var_cvar_report.csv)")
print("Saved reports/charts/rolling_sharpe_chart.png (and root rolling_sharpe_chart.png)")
print("Highest VaR 95% funds:\n", df_var.head(3)[["amfi_code", "scheme_name", "var_95_pct", "cvar_95_pct"]].to_string(index=False))
if continuity_summary:
    print("SIP continuity:", continuity_summary)
if not hhi_df.empty:
    print(f"Sector HHI: min={hhi_df['sector_hhi'].min():.4f}, median={hhi_df['sector_hhi'].median():.4f}, max={hhi_df['sector_hhi'].max():.4f}")
