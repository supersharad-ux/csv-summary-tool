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

CLOCKS = ['09:20', '09:25', '09:30', '09:35', '09:40', '09:45', '10:00', '10:30', '11:00', '15:20']
rows = []

for tk in U:
    d = raw[tk].dropna().copy()
    m = m5[tk].dropna().copy()
    if len(d) < 10 or m.empty: continue
    d.index = d.index.tz_localize(None)
    m.index = m.index.tz_convert('Asia/Kolkata')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    cond = (d['pct'].shift(4) < 0) & (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) & (d['vx'] >= 1.2)
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d): continue
        ec = float(d['Close'].iloc[i])
        ndt = d.index[i+1].date()
        bars = m[m.index.date == ndt]
        if len(bars) < 10: continue
        rec = {'max_h': (float(bars['High'].max()) / ec - 1) * 100}
        for c in CLOCKS:
            sub = bars.between_time('09:15', c)
            rec[c] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
        rows.append(rec)

R = pd.DataFrame(rows)
win = R[R['09:20'] > 0]
fail = R[R['09:20'] <= 0]

print(f"\n=== 5-MINUTE CLOCK PROFIT CURVE (NO PRE-OPEN % CAP | N={len(R)} SETUPS) ===")
print(f"{'Exit Clock':<10} | {'All Trades Avg%':>15} | {'9:20-Green Winners Avg%':>23} | {'9:20-Red/Flat Fails Avg%':>24}")
print('-' * 80)
for c in CLOCKS:
    print(f"{c + ' AM' if c < '12:00' else c + ' PM':<10} | {R[c].mean():>+14.2f}% | {win[c].mean():>+22.2f}% | {fail[c].mean():>+23.2f}%")
print('-' * 80)
print(f"Uncapped Theoretical Day High (Avg): All = {R['max_h'].mean():+.2f}% | 9:20-Green = {win['max_h'].mean():+.2f}% | 9:20-Red = {fail['max_h'].mean():+.2f}%")
