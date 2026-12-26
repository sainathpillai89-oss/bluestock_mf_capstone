from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go

PROC = Path("data/processed")
OUT = Path("reports/charts")
OUT.mkdir(parents=True, exist_ok=True)
sns.set_theme(style="whitegrid")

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
nh = pd.read_csv(PROC / "clean_nav.csv")
aum = pd.read_csv(PROC / "clean_aum_by_fund_house.csv")
sip = pd.read_csv(PROC / "clean_monthly_sip_inflows.csv")
cat = pd.read_csv(PROC / "clean_category_inflows.csv")
fol = pd.read_csv(PROC / "clean_industry_folio_count.csv")
tx = pd.read_csv(PROC / "clean_transactions.csv")
hold = pd.read_csv(PROC / "clean_portfolio_holdings.csv")

nh["amfi_code"] = nh["amfi_code"].astype(str).str.strip()
nh["date"] = pd.to_datetime(nh["date"])
nh = nh.sort_values(["amfi_code", "date"])
if "daily_return_pct" not in nh.columns:
    nh["daily_return_pct"] = nh.groupby("amfi_code")["nav"].pct_change() * 100

# 1. Plotly NAV trends (40 schemes, 2022-2026) -> HTML + PNG
fig_nav = go.Figure()
for code, grp in nh.groupby("amfi_code"):
    fig_nav.add_trace(go.Scatter(x=grp["date"], y=grp["nav"], mode="lines", name=str(code), opacity=0.65, showlegend=False))
fig_nav.add_vrect(x0="2023-01-01", x1="2023-12-31", fillcolor="green", opacity=0.08, line_width=0, annotation_text="2023 Bull Run")
fig_nav.add_vrect(x0="2024-09-01", x1="2024-11-30", fillcolor="red", opacity=0.10, line_width=0, annotation_text="2024 Correction")
fig_nav.update_layout(title="Daily NAV Trends Across Schemes (2022-2026)", xaxis_title="Date", yaxis_title="NAV (INR)")
fig_nav.write_html(str(OUT / "01_nav_trends_plotly.html"))
try:
    fig_nav.write_image(str(OUT / "01_nav_trends_plotly.png"), width=1300, height=600, scale=1.5)
except Exception:
    plt.figure(figsize=(13, 5.5))
    for _, grp in nh.groupby("amfi_code"):
        plt.plot(grp["date"], grp["nav"], alpha=0.6, linewidth=1)
    plt.axvspan(pd.Timestamp("2023-01-01"), pd.Timestamp("2023-12-31"), color="green", alpha=0.08, label="2023 Bull Run")
    plt.axvspan(pd.Timestamp("2024-09-01"), pd.Timestamp("2024-11-30"), color="red", alpha=0.10, label="2024 Correction")
    plt.title("Daily NAV Trends Across Schemes (2022-2026)")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT / "01_nav_trends_plotly.png", dpi=150)
    plt.close()

# 2. Seaborn AUM grouped bar (2022-2025)
aum["date"] = pd.to_datetime(aum["date"])
aum["year"] = aum["date"].dt.year
aum_col = pick_col(aum, ["aum_lakh_crore", "aum_crore"])
aum_sub = aum[aum["year"].between(2022, 2025)].groupby(["year", "fund_house"], as_index=False)[aum_col].max()
plt.figure(figsize=(14, 6))
ax = sns.barplot(data=aum_sub, x="fund_house", y=aum_col, hue="year")
plt.xticks(rotation=35, ha="right")
plt.title(f"AUM by Fund House (2022-2025) - {aum_col}")
plt.annotate("SBI ~12.5L Cr benchmark", xy=(0, 12.5), xytext=(0.5, 13.5),
             arrowprops=dict(arrowstyle="->", color="black"), fontsize=9)
plt.tight_layout()
plt.savefig(OUT / "02_aum_grouped_bar.png", dpi=150)
plt.close()

# 3. Plotly SIP inflow time-series (Jan 2022 - Dec 2025) -> HTML + PNG
sip_col = pick_col(sip, ["sip_inflow_crore", "inflow_crore", "amount_crore"])
month_col = pick_col(sip, ["month", "date"])
fig_sip = go.Figure()
fig_sip.add_trace(go.Scatter(x=sip[month_col], y=sip[sip_col], mode="lines+markers", name="Monthly SIP"))
max_idx = sip[sip_col].idxmax()
fig_sip.add_annotation(
    x=sip.loc[max_idx, month_col],
    y=sip.loc[max_idx, sip_col],
    text=f"Peak: Rs. {sip.loc[max_idx, sip_col]:,.0f} Cr",
    showarrow=True,
)
fig_sip.update_layout(title="Monthly SIP Inflows (Jan 2022 - Dec 2025)", xaxis_title="Month", yaxis_title="SIP Inflow (Rs. Crore)")
fig_sip.write_html(str(OUT / "03_sip_inflows_plotly.html"))
try:
    fig_sip.write_image(str(OUT / "03_sip_inflows_plotly.png"), width=1300, height=550, scale=1.5)
except Exception:
    plt.figure(figsize=(13, 5))
    plt.plot(sip[month_col].astype(str), sip[sip_col], marker="o", linewidth=2)
    plt.xticks(rotation=45, ha="right")
    plt.title("Monthly SIP Inflows (Jan 2022 - Dec 2025)")
    plt.tight_layout()
    plt.savefig(OUT / "03_sip_inflows_plotly.png", dpi=150)
    plt.close()

# 4. Category inflow heatmap
cat_val = pick_col(cat, ["net_inflow_crore", "inflow_crore", "amount_crore"])
cat_m = pick_col(cat, ["month", "date"])
cat_c = pick_col(cat, ["category", "fund_category"])
if cat_val and cat_m and cat_c:
    piv = cat.pivot_table(index=cat_c, columns=cat_m, values=cat_val, aggfunc="sum")
    plt.figure(figsize=(14, 6))
    sns.heatmap(piv, cmap="RdYlGn", center=0)
    plt.title("Category Net Inflows Heatmap (Rs. Crore)")
    plt.tight_layout()
    plt.savefig(OUT / "04_category_inflow_heatmap.png", dpi=150)
    plt.close()

# 5. Age group pie chart
age_col = pick_col(tx, ["age_group", "age_bracket"])
if age_col:
    plt.figure(figsize=(7, 7))
    tx[age_col].value_counts().plot.pie(autopct="%1.1f%%", startangle=90)
    plt.ylabel("")
    plt.title("Investor Age Group Distribution")
    plt.tight_layout()
    plt.savefig(OUT / "05_age_group_pie.png", dpi=150)
    plt.close()

# 6. SIP amount box plot by age group
tx_type_col = pick_col(tx, ["transaction_type", "type"])
amt_col = pick_col(tx, ["amount_inr", "amount"])
if age_col and amt_col:
    sub_tx = tx[tx[tx_type_col].astype(str).str.upper() == "SIP"] if tx_type_col else tx
    plt.figure(figsize=(10, 5.5))
    sns.boxplot(data=sub_tx, x=age_col, y=amt_col)
    plt.yscale("log")
    plt.title("SIP Amount by Age Group (Log Scale)")
    plt.tight_layout()
    plt.savefig(OUT / "06_sip_boxplot_age.png", dpi=150)
    plt.close()

# 7. Gender split
gender_col = pick_col(tx, ["gender"])
if gender_col:
    plt.figure(figsize=(7, 5))
    sns.countplot(data=tx, x=gender_col)
    plt.title("Investor Gender Split")
    plt.tight_layout()
    plt.savefig(OUT / "07_gender_split.png", dpi=150)
    plt.close()

# 8. State SIP bar chart (horizontal)
state_col = pick_col(tx, ["state"])
if state_col and amt_col:
    sub_tx = tx[tx[tx_type_col].astype(str).str.upper() == "SIP"] if tx_type_col else tx
    s_amt = sub_tx.groupby(state_col)[amt_col].sum().sort_values(ascending=True).tail(12)
    plt.figure(figsize=(10, 6))
    s_amt.plot.barh(color="#2b6cb0")
    plt.xlabel("SIP Amount (INR)")
    plt.title("Top States by SIP Amount")
    plt.tight_layout()
    plt.savefig(OUT / "08_state_sip_bar.png", dpi=150)
    plt.close()

# 9. T30 vs B30 pie chart
tier_col = pick_col(tx, ["city_tier", "tier", "location_tier"])
if tier_col:
    plt.figure(figsize=(7, 7))
    tx[tier_col].value_counts().plot.pie(autopct="%1.1f%%", startangle=90)
    plt.ylabel("")
    plt.title("T30 vs B30 City Tier Distribution")
    plt.tight_layout()
    plt.savefig(OUT / "09_t30_b30_pie.png", dpi=150)
    plt.close()

# 10. Folio count growth (13.26 Cr -> 26.12 Cr milestones)
fol_m = pick_col(fol, ["month", "date"])
fol_c = pick_col(fol, ["total_folios_crore", "folios_crore", "total_folios"])
if fol_m and fol_c:
    plt.figure(figsize=(12, 5))
    plt.plot(fol[fol_m].astype(str), fol[fol_c], marker="o", linewidth=2)
    plt.axhline(13.26, linestyle="--", color="gray", alpha=0.7, label="Jan 2022 Ref (13.26 Cr)")
    plt.axhline(26.12, linestyle="--", color="green", alpha=0.7, label="Dec 2025 Ref (26.12 Cr)")
    plt.xticks(rotation=45, ha="right")
    plt.title("Industry Folio Count Growth Milestones")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUT / "10_folio_growth.png", dpi=150)
    plt.close()

# 11. 10-fund return correlation heatmap
piv_r = nh.pivot(index="date", columns="amfi_code", values="daily_return_pct").dropna(axis=1, how="all")
codes_10 = list(piv_r.columns[:10])
if len(codes_10) >= 2:
    plt.figure(figsize=(9, 7.5))
    sns.heatmap(piv_r[codes_10].corr(), annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1)
    plt.title("Daily Return Correlation Matrix (10 Schemes)")
    plt.tight_layout()
    plt.savefig(OUT / "11_return_correlation_10funds.png", dpi=150)
    plt.close()

# 12. Sector allocation donut
sec_col = pick_col(hold, ["sector"])
wt_col = pick_col(hold, ["weight_pct", "weight"])
if sec_col and wt_col:
    sec_w = hold.groupby(sec_col)[wt_col].sum().sort_values(ascending=False).head(10)
    plt.figure(figsize=(8.5, 8.5))
    plt.pie(sec_w.values, labels=sec_w.index, autopct="%1.1f%%", wedgeprops=dict(width=0.45))
    plt.title("Portfolio Sector Weights Donut (Equity Funds)")
    plt.tight_layout()
    plt.savefig(OUT / "12_sector_donut.png", dpi=150)
    plt.close()

# 13-16. Extra charts to clear 15+ PNG requirement
if "expense_ratio_pct" in fm.columns:
    plt.figure(figsize=(9, 5))
    sns.histplot(fm["expense_ratio_pct"].dropna(), bins=15, kde=True)
    plt.title("Expense Ratio Distribution Across Schemes (%)")
    plt.tight_layout()
    plt.savefig(OUT / "13_expense_ratio_dist.png", dpi=150)
    plt.close()

if "category" in fm.columns:
    plt.figure(figsize=(10, 5))
    fm["category"].value_counts().plot.barh()
    plt.title("Scheme Count by Category")
    plt.tight_layout()
    plt.savefig(OUT / "14_category_counts.png", dpi=150)
    plt.close()

if tx_type_col and amt_col:
    plt.figure(figsize=(8, 5))
    tx.groupby(tx_type_col)[amt_col].sum().plot.bar()
    plt.title("Total Transaction Value by Type (INR)")
    plt.tight_layout()
    plt.savefig(OUT / "15_tx_type_volume.png", dpi=150)
    plt.close()

plt.figure(figsize=(10, 5))
sns.histplot(nh["daily_return_pct"].dropna().clip(-10, 10), bins=80)
plt.title("Daily NAV Return Distribution (Clipped +/-10%)")
plt.tight_layout()
plt.savefig(OUT / "16_daily_return_hist.png", dpi=150)
plt.close()

pngs = sorted(OUT.glob("*.png"))
print(f"Generated {len(pngs)} PNG charts in {OUT}")
