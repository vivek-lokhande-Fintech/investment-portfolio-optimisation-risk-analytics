import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
                                Image, PageBreak, HRFlowable)

R = json.load(open("outputs/results.json"))
M, A, P = R["meta"], R["assets"], R["portfolios"]
T = M["tickers"]
PLABEL = {"equal_weight": "Equal-weighted", "max_sharpe": "Maximum Sharpe", "min_variance": "Minimum variance"}
PCOLOR = {"equal_weight": "#5b7fa6", "max_sharpe": "#0e7c66", "min_variance": "#c98a2d"}
NAVY = colors.HexColor("#123a5f")

def pct(x, d=1): return f"{x*100:.{d}f}%"

plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#b9c7d4", "axes.grid": True,
                     "grid.color": "#e3ebf2", "figure.dpi": 200})

# Charts
fig, ax = plt.subplots(figsize=(7.2, 3.1))
for k in P:
    s = pd.Series({pd.Timestamp(d): v for d, v in R["monthly_wealth"][k]})
    ax.plot(s.index, s.values, label=PLABEL[k], color=PCOLOR[k], lw=2)
ax.set_ylabel("Value of $100,000"); ax.legend(frameon=False, ncol=3, loc="upper left")
ax.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}")
fig.tight_layout(); fig.savefig("outputs/chart_wealth.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 3.4))
fx = [f["ann_vol"]*100 for f in R["frontier"]]; fy = [f["ann_return"]*100 for f in R["frontier"]]
ax.plot(fx, fy, color="#123a5f", lw=2.4, label="Efficient frontier")
for t in T:
    ax.scatter(A[t]["ann_vol"]*100, A[t]["ann_return"]*100, s=28, color="#9db4cc")
    ax.annotate(t, (A[t]["ann_vol"]*100, A[t]["ann_return"]*100), fontsize=7.5,
                xytext=(4, 3), textcoords="offset points")
for k in P:
    ax.scatter(P[k]["ann_vol"]*100, P[k]["ann_return"]*100, s=90, color=PCOLOR[k],
               edgecolor="white", zorder=5, label=PLABEL[k])
ax.set_xlabel("Annualised volatility (%)"); ax.set_ylabel("Annualised return (%)")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig("outputs/chart_frontier.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 3.2))
x = range(len(T)); wdt = 0.26
for j, k in enumerate(P):
    ax.bar([i + (j-1)*wdt for i in x], [P[k]["weights"][i]*100 for i in x],
           width=wdt, label=PLABEL[k], color=PCOLOR[k])
ax.set_xticks(list(x)); ax.set_xticklabels(T); ax.set_ylabel("Weight (%)")
ax.legend(frameon=False, ncol=3, fontsize=8)
fig.tight_layout(); fig.savefig("outputs/chart_alloc.png"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7.2, 2.6))
for k in P:
    s = pd.Series({pd.Timestamp(d): v*100 for d, v in R["monthly_drawdown"][k]})
    ax.plot(s.index, s.values, label=PLABEL[k], color=PCOLOR[k], lw=1.8)
ax.set_ylabel("Drawdown (%)"); ax.legend(frameon=False, ncol=3, fontsize=8)
fig.tight_layout(); fig.savefig("outputs/chart_dd.png"); plt.close(fig)

# PDF
styles = getSampleStyleSheet()
sTitle = ParagraphStyle("t", parent=styles["Title"], textColor=NAVY, fontSize=22, leading=26)
sH = ParagraphStyle("h", parent=styles["Heading2"], textColor=NAVY, spaceBefore=14, spaceAfter=6)
sB = ParagraphStyle("b", parent=styles["BodyText"], leading=14.5, spaceAfter=7)
sCap = ParagraphStyle("c", parent=styles["BodyText"], textColor=colors.HexColor("#5a6b7c"),
                      fontSize=8.5, leading=11, spaceBefore=3, spaceAfter=10)

def tbl(data, widths, align_right_from=1):
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 8.8),
        ("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef3f8")]),
        ("LINEBELOW", (0, 0), (-1, -2), 0.4, colors.HexColor("#d8e1ea")),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t

ms, ew, mv = P["max_sharpe"], P["equal_weight"], P["min_variance"]
ep = R["episode"]
story = []
story.append(Paragraph("Investment Portfolio Optimisation<br/>&amp; Risk Analytics", sTitle))
story.append(Spacer(1, 4))
story.append(Paragraph(f"Executive summary · {M['start']} to {M['end']} · {M['trading_days']:,} trading days · USD · "
                       f"Source: {M['source']}", sCap))
story.append(HRFlowable(width="100%", color=NAVY, thickness=1.2))

story.append(Paragraph("Scenario and question", sH))
story.append(Paragraph(
    "An investment management firm wants to construct a portfolio that balances expected return against risk. "
    "We analyse 11 liquid US assets — Apple, Microsoft, Nvidia, Amazon, Alphabet, Meta, JPMorgan, Johnson &amp; Johnson, "
    "ExxonMobil, and the SPY and QQQ ETFs — and ask three questions: how did each asset behave, what does the "
    "return–risk trade-off (efficient frontier) look like, and how do an equal-weighted portfolio and two optimised "
    "portfolios compare, including under different market conditions?", sB))

story.append(Paragraph("Method in brief", sH))
story.append(Paragraph(
    "Daily simple returns from dividend- and split-adjusted closing prices. Annualised return is the mean daily return "
    "× 252; volatility is the daily standard deviation × √252; Sharpe ratios use a 4% p.a. risk-free rate. Optimisation "
    "is mean-variance, long-only, weights summing to 100% with a maximum of 30% in any single asset (a guard against "
    "the optimiser concentrating in one or two names). Value at Risk is historical — the loss exceeded on the worst "
    "5% and 1% of days, and of overlapping 21-day months. Market regimes are defined from SPY: bull/bear by its "
    "200-day moving average, high volatility as the top quartile of rolling 21-day SPY volatility. Analysis in Python; "
    "the companion Excel workbook reproduces the portfolio return, volatility and Sharpe figures with live formulas.", sB))

story.append(Paragraph("Headline comparison", sH))
story.append(tbl(
    [["Portfolio", "Ann. return", "CAGR", "Volatility", "Sharpe", "Max DD", "VaR 95% (day)", "$100k →"]] +
    [[PLABEL[k], pct(P[k]["ann_return"]), pct(P[k]["cagr"]), pct(P[k]["ann_vol"]),
      f"{P[k]['sharpe']:.2f}", pct(P[k]["max_drawdown"]), pct(P[k]["var95_daily"], 2),
      f"${P[k]['final_100k']:,.0f}"] for k in P],
    [32*mm, 22*mm, 18*mm, 22*mm, 16*mm, 20*mm, 26*mm, 24*mm]))
story.append(Paragraph(
    f"QA metric — maximum-Sharpe Sharpe ratio: <b>{ms['sharpe']:.2f}</b>, identical on the dashboard and in the Excel "
    f"workbook. The optimised max-Sharpe mix earned {pct(ms['ann_return'])} a year at {pct(ms['ann_vol'])} volatility, "
    f"against {pct(ew['ann_return'])} at {pct(ew['ann_vol'])} for equal weight. The minimum-variance mix cut volatility "
    f"to {pct(mv['ann_vol'])} and the maximum drawdown to {pct(mv['max_drawdown'])}, still returning {pct(mv['ann_return'])}.", sCap))
story.append(Image("outputs/chart_wealth.png", width=170*mm, height=73*mm))
story.append(Paragraph("Growth of $100,000, monthly values. In-sample: optimised weights were estimated on this same history.", sCap))

story.append(Paragraph("What the assets look like", sH))
story.append(Paragraph(
    f"Nvidia dominates raw return ({pct(A['NVDA']['ann_return'])} annualised) but with {pct(A['NVDA']['ann_vol'],0)} volatility, "
    f"a {pct(A['NVDA']['max_drawdown'])} maximum drawdown and a beta of {A['NVDA']['beta_spy']:.2f} to SPY. ExxonMobil has the best "
    f"single-asset Sharpe ratio ({A['XOM']['sharpe']:.2f}); Johnson &amp; Johnson is the defensive anchor "
    f"({pct(A['JNJ']['ann_vol'])} volatility, beta {A['JNJ']['beta_spy']:.2f}, correlation with Nvidia "
    f"{R['correlation']['JNJ']['NVDA']:.2f}). SPY and QQQ correlate at {R['correlation']['SPY']['QQQ']:.2f}, so holding both ETFs "
    "alongside their largest constituents adds overlap, not diversification — one reason the optimiser drops them.", sB))
story.append(tbl(
    [["Asset", "Ann. return", "CAGR", "Volatility", "Sharpe", "Max DD", "Beta"]] +
    [[f"{t} · {A[t]['name']}", pct(A[t]["ann_return"]), pct(A[t]["cagr"]), pct(A[t]["ann_vol"]),
      f"{A[t]['sharpe']:.2f}", pct(A[t]["max_drawdown"]), f"{A[t]['beta_spy']:.2f}"]
     for t in sorted(T, key=lambda x: -A[x]["sharpe"])],
    [52*mm, 24*mm, 20*mm, 24*mm, 18*mm, 22*mm, 20*mm]))
story.append(Paragraph("Assets ranked by Sharpe ratio (4% risk-free rate). Beta versus SPY.", sCap))

story.append(Paragraph("Efficient frontier and allocation", sH))
story.append(Image("outputs/chart_frontier.png", width=170*mm, height=80*mm))
story.append(Paragraph("Efficient frontier (long-only, ≤30% per asset) with individual assets and the three portfolios.", sCap))
story.append(Paragraph(
    "Most single stocks sit well below the frontier: the same return was available at materially lower risk by combining "
    "assets. The max-Sharpe portfolio holds Johnson &amp; Johnson and ExxonMobil at the 30% cap, Nvidia at "
    f"{pct(ms['weights'][T.index('NVDA')])}, JPMorgan at {pct(ms['weights'][T.index('JPM')])} and Alphabet at "
    f"{pct(ms['weights'][T.index('GOOGL')])}, with nothing in Apple, Microsoft, Amazon, SPY or QQQ. That concentration is "
    "exactly what the 30% cap is for — unconstrained, the optimiser would go further.", sB))
story.append(Image("outputs/chart_alloc.png", width=170*mm, height=76*mm))
story.append(Paragraph("Weights by asset. Equal weight is 9.1% in each of the 11 assets.", sCap))

story.append(Paragraph("Risk: drawdowns and Value at Risk", sH))
story.append(Image("outputs/chart_dd.png", width=170*mm, height=61*mm))
story.append(Paragraph("Drawdown paths, monthly values.", sCap))
story.append(tbl(
    [["Portfolio", "VaR 95% daily", "VaR 99% daily", "VaR 95% monthly", "VaR 99% monthly", "Max drawdown"]] +
    [[PLABEL[k], pct(P[k]["var95_daily"], 2), pct(P[k]["var99_daily"], 2), pct(P[k]["var95_monthly"]),
      pct(P[k]["var99_monthly"]), pct(P[k]["max_drawdown"])] for k in P],
    [36*mm, 28*mm, 28*mm, 30*mm, 30*mm, 28*mm]))
story.append(Paragraph(
    f"On a $100,000 portfolio, the max-Sharpe mix's 95% daily VaR is about ${100000*ms['var95_daily']:,.0f} — on 5% of days "
    f"losses exceeded that. Equal weight's equivalent is ${100000*ew['var95_daily']:,.0f}. Historical VaR assumes the future "
    "resembles this sample's tail; it says nothing about losses beyond the 99th percentile.", sCap))

story.append(Paragraph("Performance by market condition", sH))
regime_label = {"bull": "Bull", "bear": "Bear", "high_volatility": "High volatility", "calm": "Calm"}
story.append(tbl(
    [["Regime (days)", "Equal-weighted", "Maximum Sharpe", "Minimum variance"]] +
    [[f"{regime_label[rk]} ({rv['days']})"] +
     [f"{pct(rv[k]['ann_return'])} / {pct(rv[k]['ann_vol'],0)}" for k in P]
     for rk, rv in R["regimes"].items()],
    [42*mm, 42*mm, 42*mm, 42*mm]))
story.append(Paragraph("Annualised return / annualised volatility within regime days. Bull/bear by SPY vs its 200-day average; "
                       "high volatility = top quartile of rolling 21-day SPY volatility.", sCap))
story.append(Paragraph(
    f"In bear markets the ranking flips in favour of defence: equal weight returned "
    f"{pct(R['regimes']['bear']['equal_weight']['ann_return'])} annualised, against "
    f"{pct(R['regimes']['bear']['max_sharpe']['ann_return'])} for max-Sharpe and "
    f"{pct(R['regimes']['bear']['min_variance']['ann_return'])} for min-variance. In the worst episode — SPY's "
    f"{pct(ep['spy_drawdown'])} fall from {ep['peak_date']} to {ep['trough_date']} — equal weight lost "
    f"{pct(abs(ep['equal_weight']['total_return']))}, max-Sharpe {pct(abs(ep['max_sharpe']['total_return']))} and "
    f"min-variance {pct(abs(ep['min_variance']['total_return']))}. In bull markets all three gain strongly and the "
    "optimised mix keeps up, so the optimisation bought downside protection without giving up much upside — in this sample.", sB))

story.append(Paragraph("Recommendation", sH))
story.append(Paragraph(
    "For a balanced mandate, anchor on the maximum-Sharpe allocation but implement it with the constraints that made it "
    "sensible: keep the 30% single-name cap, rebalance periodically (the analysis assumes fixed weights, i.e. continuous "
    "rebalancing back to target), and review expected-return inputs rather than extrapolating Nvidia's run. For a "
    "capital-preservation mandate, the minimum-variance mix is the better starting point. Equal weight remains a "
    "respectable, robust benchmark — it needs no forecasts at all — and any optimised portfolio should have to beat it "
    "out of sample, after costs, before real money follows it.", sB))

story.append(Paragraph("Limitations", sH))
for txt in [
    "<b>In-sample optimisation.</b> Weights were estimated on the same 2021–2026 history used to evaluate them. The optimised portfolios' advantage is therefore flattered by hindsight (look-ahead bias); a live portfolio could not have known which assets would run. Out-of-sample or walk-forward testing is the natural next step.",
    "<b>Estimation error.</b> Mean-variance optimisation is notoriously sensitive to expected-return estimates; small changes in inputs can swing weights. The 30% cap mitigates but does not remove this.",
    "<b>Survivorship and selection.</b> The 11 assets are today's large, successful names chosen with hindsight; a 2021 investor faced a wider, riskier universe.",
    "<b>Costs and taxes ignored.</b> No transaction costs, spreads, slippage or tax; frequent rebalancing to fixed weights would incur all of them.",
    "<b>Past performance.</b> 2021–2026 contained a strong AI-led bull market and one major bear episode (2022). Returns, correlations and VaR from this window will not repeat exactly; correlations in particular tend to rise in crises.",
    "<b>Single risk-free assumption.</b> Sharpe ratios use a flat 4% p.a.; the actual cash rate varied over the sample.",
]:
    story.append(Paragraph(txt, sB))

story.append(PageBreak())
story.append(Paragraph("Appendix: weights and metrics", sH))
story.append(tbl(
    [["Asset"] + [PLABEL[k] for k in P]] +
    [[f"{t} · {M['names'][t]}"] + [pct(P[k]["weights"][i]) for k in P] for i, t in enumerate(T)] +
    [["Total"] + [pct(sum(P[k]["weights"])) for k in P]],
    [62*mm, 38*mm, 38*mm, 38*mm]))
story.append(Spacer(1, 6))
story.append(tbl(
    [["Metric"] + [PLABEL[k] for k in P]] +
    [[label] + [fmt(P[k][key]) for k in P] for label, key, fmt in [
        ("Annualised return", "ann_return", pct), ("CAGR", "cagr", pct),
        ("Volatility", "ann_vol", pct), ("Sharpe ratio (rf 4%)", "sharpe", lambda x: f"{x:.2f}"),
        ("Maximum drawdown", "max_drawdown", pct), ("VaR 95% daily", "var95_daily", lambda x: pct(x, 2)),
        ("VaR 99% daily", "var99_daily", lambda x: pct(x, 2)),
        ("VaR 95% monthly", "var95_monthly", pct), ("VaR 99% monthly", "var99_monthly", pct),
        ("Growth of $100,000", "final_100k", lambda x: f"${x:,.0f}")]],
    [62*mm, 38*mm, 38*mm, 38*mm]))
story.append(Paragraph(
    f"Data: {M['source']}, {M['start']} to {M['end']}, {M['trading_days']:,} trading days, USD. Tools: Python "
    "(pandas, NumPy, SciPy) and Excel. Companion files: Portfolio_Dashboard.html and "
    "Portfolio_Optimisation_Workbook.xlsx carry identical figures.", sCap))

def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8); canvas.setFillColor(colors.HexColor("#5a6b7c"))
    canvas.drawString(15*mm, 12*mm, "Investment Portfolio Optimisation & Risk Analytics — in-sample analysis, not investment advice.")
    canvas.drawRightString(195*mm, 12*mm, f"Page {doc.page}")
    canvas.restoreState()

doc = SimpleDocTemplate("/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Executive_Summary.pdf",
                        pagesize=A4, leftMargin=15*mm, rightMargin=15*mm, topMargin=16*mm, bottomMargin=16*mm,
                        title="Investment Portfolio Optimisation & Risk Analytics — Executive Summary",
                        author="Vivek Lokhande")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("pdf built")
