# Data Dictionary — Bluestock MF Capstone

- `dim_fund`: Master metadata for 40 mutual fund schemes (`amfi_code`, `fund_house`, `category`, `sub_category`, `expense_ratio_pct`, `risk_category`).
- `fact_nav`: Daily cleaned NAVs (`amfi_code`, `date`, `nav`, `daily_return_pct`).
- `fact_transactions`: Investor SIP/Lumpsum/Redemption records (`investor_id`, `transaction_date`, `amfi_code`, `transaction_type`, `amount_inr`, `state`, `city_tier`, `age_group`, `kyc_status`).
- `fact_performance`: Performance & risk flags (`amfi_code`, `expense_ratio_pct`, `sharpe_ratio`, `negative_sharpe_flag`, `expense_ratio_out_of_range`).
- `fact_portfolio`: Equity holdings per fund (`amfi_code`, `stock_symbol`, `sector`, `weight_pct`, `market_value_cr`).
- `fact_aum`: Quarterly AMC AUM (`date`, `fund_house`, `aum_lakh_crore`, `aum_crore`, `num_schemes`).
- `fact_sip_industry`: Monthly industry SIP inflows & accounts (`month`, `sip_inflow_crore`, `active_sip_accounts_crore`, `yoy_growth_pct`).
