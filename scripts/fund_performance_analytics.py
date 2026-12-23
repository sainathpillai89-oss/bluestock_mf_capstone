from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats

PROC = Path("data/processed")
OUT_DIR = Path("reports/analytics")
CHART_DIR = Path("reports/charts")
OUT_DIR.mkdir(parents=True, exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

RF = 0.065  # RBI repo rate proxy (6.5%)
ANN_FACTOR = np.sqrt(252)

fm = pd.read_csv(PROC / "clean_fund_master.csv")
fm["amfi_code"] = fm["amfi_code"].astype(str).str.strip()

nav = pd.read_csv(PROC / "clean_nav.csv")
nav["amfi_code"] = nav["amfi_code"].astype(str).str.strip()
nav["date"] = pd.to_datetime(nav["date"])
nav = nav.sort_values(["amfi_code", "date"]).drop_duplicates(subset=["amfi_code", "date"])

# 1. Daily returns: nav_t / nav_{t-1} - 1
nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
nav_valid = nav.dropna(subset=["daily_return"]).copy()
print(
    f"Daily returns summary: count={len(nav_valid)}, "
    f"min={nav_valid['daily_return'].min():.4f}, "
    f"median={nav_valid['daily_return'].median():.5f}, "
    f"max={nav_valid['daily_return'].max():.4f}"
)

bench = pd.read_csv(PROC / "clean_benchmark_indices.csv")
bench["date"] = pd.to_datetime(bench["date"])
bench = bench.sort_values("date")

index_col = next(
    (c for c in bench.columns if any(k in c.lower() for k in ("index", "name", "symbol", "benchmark"))),
    None,
)
val_col = next(
    (c for c in bench.columns if c.lower() in {"close", "value", "nav", "price", "index_value", "level"}),
    None,
)

bench_piv = pd.DataFrame()
nifty100_ret = pd.Series(dtype=float)
nifty50_ret = pd.Series(dtype=float)

if index_col and val_col:
    bench_piv = bench.pivot_table(index="date", columns=index_col, values=val_col, aggfunc="last").sort_index()
    bench_rets = bench_piv.pct_change()
    n100_col = next((c for c in bench_rets.columns if "100" in str(c).lower()), None)
    n50_col = next((c for c in bench_rets.columns if "50" in str(c).lower()), None)
    if n100_col:
        nifty100_ret = bench_rets[n100_col].dropna()
    if n50_col:
        nifty50_ret = bench_rets[n50_col].dropna()
    if len(nifty100_ret) == 0 and len(nifty50_ret) > 0:
        nifty100_ret = nifty50_ret  # fallback: NIFTY50 is the only index in clean_benchmark_indices.csv

def calc_cagr(series: pd.DataFrame, years: int) -> float:
    end_date = series["date"].max()
    start_target = end_date - pd.DateOffset(years=years)
    sub = series[series["date"] >= start_target]
    if len(sub) < 2:
        return np.nan
    start_nav = sub.iloc[0]["nav"]
    end_nav = sub.iloc[-1]["nav"]
    actual_years = max((sub.iloc[-1]["date"] - sub.iloc[0]["date"]).days / 365.25, 0.1)
    if start_nav <= 0 or end_nav <= 0:
        return np.nan
    return (end_nav / start_nav) ** (1 / actual_years) - 1

def max_drawdown_info(grp: pd.DataFrame):
    g = grp.sort_values("date").copy()
    g["running_max"] = g["nav"].cummax()
    g["dd"] = g["nav"] / g["running_max"] - 1.0
    min_idx = g["dd"].idxmin()
    trough_date = g.loc[min_idx, "date"]
    max_dd = float(g.loc[min_idx, "dd"])
    peak_rows = g[(g["date"] <= trough_date) & (g["nav"] == g.loc[min_idx, "running_max"])]
    peak_date = peak_rows["date"].iloc[-1] if len(peak_rows) else g["date"].iloc[0]
    return max_dd, peak_date.strftime("%Y-%m-%d"), trough_date.strftime("%Y-%m-%d")

perf_rows = []
alpha_beta_rows = []

for code, grp in nav.groupby("amfi_code"):
    grp = grp.sort_values("date").copy()
    r = grp.set_index("date")["daily_return"].dropna()
    if len(r) < 10:
        continue

    ann_ret = r.mean() * 252
    ann_vol = r.std(ddof=1) * ANN_FACTOR
    sharpe = (ann_ret - RF) / ann_vol if ann_vol > 0 else np.nan

    # Sortino: denominator uses downside deviation over negative return days
    downside = r[r < 0]
    down_dev = np.sqrt((downside ** 2).mean()) * ANN_FACTOR if len(downside) > 0 else np.nan
    sortino = (ann_ret - RF) / down_dev if down_dev and down_dev > 0 else np.nan

    cagr_1y = calc_cagr(grp, 1)
    cagr_3y = calc_cagr(grp, 3)
    cagr_5y = calc_cagr(grp, 5)

    mdd, peak_dt, trough_dt = max_drawdown_info(grp)

    alpha_ann, beta, r_val, p_val, te_100, te_50 = np.nan, np.nan, np.nan, np.nan, np.nan, np.nan
    if len(nifty100_ret) > 0:
        aligned = pd.DataFrame({"fund": r, "bench": nifty100_ret}).dropna()
        if len(aligned) >= 20:
            slope, intercept, r_val, p_val, _ = stats.linregress(aligned["bench"], aligned["fund"])
            beta = float(slope)
            alpha_ann = float(intercept * 252)
            te_100 = float((aligned["fund"] - aligned["bench"]).std(ddof=1) * ANN_FACTOR)

    if len(nifty50_ret) > 0:
        aligned_50 = pd.DataFrame({"fund": r, "bench": nifty50_ret}).dropna()
        if len(aligned_50) >= 20:
            te_50 = float((aligned_50["fund"] - aligned_50["bench"]).std(ddof=1) * ANN_FACTOR)

    meta = fm[fm["amfi_code"] == code]
    scheme_name = meta["scheme_name"].iloc[0] if len(meta) else code
    fund_house = meta["fund_house"].iloc[0] if len(meta) else ""
    er = (
        float(meta["expense_ratio_pct"].iloc[0])
        if ("expense_ratio_pct" in meta and len(meta) and pd.notna(meta["expense_ratio_pct"].iloc[0]))
        else np.nan
    )

    perf_rows.append({
        "amfi_code": code,
        "scheme_name": scheme_name,
        "fund_house": fund_house,
        "expense_ratio_pct": er,
        "cagr_1y": cagr_1y,
        "cagr_3y": cagr_3y,
        "cagr_5y": cagr_5y,
        "ann_return": ann_ret,
        "ann_volatility": ann_vol,
        "sharpe_ratio": sharpe,
        "sortino_ratio": sortino,
        "alpha_ann": alpha_ann,
        "beta_nifty100": beta,
        "tracking_error_nifty100": te_100,
        "tracking_error_nifty50": te_50,
        "max_drawdown": mdd,
        "dd_peak_date": peak_dt,
        "dd_trough_date": trough_dt,
    })

    alpha_beta_rows.append({
        "amfi_code": code,
        "scheme_name": scheme_name,
        "alpha_ann": alpha_ann,
        "beta_nifty100": beta,
        "r_value": r_val,
        "p_value": p_val,
        "tracking_error_nifty100": te_100,
        "tracking_error_nifty50": te_50,
    })

df_perf = pd.DataFrame(perf_rows)
df_ab = pd.DataFrame(alpha_beta_rows)

# Composite Scorecard (0-100)
ret_proxy = df_perf["cagr_3y"].fillna(df_perf["ann_return"])
r_3y = ret_proxy.rank(pct=True, method="average")
r_sharpe = df_perf["sharpe_ratio"].rank(pct=True, method="average")
r_alpha = df_perf["alpha_ann"].rank(pct=True, method="average")
r_er_inv = (-df_perf["expense_ratio_pct"]).rank(pct=True, method="average")
r_mdd_inv = (-df_perf["max_drawdown"].abs()).rank(pct=True, method="average")

score = (
    0.30 * r_3y.fillna(0.5)
    + 0.25 * r_sharpe.fillna(0.5)
    + 0.20 * r_alpha.fillna(0.5)
    + 0.15 * r_er_inv.fillna(0.5)
    + 0.10 * r_mdd_inv.fillna(0.5)
) * 100.0

df_perf["fund_score_0_100"] = score.round(2)
df_perf = df_perf.sort_values("fund_score_0_100", ascending=False).reset_index(drop=True)
df_perf["rank"] = df_perf.index + 1

scorecard_cols = [
    "rank", "amfi_code", "scheme_name", "fund_house", "fund_score_0_100",
    "cagr_1y", "cagr_3y", "cagr_5y", "sharpe_ratio", "sortino_ratio",
    "alpha_ann", "beta_nifty100", "expense_ratio_pct", "max_drawdown",
    "dd_peak_date", "dd_trough_date", "tracking_error_nifty100", "tracking_error_nifty50"
]
df_perf[scorecard_cols].to_csv(OUT_DIR / "fund_scorecard.csv", index=False)
df_ab.to_csv(OUT_DIR / "alpha_beta.csv", index=False)

# Benchmark comparison chart: Top 5 funds vs Nifty 50 & Nifty 100 (3-year)
top5_codes = df_perf.head(5)["amfi_code"].tolist()
nav_piv = nav.pivot(index="date", columns="amfi_code", values="nav").sort_index()
end_dt = nav_piv.index.max()
start_3y = end_dt - pd.DateOffset(years=3)
nav_3y = nav_piv.loc[nav_piv.index >= start_3y, top5_codes].ffill().bfill()
norm_funds = (nav_3y / nav_3y.iloc[0]) * 100.0

plt.figure(figsize=(12, 6))
for code in top5_codes:
    label = str(df_perf.loc[df_perf["amfi_code"] == code, "scheme_name"].iloc[0])[:32]
    plt.plot(norm_funds.index, norm_funds[code], linewidth=2, label=f"{code} - {label}")

if len(bench_piv) > 0:
    b_3y = bench_piv.loc[bench_piv.index >= start_3y].ffill().bfill()
    for col in b_3y.columns:
        low = str(col).lower()
        if "50" in low or "100" in low:
            norm_b = (b_3y[col] / b_3y[col].iloc[0]) * 100.0
            plt.plot(norm_b.index, norm_b, linestyle="--", linewidth=2, label=f"Benchmark: {col}")

plt.title("Top 5 Funds vs Nifty 50 & Nifty 100 (3-Year Normalized, Base = 100)")
plt.xlabel("Date")
plt.ylabel("Normalized Value (Base = 100)")
plt.legend(bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.savefig(CHART_DIR / "benchmark_comparison_top5.png", dpi=160)
plt.close()

print(f"Wrote {OUT_DIR / 'fund_scorecard.csv'} ({len(df_perf)} funds)")
print(f"Wrote {OUT_DIR / 'alpha_beta.csv'}")
print(f"Wrote {CHART_DIR / 'benchmark_comparison_top5.png'}")
