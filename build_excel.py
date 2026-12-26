import json
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

R = json.load(open("outputs/results.json"))
M, A, P = R["meta"], R["assets"], R["portfolios"]
T = M["tickers"]
PLABEL = {"equal_weight": "Equal-weighted", "max_sharpe": "Maximum Sharpe", "min_variance": "Minimum variance"}
prices = pd.read_csv("outputs/prices_analysis.csv", index_col=0, parse_dates=True)
rets = pd.read_csv("outputs/returns.csv", index_col=0, parse_dates=True)
cov = rets.cov() * 252

NAVY = "123A5F"; TEAL = "0E7C66"; LIGHT = "EAF1F7"
hdr_font = Font(bold=True, color="FFFFFF"); hdr_fill = PatternFill("solid", fgColor=NAVY)
title_font = Font(bold=True, size=14, color=NAVY); sub_font = Font(bold=True, size=11, color=NAVY)
thin = Border(bottom=Side(style="thin", color="D8E1EA"))

wb = Workbook()

def header(ws, row, values, widths=None):
    for j, v in enumerate(values, 1):
        c = ws.cell(row=row, column=j, value=v)
        c.font = hdr_font; c.fill = hdr_fill; c.alignment = Alignment(horizontal="center", wrap_text=True)
    if widths:
        for j, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = ws.cell(row=row + 1, column=1).coordinate

# README
ws = wb.active; ws.title = "README"; ws.sheet_properties.tabColor = NAVY
ws.column_dimensions["A"].width = 110
lines = [
    ("Investment Portfolio Optimisation & Risk Analytics", title_font),
    ("", None),
    ("Business scenario: an investment management firm wants a portfolio that balances expected return against risk, "
     "using 11 US stocks and ETFs.", None),
    (f"Data: {M['source']}. Analysis window {M['start']} to {M['end']} ({M['trading_days']:,} trading days), USD. "
     "Prices fetched 2026-12-26; 2020 prices used only as the base for the first return and the 200-day moving average.", None),
    ("Method: daily simple returns; annualised return = mean daily return x 252; volatility = daily std x SQRT(252); "
     "Sharpe uses a 4% p.a. risk-free rate; optimisation is long-only, weights sum to 100%, max 30% per asset; "
     "VaR is historical (percentile of realised returns).", None),
    (f"QA metric: maximum-Sharpe portfolio Sharpe ratio = {P['max_sharpe']['sharpe']:.2f} "
     "(identical on the dashboard, PDF summary and the Portfolios sheet formula).", None),
    ("", None),
    ("Sheets", sub_font),
    ("Prices / Returns — adjusted closing prices and daily simple returns used throughout.", None),
    ("Asset_Metrics — per-asset return, volatility, Sharpe, drawdown, beta, VaR.", None),
    ("Correlation / Covariance — daily-return correlation matrix and annualised covariance matrix.", None),
    ("Frontier — efficient-frontier points (return, volatility, Sharpe).", None),
    ("Portfolios — weights for the three portfolios with live Excel formulas for return, volatility and Sharpe; "
     "drawdown/VaR/growth are values computed in Python (labelled).", None),
    ("Regime_Analysis — bull/bear and high-volatility/calm performance, plus the worst SPY drawdown episode.", None),
    ("Data_Dictionary — definitions for every field.", None),
    ("", None),
    ("Limitations: in-sample optimisation (weights estimated on the same history used for evaluation) flatters the "
     "optimised portfolios; past performance does not guarantee future results; expected-return estimation error is "
     "the main weakness of mean-variance optimisation.", None),
]
for i, (txt, font) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=txt)
    if font: c.font = font
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[i].height = 30 if len(txt) > 110 else 16

# Prices & Returns
for name, df, fmt in [("Prices", prices, '#,##0.00'), ("Returns", rets, '0.00%')]:
    ws = wb.create_sheet(name)
    header(ws, 1, ["Date"] + T, [13] + [11] * len(T))
    for i, (d, row) in enumerate(df.iterrows(), 2):
        ws.cell(row=i, column=1, value=d).number_format = "yyyy-mm-dd"
        for j, t in enumerate(T, 2):
            c = ws.cell(row=i, column=j, value=float(row[t])); c.number_format = fmt

# Asset metrics
ws = wb.create_sheet("Asset_Metrics")
header(ws, 1, ["Ticker", "Name", "Ann. return", "CAGR", "Volatility", "Sharpe (rf 4%)",
               "Max drawdown", "Beta vs SPY", "VaR 95% daily", "Total return"],
       [10, 24, 13, 11, 12, 14, 14, 12, 13, 13])
for i, t in enumerate(T, 2):
    a = A[t]
    vals = [t, a["name"], a["ann_return"], a["cagr"], a["ann_vol"], a["sharpe"],
            a["max_drawdown"], a["beta_spy"], a["var95_daily"], a["total_return"]]
    for j, v in enumerate(vals, 1):
        c = ws.cell(row=i, column=j, value=v); c.border = thin
        if j >= 3: c.number_format = '0.00%' if j != 6 and j != 8 else '0.00'

# Correlation & Covariance
for name, df in [("Correlation", rets.corr()), ("Covariance", cov)]:
    ws = wb.create_sheet(name)
    header(ws, 1, [""] + T, [10] + [10] * len(T))
    for i, t in enumerate(T, 2):
        ws.cell(row=i, column=1, value=t).font = Font(bold=True)
        for j, u in enumerate(T, 2):
            c = ws.cell(row=i, column=j, value=float(df.loc[t, u]))
            c.number_format = '0.00' if name == "Correlation" else '0.0000'
    if name == "Correlation":
        ws.conditional_formatting.add(f"B2:{get_column_letter(1+len(T))}{1+len(T)}",
            ColorScaleRule(start_type="num", start_value=-0.2, start_color="F4B8B8",
                           mid_type="num", mid_value=0.3, mid_color="FFFFFF",
                           end_type="num", end_value=1, end_color="7FB3D9"))
        ws.cell(row=len(T) + 3, column=1,
                value="Correlation of daily simple returns. SPY-QQQ = 0.94 (little diversification); "
                      "JNJ is the main diversifier.").font = Font(italic=True, color="5A6B7C")
    else:
        ws.cell(row=len(T) + 3, column=1,
                value="Annualised covariance of daily returns (daily covariance x 252). Used by the "
                      "Portfolios sheet volatility formulas.").font = Font(italic=True, color="5A6B7C")

# Frontier
ws = wb.create_sheet("Frontier")
header(ws, 1, ["Point", "Ann. return", "Volatility", "Sharpe (rf 4%)"], [10, 14, 14, 16])
for i, f in enumerate(R["frontier"], 2):
    for j, v in enumerate([i - 1, f["ann_return"], f["ann_vol"], f["sharpe"]], 1):
        c = ws.cell(row=i, column=j, value=v); c.border = thin
        if j in (2, 3): c.number_format = '0.00%'
        if j == 4: c.number_format = '0.00'
ws.cell(row=len(R["frontier"]) + 3, column=1,
        value="Lowest-volatility portfolio at each return level; long-only, max 30% per asset.").font = Font(italic=True, color="5A6B7C")

# Portfolios with live formulas
ws = wb.create_sheet("Portfolios")
ws.column_dimensions["A"].width = 26
for j in range(2, 6): ws.column_dimensions[get_column_letter(j)].width = 18
ws.cell(row=1, column=1, value="Portfolio weights and metrics").font = title_font
header(ws, 2, ["Asset"] + [PLABEL[k] for k in P])
for i, t in enumerate(T):
    r = 3 + i
    ws.cell(row=r, column=1, value=f"{t} · {M['names'][t]}")
    for j, k in enumerate(P, 2):
        c = ws.cell(row=r, column=j, value=P[k]["weights"][i]); c.number_format = '0.00%'; c.border = thin
w_top, w_bot = 3, 2 + len(T)
r = w_bot + 1
ws.cell(row=r, column=1, value="Total weight").font = Font(bold=True)
for j in range(2, 5):
    col = get_column_letter(j)
    c = ws.cell(row=r, column=j, value=f"=SUM({col}{w_top}:{col}{w_bot})")
    c.number_format = '0.00%'; c.font = Font(bold=True)
r += 2
ws.cell(row=r, column=1, value="Metrics (formulas where shown)").font = sub_font
metrics = [
    ("Annualised return (formula)", '0.00%', lambda col: f"=SUMPRODUCT({col}{w_top}:{col}{w_bot},Asset_Metrics!$C$2:$C$12)"),
    ("Volatility (formula)", '0.00%', lambda col: f"=SQRT(MMULT(MMULT(TRANSPOSE({col}{w_top}:{col}{w_bot}),Covariance!$B$2:$L$12),{col}{w_top}:{col}{w_bot}))"),
    ("Sharpe ratio, rf 4% (formula)", '0.00', None),  # filled below referencing rows above
    ("CAGR (Python value)", '0.00%', "cagr"),
    ("Maximum drawdown (Python value)", '0.00%', "max_drawdown"),
    ("VaR 95% daily (Python value)", '0.00%', "var95_daily"),
    ("VaR 99% daily (Python value)", '0.00%', "var99_daily"),
    ("VaR 95% monthly (Python value)", '0.00%', "var95_monthly"),
    ("VaR 99% monthly (Python value)", '0.00%', "var99_monthly"),
    ("Growth of $100,000 (Python value)", '$#,##0', "final_100k"),
]
ret_row = r + 1; vol_row = r + 2
for mi, (label, fmt, src) in enumerate(metrics):
    rr = r + 1 + mi
    ws.cell(row=rr, column=1, value=label)
    for j, k in enumerate(P, 2):
        col = get_column_letter(j)
        if callable(src):
            v = src(col)
        elif src is None:
            v = f"=({col}{ret_row}-0.04)/{col}{vol_row}"
        else:
            v = P[k][src]
        c = ws.cell(row=rr, column=j, value=v); c.number_format = fmt; c.border = thin
        if "Sharpe" in label: c.font = Font(bold=True)
note_r = r + 1 + len(metrics) + 1
ws.cell(row=note_r, column=1,
        value="Volatility formula uses the Covariance sheet (array formula; in older Excel confirm with Ctrl+Shift+Enter). "
              "QA metric: Maximum Sharpe Sharpe ratio = 1.39.").font = Font(italic=True, color="5A6B7C")

# Regime analysis
ws = wb.create_sheet("Regime_Analysis")
header(ws, 1, ["Regime", "Days", "Share", "Portfolio", "Ann. return", "Volatility", "Sharpe", "Max drawdown*"],
       [34, 9, 9, 20, 13, 12, 10, 14])
regime_label = {"bull": "Bull (SPY > 200-day avg)", "bear": "Bear (SPY < 200-day avg)",
                "high_volatility": "High volatility (top quartile)", "calm": "Calm"}
row = 2
for rk, rv in R["regimes"].items():
    for k in P:
        vals = [regime_label[rk], rv["days"], rv["share"], PLABEL[k], rv[k]["ann_return"],
                rv[k]["ann_vol"], rv[k]["sharpe"], rv[k]["max_drawdown"]]
        for j, v in enumerate(vals, 1):
            c = ws.cell(row=row, column=j, value=v); c.border = thin
            if j in (3, 5, 6, 8): c.number_format = '0.0%'
            if j == 7: c.number_format = '0.00'
        row += 1
ep = R["episode"]
row += 1
ws.cell(row=row, column=1, value=f"Worst SPY drawdown episode: {ep['peak_date']} to {ep['trough_date']} "
        f"(SPY {ep['spy_drawdown']:.1%})").font = sub_font
row += 1
header(ws, row, ["Portfolio", "Total return over episode", "Volatility"], [20, 26, 14])
for k in P:
    row += 1
    ws.cell(row=row, column=1, value=PLABEL[k])
    c = ws.cell(row=row, column=2, value=ep[k]["total_return"]); c.number_format = '0.0%'
    c = ws.cell(row=row, column=3, value=ep[k]["ann_vol"]); c.number_format = '0.0%'
row += 2
ws.cell(row=row, column=1, value="* Regime drawdown is measured across regime days only (concatenated), "
        "so it can exceed the full-sample drawdown.").font = Font(italic=True, color="5A6B7C")

# Data dictionary
ws = wb.create_sheet("Data_Dictionary")
header(ws, 1, ["Field", "Definition"], [28, 105])
defs = [
    ("Adjusted close", "Closing price adjusted for dividends and splits (Yahoo Finance). USD."),
    ("Daily simple return", "Price today / price yesterday - 1."),
    ("Annualised return", "Mean daily return x 252 trading days (arithmetic)."),
    ("CAGR", "Compound annual growth rate of the cumulative wealth path."),
    ("Volatility", "Standard deviation of daily returns x SQRT(252)."),
    ("Sharpe ratio", "(Annualised return - 4% risk-free rate) / volatility."),
    ("Maximum drawdown", "Largest peak-to-trough fall in cumulative wealth."),
    ("VaR 95% / 99%", "Historical Value at Risk: loss exceeded on the worst 5% / 1% of days "
     "(monthly: overlapping 21-trading-day returns). Shown as a positive loss %."),
    ("Beta vs SPY", "Covariance of asset returns with SPY / variance of SPY returns."),
    ("Efficient frontier", "Lowest-volatility portfolio for each target return; long-only, max 30% per asset."),
    ("Bull / Bear regime", "SPY above / below its 200-day moving average."),
    ("High-volatility regime", "Rolling 21-day SPY volatility in its top quartile over the sample."),
]
for i, (f, d) in enumerate(defs, 2):
    ws.cell(row=i, column=1, value=f).font = Font(bold=True)
    c = ws.cell(row=i, column=2, value=d); c.alignment = Alignment(wrap_text=True)
    ws.row_dimensions[i].height = 28

for name in ["Asset_Metrics", "Correlation", "Frontier", "Portfolios", "Regime_Analysis"]:
    wb[name].sheet_properties.tabColor = TEAL

out = "/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Optimisation_Workbook.xlsx"
wb.save(out)
print("saved", out, wb.sheetnames)
