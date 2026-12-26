import json, subprocess
import numpy as np, pandas as pd
from openpyxl import load_workbook

R = json.load(open("outputs/results.json"))
# Independent recompute from raw prices
raw = pd.read_csv("data/prices_raw.csv", index_col=0, parse_dates=True)
prices = raw.loc["2020-12-31":"2026-12-24"]
rets = prices.pct_change().dropna()
mu = rets.mean().values * 252
cov = rets.cov().values * 252
for k, p in R["portfolios"].items():
    w = np.array(p["weights"])
    ann = w @ mu; vol = np.sqrt(w @ cov @ w); sharpe = (ann - 0.04) / vol
    pr = rets.values @ w
    wealth = np.cumprod(1 + pr)
    dd = (wealth / np.maximum.accumulate(wealth) - 1).min()
    print(k, "weights sum", round(w.sum(), 10),
          "ann", round(ann, 6), "vs", round(p["ann_return"], 6),
          "vol", round(vol, 6), "vs", round(p["ann_vol"], 6),
          "sharpe", round(sharpe, 6), "vs", round(p["sharpe"], 6),
          "maxdd", round(dd, 6), "vs", round(p["max_drawdown"], 6),
          "final", round(100000*wealth[-1], 2), "vs", round(p["final_100k"], 2))
    assert abs(w.sum() - 1) < 1e-9 and w.max() <= 0.300001
    assert abs(sharpe - p["sharpe"]) < 1e-9 and abs(dd - p["max_drawdown"]) < 1e-9

qa = f"{R['portfolios']['max_sharpe']['sharpe']:.2f}"
print("QA value:", qa)

html = open("/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Dashboard.html").read()
print("QA in dashboard:", qa in html, "| dashboard has no external refs:",
      "http://" not in html.replace("https://", "") and "src=\"http" not in html and "cdn" not in html.lower())

wb = load_workbook("/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Optimisation_Workbook.xlsx")
print("sheets:", wb.sheetnames)
for s in ["Prices", "Returns"]:
    print(s, "rows", wb[s].max_row, "cols", wb[s].max_column)
ws = wb["Portfolios"]
# evaluate formula inputs manually from sheet values
weights = {c: [ws.cell(row=r, column=c).value for r in range(3, 14)] for c in (2, 3, 4)}
am = wb["Asset_Metrics"]; asset_ret = [am.cell(row=r, column=3).value for r in range(2, 13)]
cv = wb["Covariance"]; covm = np.array([[cv.cell(row=r, column=c).value for c in range(2, 13)] for r in range(2, 13)])
for c, k in zip((2, 3, 4), R["portfolios"]):
    w = np.array(weights[c]); ann = w @ np.array(asset_ret); vol = np.sqrt(w @ covm @ w)
    print("Excel", k, "ann", round(ann, 6), "vol", round(vol, 6), "sharpe", round((ann-0.04)/vol, 4))
print("formula cells:", ws["B17"].value, "|", ws["C19"].value if ws["C19"].value else "")

out = subprocess.run(["pdftotext", "/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Executive_Summary.pdf", "-"],
                     capture_output=True, text=True)
print("QA in PDF:", qa in out.stdout)
info = subprocess.run(["pdfinfo", "/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Executive_Summary.pdf"],
                      capture_output=True, text=True)
print(info.stdout)
