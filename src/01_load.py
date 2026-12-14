"""Load Superstore orders, build monthly actuals by category, a 2012 budget, and save to SQLite."""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

orders = pd.read_csv(DATA / "superstore_orders.csv", encoding="latin1")
orders["Order Date"] = pd.to_datetime(orders["Order Date"])
orders["month"] = orders["Order Date"].dt.to_period("M").dt.to_timestamp()

# Monthly actuals by product category. Cost = sales minus profit (all costs, incl. shipping).
actuals = (orders.groupby(["month", "Product Category"], as_index=False)
           .agg(sales=("Sales", "sum"), profit=("Profit", "sum"), orders=("Order ID", "nunique")))
actuals = actuals.rename(columns={"Product Category": "category"})
actuals["cost"] = actuals["sales"] - actuals["profit"]
actuals[["sales", "profit", "cost"]] = actuals[["sales", "profit", "cost"]].round(2)

# Budget for 2012: the plan a finance team would set in late 2011 =
# each month and category's 2011 actual sales x (1 + planned growth); profit at the 2011 margin.
PLANNED_GROWTH = 0.05
base = actuals[actuals["month"].dt.year == 2011].copy()
budget = pd.DataFrame({
    "month": base["month"] + pd.DateOffset(years=1),
    "category": base["category"],
    "budget_sales": (base["sales"] * (1 + PLANNED_GROWTH)).round(2),
    "budget_profit": (base["profit"] * (1 + PLANNED_GROWTH)).round(2),
})

with sqlite3.connect(DATA / "finance.db") as con:
    actuals.assign(month=actuals["month"].dt.strftime("%Y-%m-%d")).to_sql("actuals", con, if_exists="replace", index=False)
    budget.assign(month=budget["month"].dt.strftime("%Y-%m-%d")).to_sql("budget", con, if_exists="replace", index=False)
print(f"Actuals: {len(actuals)} month-category rows, {actuals['month'].min():%b %Y} to {actuals['month'].max():%b %Y}")
print(f"Budget 2012: {len(budget)} rows, total sales plan {budget['budget_sales'].sum():,.0f}")
