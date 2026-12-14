"""Run the variance SQL, write driver commentary, and build:
- reports/variance_report_2012.xlsx : Excel report with live formulas, conditional formatting and charts
- reports/powerbi_model.xlsx       : clean tables (Actuals, Budget, Forecast) used as the Power BI data source
"""
import sqlite3
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.table import Table, TableStyleInfo

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
con = sqlite3.connect(ROOT / "data" / "finance.db")

res = {}
for block in (ROOT / "sql" / "variance.sql").read_text().split("-- name: ")[1:]:
    name, query = block.split("\n", 1)
    res[name.strip()] = pd.read_sql_query(query, con)
    res[name.strip()].to_csv(REPORTS / f"{name.strip()}.csv", index=False)

mv, cv = res["monthly_variance"], res["category_variance"]
fc = pd.read_csv(REPORTS / "forecast_by_month.csv", parse_dates=["month"])
bt = pd.read_csv(REPORTS / "forecast_backtest.csv")

# Driver commentary, written from the numbers
def money_s(v):
    return f"{'+' if v >= 0 else '-'}${abs(v):,.0f}"


tot_a, tot_b = mv["actual_sales"].sum(), mv["budget_sales"].sum()
pa, pb = mv["actual_profit"].sum(), mv["budget_profit"].sum()
worst_m = mv.loc[mv["var_to_budget"].idxmin()]
best_m = mv.loc[mv["var_to_budget"].idxmax()]
miss = cv.iloc[0]
commentary = [
    f"Sales finished at ${tot_a:,.0f}, {money_s(tot_a - tot_b)} ({(tot_a - tot_b) / tot_b:+.1%}) against budget.",
    f"Profit finished at ${pa:,.0f}, {money_s(pa - pb)} ({(pa - pb) / pb:+.1%}) against budget: revenue grew but margin fell.",
    f"{miss['category']} was the biggest miss: sales {miss['var_to_budget_pct']:+.1f}% vs budget and a {miss['margin_pct']:.1f}% margin.",
    f"Largest monthly miss: {pd.to_datetime(worst_m['month']):%B} ({worst_m['var_to_budget_pct']:+.1f}% vs budget); "
    f"best month: {pd.to_datetime(best_m['month']):%B} ({best_m['var_to_budget_pct']:+.1f}%).",
    f"Forecast method tested on 2012: {bt.iloc[-1]['mape_seasonal_trend_pct']:.1f}% average monthly error for the company total, "
    f"vs {bt.iloc[-1]['mape_seasonal_naive_pct']:.1f}% for a same-month-last-year guess.",
]
(REPORTS / "commentary.txt").write_text("\n".join(f"- {c}" for c in commentary) + "\n")
print("\n".join(commentary))

head, fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E78")
red = PatternFill("solid", fgColor="F8CBAD")
green = PatternFill("solid", fgColor="C6EFCE")
money = '#,##0;(#,##0)'


def write_table(ws, df, start_row=1):
    ws.append(list(df.columns)) if start_row == 1 else None
    for c in ws[start_row]:
        c.font, c.fill = head, fill
    for row in df.itertuples(index=False):
        ws.append(list(row))
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 16
    ws.freeze_panes = "A2"


# ---------- Excel variance report ----------
wb = Workbook()
dash = wb.active
dash.title = "Dashboard"

mws = wb.create_sheet("Monthly Variance")
mdf = mv[["month", "actual_sales", "budget_sales", "prior_year_sales", "actual_profit", "budget_profit"]].copy()
mdf["month"] = pd.to_datetime(mdf["month"]).dt.strftime("%b %Y")
mws.append(["Month", "Actual sales", "Budget sales", "Prior-year sales", "Actual profit", "Budget profit",
            "Var to budget", "Var to budget %", "YoY %"])
for i, r in enumerate(mdf.itertuples(index=False), start=2):
    mws.append(list(r) + [f"=B{i}-C{i}", f"=G{i}/C{i}", f"=B{i}/D{i}-1"])
for c in mws[1]:
    c.font, c.fill = head, fill
for row in mws.iter_rows(min_row=2, min_col=2, max_col=7):
    for c in row:
        c.number_format = money
for row in mws.iter_rows(min_row=2, min_col=8, max_col=9):
    for c in row:
        c.number_format = "0.0%"
last = mws.max_row
mws.conditional_formatting.add(f"G2:G{last}", CellIsRule(operator="lessThan", formula=["0"], fill=red))
mws.conditional_formatting.add(f"G2:G{last}", CellIsRule(operator="greaterThan", formula=["0"], fill=green))
for col in "ABCDEFGHI":
    mws.column_dimensions[col].width = 16
mws.freeze_panes = "A2"

cws = wb.create_sheet("Category Variance")
cws.append(["Category", "Actual sales", "Budget sales", "Actual profit", "Budget profit",
            "Sales var", "Sales var %", "Profit var", "Margin %"])
for i, r in enumerate(cv.itertuples(index=False), start=2):
    cws.append([r.category, r.actual_sales, r.budget_sales, r.actual_profit, r.budget_profit,
                f"=B{i}-C{i}", f"=F{i}/C{i}", f"=D{i}-E{i}", f"=D{i}/B{i}"])
for c in cws[1]:
    c.font, c.fill = head, fill
for row in cws.iter_rows(min_row=2, min_col=2, max_col=8):
    for c in row:
        c.number_format = money
for row in cws.iter_rows(min_row=2, min_col=7, max_col=7):
    for c in row:
        c.number_format = "0.0%"
for row in cws.iter_rows(min_row=2, min_col=9, max_col=9):
    for c in row:
        c.number_format = "0.0%"
cws.conditional_formatting.add("F2:F4", CellIsRule(operator="lessThan", formula=["0"], fill=red))
cws.conditional_formatting.add("H2:H4", CellIsRule(operator="lessThan", formula=["0"], fill=red))
for col in "ABCDEFGHI":
    cws.column_dimensions[col].width = 16

fws = wb.create_sheet("Forecast 2013")
f13 = fc[fc["month"].dt.year == 2013].pivot_table(index="month", columns="category", values="forecast", aggfunc="sum")
fws.append(["Month"] + list(f13.columns) + ["Total"])
for i, (m, r) in enumerate(f13.iterrows(), start=2):
    fws.append([m.strftime("%b %Y")] + [round(v, 0) for v in r.values] + [f"=SUM(B{i}:D{i})"])
fws.append(["Total"] + [f"=SUM({c}2:{c}13)" for c in "BCDE"])
for c in fws[1]:
    c.font, c.fill = head, fill
for row in fws.iter_rows(min_row=2, min_col=2, max_col=5):
    for c in row:
        c.number_format = money
for col in "ABCDE":
    fws.column_dimensions[col].width = 18
bws = wb.create_sheet("Forecast Backtest")
write_table(bws, bt)

# Dashboard: KPI tiles with formulas, commentary and charts
dash["A1"] = "2012 Financial Performance: Actual vs Budget vs Prior Year"
dash["A1"].font = Font(bold=True, size=16)
kpis = [("Actual sales", "=SUM('Monthly Variance'!B2:B13)"),
        ("Budget sales", "=SUM('Monthly Variance'!C2:C13)"),
        ("Sales var to budget", "=B3-B4"),
        ("Actual profit", "=SUM('Monthly Variance'!E2:E13)"),
        ("Budget profit", "=SUM('Monthly Variance'!F2:F13)"),
        ("Profit var to budget", "=B6-B7"),
        ("Sales growth vs 2011", "=B3/SUM('Monthly Variance'!D2:D13)-1"),
        ("2013 sales forecast", "='Forecast 2013'!E14")]
dash.append([])
for i, (k, f) in enumerate(kpis, start=3):
    dash[f"A{i}"], dash[f"B{i}"] = k, f
    dash[f"A{i}"].font = Font(bold=True)
    dash[f"B{i}"].number_format = "0.0%" if "growth" in k else money
dash.conditional_formatting.add("B5", CellIsRule(operator="lessThan", formula=["0"], fill=red))
dash.conditional_formatting.add("B8", CellIsRule(operator="lessThan", formula=["0"], fill=red))
dash["A12"] = "What happened"
dash["A12"].font = Font(bold=True, size=12)
for i, c in enumerate(commentary, start=13):
    dash[f"A{i}"] = f"• {c}"
dash.column_dimensions["A"].width = 26
dash.column_dimensions["B"].width = 16

line = LineChart()
line.title, line.y_axis.title, line.height, line.width = "2012 monthly sales: actual vs budget vs prior year", "Sales", 8, 18
line.add_data(Reference(mws, min_col=2, max_col=4, min_row=1, max_row=13), titles_from_data=True)
line.set_categories(Reference(mws, min_col=1, min_row=2, max_row=13))
dash.add_chart(line, "D2")
bar = BarChart()
bar.title, bar.height, bar.width = "Profit by category: actual vs budget", 8, 18
bar.add_data(Reference(cws, min_col=4, max_col=5, min_row=1, max_row=4), titles_from_data=True)
bar.set_categories(Reference(cws, min_col=1, min_row=2, max_row=4))
dash.add_chart(bar, "D19")
wb.save(REPORTS / "variance_report_2012.xlsx")

# ---------- Power BI data source: one Excel table per entity ----------
act = pd.read_sql_query("SELECT * FROM actuals", con, parse_dates=["month"])
bud = pd.read_sql_query("SELECT * FROM budget", con, parse_dates=["month"])
fcast = fc.rename(columns={"actual": "actual_sales", "forecast": "forecast_sales", "naive": "naive_sales"})
pb = Workbook()
pb.remove(pb.active)
for name, df in [("Actuals", act), ("Budget", bud), ("Forecast", fcast)]:
    ws = pb.create_sheet(name)
    ws.append(list(df.columns))
    for r in df.itertuples(index=False):
        ws.append([v.to_pydatetime() if isinstance(v, pd.Timestamp) else (None if pd.isna(v) else v) for v in r])
    for c in ws["A"][1:]:
        c.number_format = "yyyy-mm-dd"
    ref = f"A1:{ws.cell(1, df.shape[1]).column_letter}{len(df) + 1}"
    t = Table(displayName=name, ref=ref)
    t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True)
    ws.add_table(t)
pb.save(REPORTS / "powerbi_model.xlsx")
print("Saved Excel report and Power BI data source")
