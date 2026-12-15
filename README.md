# Financial Forecasting & Variance Analysis: Actual vs Budget vs Prior Year

A month-end FP&A workflow on four years of retail sales (Superstore orders, 2009-2012): monthly actuals by product category, a 2012 budget, budget-vs-actual and year-over-year variance in SQL, driver commentary written from the numbers, a tested sales forecast for 2013, and an Excel variance report with live formulas and charts.

**Tools:** SQL (SQLite: CTEs, `LAG`, running totals with window functions) · Python (pandas, NumPy) · Excel (openpyxl: formulas, conditional formatting, charts) · Tableau

**Live dashboard:** [2012 actual vs budget vs forecast on Tableau Public](https://public.tableau.com/app/profile/durga.prasad.gundepalli/viz/FinancialForecastingandVariance2012/2012SalesBeatBudgetby3_1butProfitMissedby14_6FurnitureTurnedLoss-Making)

## Business questions
1. Did 2012 hit budget on sales and profit, and which categories and months drove the gap?
2. How did 2012 compare with 2011?
3. What should we expect for 2013, and how accurate is the forecast method?

## Results (2012)

| Metric | Value |
|---|---|
| Sales vs budget | $3.72M vs $3.61M budget: **+$111K (+3.1%)**, and +8.2% vs 2011 |
| Profit vs budget | $342K vs $401K budget: **-$59K (-14.6%)**, so revenue grew but margin fell |
| Margin | 9.2%, down from 11.1% in 2011 |
| Biggest miss | Furniture: sales -11.2% vs budget and a -0.5% margin (a loss, vs a $54K profit plan) |
| Biggest beats | Office Supplies +21.1% and Technology +5.8% vs budget |
| Weakest / strongest month | November -33.7% vs budget; May +39.5% |
| Forecast accuracy (tested on 2012) | 11.5% average monthly error for total sales vs 18.5% for a same-month-last-year guess; full-year total within 4.7% |
| 2013 sales forecast | $3.99M (Technology $1.63M, Furniture $1.22M, Office Supplies $1.14M) |

**Key takeaways**
- Top-line growth hid a profit problem: Furniture sales fell short and its margin went negative, so the fix is pricing and discounting in Furniture, not more volume.
- Monthly sales swing a lot (November was a third below plan), so management should track year-to-date variance and not react to a single month.
- The seasonal + trend forecast clearly beats a naive guess for the company total; category-level forecasts are noisier (20-29% monthly error) and are best used as ranges.

## How the budget and forecast are built
- **Budget 2012:** each month and category's 2011 actual sales x 1.05 (a 5% growth plan), with profit at the 2011 margin. This mirrors how a plan is often set from last year's run rate.
- **Forecast:** per category, a seasonal index (each month's share of its year) times a straight-line trend fitted to the last 24 de-seasonalized months. It is tested by training on 2009-2011 and forecasting 2012, then refit on all four years to forecast 2013.

## Output
- `reports/variance_report_2012.xlsx`:
  - **Dashboard**: KPI tiles driven by formulas, driver commentary, and charts (monthly actual vs budget vs prior year; profit by category)
  - **Monthly Variance** and **Category Variance**: variance $ and % as live formulas, with red/green highlighting
  - **Forecast 2013** and **Forecast Backtest**
- `reports/powerbi_model.xlsx`: clean `Actuals`, `Budget` and `Forecast` tables, ready to load into Power BI or Tableau
- `reports/commentary.txt` and the CSV results of each SQL query

## How to run
```
pip install -r requirements.txt
python run_all.py
```
Source data: Superstore sales sample (`data/superstore_orders.csv`, 8,399 orders), from github.com/curran/data.

## Project structure
| Path | What it does |
|---|---|
| `src/01_load.py` | monthly actuals by category, 2012 budget, loads SQLite |
| `src/02_forecast.py` | seasonal + trend forecast, 2012 backtest vs seasonal naive, 2013 forecast |
| `sql/variance.sql` | monthly variance with `LAG` for prior year and running YTD; category variance ranked by miss |
| `src/03_build_reports.py` | runs the SQL, writes the commentary, builds the Excel report and the Power BI data file |
