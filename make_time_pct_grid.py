import os
import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
U = [
    'POONAWALLA.NS','LUPIN.NS','KAYNES.NS','KPITTECH.NS','CDSL.NS','BEL.NS','TRENT.NS','PERSISTENT.NS',
    'POLYCAB.NS','DIXON.NS','AUROPHARMA.NS','FEDERALBNK.NS','ASHOKLEY.NS','BHARATFORG.NS','CUMMINSIND.NS',
    'INDHOTEL.NS','MPHASIS.NS','MUTHOOTFIN.NS','COFORGE.NS','SUZLON.NS','PRESTIGE.NS','OBEROIRLTY.NS',
    'PHOENIXLTD.NS','MAXHEALTH.NS','FORTIS.NS','LALPATHLAB.NS','ASTRAL.NS','SUPREMEIND.NS','VOLTAS.NS',
    'BLUESTARCO.NS','IDFCFIRSTB.NS','AUBANK.NS','BSE.NS','MCX.NS','ANGELONE.NS','EXIDEIND.NS','CYIENT.NS',
    'SONACOMS.NS','KPIL.NS','KEC.NS','NCC.NS','NBCC.NS','HUDCO.NS','IRCON.NS','RVNL.NS','MAZDOCK.NS',
    'GRSE.NS','DATAPATTNS.NS','PARAS.NS','ZENTEC.NS','HAPPSTMNDS.NS','LATENTVIEW.NS','TANLA.NS','AFFLE.NS',
    'ROUTE.NS','INDIAMART.NS','DEEPAKNTR.NS','NAVINFLUOR.NS','AARTIIND.NS'
]

raw = yf.download(U, period='59d', interval='1d', group_by='ticker', progress=False, auto_adjust=True)
m5  = yf.download(U, period='59d', interval='5m', group_by='ticker', progress=False, auto_adjust=True)

CLOCKS = ['09:20', '09:25', '09:30', '09:45', '10:00', '10:30', '11:00', '13:00', '15:20']
TARGETS = [0.50, 0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50, 3.00, 3.50, 4.00]

trades = []
for tk in U:
    d = raw[tk].dropna().copy()
    m = m5[tk].dropna().copy()
    if len(d) < 10 or m.empty:
        continue
    d.index = d.index.tz_localize(None)
    m.index = m.index.tz_convert('Asia/Kolkata')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    cond = (d['pct'].shift(4) < 0) & (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) & (d['vx'] >= 1.2)
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d):
            continue
        ec = float(d['Close'].iloc[i])
        ndt = d.index[i+1].date()
        bars = m[m.index.date == ndt]
        if len(bars) < 10:
            continue
        rec = {}
        for c in CLOCKS:
            sub = bars.between_time('09:15', c)
            rec[f'max_{c}'] = (float(sub['High'].max()) / ec - 1) * 100 if len(sub) else np.nan
            rec[f'cls_{c}'] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
        trades.append(rec)

df_t = pd.DataFrame(trades)
grid_rows = []
for t in TARGETS:
    row = {'Target_Pct': f'+{t:.2f}%'}
    for c in CLOCKS:
        lbl = f'{c} AM' if c < '12:00' else f'{c} PM'
        hit_pct = (df_t[f'max_{c}'] >= t).mean() * 100
        avg_ret = np.where(df_t[f'max_{c}'] >= t, t, df_t[f'cls_{c}']).mean()
        row[lbl] = f'{hit_pct:4.1f}% ({avg_ret:+.2f}%)'
    grid_rows.append(row)

grid = pd.DataFrame(grid_rows)
out_csv = r'D:\TradingAgent\Time_Pct_Grid.csv'
grid.to_csv(out_csv, index=False)

print(f'\n=== TIME-WISE x PROFIT-%-WISE GRID: HIT% (AVG NET RETURN% IF CLOSED AT CLOCK) | N={len(df_t)} ===')
print(grid.to_string(index=False))
print(f'\n[SAVED] Downloadable CSV ready at: {out_csv}')
os.startfile(out_csv)
