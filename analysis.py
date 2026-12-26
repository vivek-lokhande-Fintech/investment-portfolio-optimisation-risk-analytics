import json
import numpy as np
import pandas as pd
from scipy.optimize import minimize

RF = 0.04
TD = 252
NAMES = {"AAPL":"Apple","MSFT":"Microsoft","NVDA":"Nvidia","AMZN":"Amazon",
         "GOOGL":"Alphabet","META":"Meta","JPM":"JPMorgan","JNJ":"Johnson & Johnson",
         "XOM":"ExxonMobil","SPY":"SPY (S&P 500 ETF)","QQQ":"QQQ (Nasdaq-100 ETF)"}

prices_all = pd.read_csv("data/prices_raw.csv", index_col=0, parse_dates=True)
tickers = list(prices_all.columns)
# Analysis window: returns from first trading day of 2021, using 2020-12-31 close as base
prices = prices_all.loc["2020-12-31":"2026-12-24"]
rets = prices.pct_change().dropna()
assert rets.index.min() >= pd.Timestamp("2021-01-01")
print("Returns:", rets.shape, rets.index.min().date(), rets.index.max().date())

mu = rets.mean().values * TD                      # arithmetic annualised expected return
cov = rets.cov().values * TD                      # annualised covariance
vols = np.sqrt(np.diag(cov))

def port_stats(w):
    w = np.asarray(w, dtype=float)
    pr = rets.values @ w
    ann_ret_arith = pr.mean() * TD
    ann_vol = pr.std(ddof=1) * np.sqrt(TD)
    sharpe = (ann_ret_arith - RF) / ann_vol
    wealth = np.cumprod(1 + pr)
    cagr = wealth[-1] ** (TD / len(pr)) - 1
    peak = np.maximum.accumulate(wealth)
    dd = wealth / peak - 1
    maxdd = dd.min()
    var95 = -np.percentile(pr, 5)
    var99 = -np.percentile(pr, 1)
    m21 = pd.Series(pr).rolling(21).apply(lambda x: np.prod(1 + x) - 1, raw=True).dropna().values
    var95_m = -np.percentile(m21, 5)
    var99_m = -np.percentile(m21, 1)
    return dict(weights=w.tolist(), ann_return=float(ann_ret_arith), cagr=float(cagr),
                ann_vol=float(ann_vol), sharpe=float(sharpe), max_drawdown=float(maxdd),
                var95_daily=float(var95), var99_daily=float(var99),
                var95_monthly=float(var95_m), var99_monthly=float(var99_m),
                final_100k=float(100000 * wealth[-1]), total_return=float(wealth[-1] - 1))

# --- Asset metrics ---
spy_r = rets["SPY"].values
assets = {}
for i, t in enumerate(tickers):
    r = rets[t].values
    wealth = np.cumprod(1 + r)
    dd = wealth / np.maximum.accumulate(wealth) - 1
    beta = np.cov(r, spy_r, ddof=1)[0, 1] / np.var(spy_r, ddof=1)
    assets[t] = dict(name=NAMES[t], ann_return=float(mu[i]),
                     cagr=float(wealth[-1] ** (TD / len(r)) - 1),
                     ann_vol=float(vols[i]), sharpe=float((mu[i] - RF) / vols[i]),
                     max_drawdown=float(dd.min()), beta_spy=float(beta),
                     var95_daily=float(-np.percentile(r, 5)),
                     total_return=float(wealth[-1] - 1),
                     start_price=float(prices[t].iloc[0]), end_price=float(prices[t].iloc[-1]))

corr = rets.corr()

# --- Optimisation: long-only, max 30% per asset ---
bounds = [(0, 0.30)] * len(tickers)
cons = [{"type": "eq", "fun": lambda w: w.sum() - 1}]
rng = np.random.default_rng(42)
starts = [np.repeat(1/len(tickers), len(tickers))] + \
         [rng.dirichlet(np.ones(len(tickers))) for _ in range(20)]

def neg_sharpe(w):
    return -(w @ mu - RF) / np.sqrt(w @ cov @ w)
def port_var(w):
    return w @ cov @ w

best = {}
for label, obj in [("max_sharpe", neg_sharpe), ("min_variance", port_var)]:
    res_best = None
    for s in starts:
        s = np.clip(s, 0, 0.30); s = s / s.sum()
        r = minimize(obj, s, method="SLSQP", bounds=bounds, constraints=cons,
                     options={"maxiter": 1000, "ftol": 1e-12})
        if r.success and (res_best is None or r.fun < res_best.fun):
            res_best = r
    best[label] = res_best.x
    print(label, "weights sum", res_best.x.sum(), dict(zip(tickers, np.round(res_best.x, 4))))

portfolios = {
    "equal_weight": port_stats(np.repeat(1/len(tickers), len(tickers))),
    "max_sharpe": port_stats(best["max_sharpe"]),
    "min_variance": port_stats(best["min_variance"]),
}
for k, v in portfolios.items():
    print(k, {m: round(v[m], 4) for m in ["ann_return","cagr","ann_vol","sharpe","max_drawdown","var95_daily","final_100k"]})

# --- Efficient frontier ---
mv_ret = portfolios["min_variance"]["ann_return"]
max_ret = max(mu.max(), portfolios["max_sharpe"]["ann_return"])
targets = np.linspace(mv_ret, min(max_ret, mv_ret + 0.35), 40)
frontier = []
for tgt in targets:
    c = cons + [{"type": "ineq", "fun": lambda w, t=tgt: w @ mu - t}]
    r = minimize(port_var, best["min_variance"], method="SLSQP", bounds=bounds,
                 constraints=c, options={"maxiter": 1000, "ftol": 1e-12})
    if r.success:
        frontier.append(dict(target_return=float(tgt), ann_return=float(r.x @ mu),
                             ann_vol=float(np.sqrt(r.x @ cov @ r.x)),
                             sharpe=float((r.x @ mu - RF) / np.sqrt(r.x @ cov @ r.x))))
print("frontier points", len(frontier))

# --- Daily portfolio series (for charts / regimes) ---
port_rets = pd.DataFrame({k: rets.values @ np.array(v["weights"]) for k, v in portfolios.items()},
                         index=rets.index)
wealth = (1 + port_rets).cumprod() * 100000
drawdown = wealth / wealth.cummax() - 1

# --- Regimes from SPY (200dma uses 2020 warm-up) ---
spy_all = prices_all["SPY"]
ma200 = spy_all.rolling(200).mean()
above = (spy_all > ma200).loc[rets.index]
roll_vol = rets["SPY"].rolling(21).std() * np.sqrt(TD)
hv_thresh = roll_vol.quantile(0.75)
regime_defs = {
    "bull": above,
    "bear": ~above,
    "high_volatility": roll_vol >= hv_thresh,
    "calm": roll_vol < hv_thresh,
}
regimes = {}
for rname, mask in regime_defs.items():
    mask = mask.fillna(False)
    regimes[rname] = {"days": int(mask.sum()), "share": float(mask.mean())}
    for pname in portfolios:
        r = port_rets.loc[mask, pname].values
        w = np.cumprod(1 + r)
        dd = (w / np.maximum.accumulate(w) - 1).min() if len(w) else np.nan
        regimes[rname][pname] = dict(
            ann_return=float(r.mean() * TD), ann_vol=float(r.std(ddof=1) * np.sqrt(TD)),
            sharpe=float((r.mean() * TD - RF) / (r.std(ddof=1) * np.sqrt(TD))),
            max_drawdown=float(dd), total_return=float(w[-1] - 1))
    regimes[rname]["spy_ann_return"] = float(rets.loc[mask, "SPY"].mean() * TD)
print("regimes", {k: v["days"] for k, v in regimes.items()}, "hv thresh", round(float(hv_thresh), 4))

# --- Worst SPY drawdown episode in sample ---
spy_w = (1 + rets["SPY"]).cumprod()
spy_dd = spy_w / spy_w.cummax() - 1
trough = spy_dd.idxmin()
peak = spy_w.loc[:trough].idxmax()
episode = {"peak_date": str(peak.date()), "trough_date": str(trough.date()),
           "spy_drawdown": float(spy_dd.min())}
for pname in portfolios:
    r = port_rets.loc[peak:trough, pname].iloc[1:]
    episode[pname] = dict(total_return=float(np.prod(1 + r) - 1),
                          ann_vol=float(r.std(ddof=1) * np.sqrt(TD)))
print("episode", episode)

# Monthly returns for chart (downsampled wealth, monthly)
monthly_wealth = wealth.resample("ME").last()
monthly_dd = drawdown.resample("ME").last()

out = dict(
    meta=dict(source="Yahoo Finance (adjusted closing prices, dividends & splits adjusted)",
              currency="USD", start=str(rets.index.min().date()), end=str(rets.index.max().date()),
              trading_days=int(len(rets)), tickers=tickers, names=NAMES,
              risk_free=RF, max_weight=0.30, return_type="daily simple returns",
              qa_metric="max_sharpe_sharpe", qa_value=portfolios["max_sharpe"]["sharpe"]),
    assets=assets, portfolios=portfolios, frontier=frontier,
    correlation={t: {u: float(corr.loc[t, u]) for u in tickers} for t in tickers},
    regimes=regimes, episode=episode,
    monthly_wealth={k: [[str(d.date()), float(v)] for d, v in monthly_wealth[k].items()] for k in wealth.columns},
    monthly_drawdown={k: [[str(d.date()), float(v)] for d, v in monthly_dd[k].items()] for k in drawdown.columns},
)
with open("outputs/results.json", "w") as f:
    json.dump(out, f, indent=1)
prices.loc[rets.index[0]:].to_csv("outputs/prices_analysis.csv")
rets.to_csv("outputs/returns.csv")
port_rets.to_csv("outputs/portfolio_returns.csv")
print("QA max-Sharpe Sharpe:", round(portfolios["max_sharpe"]["sharpe"], 4))
print("saved outputs/results.json")
