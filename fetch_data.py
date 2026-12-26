import json, time, urllib.request
import pandas as pd

TICKERS = ["AAPL","MSFT","NVDA","AMZN","GOOGL","META","JPM","JNJ","XOM","SPY","QQQ"]
# 2020-01-01 to 2026-12-27 UTC
P1, P2 = 1577836800, 1798761600
HDRS = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

series = {}
for t in TICKERS:
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}"
           f"?period1={P1}&period2={P2}&interval=1d&events=div%2Csplit")
    req = urllib.request.Request(url, headers=HDRS)
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    res = data["chart"]["result"][0]
    ts = res["timestamp"]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    idx = pd.to_datetime(ts, unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    s = pd.Series(adj, index=idx, name=t)
    s = s[~s.index.duplicated(keep="last")].sort_index()
    series[t] = s
    print(t, len(s), s.index.min().date(), s.index.max().date(), "NaNs:", int(s.isna().sum()))
    time.sleep(0.5)

prices = pd.DataFrame(series)[TICKERS]
prices.to_csv("/home/hatch/workspace/investment-portfolio-project/data/prices_raw.csv")
print(prices.shape)
print(prices.tail(3))
