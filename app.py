from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Bluestock MF Capstone Dashboard", layout="wide")
st.title("Bluestock Mutual Fund Capstone — Interactive Dashboard")

ROOT = Path(__file__).resolve().parent
ANALYTICS = ROOT / "reports" / "analytics"
CHARTS = ROOT / "reports" / "charts"

def load_csv(name: str) -> pd.DataFrame:
    p = ANALYTICS / name
    return pd.read_csv(p) if p.exists() else pd.DataFrame()

sc = load_csv("fund_scorecard.csv")
var_df = load_csv("var_cvar_report.csv")
ab = load_csv("alpha_beta.csv")

page = st.sidebar.radio(
    "Dashboard Page (4 Views)",
    ["1. Overview & KPIs", "2. Fund Scorecard", "3. Risk & VaR/CVaR", "4. Charts & Recommender"],
)

# At least 2 interactive filters on every page
if not sc.empty and "fund_house" in sc.columns:
    houses = ["All"] + sorted(sc["fund_house"].dropna().astype(str).unique().tolist())
else:
    houses = ["All"]
sel_house = st.sidebar.selectbox("Fund House Filter", houses)
min_score = st.sidebar.slider("Minimum Scorecard (0-100)", 0.0, 100.0, 0.0, 5.0)

filtered_sc = sc.copy()
if not filtered_sc.empty:
    if sel_house != "All" and "fund_house" in filtered_sc.columns:
        filtered_sc = filtered_sc[filtered_sc["fund_house"].astype(str) == sel_house]
    if "fund_score_0_100" in filtered_sc.columns:
        filtered_sc = filtered_sc[pd.to_numeric(filtered_sc["fund_score_0_100"], errors="coerce").fillna(0) >= min_score]

if page == "1. Overview & KPIs":
    c1, c2, c3 = st.columns(3)
    c1.metric("Tracked Funds", len(filtered_sc) if not filtered_sc.empty else 0)
    c2.metric("Avg Scorecard", f"{filtered_sc['fund_score_0_100'].mean():.1f}" if (not filtered_sc.empty and "fund_score_0_100" in filtered_sc.columns) else "N/A")
    c3.metric("Avg Sharpe", f"{filtered_sc['sharpe_ratio'].mean():.2f}" if (not filtered_sc.empty and "sharpe_ratio" in filtered_sc.columns) else "N/A")
    st.caption("Benchmark note: NIFTY50 is used as the available proxy where NIFTY100 was absent in source CSVs.")
    if not filtered_sc.empty:
        st.dataframe(filtered_sc.head(15), use_container_width=True)

elif page == "2. Fund Scorecard":
    st.subheader("Fund Scorecard & Alpha/Beta")
    if not filtered_sc.empty:
        st.dataframe(filtered_sc, use_container_width=True)
    else:
        st.info("Download fund_scorecard.csv from your Google Drive folder into reports/analytics/.")
    if not ab.empty:
        st.dataframe(ab.head(20), use_container_width=True)

elif page == "3. Risk & VaR/CVaR":
    st.subheader("Historical 95% VaR & CVaR")
    if not var_df.empty:
        st.dataframe(var_df, use_container_width=True)
    else:
        st.info("Download var_cvar_report.csv from your Google Drive folder into reports/analytics/.")

else:
    st.subheader("Exported Charts & Top-3 Recommender")
    risk_choice = st.selectbox("Risk Appetite", ["Low", "Moderate", "High"])
    try:
        from recommender import recommend_funds
        st.dataframe(recommend_funds(risk_choice, top_n=3), use_container_width=True)
    except Exception as e:
        st.warning(f"Recommender check: {e}")

    for chart_name in ["benchmark_comparison_top5.png", "rolling_sharpe_chart.png", "var_cvar_top10.png"]:
        img = CHARTS / chart_name
        if img.exists():
            st.image(str(img), caption=chart_name, use_container_width=True)
