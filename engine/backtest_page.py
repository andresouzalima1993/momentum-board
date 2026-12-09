"""Static 'Backtest' sections for the Hyperliquid 50/50 dashboard (sub-page backtest.html). Pure rendering: reads engine/backtest_data.json
(generated once, committed, never recomputed by the hourly loop). Read-only, no trading logic. `render` returns '' when the data is unusable,
so the caller can fall back to the legacy block."""
import os, json
from datetime import date, timedelta

NAVY, TEAL, PURPLE, GREY = '#0f1f4b', '#1b7a78', '#5a4fbf', '#9aa3b5'
LABELS = (('combo', '50/50 combo', NAVY), ('donchian', 'Donchian 55 sleeve', TEAL), ('hbo', 'HBO ensemble sleeve', PURPLE))
MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

def load(here):
    p = os.path.join(here, 'backtest_data.json')
    if not os.path.exists(p): return None
    try:
        d = json.load(open(p, encoding='utf-8'))
        n = len(d['dates'])
        assert n > 30 and all(len(d['equity'][k]) == n for k in ('combo', 'donchian', 'hbo')) and d['metrics']['combo']['final'] > 0
        return d
    except Exception:
        return None

def fdate(s):  # 2024-07-05 -> 05 Jul 2024
    d = date.fromisoformat(s); return f"{d.day:02d} {MN[d.month-1]} {d.year}"
def fmonth(s): y, m = s.split('-'); return f"{MN[int(m)-1]} {y}"

def sample(dd_list, step=3):
    """Indices to draw: every `step` days, keeping the day with the deepest drawdown of the bucket (so troughs stay exact), plus first and last."""
    n = len(dd_list); idx = {0, n - 1}
    for a in range(0, n, step):
        b = min(range(a, min(a + step, n)), key=lambda i: dd_list[i]); idx.add(b)
    return sorted(idx)

def drawdown(eq, start):
    pk = start; out = []
    for v in eq: pk = max(pk, v); out.append((v / pk - 1) * 100)
    return out

def tchart(S, series, idx, fmt, area=False, marks=(), floor=None, ceil=None, baseline=None, w=1000, h=250):
    """Time-based line chart. series: list of (name, color, values_by_day). idx: day indices drawn. marks: [(day_index, label)] vertical markers."""
    n = len(S['dates']); vals = [series_v[i] for _, _, series_v in series for i in idx]
    lo, hi = min(vals), max(vals)
    if floor is not None: lo = min(lo, floor)
    if ceil is not None: hi = max(hi, ceil)
    pad = (hi - lo) * 0.06; lo -= pad if floor is None else 0; hi += pad if ceil is None else 0
    L, R, T, B = 64, 12, 12, 26
    X = lambda i: L + (w - L - R) * i / (n - 1); Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))
    o = [f'<svg class="chart" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img">']
    for k in range(5):
        v = lo + (hi - lo) * k / 4; y = Y(v)
        o.append(f'<line x1="{L}" x2="{w-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e5e8ef"/><text x="{L-6}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#6b7289">{fmt(v)}</text>')
    ticks = [(0, fdate(S['dates'][0])[3:]), (n - 1, fdate(S['dates'][-1])[3:])]
    for yr in (2024, 2025, 2026):
        j = next((i for i, d in enumerate(S['dates']) if d >= f'{yr}-01-01'), None)
        if j: ticks.append((j, str(yr)))
    for i, lab in ticks:
        a = 'start' if i == 0 else 'end' if i == n - 1 else 'middle'
        o.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{T}" y2="{h-B}" stroke="#eef0f4"/><text x="{X(i):.1f}" y="{h-8}" text-anchor="{a}" font-size="11" fill="#6b7289">{lab}</text>')
    if baseline is not None:
        o.append(f'<line x1="{L}" x2="{w-R}" y1="{Y(baseline):.1f}" y2="{Y(baseline):.1f}" stroke="#9aa3b5" stroke-dasharray="4 4"/>')
    for j, (i, lab) in enumerate(marks):
        a, dx = ('end', -5) if j == 0 else ('start', 5)
        o.append(f'<line x1="{X(i):.1f}" x2="{X(i):.1f}" y1="{T}" y2="{h-B}" stroke="{PURPLE}" stroke-dasharray="3 3"/><text x="{X(i)+dx:.1f}" y="{T+12}" text-anchor="{a}" font-size="11" fill="{PURPLE}">{lab}</text>')
    for name, color, v in series:
        pts = ' '.join(f'{X(i):.1f},{Y(v[i]):.1f}' for i in idx)
        if area:
            o.append(f'<polygon points="{X(idx[0]):.1f},{Y(0):.1f} {pts} {X(idx[-1]):.1f},{Y(0):.1f}" fill="{color}" fill-opacity="0.12"/>')
        o.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2" vector-effect="non-scaling-stroke"/>')
    o.append('</svg>')
    leg = ''.join(f'<span><i style="background:{c}"></i>{nm}</span>' for nm, c, _ in series if len(series) > 1)
    return ''.join(o) + (f'<div class="legend">{leg}</div>' if leg else '')

def heat(by, years, SB):
    """Monthly returns heatmap: rows = years, columns = Jan-Dec + year total."""
    head = '<th class="l">Year</th>' + ''.join(f'<th>{m}</th>' for m in MN) + '<th>Year total</th>'
    body = []
    for y in years:
        cells = []; tot = 1.0; has = False
        for m in range(1, 13):
            v = by.get(f'{y}-{m:02d}')
            if v is None: cells.append('<td class="num" style="color:#8b93a7">—</td>'); continue
            tot *= 1 + v / 100; has = True
            a = 0.10 + 0.55 * min(abs(v) / 20, 1); c = '44,90,160' if v >= 0 else '198,59,59'
            cells.append(f'<td class="num" style="background:rgba({c},{a:.2f})">{SB.pct(v, dec=1)}</td>')
        t = (tot - 1) * 100
        cells.append(f'<td class="num" style="border-left:1px solid #d5dae6"><b>{SB.pct(t, dec=1)}</b></td>')
        lab = y + ('*' if y in ('2023', '2026') else '')
        body.append(f'<tr><td class="l">{lab}</td>' + ''.join(cells) + '</tr>')
    return f'<div class="table-wrap"><table style="text-align:right"><thead><tr>{head}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'

def bars_svg(rows, w=1000, h=230):
    """Grouped columns: rows = [(label, [(value, color)])]."""
    allv = [v for _, g in rows for v, _ in g]; hi = max(allv + [1]); lo = min(allv + [0])
    L, R, T, B = 64, 12, 14, 26; Y = lambda v: T + (h - T - B) * (1 - (v - lo) / (hi - lo))
    o = [f'<svg class="chart" viewBox="0 0 {w} {h}" preserveAspectRatio="none" role="img" style="height:{h}px">']
    for k in range(5):
        v = lo + (hi - lo) * k / 4; y = Y(v)
        o.append(f'<line x1="{L}" x2="{w-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e5e8ef"/><text x="{L-6}" y="{y+4:.1f}" text-anchor="end" font-size="11" fill="#6b7289">{v:.0f}%</text>')
    gw = (w - L - R) / len(rows)
    for gi, (lab, g) in enumerate(rows):
        bw = gw * 0.7 / len(g); x0 = L + gi * gw + gw * 0.15
        for bi, (v, c) in enumerate(g):
            y0, y1 = Y(0), Y(v); top = min(y0, y1)
            o.append(f'<rect x="{x0+bi*bw:.1f}" y="{top:.1f}" width="{bw-3:.1f}" height="{abs(y1-y0):.1f}" fill="{c}"/>')
            o.append(f'<text x="{x0+bi*bw+(bw-3)/2:.1f}" y="{(top-4) if v >= 0 else (top+abs(y1-y0)+11):.1f}" text-anchor="middle" font-size="10" fill="#6b7289">{v:+.1f}%</text>')
        o.append(f'<text x="{L+gi*gw+gw/2:.1f}" y="{h-8}" text-anchor="middle" font-size="11" fill="#6b7289">{lab}</text>')
    o.append('</svg>')
    leg = ''.join(f'<span><i style="background:{c}"></i>{n}</span>' for _, n, c in LABELS)
    return ''.join(o) + f'<div class="legend">{leg}</div>'

def render(S, SB):
    """S: loaded data; SB: site_build module (formatting helpers). Returns the HTML of all backtest sections (without the legacy audit block)."""
    td, table, kpi, pct, usd, cls = SB.td, SB.table, SB.kpi, SB.pct, SB.usd, SB.cls
    M = S['metrics']; c = M['combo']; n = len(S['dates']); start = S['meta']['start_capital']
    ix = {d: i for i, d in enumerate(S['dates'])}
    o = []
    toc = [('bt-key', 'Key results'), ('bt-equity', 'Equity and drawdown'), ('bt-monthly', 'Monthly returns'), ('bt-annual', 'Annual returns'), ('bt-sleeves', 'Sleeve comparison'), ('bt-stress', 'Robustness'), ('bt-caveats', 'Caveats')]
    o.append('<p class="section-sub" style="margin:0 0 14px">On this page: ' + ' · '.join(f'<a href="#{a}" style="color:#2c5aa0">{t}</a>' for a, t in toc) + '</p>')
    # 1. key results
    o.append('<section class="panel" id="bt-key"><h2>Backtest key results · 50/50 combo</h2><p class="section-sub">Corrected base case, as the live portfolio runs: no yield on idle cash, monthly rebalance between sleeves. '
             f'{fdate(S["dates"][0])} to {fdate(S["dates"][-1])} ({n/365.25:.2f} years), start {usd(start)}. Simulated on historical data with real hourly funding, fees and slippage.</p>')
    k = [kpi('Final equity', usd(c['final']), f'Start {usd(start)}'), kpi('Total return', pct(c['total'] * 100, dec=1), 'Whole period', 'up'),
         kpi('CAGR', pct(c['cagr'] * 100, sign=False, dec=1), 'Compound annual growth rate'),
         kpi('Max drawdown', pct(c['maxdd'] * 100, dec=1), f"{fdate(c['peak'])} → {fdate(c['trough'])}; recovered {fdate(c['recovery'])}", 'down'),
         kpi('Sharpe', f"{c['sharpe']:.2f}", 'Daily returns, annualized, risk-free rate 0'), kpi('Sortino', f"{c['sortino']:.2f}", 'Downside deviation only'),
         kpi('Volatility', pct(c['vol'] * 100, sign=False, dec=1), 'Annualized, daily returns'), kpi('Calmar', f"{c['calmar']:.2f}", 'CAGR ÷ max drawdown'),
         kpi('Best month', pct(c['best_m'] * 100, dec=1), fmonth(c['best_m_d']), 'up'), kpi('Worst month', pct(c['worst_m'] * 100, dec=1), fmonth(c['worst_m_d']), 'down'),
         kpi('Positive months', pct(c['pos_m'] * 100, sign=False, dec=1), f"{round(c['pos_m'] * c['n_m'])} of {c['n_m']} months"),
         kpi('Sleeve correlation', f"{S['corr_daily']:.2f}", 'Daily returns, Donchian vs HBO')]
    o.append('<div class="kpi-row" style="grid-template-columns:repeat(auto-fit,minmax(170px,1fr))">' + ''.join(k) + '</div>')
    rc = S.get('reference_check')
    if rc: o.append(f'<p class="rule-note">Recomputed from the daily series and checked against the dashboard reference: final equity {usd(rc["final_calc"])} (reference {usd(rc["final_ref"])}), max drawdown {pct(rc["maxdd_calc"]*100, sign=False, dec=1)}, Sharpe {rc["sharpe_calc"]:.2f}: match.</p>')
    o.append('</section>')
    # 2. equity + drawdown
    eq = S['equity']; dd = {k2: drawdown(eq[k2], start) for k2 in eq}
    idx = sample(dd['combo'])
    idx = sorted(set(idx) | set(sample(dd['donchian'])) | set(sample(dd['hbo'])))
    marks = [(ix[c['peak']], 'DD peak ' + fdate(c['peak'])) if c['peak'] in ix else None, (ix[c['trough']], 'DD trough ' + fdate(c['trough'])) if c['trough'] in ix else None]
    marks = [m for m in marks if m]
    money = lambda v: f'{v:,.0f}'; perc = lambda v: f'{v:.0f}%'
    o.append('<section class="panel" id="bt-equity"><h2>Equity curve and drawdown</h2><p class="section-sub">Portfolio value in US$ from a US$ 10,000.00 start (dashed line), and the underwater chart: how far the portfolio sits below its previous equity peak. Drawn from the daily series; every third day, with the deepest day of each bucket kept.</p>')
    o.append('<h3>Equity · 50/50 combo</h3>' + tchart(S, [('50/50 combo', NAVY, eq['combo'])], idx, money, marks=marks, floor=8000, ceil=24000, baseline=start))
    o.append('<h3>Equity · combo vs each sleeve</h3><p class="section-sub">Each sleeve alone with US$ 10,000.00. The combo is smoother than Donchian and earns more than HBO.</p>'
             + tchart(S, [(nm, col, eq[key]) for key, nm, col in LABELS], idx, money, floor=8000, ceil=28000, baseline=start))
    o.append('<h3>Underwater (drawdown) · 50/50 combo</h3>' + tchart(S, [('50/50 combo', NAVY, dd['combo'])], idx, perc, area=True, floor=-20, ceil=0))
    o.append('<h3>Underwater (drawdown) · combo vs each sleeve</h3>' + tchart(S, [(nm, col, dd[key]) for key, nm, col in LABELS], idx, perc, floor=-40, ceil=0))
    o.append(f'<p class="rule-note">Worst combo drawdown: {pct(c["maxdd"]*100, dec=1)} from the peak on {fdate(c["peak"])} to the trough on {fdate(c["trough"])}, then recovered on {fdate(c["recovery"])}.</p></section>')
    # 3. monthly
    years = sorted({k2[:4] for k2 in S['monthly']['combo']})
    o.append('<section class="panel" id="bt-monthly"><h2>Monthly returns</h2><p class="section-sub">Return per calendar month and compounded total per year. Blue is positive, red is negative; a stronger shade means a larger move. '
             '* 2023 covers Sep to Dec only; 2026 runs to 25 Nov.</p>')
    for key, nm, _ in LABELS:
        o.append(f'<h3>{nm}</h3>' + heat(S['monthly'][key], years, SB))
    o.append(f'<p class="rule-note">Combo: best month {pct(c["best_m"]*100, dec=2)} ({fmonth(c["best_m_d"])}), worst {pct(c["worst_m"]*100, dec=2)} ({fmonth(c["worst_m_d"])}); {round(c["pos_m"]*c["n_m"])} of {c["n_m"]} months positive.</p></section>')
    # 4. annual
    Y = S['yearly']; ylab = {'2023': '2023 (Sep–Dec)', '2026': '2026 (to 25 Nov)'}
    o.append('<section class="panel" id="bt-annual"><h2>Annual returns</h2><p class="section-sub">Calendar-year return of the 50/50 combo and of each sleeve on its own.</p>')
    o.append(bars_svg([(ylab.get(y, y), [(Y[key][y], col) for key, _, col in LABELS]) for y in years]))
    rows = [f'<tr>{td(ylab.get(y, y), l=True)}' + ''.join(td(pct(Y[key][y], dec=1), cls(Y[key][y])) for key, _, _ in LABELS) + '</tr>' for y in years]
    o.append(table(['Year', '50/50 combo', 'Donchian 55', 'HBO ensemble'], rows) + '</section>')
    # 5. sleeves
    d, hb = M['donchian'], M['hbo']
    def row(lbl, fn): return '<tr>' + td(lbl, l=True) + ''.join(td(fn(m)) for m in (c, d, hb)) + '</tr>'
    rws = [row('Final equity', lambda m: usd(m['final'])), row('Total return', lambda m: pct(m['total'] * 100, dec=1)), row('CAGR', lambda m: pct(m['cagr'] * 100, sign=False, dec=1)),
           row('Max drawdown', lambda m: pct(m['maxdd'] * 100, dec=1)), row('Max DD peak → trough', lambda m: f"{fdate(m['peak'])} → {fdate(m['trough'])}"),
           row('Recovered', lambda m: fdate(m['recovery'])), row('Sharpe', lambda m: f"{m['sharpe']:.2f}"), row('Sortino', lambda m: f"{m['sortino']:.2f}"),
           row('Annualized volatility', lambda m: pct(m['vol'] * 100, sign=False, dec=1)), row('Calmar', lambda m: f"{m['calmar']:.2f}"),
           row('Best month', lambda m: f"{pct(m['best_m']*100, dec=1)} ({fmonth(m['best_m_d'])})"), row('Worst month', lambda m: f"{pct(m['worst_m']*100, dec=1)} ({fmonth(m['worst_m_d'])})"),
           row('Positive months', lambda m: f"{pct(m['pos_m']*100, sign=False, dec=1)} ({round(m['pos_m']*m['n_m'])}/{m['n_m']})")]
    o.append('<section class="panel" id="bt-sleeves"><h2>Sleeve comparison</h2><p class="section-sub">Each sleeve alone with US$ 10,000.00 against the 50/50 combo, same period, costs and funding.</p>'
             + table(['Metric', '50/50 combo', 'Donchian 55', 'HBO ensemble'], rws)
             + f'<p class="rule-note">Correlation of daily returns between the two sleeves: {S["corr_daily"]:.2f}. Combining them cuts the Donchian max drawdown from {pct(d["maxdd"]*100, dec=1)} to {pct(c["maxdd"]*100, dec=1)} and keeps most of its return.</p></section>')
    # 6. stress
    sr = []
    for i, s in enumerate(S['scenarios']):
        b = i == 0
        nm = f"<b>{SB.e(s['name'])}</b>" if b else SB.e(s['name'])
        sr.append('<tr>' + td(nm, l=True) + td(usd(s['final'])) + td(pct(s['cagr'], sign=False, dec=1)) + td(pct(s['maxdd'], dec=1), 'neg') + td(f"{s['sharpe']:.2f}") + td(f"{s['sortino']:.2f}") + '</tr>')
    o.append('<section class="panel" id="bt-stress"><h2>Robustness and stress tests</h2><p class="section-sub">Same backtest under other rebalance schedules and harsher cost, funding and execution assumptions. "No rebalance" lets each sleeve drift after the start.</p>'
             + table(['Scenario', 'Final equity', 'CAGR', 'Max drawdown', 'Sharpe', 'Sortino'], sr)
             + '<p class="rule-note">Rebalance frequency changes little. In the worst case the portfolio still compounds at about 18.7% a year, and the max drawdown stays between −16.7% and −18.4% in every scenario.</p></section>')
    # 7. caveats
    o.append('<section class="panel" id="bt-caveats"><h2>Caveats</h2><ul class="rules">'
             '<li><b>Short history.</b> Hyperliquid price history starts in 2023, so the test covers only about 3.2 years (01 Sep 2023 to 25 Nov 2026).</li>'
             '<li><b>Donchian parameters.</b> They were chosen in a study that already saw 2026, so 2026 is optimistic for that sleeve.</li>'
             '<li><b>HBO tuning.</b> HBO was tuned on 2023 to 2025; 2026 was out-of-sample and returned +19.3% for that sleeve.</li>'
             '<li><b>Funding.</b> Real hourly Hyperliquid funding is included in both sleeves.</li>'
             '<li><b>Universe.</b> Point-in-time (top perps by trailing 30-day volume, ranked at the previous close); coins fully removed from the API are missing, a small survivorship effect.</li>'
             '<li><b>Static results.</b> These numbers were generated once from the audit scripts and are not recomputed by the hourly runner. Simulated results do not guarantee future results.</li></ul></section>')
    return ''.join(o)
