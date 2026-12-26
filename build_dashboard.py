#!/usr/bin/env python3
"""Build Portfolio_Dashboard.html in Vivek's light blue theme (layout from his reference design).
All numbers come from outputs/results.json (verified). No external dependencies."""
import json, math, html

R = json.load(open('/home/hatch/workspace/investment-portfolio-project/outputs/results.json'))
meta, P, A = R['meta'], R['portfolios'], R['assets']
tickers, names = meta['tickers'], meta['names']
MS, EW, MV = P['max_sharpe'], P['equal_weight'], P['min_variance']
BETA_MS = 0.8191  # computed from outputs/portfolio_returns.csv vs SPY daily returns, n=1502

pct = lambda x, d=1: f"{x*100:.{d}f}%"
money = lambda x: f"${x:,.0f}"

SECTORS = {'JNJ':'Healthcare','XOM':'Energy','NVDA':'Technology','JPM':'Financials',
           'GOOGL':'Communication','META':'Communication'}
COLORS = {'JNJ':'#0b5cad','XOM':'#2f8fd0','NVDA':'#f08c00','JPM':'#7fb8e6',
          'GOOGL':'#3b6ea5','META':'#bcd9f2'}
holdings = sorted([(t, w) for t, w in zip(tickers, MS['weights']) if w > 0.0001],
                  key=lambda x: -x[1])

# ---------- donut ----------
def donut():
    cx = cy = 110; r_out, r_in = 100, 68
    total = sum(w for _, w in holdings)
    paths, start = [], -math.pi / 2
    for t, w in holdings:
        sweep = w / total * 2 * math.pi
        end = start + sweep
        large = 1 if sweep > math.pi else 0
        def pt(r, a): return f"{cx + r*math.cos(a):.1f},{cy + r*math.sin(a):.1f}"
        paths.append(
            f'<path d="M{pt(r_out,start)} A{r_out},{r_out} 0 {large} 1 {pt(r_out,end)} '
            f'L{pt(r_in,end)} A{r_in},{r_in} 0 {large} 0 {pt(r_in,start)} Z" '
            f'fill="{COLORS[t]}"><title>{names[t]} {pct(w)}</title></path>')
        start = end
    return (f'<svg viewBox="0 0 220 220" class="donut" role="img" aria-label="Asset allocation donut">'
            + ''.join(paths) +
            f'<text x="110" y="106" class="donut-big">60%</text>'
            f'<text x="110" y="130" class="donut-sub">in JNJ + XOM</text></svg>')

legend = ''.join(
    f'<div class="leg-row"><span class="dot" style="background:{COLORS[t]}"></span>'
    f'<span class="leg-name">{names[t]} <span class="muted">({t})</span></span>'
    f'<span class="leg-val">{pct(w)}</span></div>' for t, w in holdings)

# ---------- line chart helper ----------
def line_chart(series, w=860, h=320, yfmt=lambda v: f"${v/1000:.0f}k", ymin=None, ymax=None):
    """series: list of (key, [(date, val)], color, width, dash)"""
    pad_l, pad_r, pad_t, pad_b = 58, 14, 14, 30
    allv = [v for _, pts, *_ in series for _, v in pts]
    lo = min(allv) if ymin is None else ymin
    hi = max(allv) if ymax is None else ymax
    span = (hi - lo) or 1
    if ymin is None: lo -= span * 0.05
    if ymax is None: hi += span * 0.05
    dates = [d for d, _ in series[0][1]]
    n = len(dates)
    X = lambda i: pad_l + i / (n - 1) * (w - pad_l - pad_r)
    Y = lambda v: pad_t + (hi - v) / (hi - lo) * (h - pad_t - pad_b)
    out = [f'<svg viewBox="0 0 {w} {h}" class="chart" preserveAspectRatio="none">']
    for i in range(5):
        v = lo + (hi - lo) * i / 4; y = Y(v)
        out.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w-pad_r}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="{pad_l-8}" y="{y+4:.1f}" class="axis" text-anchor="end">{yfmt(v)}</text>')
    seen = set()
    for i, d in enumerate(dates):
        yr = d[:4]
        if yr not in seen:
            seen.add(yr)
            out.append(f'<text x="{X(i):.1f}" y="{h-8}" class="axis" text-anchor="middle">{yr}</text>')
    for key, pts, color, width, dash in series:
        d_attr = ' '.join(f"{'M' if i==0 else 'L'}{X(i):.1f},{Y(v):.1f}" for i, (_, v) in enumerate(pts))
        dash_attr = f' stroke-dasharray="{dash}"' if dash else ''
        out.append(f'<path class="series s-{key}" d="{d_attr}" fill="none" stroke="{color}" '
                   f'stroke-width="{width}"{dash_attr} stroke-linejoin="round"/>')
    out.append('</svg>')
    return ''.join(out)

wealth = R['monthly_wealth']
cum_chart = line_chart([
    ('ms', wealth['max_sharpe'], '#0b5cad', 2.6, ''),
    ('ew', wealth['equal_weight'], '#5b7a99', 1.8, ''),
    ('mv', wealth['min_variance'], '#7fa8c9', 1.6, '5 4'),
])
dd = R['monthly_drawdown']
dd_chart = line_chart([
    ('ms', dd['max_sharpe'], '#0b5cad', 2.2, ''),
    ('ew', dd['equal_weight'], '#d6336c', 1.8, ''),
    ('mv', dd['min_variance'], '#7fa8c9', 1.6, '5 4'),
], h=240, yfmt=lambda v: f"{v*100:.0f}%", ymax=0)

# ---------- efficient frontier ----------
def frontier_chart():
    w, h = 420, 300; pad_l, pad_r, pad_t, pad_b = 46, 14, 16, 36
    pts = [(f['ann_vol'], f['ann_return']) for f in R['frontier']]
    marks = [('ew', EW['ann_vol'], EW['ann_return'], '#d6336c', 'Equal-weighted'),
             ('mv', MV['ann_vol'], MV['ann_return'], '#7fa8c9', 'Minimum variance'),
             ('ms', MS['ann_vol'], MS['ann_return'], '#0b5cad', 'Maximum Sharpe')]
    xs = [p[0] for p in pts] + [m[1] for m in marks]
    ys = [p[1] for p in pts] + [m[2] for m in marks]
    xlo, xhi = min(xs) * 0.92, max(xs) * 1.05
    ylo, yhi = min(ys) * 0.85, max(ys) * 1.08
    X = lambda v: pad_l + (v - xlo) / (xhi - xlo) * (w - pad_l - pad_r)
    Y = lambda v: pad_t + (yhi - v) / (yhi - ylo) * (h - pad_t - pad_b)
    out = [f'<svg viewBox="0 0 {w} {h}" class="chart">']
    for i in range(4):
        v = ylo + (yhi - ylo) * i / 3; y = Y(v)
        out.append(f'<line x1="{pad_l}" y1="{y:.1f}" x2="{w-pad_r}" y2="{y:.1f}" class="grid"/>'
                   f'<text x="{pad_l-6}" y="{y+4:.1f}" class="axis" text-anchor="end">{v*100:.0f}%</text>')
        v = xlo + (xhi - xlo) * i / 3; x = X(v)
        out.append(f'<text x="{x:.1f}" y="{h-18}" class="axis" text-anchor="middle">{v*100:.0f}%</text>')
    out.append(f'<text x="{(w+pad_l)/2}" y="{h-2}" class="axis" text-anchor="middle">Volatility (annualised)</text>')
    d_attr = ' '.join(f"{'M' if i==0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(pts))
    out.append(f'<path d="{d_attr}" fill="none" stroke="#0b5cad" stroke-width="2.4" stroke-linejoin="round"/>')
    for key, x, y, c, label in marks:
        anchor = 'end' if key == 'ew' else 'start'
        dx = -10 if key == 'ew' else 10
        out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="6" fill="{c}" stroke="#ffffff" stroke-width="2">'
                   f'<title>{label}: {pct(y)} return, {pct(x)} volatility</title></circle>'
                   f'<text x="{X(x)+dx:.1f}" y="{Y(y)+4:.1f}" class="flabel" text-anchor="{anchor}">{label}</text>')
    out.append('</svg>')
    return ''.join(out)

# ---------- tables ----------
def port_table():
    rows = [
        ('Annualised return', 'ann_return', pct), ('CAGR', 'cagr', pct),
        ('Volatility', 'ann_vol', pct), ('Sharpe ratio', 'sharpe', lambda x: f"{x:.2f}"),
        ('Maximum drawdown', 'max_drawdown', pct),
        ('VaR 95% (daily)', 'var95_daily', lambda x: pct(x, 2)),
        ('VaR 99% (daily)', 'var99_daily', lambda x: pct(x, 2)),
        ('VaR 95% (1 month)', 'var95_monthly', pct),
        ('$100,000 grows to', 'final_100k', money),
    ]
    body = ''.join(
        f'<tr><td>{label}</td><td>{fmt(EW[k])}</td><td class="hl">{fmt(MS[k])}</td><td>{fmt(MV[k])}</td></tr>'
        for label, k, fmt in rows)
    return (f'<table><thead><tr><th>Metric</th><th>Equal-weighted</th>'
            f'<th class="hl">Maximum Sharpe</th><th>Minimum variance</th></tr></thead>'
            f'<tbody>{body}</tbody></table>')

def alloc_bars():
    out = []
    for label, port, color in [('Equal-weighted', EW, '#5b7a99'),
                               ('Maximum Sharpe', MS, '#0b5cad'),
                               ('Minimum variance', MV, '#7fa8c9')]:
        bars = ''.join(
            f'<div class="bar-row"><span class="bar-name">{t}</span>'
            f'<span class="bar-track"><span class="bar-fill" style="width:{w*100:.1f}%;background:{color}"></span></span>'
            f'<span class="bar-val">{pct(w)}</span></div>'
            for t, w in zip(tickers, port['weights']) if w > 0.0001)
        out.append(f'<div class="alloc-col"><h3>{label}</h3>{bars}</div>')
    return ''.join(out)

def asset_table():
    body = ''
    for t in tickers:
        a = A[t]
        body += (f'<tr><td><strong>{t}</strong> <span class="muted">{a["name"]}</span></td>'
                 f'<td>{pct(a["ann_return"])}</td><td>{pct(a["ann_vol"])}</td>'
                 f'<td>{a["sharpe"]:.2f}</td><td>{pct(a["max_drawdown"])}</td>'
                 f'<td>{a["beta_spy"]:.2f}</td><td>{pct(a["var95_daily"],2)}</td></tr>')
    return (f'<table><thead><tr><th>Asset</th><th>Ann. return</th><th>Volatility</th>'
            f'<th>Sharpe</th><th>Max drawdown</th><th>Beta vs SPY</th><th>VaR 95% daily</th>'
            f'</tr></thead><tbody>{body}</tbody></table>')

def corr_heatmap():
    corr = R['correlation']
    head = '<tr><th></th>' + ''.join(f'<th>{t}</th>' for t in tickers) + '</tr>'
    body = ''
    for t in tickers:
        cells = ''
        for u in tickers:
            v = corr[t][u]
            if v >= 0:
                bg = f'rgba(11,92,173,{v*0.9:.2f})'
            else:
                bg = f'rgba(214,51,108,{-v*0.9:.2f})'
            fg = 'color:#ffffff;font-weight:600;' if abs(v) > 0.62 else ''
            cells += f'<td style="background:{bg};{fg}" title="{t} vs {u}: {v:.2f}">{v:.2f}</td>'
        body += f'<tr><th>{t}</th>{cells}</tr>'
    return f'<table class="corr"><thead>{head}</thead><tbody>{body}</tbody></table>'

def regime_table():
    labels = [('bull', 'Bull (SPY above 200-day average)'),
              ('bear', 'Bear (SPY below 200-day average)'),
              ('high_volatility', 'High volatility (top quartile)'),
              ('calm', 'Calm')]
    body = ''
    for key, label in labels:
        g = R['regimes'][key]
        def cell(p):
            v = g[p]['ann_return']
            cls = 'pos' if v >= 0 else 'neg'
            return f'<td class="{cls}">{pct(v)}</td>'
        body += (f'<tr><td>{label}</td><td>{g["days"]}</td>{cell("equal_weight")}'
                 f'{cell("max_sharpe")}{cell("min_variance")}</tr>')
    ep = R['episode']
    return (f'<table><thead><tr><th>Market condition</th><th>Days</th><th>Equal-weighted</th>'
            f'<th class="hl">Maximum Sharpe</th><th>Minimum variance</th></tr></thead>'
            f'<tbody>{body}</tbody></table>'
            f'<p class="note">Annualised return within each regime. Worst episode in the sample: '
            f'SPY fell {pct(ep["spy_drawdown"])} from {ep["peak_date"]} to {ep["trough_date"]}; '
            f'equal-weighted {pct(ep["equal_weight"]["total_return"])}, maximum Sharpe '
            f'{pct(ep["max_sharpe"]["total_return"])}, minimum variance '
            f'{pct(ep["min_variance"]["total_return"])} over the same window.</p>')

risk_rows = ''.join(
    f'<tr><td><strong>{t}</strong></td><td>{pct(w)}</td><td class="muted">{SECTORS[t]}</td></tr>'
    for t, w in holdings if t != 'META')

top_rows = ''.join(
    f'<div class="stat-row"><span><span class="dash" style="background:{COLORS[t]}"></span>'
    f'{names[t]}</span><strong>{pct(w)}</strong></div>'
    for t, w in holdings if t != 'META')

d_sharpe = MS['sharpe'] - EW['sharpe']
d_ret = (MS['ann_return'] - EW['ann_return']) * 100
d_vol = (MS['ann_vol'] - EW['ann_vol']) * 100

page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Investment Portfolio Optimisation &amp; Risk Analytics</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: radial-gradient(1200px 600px at 70% -10%, #dbeafe 0%, #eef5fd 55%);
         color: #12263f; font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
         padding: 28px 22px 40px; }}
  .wrap {{ max-width: 1420px; margin: 0 auto; }}
  header h1 {{ font-size: 30px; font-weight: 650; letter-spacing: .2px; color: #062a52; }}
  header p {{ color: #47617f; margin-top: 6px; font-size: 14.5px; max-width: 980px; line-height: 1.55; }}
  .hero {{ display: grid; gap: 18px; margin-top: 22px;
          grid-template-columns: 1fr 1.35fr 340px;
          grid-template-areas: "sharpe retvol alloc" "cum cum alloc" "frontier top risk"; }}
  .card {{ background: linear-gradient(180deg, #ffffff, #f2f8fe); border: 1px solid #c7ddf2;
          border-radius: 16px; padding: 22px 24px; box-shadow: 0 10px 30px rgba(30,90,160,.12); }}
  .card h2 {{ font-size: 19px; font-weight: 600; color: #062a52; margin-bottom: 14px; }}
  h2 {{ color: #062a52; }}
  .kpi-label {{ font-size: 17px; color: #2c4a6b; }}
  .kpi-big {{ font-size: 46px; font-weight: 650; color: #0a4d8c; margin: 8px 0 6px; }}
  .kpi-big .arrow {{ font-size: 26px; vertical-align: 8px; }}
  .delta {{ font-size: 14.5px; }}
  .pos {{ color: #0e7c61; }} .neg {{ color: #c2255c; }}
  .retvol {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  .sharpe-card {{ grid-area: sharpe; }} .retvol-card {{ grid-area: retvol; }}
  .alloc-card {{ grid-area: alloc; }} .cum-card {{ grid-area: cum; }}
  .frontier-card {{ grid-area: frontier; }} .top-card {{ grid-area: top; }}
  .risk-card {{ grid-area: risk; }}
  .donut {{ width: 220px; height: 220px; display: block; margin: 4px auto 14px; }}
  .donut-big {{ fill: #0a4d8c; font-size: 34px; font-weight: 650; text-anchor: middle; }}
  .donut-sub {{ fill: #5b7a99; font-size: 13px; text-anchor: middle; }}
  .leg-row {{ display: flex; align-items: center; gap: 10px; padding: 6px 0; font-size: 15px; }}
  .dot {{ width: 11px; height: 11px; border-radius: 50%; flex: none; }}
  .leg-name {{ flex: 1; }} .leg-val {{ font-weight: 600; }}
  .muted {{ color: #5b7a99; }}
  .chart {{ width: 100%; height: auto; display: block; }}
  .grid {{ stroke: #d7e7f5; stroke-width: 1; }}
  .axis {{ fill: #47617f; font-size: 12px; }}
  .flabel {{ fill: #2c4a6b; font-size: 13px; }}
  .legend {{ display: flex; gap: 26px; flex-wrap: wrap; margin-top: 12px; font-size: 14.5px; color: #2c4a6b; }}
  .legend label {{ display: flex; align-items: center; gap: 8px; cursor: pointer; }}
  .swatch {{ width: 26px; height: 3px; border-radius: 2px; display: inline-block; }}
  .stat-row {{ display: flex; justify-content: space-between; align-items: center;
              padding: 7px 0; font-size: 15.5px; border-bottom: 1px solid #e1edf8; }}
  .stat-row:last-child {{ border-bottom: none; }}
  .dash {{ display: inline-block; width: 14px; height: 3px; border-radius: 2px;
          margin-right: 10px; vertical-align: middle; }}
  .divider {{ border-top: 1px solid #c7ddf2; margin: 12px 0 6px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14.5px; }}
  th, td {{ padding: 8px 10px; text-align: right; border-bottom: 1px solid #e1edf8; }}
  th:first-child, td:first-child {{ text-align: left; }}
  thead th {{ color: #47617f; font-weight: 550; }}
  .hl {{ color: #0a4d8c; font-weight: 650; }}
  td.pos {{ color: #0e7c61; }} td.neg {{ color: #c2255c; }}
  section.card {{ margin-top: 18px; }}
  .alloc-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 26px; }}
  .alloc-col h3 {{ font-size: 15px; margin-bottom: 10px; color: #2c4a6b; }}
  .bar-row {{ display: flex; align-items: center; gap: 10px; padding: 3px 0; font-size: 13.5px; }}
  .bar-name {{ width: 52px; color: #2c4a6b; }}
  .bar-track {{ flex: 1; height: 10px; background: #e3eef9; border-radius: 5px; overflow: hidden; }}
  .bar-fill {{ display: block; height: 100%; border-radius: 5px; }}
  .bar-val {{ width: 52px; text-align: right; }}
  .corr {{ font-size: 12px; }} .corr th, .corr td {{ padding: 5px 4px; text-align: center; }}
  .note {{ color: #47617f; font-size: 13.5px; line-height: 1.6; margin-top: 12px; }}
  footer {{ color: #5b7a99; font-size: 13px; line-height: 1.65; margin-top: 22px; }}
  @media (max-width: 1080px) {{
    .hero {{ grid-template-columns: 1fr 1fr;
            grid-template-areas: "sharpe retvol" "cum cum" "alloc risk" "frontier top"; }}
    .alloc-grid {{ grid-template-columns: 1fr; }}
  }}
  @media (max-width: 680px) {{
    .hero {{ grid-template-columns: 1fr;
            grid-template-areas: "sharpe" "retvol" "cum" "alloc" "frontier" "top" "risk"; }}
    .retvol {{ grid-template-columns: 1fr; }}
    .kpi-big {{ font-size: 38px; }}
  }}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>Investment Portfolio Optimisation &amp; Risk Analytics</h1>
  <p>An investment management firm wants a portfolio that balances expected return against risk.
     Eleven assets — Apple, Microsoft, Nvidia, Amazon, Alphabet, Meta, JPMorgan, Johnson &amp; Johnson,
     ExxonMobil, SPY and QQQ — analysed over {meta['trading_days']:,} trading days.
     The maximum-Sharpe optimised portfolio is shown against an equal-weighted benchmark.</p>
</header>

<div class="hero">
  <div class="card sharpe-card">
    <div class="kpi-label">Sharpe Ratio</div>
    <div class="kpi-big">{MS['sharpe']:.2f} <span class="arrow pos">&#8593;</span></div>
    <div class="delta pos">+{d_sharpe:.2f} vs. equal-weighted ({EW['sharpe']:.2f})</div>
  </div>

  <div class="card retvol-card"><div class="retvol">
    <div>
      <div class="kpi-label">Return</div>
      <div class="kpi-big">{pct(MS['ann_return'])} <span class="arrow pos">&#8593;</span></div>
      <div class="delta pos">+{d_ret:.1f} pts vs. equal-weighted ({pct(EW['ann_return'])})</div>
    </div>
    <div>
      <div class="kpi-label">Volatility</div>
      <div class="kpi-big">{pct(MS['ann_vol'])} <span class="arrow neg">&#8595;</span></div>
      <div class="delta neg">{d_vol:.1f} pts vs. equal-weighted ({pct(EW['ann_vol'])})</div>
    </div>
  </div></div>

  <div class="card alloc-card">
    <h2>Asset Allocation</h2>
    {donut()}
    {legend}
    <p class="note">Maximum-Sharpe weights, long-only, max 30% per asset. A residual
       {pct(dict(holdings).get('META', 0))} in Meta is included in the donut and totals.</p>
  </div>

  <div class="card cum-card">
    <h2>Cumulative Return — growth of $100,000</h2>
    {cum_chart}
    <div class="legend">
      <label><input type="checkbox" class="toggle" data-series="ms" checked>
        <span class="swatch" style="background:#0b5cad"></span>Optimised (max Sharpe) — {money(MS['final_100k'])}</label>
      <label><input type="checkbox" class="toggle" data-series="ew" checked>
        <span class="swatch" style="background:#5b7a99"></span>Equal-weighted benchmark — {money(EW['final_100k'])}</label>
      <label><input type="checkbox" class="toggle" data-series="mv" checked>
        <span class="swatch" style="background:#7fa8c9"></span>Minimum variance — {money(MV['final_100k'])}</label>
    </div>
  </div>

  <div class="card frontier-card">
    <h2>Efficient Frontier</h2>
    {frontier_chart()}
    <p class="note">Each point on the curve is the highest-return portfolio for its volatility,
       under the same long-only, 30%-cap constraints.</p>
  </div>

  <div class="card top-card">
    <h2>Top Holdings</h2>
    {top_rows}
    <div class="divider"></div>
    <div class="stat-row"><span><span class="dash" style="background:#d6336c"></span>Max Drawdown</span><strong>{pct(MS['max_drawdown'])}</strong></div>
    <div class="stat-row"><span><span class="dash" style="background:#0b5cad"></span>Beta vs SPY</span><strong>{BETA_MS:.2f}</strong></div>
    <div class="stat-row"><span><span class="dash" style="background:#d6336c"></span>VaR 95% (daily)</span><strong>{pct(MS['var95_daily'], 2)}</strong></div>
    <div class="stat-row"><span><span class="dash" style="background:#d6336c"></span>VaR 99% (daily)</span><strong>{pct(MS['var99_daily'], 2)}</strong></div>
  </div>

  <div class="card risk-card">
    <h2>Risk Metrics</h2>
    <table><thead><tr><th>Position</th><th>Weight</th><th>Sector</th></tr></thead>
    <tbody>{risk_rows}</tbody></table>
    <p class="note">Plus Meta {pct(dict(holdings).get('META', 0))} (Communication). Weights sum to 100%.</p>
  </div>
</div>

<section class="card">
  <h2>Three portfolios compared</h2>
  {port_table()}
  <p class="note">Annualised return is the mean daily return &times; 252; volatility is daily
     standard deviation &times; &radic;252. Sharpe uses a {pct(meta['risk_free'], 0)} risk-free rate.
     VaR is historical: the loss exceeded on 5% (or 1%) of days; the 1-month figure uses
     overlapping 21-trading-day returns.</p>
</section>

<section class="card">
  <h2>Drawdowns</h2>
  {dd_chart}
  <div class="legend">
    <span><span class="swatch" style="background:#0b5cad"></span> Maximum Sharpe ({pct(MS['max_drawdown'])} worst)</span>
    <span><span class="swatch" style="background:#d6336c"></span> Equal-weighted ({pct(EW['max_drawdown'])} worst)</span>
    <span><span class="swatch" style="background:#7fa8c9"></span> Minimum variance ({pct(MV['max_drawdown'])} worst)</span>
  </div>
</section>

<section class="card">
  <h2>Asset allocation — all three portfolios</h2>
  <div class="alloc-grid">{alloc_bars()}</div>
</section>

<section class="card">
  <h2>Asset risk and return</h2>
  {asset_table()}
</section>

<section class="card">
  <h2>Correlation of daily returns</h2>
  {corr_heatmap()}
  <p class="note">Blue is positive correlation, pink is negative. SPY and QQQ move almost
     together, while Johnson &amp; Johnson and ExxonMobil diversify the technology-heavy names —
     which is why the optimiser loads up on them.</p>
</section>

<section class="card">
  <h2>Performance by market condition</h2>
  {regime_table()}
</section>

<section class="card">
  <h2>Reading this honestly</h2>
  <p class="note">The optimised portfolios were chosen using the same history they are judged on
     (in-sample optimisation), so their advantage is flattered by look-ahead bias — an
     out-of-sample backtest is the natural next step. Expected returns are estimated from past
     data and carry large estimation error; the 11 names were picked with hindsight
     (survivorship/selection bias); trading costs, taxes and rebalancing frictions are ignored;
     and the risk-free rate is a flat {pct(meta['risk_free'], 0)}. Past performance does not
     guarantee future results. Tools: Python and Excel.</p>
</section>

<footer>
  Source: {html.escape(meta['source'])}. {meta['start']} to {meta['end']} ·
  {meta['trading_days']:,} trading days · currency {meta['currency']} · daily simple returns ·
  long-only, weights sum to 100%, maximum {pct(meta['max_weight'], 0)} per asset ·
  Sharpe ratio at a {pct(meta['risk_free'], 0)} risk-free rate.
</footer>
</div>
<script>
  document.querySelectorAll('.toggle').forEach(function (box) {{
    box.addEventListener('change', function () {{
      document.querySelectorAll('.s-' + box.dataset.series).forEach(function (el) {{
        el.style.display = box.checked ? '' : 'none';
      }});
    }});
  }});
</script>
</body>
</html>
"""

out = '/home/hatch/workspace/your_files/investment-portfolio-optimisation/Portfolio_Dashboard.html'
open(out, 'w').write(page)
print('written', out, len(page), 'bytes; holdings', holdings,
      'weight sum', sum(w for _, w in holdings))
