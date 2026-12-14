"""Forecast monthly sales by category, test the method on 2012, then forecast 2013.

Method: seasonal index x trend, built per category from monthly history.
- trend: straight line fitted to the last 24 months of de-seasonalized sales
- seasonality: each calendar month's average share of its year, from all training years
Backtest: train on 2009-2011, forecast 2012, compare with what actually happened,
against a seasonal-naive baseline (same month last year).
"""
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
REPORTS.mkdir(exist_ok=True)

with sqlite3.connect(ROOT / "data" / "finance.db") as con:
    act = pd.read_sql_query("SELECT month, category, sales FROM actuals", con, parse_dates=["month"])


def seasonal_trend_forecast(history: pd.Series, horizon: int) -> np.ndarray:
    """history: monthly sales indexed by month start (full years)."""
    h = history.sort_index()
    yearly = h.groupby(h.index.year).transform("sum")
    idx = (h / yearly * 12).groupby(h.index.month).mean()          # seasonal index, averages 1
    deseason = h / idx.reindex(h.index.month).values
    recent = deseason.iloc[-24:]
    t = np.arange(len(recent))
    slope, intercept = np.polyfit(t, recent.values, 1)
    future_t = np.arange(len(recent), len(recent) + horizon)
    future_months = pd.date_range(h.index[-1] + pd.offsets.MonthBegin(1), periods=horizon, freq="MS")
    return (intercept + slope * future_t) * idx.reindex(future_months.month).values


def mape(actual, pred):
    return float(np.mean(np.abs((actual - pred) / actual)) * 100)


rows, back = [], []
for cat, g in act.groupby("category"):
    s = g.set_index("month")["sales"].asfreq("MS").fillna(0)
    train, test = s[s.index.year <= 2011], s[s.index.year == 2012]
    pred = seasonal_trend_forecast(train, 12)
    naive = train.iloc[-12:].values
    back.append({"category": cat,
                 "mape_seasonal_trend_pct": round(mape(test.values, pred), 1),
                 "mape_seasonal_naive_pct": round(mape(test.values, naive), 1),
                 "annual_error_seasonal_trend_pct": round((pred.sum() - test.sum()) / test.sum() * 100, 1),
                 "annual_error_seasonal_naive_pct": round((naive.sum() - test.sum()) / test.sum() * 100, 1)})
    for m, a, p, n in zip(test.index, test.values, pred, naive):
        rows.append({"month": m, "category": cat, "actual": round(a, 2), "forecast": round(p, 2), "naive": round(n, 2)})

    f13 = seasonal_trend_forecast(s, 12)
    for m, v in zip(pd.date_range("2013-01-01", periods=12, freq="MS"), f13):
        rows.append({"month": m, "category": cat, "actual": np.nan, "forecast": round(v, 2), "naive": np.nan})

fc = pd.DataFrame(rows)
fc.to_csv(REPORTS / "forecast_by_month.csv", index=False)
bt = pd.DataFrame(back)

# Company total backtest (sum of categories)
tot = fc[fc["month"].dt.year == 2012].groupby("month")[["actual", "forecast", "naive"]].sum()
bt = pd.concat([bt, pd.DataFrame([{
    "category": "Total company",
    "mape_seasonal_trend_pct": round(mape(tot["actual"].values, tot["forecast"].values), 1),
    "mape_seasonal_naive_pct": round(mape(tot["actual"].values, tot["naive"].values), 1),
    "annual_error_seasonal_trend_pct": round((tot["forecast"].sum() - tot["actual"].sum()) / tot["actual"].sum() * 100, 1),
    "annual_error_seasonal_naive_pct": round((tot["naive"].sum() - tot["actual"].sum()) / tot["actual"].sum() * 100, 1),
}])], ignore_index=True)
bt.to_csv(REPORTS / "forecast_backtest.csv", index=False)
print(bt.to_string(index=False))
f13_total = fc[fc["month"].dt.year == 2013]["forecast"].sum()
print(f"2013 sales forecast: {f13_total:,.0f} (2012 actual {tot['actual'].sum():,.0f})")
