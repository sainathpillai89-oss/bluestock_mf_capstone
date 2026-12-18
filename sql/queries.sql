-- 1. Top 5 fund houses by latest AUM
SELECT fund_house, aum_crore, date
FROM fact_aum
WHERE date = (SELECT MAX(date) FROM fact_aum)
ORDER BY aum_crore DESC
LIMIT 5;

-- 2. Average NAV per month by scheme
SELECT amfi_code, substr(date, 1, 7) AS year_month, ROUND(AVG(nav), 2) AS avg_nav
FROM fact_nav
GROUP BY amfi_code, year_month
LIMIT 20;

-- 3. Monthly SIP inflow & YoY growth
SELECT month, sip_inflow_crore, yoy_growth_pct
FROM fact_sip_industry
ORDER BY month;

-- 4. Transactions by state
SELECT state, COUNT(*) AS tx_count, ROUND(SUM(amount_inr), 2) AS total_amount_inr
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- 5. Funds with expense ratio < 1%
SELECT amfi_code, fund_house, scheme_name, expense_ratio_pct
FROM dim_fund
WHERE expense_ratio_pct < 1.0
ORDER BY expense_ratio_pct ASC;

-- 6. Transaction split by type
SELECT transaction_type, COUNT(*) AS tx_count, ROUND(SUM(amount_inr), 2) AS total_amount_inr
FROM fact_transactions
GROUP BY transaction_type;

-- 7. Top 10 schemes by latest NAV
SELECT f.amfi_code, f.scheme_name, n.nav
FROM fact_nav n
JOIN dim_fund f ON f.amfi_code = n.amfi_code
WHERE n.date = (SELECT MAX(date) FROM fact_nav)
ORDER BY n.nav DESC
LIMIT 10;

-- 8. Portfolio sector allocation
SELECT sector, ROUND(SUM(weight_pct), 2) AS total_weight_pct
FROM fact_portfolio
GROUP BY sector
ORDER BY total_weight_pct DESC;

-- 9. KYC verification split
SELECT kyc_status, COUNT(*) AS tx_count
FROM fact_transactions
GROUP BY kyc_status;

-- 10. Negative Sharpe ratio flags
SELECT amfi_code, sharpe_ratio, expense_ratio_pct
FROM fact_performance
WHERE negative_sharpe_flag = 1;
