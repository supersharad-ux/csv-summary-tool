import sys, io
_old=sys.stdout
sys.stdout=io.StringIO()
try:
    import os, webbrowser, datetime as dt
    import yfinance as yf
    import pandas as pd
    
    os.system('')
    OUT_HTML = r'./dashboard.html'
    
    INDICES = {
        'Nifty 50': '^NSEI',
        'Midcap 150': 'NIFTYMIDCAP150.NS',
        'Smlcap 250': 'NIFTYSMLCAP250.NS',
    }
    
    STOCKS = [
        ('POONAWALLA', 'POONAWALLA.NS', 'M150'),
        ('EXIDEIND', 'EXIDEIND.NS', 'S250'),
        ('CYIENT', 'CYIENT.NS', 'S250'),
        ('LUPIN', 'LUPIN.NS', 'M150'),
        ('KAYNES', 'KAYNES.NS', 'M150'),
        ('KPITTECH', 'KPITTECH.NS', 'M150'),
        ('CDSL', 'CDSL.NS', 'M150'),
    ]
    
    def get_hist(ticker, period='2mo'):
        df = yf.download(ticker, period=period, interval='1d', progress=False, auto_adjust=True)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df.dropna()
    
    idx_data = {}
    for name, tk in INDICES.items():
        df = get_hist(tk)
        df['pct'] = df['Close'].pct_change() * 100
        df['s25'] = df['pct'] + df['pct'].shift(1) + 0.5 * df['pct'].shift(2)
        df['s5']  = df['pct'].rolling(5).sum()
        df['s10'] = df['pct'].rolling(10).sum()
        df['s15'] = df['pct'].rolling(15).sum()
        idx_data[name] = df.tail(6)
    
    n_df = idx_data['Nifty 50']
    last_n = n_df.iloc[-1]
    streak = 0
    for p in reversed(n_df['pct'].tolist()):
        if p > 0 and streak >= 0: streak += 1
        elif p < 0 and streak <= 0: streak -= 1
        else: break
    
    if streak >= 3 and last_n['s10'] > 0 and last_n['s15'] > 0:
        sig = f'LONG ACTIVE (DAY {streak} GREEN) — Write Bull Put Spread'
    elif streak <= -3 and last_n['s10'] < 0 and last_n['s15'] < 0:
        sig = f'SHORT ACTIVE (DAY {abs(streak)} RED) — Write Bear Call Spread'
    else:
        side = 'GREEN' if streak > 0 else ('RED' if streak < 0 else 'FLAT')
        sig = f'STANDBY (DAY {abs(streak)} {side}) — Needs Day 3+ GREEN (SUM10/15 > 0) or Day 3+ RED (SUM10/15 < 0)'
    
    atm = int(round(last_n['Close'] / 50.0) * 50)
    stk_list = []
    stk_dates = []
    
    for sym, tk, uni in STOCKS:
        df = get_hist(tk, '2mo')
        df['pct'] = df['Close'].pct_change() * 100
        df['s25'] = df['pct'] + df['pct'].shift(1) + 0.5 * df['pct'].shift(2)
        df['s5']  = df['pct'].rolling(5).sum()
        df['s10'] = df['pct'].rolling(10).sum()
        df['s15'] = df['pct'].rolling(15).sum()
        vol_avg = df['Volume'].iloc[-11:-1].mean()
        vol_x = df['Volume'].iloc[-1] / vol_avg if vol_avg else 1.0
        sub = df.tail(6)  # Oldest on top -> Current latest at bottom (matches Indices)
        if not stk_dates:
            stk_dates = sub.index.strftime('%Y-%m-%d').tolist()
        last_s = sub.iloc[-1]
        cmp = last_s['Close']
        qty = max(1, int(35000 // cmp))
        t1, t2 = round(cmp * 1.0055, 2), round(cmp * 1.0075, 2)
        stk_list.append({
            'sym': sym, 'uni': uni, 'cmp': cmp, 'qty': qty,
            'vol_m': last_s['Volume'] / 1e6, 'vol_x': vol_x,
            'pcts': sub['pct'].tolist(),
            'closes': sub['Close'].tolist(),
            's25': last_s['s25'], 's5': last_s['s5'], 's10': last_s['s10'], 's15': last_s['s15'],
            't1': t1, 't2': t2
        })
    
    def cell_cls(v):
        if v < 0: return 'neg-cell'
        if v > 0: return 'pos-cell'
        return ''
    
    # HTML Vertical Stock Matrix: Summary/Volume/Sums at TOP, Dates Oldest -> Latest at BOTTOM, White Vertical Dividers
    stk_th = ''.join([f'<th class="wdiv">{s["sym"]} <span class="tag">({s["uni"]})</span></th>' for s in stk_list])
    row_cmp = ''.join([f'<td class="wdiv"><b>{s["cmp"]:,.1f}</b> | Q:{s["qty"]}</td>' for s in stk_list])
    row_tgt = ''.join([f'<td class="wdiv pos">{s["t1"]:,.1f} / {s["t2"]:,.1f}</td>' for s in stk_list])
    row_vol = ''.join([
        f'<td class="wdiv {"pos" if s["vol_x"]>=1.2 else ("neg" if s["vol_x"]<0.8 else "")}">{s["vol_m"]:.1f}M | <b>{s["vol_x"]:.1f}x</b></td>'
        for s in stk_list
    ])
    row_s25_5 = ''.join([
        f'<td class="wdiv"><span class="{"pos" if s["s25"]>0 else ("neg" if s["s25"]<0 else "")}">{s["s25"]:+.2f}%</span> / '
        f'<span class="{"pos" if s["s5"]>0 else ("neg" if s["s5"]<0 else "")}">{s["s5"]:+.2f}%</span></td>'
        for s in stk_list
    ])
    row_s10_15 = ''.join([
        f'<td class="wdiv"><span class="{"pos" if s["s10"]>0 else ("neg" if s["s10"]<0 else "")}">{s["s10"]:+.2f}%</span> / '
        f'<span class="{"pos" if s["s15"]>0 else ("neg" if s["s15"]<0 else "")}">{s["s15"]:+.2f}%</span></td>'
        for s in stk_list
    ])
    
    date_rows_html = ''
    last_idx = len(stk_dates) - 1
    for d_idx, d_str in enumerate(stk_dates):
        lbl = f'<b>{d_str} (Now)</b>' if d_idx == last_idx else d_str
        cells = ''
        for s in stk_list:
            p = s['pcts'][d_idx]
            c = s['closes'][d_idx]
            val = f'<b>{p:+.2f}%</b> ({c:,.1f})' if d_idx == last_idx else f'{p:+.2f}% ({c:,.1f})'
            cells += f'<td class="wdiv {cell_cls(p)}">{val}</td>'
        date_rows_html += f'<tr><td>{lbl}</td>{cells}</tr>'
    
    dates = n_df.index.strftime('%Y-%m-%d').tolist()
    trows = ''
    for i, d in enumerate(dates):
        n, m, s = idx_data['Nifty 50'].iloc[i], idx_data['Midcap 150'].iloc[i], idx_data['Smlcap 250'].iloc[i]
        def f(v): return f'<td class="{cell_cls(v)}">{v:+.2f}%</td>'
        trows += (
            f'<tr><td>{d}</td>'
            f'<td>{n["Close"]:,.1f}</td>{f(n["pct"])}{f(n["s25"])}{f(n["s5"])}{f(n["s10"])}{f(n["s15"])}'
            f'<td class="wdiv">{m["Close"]:,.1f}</td>{f(m["pct"])}{f(m["s25"])}{f(m["s5"])}{f(m["s10"])}{f(m["s15"])}'
            f'<td class="wdiv">{s["Close"]:,.1f}</td>{f(s["pct"])}{f(s["s25"])}{f(s["s5"])}{f(s["s10"])}{f(s["s15"])}</tr>'
        )
    
    html = f'''<!DOCTYPE html><html><head><meta charset="utf-8"><title>Nifty All-In-One Agent</title>
    <style>
    body{{background:#0b1120;color:#e2e8f0;font-family:Segoe UI,Arial,sans-serif;margin:5px 8px;font-size:10.5px}}
    h2{{color:#38bdf8;margin:0 0 2px 0;font-size:13.5px}}
    .meta{{color:#94a3b8;margin-bottom:4px;font-size:10px}}
    .box{{background:#111827;border:1px solid #1e293b;border-radius:4px;padding:5px 7px;margin-bottom:5px;line-height:1.32}}
    .pos{{color:#4ade80;font-weight:600}} .neg{{color:#f87171;font-weight:600}}
    .pos-cell{{color:#4ade80;background:rgba(74,222,128,0.10);font-weight:600}}
    .neg-cell{{color:#f87171;background:rgba(248,113,113,0.15);font-weight:600}}
    .tag{{color:#94a3b8;font-weight:400;font-size:8.5px}}
    table.grid{{width:100%;border-collapse:collapse;background:#111827;margin-bottom:5px;font-size:9.3px}}
    table.grid th,table.grid td{{padding:2px 3px;border-bottom:1px solid #1e293b;border-right:1px solid #1e293b;text-align:right;white-space:nowrap}}
    table.grid th{{background:#1e293b;color:#cbd5e1;text-align:center}}
    table.grid th:first-child,table.grid td:first-child{{text-align:left}}
    table.stk td{{text-align:center}}
    table.stk td:first-child{{text-align:left}}
    .wdiv{{border-left:1.5px solid #e2e8f0 !important}}
    .top-sep td{{border-bottom:1.5px solid #94a3b8 !important}}
    </style><meta name="viewport" content="width=device-width, initial-scale=0.65"><style>body{margin:2px;padding:2px;font-size:13px;}table{width:100%;border-collapse:collapse;font-size:12px;}th,td{padding:4px 6px !important;white-space:nowrap;}</style></head><body>
    <h2>NIFTY ALL-IN-ONE AGENT</h2>
    <div class="meta">Updated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST | Nifty 50: <b>{last_n['Close']:,.2f} ({last_n['pct']:+.2f}%)</b> | S2.5: <b>{last_n['s25']:+.2f}%</b> | S5: <b>{last_n['s5']:+.2f}%</b> | S10: <b>{last_n['s10']:+.2f}%</b> | S15: <b>{last_n['s15']:+.2f}%</b></div>
    <div class="box">
      <div style="color:#38bdf8;font-weight:700;margin-bottom:1px">SYSTEM 1 (OPTION WRITING SPREADS): {sig}</div>
      <div><b>100-Pt Strikes:</b> Bull Put: Write {atm} PE + Buy {atm-100} PE | Bear Call: Write {atm} CE + Buy {atm+100} CE &nbsp;|&nbsp; <b>200-Pt Strikes:</b> Bull Put: Write {atm} PE + Buy {atm-200} PE | Bear Call: Write {atm} CE + Buy {atm+200} CE</div>
      <div style="margin-top:2px">
        1. <b>Supra-Normal:</b> 100-Pt: +40..55 pts (+₹2,600-3,575/lot) | 200-Pt: +80..115 pts (+₹5,200-7,475/lot) — Exit <b>IMMEDIATELY at 9:15 AM</b> open impulse.<br>
        2. <b>Normal Range:</b> 100-Pt: +15..25 pts (+₹975-1,625/lot) | 200-Pt: +30..50 pts (+₹1,950-3,250/lot) — Peak booking window: <b>9:17–9:19 AM</b> (+0.15% target vs prior settlement close); hard exit at <b>9:20 AM</b>.<br>
        3. <b>Loss:</b> 100-Pt: -18..25 pts (-₹1,170-1,625/lot) | 200-Pt: -35..45 pts (-₹2,275-2,925/lot) — Force-close at <b>9:20 AM</b> on flat or adverse open.
      </div>
      <hr style="border-color:#1e293b;margin:3px 0">
      <div style="font-weight:700;margin-bottom:1px">DIRECTION &amp; EXECUTION SEQUENCE (OPTION WRITING SPREADS):</div>
      <div class="pos">• LONG (3+ Green Closes &amp; SUM10/15 &gt; 0) — Write Bull Put Spread: Entry (2:45–3:15 PM): 1) BUY OTM PE &rarr; 2) SELL ATM PE | Exit (9:15/9:20 AM): 1) BUY Sold ATM PE &rarr; 2) SELL Bought OTM PE</div>
      <div class="neg">• SHORT (3+ Red Closes &amp; SUM10/15 &lt; 0) — Write Bear Call Spread: Entry (2:45–3:15 PM): 1) BUY OTM CE &rarr; 2) <span style='color:#f87171;font-weight:bold;'>SELL ATM CE</span> | Exit (9:15/9:20 AM): 1) BUY Sold ATM CE &rarr; 2) SELL Bought OTM CE</div>
    </div>
    <table class="grid">
      <tr>
        <th>Date</th>
        <th>Nifty 50</th><th>Nifty %</th><th>N S2.5</th><th>N S5</th><th>N S10</th><th>N S15</th>
        <th class="wdiv">Midcap 150</th><th>Mid %</th><th>M S2.5</th><th>M S5</th><th>M S10</th><th>M S15</th>
        <th class="wdiv">Smlcap 250</th><th>Sml %</th><th>S S2.5</th><th>S S5</th><th>S S10</th><th>S S15</th>
      </tr>
      {trows}
    </table>
    <div style="color:#38bdf8;font-weight:700;margin-bottom:2px"><span style='color:#4ade80;font-weight:bold;'>SYSTEM 2 CASH BTST INITIATION: 3:15-3:20 PM</span> (Confirm 4th Green Close) | Exit Next Day: 9:15-9:30 AM (+0.55% / +0.75% Target or Hard Exit)<br>SYSTEM 2 &amp; EARLY WATCHLIST (TOP 7 — CHRONOLOGICAL BOTTOM LATEST | STRICT &lt; 0 RED):</div>
    <table class="grid stk">
      <tr><th>Metric / Date</th>{stk_th}</tr>
      <tr><td><b>CMP | Qty</b></td>{row_cmp}</tr>
      <tr><td><b>+0.55 / +0.75</b></td>{row_tgt}</tr>
      <tr><td><b>Vol | VolX</b></td>{row_vol}</tr>
      <tr><td><b>S2.5 / S5</b></td>{row_s25_5}</tr>
      <tr class="top-sep"><td><b>S10 / S15</b></td>{row_s10_15}</tr>
      {date_rows_html}
    </table>
    </body></html>'''
    
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    with open(OUT_HTML, 'w', encoding='utf-8') as f:
        f.write(html)
    
    G, R, C, Y, B, W = '\033[92m', '\033[91m', '\033[96m', '\033[93m', '\033[1m', '\033[0m'
    WH = '\033[97m'
    SEP = f"{WH}|{W}"
    
    def cp(v, w=5):
        col = R if v < 0 else (G if v > 0 else W)
        return f"{col}{v:>+{w}.2f}%{W}"
    
    sig_col = G if 'LONG ACTIVE' in sig else (R if 'SHORT ACTIVE' in sig else Y)
    
    G, R, C, Y, B, W = '\033[92m', '\033[91m', '\033[96m', '\033[93m', '\033[1m', '\033[0m'
    WH = '\033[97m'
    SEP = f"{WH}|{W}"
    
    def cp(v, w=5):
        col = R if v < 0 else (G if v > 0 else W)
        return f"{col}{v:>+{w}.2f}%{W}"
    
    sig_col = G if 'LONG ACTIVE' in sig else (R if 'SHORT ACTIVE' in sig else Y)
    print(f"{C}{'=' * 150}{W}")
    print(f"{B}{C}NIFTY ALL-IN-ONE AGENT{W} | {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')} IST")
    print(f"{B}SYSTEM 1:{W} {B}{sig_col}{sig}{W}")
    print(f"100-Pt: {G}Bull Put: Write {atm} PE + Buy {atm-100} PE{W} | {R}Bear Call: Write {atm} CE + Buy {atm+100} CE{W}")
    print(f"200-Pt: {G}Bull Put: Write {atm} PE + Buy {atm-200} PE{W} | {R}Bear Call: Write {atm} CE + Buy {atm+200} CE{W}")
    print(f"{C}{'=' * 150}{W}")
    print(f"{B}{'Date':<11} {'Nifty':>8} {'N%':>6} {'NS2.5':>6} {'NS5':>6} {'NS10':>6} {'NS15':>6} {SEP} {'Mid150':>8} {'M%':>6} {'MS2.5':>6} {'MS5':>6} {'MS10':>6} {'MS15':>6} {SEP} {'Sml250':>8} {'S%':>6} {'SS2.5':>6} {'SS5':>6} {'SS10':>6} {'SS15':>6}{W}")
    print('-' * 150)
    for i, d in enumerate(dates):
        n, m, s = idx_data['Nifty 50'].iloc[i], idx_data['Midcap 150'].iloc[i], idx_data['Smlcap 250'].iloc[i]
        print(f"{d:<11} {n['Close']:>8,.1f} {cp(n['pct'])} {cp(n['s25'])} {cp(n['s5'])} {cp(n['s10'])} {cp(n['s15'])} {SEP} "
              f"{m['Close']:>8,.1f} {cp(m['pct'])} {cp(m['s25'])} {cp(m['s5'])} {cp(m['s10'])} {cp(m['s15'])} {SEP} "
              f"{s['Close']:>8,.1f} {cp(s['pct'])} {cp(s['s25'])} {cp(s['s5'])} {cp(s['s10'])} {cp(s['s15'])}")
    print(f"{C}{'=' * 150}{W}")
    
    hdr = f"{B}{'Metric/Date':<12}{W}{SEP}" + SEP.join([f"{B}{s['sym']+'('+s['uni']+')':^18}{W}" for s in stk_list])
    print(hdr)
    print('-' * 150)
    print(f"{'CMP | Qty':<12}{SEP}" + SEP.join([f" {s['cmp']:>8,.1f} | Q:{s['qty']:<4} " for s in stk_list]))
    print(f"{'+0.55/+0.75':<12}{SEP}" + SEP.join([f" {G}{s['t1']:>7,.1f}/{s['t2']:>7,.1f}{W} " for s in stk_list]))
    
    vol_cells = []
    for s in stk_list:
        vc = G if s['vol_x'] >= 1.2 else (R if s['vol_x'] < 0.8 else W)
        vol_cells.append(f" {s['vol_m']:>6.1f}M | {vc}{s['vol_x']:>4.1f}x{W}  ")
    print(f"{'Vol | VolX':<12}{SEP}" + SEP.join(vol_cells))
    
    print(f"{'S2.5 / S5':<12}{SEP}" + SEP.join([f" {(R if s['s25']<0 else G)}{s['s25']:>+6.2f}{W}/{(R if s['s5']<0 else G)}{s['s5']:>+6.2f}%{W}  " for s in stk_list]))
    print(f"{'S10 / S15':<12}{SEP}" + SEP.join([f" {(R if s['s10']<0 else G)}{s['s10']:>+6.2f}{W}/{(R if s['s15']<0 else G)}{s['s15']:>+6.2f}%{W}  " for s in stk_list]))
    print(f"{WH}{'-' * 150}{W}")
    
    for d_idx, d_str in enumerate(stk_dates):
        lbl = f"{d_str}*" if d_idx == last_idx else d_str
        row_cells = []
        for s in stk_list:
            p = s['pcts'][d_idx]
            c = s['closes'][d_idx]
            col = R if p < 0 else (G if p > 0 else W)
            row_cells.append(f" {col}{p:>+6.2f}%{W} ({c:>7,.1f})")
        print(f"{lbl:<12}{SEP}" + SEP.join(row_cells))
    
    print(f"{C}{'=' * 150}{W}")
    print(f"{B}1. Supra-Normal:{W} 100-Pt: +40..55 pts (+Rs.2,600-3,575/lot) | 200-Pt: +80..115 pts (+Rs.5,200-7,475/lot) -> Exit {B}IMMEDIATELY at 9:15 AM{W} open impulse.")
    print(f"{B}2. Normal Range:{W} 100-Pt: +15..25 pts (+Rs.975-1,625/lot)   | 200-Pt: +30..50 pts (+Rs.1,950-3,250/lot)  -> Peak window: {B}9:17-9:19 AM{W} (+0.15% target); hard exit at {B}9:20 AM{W}.")
    print(f"{B}3. Loss:{W}         100-Pt: -18..25 pts (-Rs.1,170-1,625/lot) | 200-Pt: -35..45 pts (-Rs.2,275-2,925/lot)  -> Force-close at {B}9:20 AM{W} on flat or adverse open.")
    print(f"{G}• LONG (3+ Green & SUM10/15 > 0) — Write Bull Put Spread:  Entry (2:45-3:15 PM): 1) BUY OTM PE -> 2) SELL ATM PE | Exit (9:15/9:20 AM): 1) BUY Sold ATM PE -> 2) SELL Bought OTM PE{W}")
    print(f"{R}• SHORT (3+ Red & SUM10/15 < 0)  — Write Bear Call Spread: Entry (2:45-3:15 PM): 1) BUY OTM CE -> 2) SELL ATM CE | Exit (9:15/9:20 AM): 1) BUY Sold ATM CE -> 2) SELL Bought OTM CE{W}")
finally:
    sys.stdout=_old
from IPython.display import HTML, display
display(HTML(open("./dashboard.html",encoding="utf-8").read()))
