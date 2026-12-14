-- Budget vs actual vs prior year for 2012, built from the actuals and budget tables.

-- name: monthly_variance
-- Total company by month: actual vs budget, vs prior year (LAG), and year-to-date (running SUM)
WITH m AS (
    SELECT month, SUM(sales) AS sales, SUM(profit) AS profit
    FROM actuals GROUP BY month
),
b AS (
    SELECT month, SUM(budget_sales) AS budget_sales, SUM(budget_profit) AS budget_profit
    FROM budget GROUP BY month
),
yoy AS (
    SELECT month, sales, profit,
           LAG(sales, 12) OVER (ORDER BY month) AS py_sales,
           LAG(profit, 12) OVER (ORDER BY month) AS py_profit
    FROM m
)
SELECT y.month,
       ROUND(y.sales, 0) AS actual_sales,
       ROUND(b.budget_sales, 0) AS budget_sales,
       ROUND(y.sales - b.budget_sales, 0) AS var_to_budget,
       ROUND((y.sales - b.budget_sales) * 100.0 / b.budget_sales, 1) AS var_to_budget_pct,
       ROUND(y.py_sales, 0) AS prior_year_sales,
       ROUND((y.sales - y.py_sales) * 100.0 / y.py_sales, 1) AS yoy_pct,
       ROUND(SUM(y.sales) OVER (ORDER BY y.month), 0) AS ytd_actual,
       ROUND(SUM(b.budget_sales) OVER (ORDER BY y.month), 0) AS ytd_budget,
       ROUND(y.profit, 0) AS actual_profit,
       ROUND(b.budget_profit, 0) AS budget_profit
FROM yoy y
JOIN b ON b.month = y.month
ORDER BY y.month;

-- name: category_variance
-- Full-year 2012 by category, ranked by the size of the sales miss
WITH a AS (
    SELECT category, SUM(sales) AS sales, SUM(profit) AS profit
    FROM actuals WHERE month >= '2012-01-01' GROUP BY category
),
p AS (
    SELECT category, SUM(sales) AS py_sales FROM actuals
    WHERE month >= '2011-01-01' AND month < '2012-01-01' GROUP BY category
),
b AS (
    SELECT category, SUM(budget_sales) AS budget_sales, SUM(budget_profit) AS budget_profit
    FROM budget GROUP BY category
)
SELECT a.category,
       ROUND(a.sales, 0) AS actual_sales,
       ROUND(b.budget_sales, 0) AS budget_sales,
       ROUND(a.sales - b.budget_sales, 0) AS var_to_budget,
       ROUND((a.sales - b.budget_sales) * 100.0 / b.budget_sales, 1) AS var_to_budget_pct,
       ROUND((a.sales - p.py_sales) * 100.0 / p.py_sales, 1) AS yoy_pct,
       ROUND(a.profit, 0) AS actual_profit,
       ROUND(b.budget_profit, 0) AS budget_profit,
       ROUND(a.profit * 100.0 / a.sales, 1) AS margin_pct,
       RANK() OVER (ORDER BY a.sales - b.budget_sales) AS miss_rank
FROM a JOIN b USING (category) JOIN p USING (category)
ORDER BY miss_rank;

-- name: annual_summary
SELECT SUBSTR(month, 1, 4) AS year,
       ROUND(SUM(sales), 0) AS sales,
       ROUND(SUM(profit), 0) AS profit,
       ROUND(SUM(profit) * 100.0 / SUM(sales), 1) AS margin_pct
FROM actuals
GROUP BY year
ORDER BY year;
