# Day 1 Data Quality Summary

## Files Checked
- `1788499980509-304c1255-08_investor_transactions.csv`: rows/cols `(32778, 13)`, duplicates `0`, nulls `{}`
- `1788499982117-e3d6ab98-09_portfolio_holdings.csv`: rows/cols `(322, 8)`, duplicates `0`, nulls `{}`
- `1788499982615-f9647ab2-10_benchmark_indices.csv`: rows/cols `(8050, 3)`, duplicates `0`, nulls `{}`
- `1788499983024-b042c300-01_fund_master.csv`: rows/cols `(40, 15)`, duplicates `0`, nulls `{}`
- `1788499983331-4389156d-02_nav_history.csv`: rows/cols `(46000, 3)`, duplicates `0`, nulls `{}`
- `1788499984134-b0cbf625-03_aum_by_fund_house.csv`: rows/cols `(90, 5)`, duplicates `0`, nulls `{}`
- `1788499984405-d702a6c6-04_monthly_sip_inflows.csv`: rows/cols `(48, 6)`, duplicates `0`, nulls `{'yoy_growth_pct': 12}`
- `1788499984721-4b860901-05_category_inflows.csv`: rows/cols `(144, 3)`, duplicates `0`, nulls `{}`
- `1788499985036-da4a0c4a-06_industry_folio_count.csv`: rows/cols `(21, 6)`, duplicates `0`, nulls `{}`
- `1788499985420-bb134abf-07_scheme_performance.csv`: rows/cols `(40, 19)`, duplicates `0`, nulls `{}`

## Fund Master Summary
- Unique fund houses: 10
- Categories: ['Debt', 'Equity']
- Sub-categories: ['ELSS', 'Flexi Cap', 'Gilt', 'Index', 'Index/ETF', 'Large & Mid Cap', 'Large Cap', 'Liquid', 'Mid Cap', 'Short Duration', 'Small Cap', 'Value']
- Risk categories: ['High', 'Low', 'Moderate', 'Moderately High', 'Very High']

## Code Validation
- Master codes missing in nav_history: []
- Transaction codes missing in fund_master: []
