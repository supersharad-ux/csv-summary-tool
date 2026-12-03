import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')

# 45 liquid NSE Midcap/Smallcap stocks with long multi-decade trading history (2005-2026)
STOCKS_20YR = [
    'LUPIN.NS','AUROPHARMA.NS','FEDERALBNK.NS','ASHOKLEY.NS','BHARATFORG.NS','CUMMINSIND.NS',
    'INDHOTEL.NS','MPHASIS.NS','MUTHOOTFIN.NS','COFORGE.NS','PRESTIGE.NS','OBEROIRLTY.NS',
    'PHOENIXLTD.NS','FORTIS.NS','ASTRAL.NS','SUPREMEIND.NS','VOLTAS.NS','BLUESTARCO.NS',
    'BEL.NS','TRENT.NS','PERSISTENT.NS','EXIDEIND.NS','CYIENT.NS','KPIL.NS','KEC.NS',
    'NCC.NS','NBCC.NS','IRCON.NS','DEEPAKNTR.NS','NAVINFLUOR.NS','AARTIIND.NS',
    'TATACHEM.NS','BATAINDIA.NS','ESCORTS.NS','LICHSGFIN.NS','CANBK.NS','BANKBARODA.NS',
    'PNB.NS','UNIONBANK.NS','INDIANB.NS','CONCOR.NS','PETRONET.NS','IGL.NS','MGL.NS','GSPL.NS'
]

raw = yf.download(STOCKS_20YR + ['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True)

def load_idx(tk):
    d = raw[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s':'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s':'m'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s':'s'}), how='left')
# Use Nifty sync prior to Midcap/Smallcap index inception dates, full 3-index sync once available
idx['sync'] = idx['n'] & idx['m'].fillna(True) & idx['s'].fillna(True)

rows = []
for tk in STOCKS_20YR:
    d = raw[tk].dropna().copy()
    if len(d) < 60: continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)

    # Strict G4: 4 green closes after red, Pct_D4 > Pct_D3 > 0%, VolX >= 1.2x, Index Sync
    cond = (
        (d['pct'].shift(4) < 0) &
        (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) &
        (d['pct'] > d['pct'].shift(1)) &
        (d['vx'] >= 1.2) & d['sync']
    )
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d): continue
        ec = float(d['Close'].iloc[i])
        nxt = d.iloc[i+1]
        rows.append({
            'year': d.index[i].year,
            'period': 'IS (2005-2015)' if d.index[i].year <= 2015 else 'OOS (2016-2026)',
            'open_gap': (float(nxt['Open']) / ec - 1) * 100,
            'dh': (float(nxt['High']) / ec - 1) * 100,
            'dl': (float(nxt['Low']) / ec - 1) * 100,
            'dc': float(nxt['pct'])
        })

R = pd.DataFrame(rows)
IS  = R[R['period'] == 'IS (2005-2015)']
OOS = R[R['period'] == 'OOS (2016-2026)']

print(f"\n=== 21-YEAR WALK-FORWARD VALIDATION (2005-2026 | TOTAL STRICT G4 TRADES: {len(R)}) ===")
print(f"In-Sample (2005-2015): {len(IS)} trades  |  Blind Out-of-Sample (2016-2026): {len(OOS)} trades\n")

TARGETS = [0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50, 3.00]
print(f"{'GTT Target':<10} | {'IS Hit%':>8} | {'IS AvgRet':>9} | {'OOS Hit%':>8} | {'OOS AvgRet':>10} | {'OOS Cumul%':>10}")
print('-' * 70)
for t in TARGETS:
    is_h  = (IS['dh'] >= t).mean() * 100
    is_r  = np.where(IS['dh'] >= t, t, IS['dc']).mean()
    oos_h = (OOS['dh'] >= t).mean() * 100
    oos_r = np.where(OOS['dh'] >= t, t, OOS['dc']).mean()
    oos_c = np.where(OOS['dh'] >= t, t, OOS['dc']).sum()
    print(f"+{t:<8.2f}% | {is_h:>7.1f}% | {is_r:>+8.2f}% | {oos_h:>7.1f}% | {oos_r:>+9.2f}% | {oos_c:>+9.1f}%")
