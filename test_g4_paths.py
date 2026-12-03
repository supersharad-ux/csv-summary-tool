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

    # Stock G4 after Day-0 Red + Nifty G3+
    g4 = (df['pct'].shift(4) < 0) & (df['pct'].shift(3) > 0) & (df['pct'].shift(2) > 0) & (df['pct'].shift(1) > 0) & (df['pct'] > 0) & df['ng3']
    for i in np.where(g4)[0]:
        if i + 1 >= len(df): continue
        d3, d4 = df['pct'].iloc[i-1], df['pct'].iloc[i]
        path = 'PATH B (D4 > D3 Accel)' if d4 > d3 else 'PATH A (D4 <= D3 Decel)'
        nxt = df.iloc[i+1]
        rows.append({
            'path': path, 'covid': (df.index[i].year == 2020),
            'd5_open': nxt['open_gap'], 'd5_high': nxt['high_pct'], 'd5_close': nxt['pct'],
            'hit_055': nxt['high_pct'] >= 0.55,
            'surge_4': nxt['high_pct'] >= 4.0,
            'surge_7': nxt['high_pct'] >= 7.0,
            'close_3': nxt['pct'] >= 3.0
        })

res = pd.DataFrame(rows)
for label, sub in [('20 MID/SMALLCAP STOCKS (2018-2026)', res), ('2020 COVID PERIOD ONLY', res[res['covid']])]:
    print(f'\n=== {label} (Total Stock G4 + Nifty G3+ Setups: {len(sub)}) ===')
    for p, g in sub.groupby('path'):
        print(f"{p:<24} | N={len(g):>3} | Hit +0.55%: {g['hit_055'].mean()*100:5.1f}% | High >= +4%: {g['surge_4'].mean()*100:5.1f}% | High >= +7%: {g['surge_7'].mean()*100:5.1f}% | Close >= +3%: {g['close_3'].mean()*100:5.1f}% | Avg Open: {g['d5_open'].mean():+.2f}% | Avg Close: {g['d5_close'].mean():+.2f}%")
