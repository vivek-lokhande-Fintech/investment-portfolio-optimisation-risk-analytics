# Investment Portfolio Optimisation & Risk Analytics

**Can optimisation beat simply splitting money equally — and does it protect you when markets fall?**

An investment management scenario: construct a portfolio from 11 large US stocks and ETFs that balances expected return against risk, then compare an equally weighted portfolio against optimised portfolios across different market conditions.

**Live dashboard:** see the GitHub Pages link for this repository (interactive, light-blue theme).
**Full write-up:** `Portfolio_Executive_Summary.pdf` · **Calculations:** `Portfolio_Optimisation_Workbook.xlsx`

## Universe and data

Apple (AAPL), Microsoft (MSFT), Nvidia (NVDA), Amazon (AMZN), Alphabet (GOOGL), Meta (META), JPMorgan (JPM), Johnson & Johnson (JNJ), ExxonMobil (XOM), SPY and QQQ.

- Source: Yahoo Finance adjusted closing prices (dividends and splits adjusted), USD
- Period: 4 January 2021 – 24 December 2026 · 1,502 trading days · no missing values

## Method

- Daily simple returns; annualised return = mean × 252; volatility = σ × √252
- Sharpe ratios at a 4% p.a. risk-free rate
- Mean-variance optimisation (SciPy): long-only, weights sum to 100%, maximum 30% in any single asset
- Three portfolios compared: **equal-weighted**, **maximum Sharpe**, **minimum variance**
- Risk analytics: correlation matrix, efficient frontier (21 points), maximum drawdown, historical Value at Risk (95% and 99%, daily and monthly)
- Market regimes split by SPY trend (200-day moving average): bull vs bear, plus the worst drawdown episode in the sample

## Headline results

| Portfolio | Annual return | Volatility | Sharpe | Max drawdown | VaR 95% (daily) | $100k grows to |
|---|---:|---:|---:|---:|---:|---:|
| Equal-weighted | 22.9% | 20.3% | 0.93 | −30.3% | 2.06% | $345,802 |
| **Maximum Sharpe** | **28.1%** | **17.3%** | **1.39** | **−19.5%** | **1.62%** | **$487,524** |
| Minimum variance | 17.6% | 13.4% | 1.01 | −13.1% | 1.34% | $269,870 |

Maximum-Sharpe weights: Johnson & Johnson 30.0%, ExxonMobil 30.0%, Nvidia 19.7%, JPMorgan 10.9%, Alphabet 9.4% (plus a residual 0.1% in Meta).

## Key findings

- **Optimisation won on every risk-adjusted measure in-sample:** higher return, lower volatility, shallower drawdown and lower VaR than equal weighting.
- **Downside protection was where it mattered most.** In bear-market conditions (293 days), annualised returns were equal-weighted −32.4%, maximum-Sharpe −13.0%, minimum-variance −9.6% — while in bull markets the optimised portfolio still kept up (38.1% vs 36.3%).
- **Johnson & Johnson is the diversifier** (beta 0.18 vs SPY, correlation −0.11 with Nvidia), which is why both optimised portfolios hold the maximum 30% in it.
- **SPY and QQQ overlap heavily** (correlation 0.94): holding both adds concentration, not diversification.
- **Nvidia returned 53.8% a year** but with 52.8% volatility and a −66.3% maximum drawdown — the highest return was not the best portfolio ingredient on its own. ExxonMobil had the best single-asset Sharpe ratio (0.97).

## Limitations — read this honestly

- Optimisation is **in-sample**: weights were chosen using the same history they are judged on, which flatters the optimised portfolios (look-ahead bias). Out-of-sample testing is the natural next step.
- Expected returns are estimated from history and are notoriously noisy; small estimation errors can swing optimal weights.
- The 11 names were selected with hindsight (selection/survivorship bias), and no transaction costs, taxes or rebalancing frictions are modelled.
- Past performance does not predict future returns. This is an analytics project, not investment advice.

## Repository contents

| File | What it is |
|---|---|
| `index.html` | Interactive dashboard (GitHub Pages) |
| `Portfolio_Executive_Summary.pdf` | 5-page executive summary |
| `Portfolio_Optimisation_Workbook.xlsx` | Prices, returns, correlations, frontier, portfolio formulas, regime analysis |
| `prices.csv` | Adjusted daily prices used |
| `fetch_data.py` | Downloads prices from Yahoo Finance |
| `analysis.py` | Returns, optimisation, frontier, VaR, regimes |
| `build_dashboard.py` / `build_excel.py` / `build_pdf.py` | Build the three deliverables |
| `verify.py` | Independent recomputation check of headline metrics |

## Tools

Python (pandas, NumPy, SciPy, Matplotlib) and Microsoft Excel.

---

*Built by Vivek Lokhande — MSc Fintech, Risk & Investment Analysis, University of Sussex.*
