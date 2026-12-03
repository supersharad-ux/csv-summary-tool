import yfinance as yf
import pandas as pd
import numpy as np

TICKERS = [
    'POONAWALLA.NS', 'EXIDEIND.NS', 'CYIENT.NS', 'LUPIN.NS', 'KAYNES.NS', 'KPITTECH.NS', 'CDSL.NS',
    'BEL.NS', 'TRENT.NS', 'PERSISTENT.NS', 'POLYCAB.NS', 'DIXON.NS', 'AUROPHARMA.NS', 'FEDERALBNK.NS',
    'ASHOKLEY.NS', 'BHARATFORG.NS', 'CUMMINSIND.NS', 'INDHOTEL.NS', 'MPHASIS.NS', 'MUTHOOTFIN.NS'
]

nifty = yf.download('^NSEI', start='2018-01-01', progress=False, auto_adjust=True)
if isinstance(nifty.columns, pd.MultiIndex): nifty.columns = nifty.columns.get_level_values(0)
nifty['npct'] = nifty['Close'].pct_change() * 100
nifty['ng3'] = (nifty['npct'] > 0) & (nifty['npct'].shift(1) > 0) & (nifty['npct'].shift(2) > 0)

rows = []
for tk in TICKERS:
    df = yf.download(tk, start='2018-01-01', progress=False, auto_adjust=True)
    if df.empty: continue
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df = df.join(nifty[['ng3']], how='inner')
    df['pct'] = df['Close'].pct_change() * 100
    df['open_gap'] = (df['Open'] / df['Close'].shift(1) - 1) * 100
    df['high_pct'] = (df['High'] / df['Close'].shift(1) - 1) * 100
    df['low_pct']  = (df['Low'] / df['Close'].shift(1) - 1) * 100

    g4 = (df['pct'].shift(4) < 0) & (df['pct'].shift(3) > 0) & (df['pct'].shift(2) > 0) & (df['pct'].shift(1) > 0) & (df['pct'] > 0) & df['ng3']
    for i in np.flatnonzero(g4):
        if i + 1 >= len(df): continue
        nxt = df.iloc[i+1]
        o, h, l, c = nxt['open_gap'], nxt['high_pct'], nxt['low_pct'], nxt['pct']

        # Strategy 1: Old Fixed +0.55% Cap (exits at +0.55% if High >= 0.55%, else exits at Open/9:20)
        ret_old = 0.55 if h >= 0.55 else o

        # Strategy 2: 9:20 Gate (>= +0.50% stays in with +0.35% floor, +4.50% target, 3:20 PM close exit)
        if h < 0.50:
            ret_gate = o
        else:
            if h >= 4.50:
                ret_gate = 4.50
            elif l <= 0.35 and c < 0.35:
                ret_gate = 0.35
            else:
                ret_gate = c

        rows.append({
            'covid': (df.index[i].year == 2020),
            'ret_old': ret_old,
            'ret_gate': ret_gate,
            'runner': h >= 4.50
        })

res = pd.DataFrame(rows)
for lbl, sub in [('ALL YEARS (2018-2026)', res), ('2020 COVID PERIOD ONLY', res[res['covid']])]:
    print(f"\n=== {lbl} (G4 + Nifty G3 Setups: {len(sub)}) ===")
    print(f"1. Old Fixed +0.55% Cap         | Avg Return/Trade: {sub['ret_old'].mean():+.2f}% | Total Cumul: {sub['ret_old'].sum():+6.1f}% | +4.5% Runners Captured: 0")
    print(f"2. 9:20 Gate -> +4.5% / 3:20 PM | Avg Return/Trade: {sub['ret_gate'].mean():+.2f}% | Total Cumul: {sub['ret_gate'].sum():+6.1f}% | +4.5% Runners Captured: {sub['runner'].sum()} ({sub['runner'].mean()*100:.1f}%)")
