import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')

UNIVERSE = [
    ('POONAWALLA.NS','M150'), ('LUPIN.NS','M150'), ('KAYNES.NS','M150'), ('KPITTECH.NS','M150'),
    ('CDSL.NS','M150'), ('BEL.NS','M150'), ('TRENT.NS','M150'), ('PERSISTENT.NS','M150'),
    ('POLYCAB.NS','M150'), ('DIXON.NS','M150'), ('AUROPHARMA.NS','M150'), ('FEDERALBNK.NS','M150'),
    ('ASHOKLEY.NS','M150'), ('BHARATFORG.NS','M150'), ('CUMMINSIND.NS','M150'), ('INDHOTEL.NS','M150'),
    ('MPHASIS.NS','M150'), ('MUTHOOTFIN.NS','M150'), ('COFORGE.NS','M150'), ('SUZLON.NS','M150'),
    ('PRESTIGE.NS','M150'), ('OBEROIRLTY.NS','M150'), ('PHOENIXLTD.NS','M150'), ('MAXHEALTH.NS','M150'),
    ('FORTIS.NS','M150'), ('LALPATHLAB.NS','M150'), ('ASTRAL.NS','M150'), ('SUPREMEIND.NS','M150'),
    ('VOLTAS.NS','M150'), ('BLUESTARCO.NS','M150'), ('IDFCFIRSTB.NS','M150'), ('AUBANK.NS','M150'),
    ('BSE.NS','M150'), ('MCX.NS','M150'), ('ANGELONE.NS','M150'),
    ('EXIDEIND.NS','S250'), ('CYIENT.NS','S250'), ('SONACOMS.NS','S250'), ('KPIL.NS','S250'),
    ('KEC.NS','S250'), ('NCC.NS','S250'), ('NBCC.NS','S250'), ('HUDCO.NS','S250'),
    ('IRCON.NS','S250'), ('RVNL.NS','S250'), ('MAZDOCK.NS','S250'), ('GRSE.NS','S250'),
    ('DATAPATTNS.NS','S250'), ('PARAS.NS','S250'), ('ZENTEC.NS','S250'), ('HAPPSTMNDS.NS','S250'),
    ('LATENTVIEW.NS','S250'), ('TANLA.NS','S250'), ('AFFLE.NS','S250'), ('ROUTE.NS','S250'),
    ('INDIAMART.NS','S250'), ('DEEPAKNTR.NS','S250'), ('NAVINFLUOR.NS','S250'), ('AARTIIND.NS','S250')
]

syms = [tk for tk, _ in UNIVERSE]
raw = yf.download(syms + ['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2018-01-01', group_by='ticker', progress=False, auto_adjust=True)

def load_idx(tk):
    d = raw[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    sums = [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()]
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in sums)
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s': 'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s': 'm'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s': 's'}), how='left')
idx['m'] = idx['m'].fillna(idx['n'])
idx['s'] = idx['s'].fillna(idx['m'])
idx['sync'] = idx['n'] & idx['m'] & idx['s']
cut_1y = idx.tail(252).index.min()

rows = []
for tk, uni in UNIVERSE:
    d = raw[tk].dropna().copy()
    if len(d) < 30: continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx'] = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    d['to'] = (d['Close'] * d['Volume']) / 1e7
    min_vx = 1.4 if uni == 'S250' else 1.2

    # Strict G4: 4 consecutive green days after red, Pct_D4 > Pct_D3 > 0%, VolX & Turnover & 3-Index Sync
    cond = (
        (d['pct'].shift(4) < 0) &
        (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) &
        (d['pct'] > d['pct'].shift(1)) &
        (d['vx'] >= min_vx) & (d['to'] >= 15.0) & d['sync']
    )
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d): continue
        ec = d['Close'].iloc[i]
        nxt = d.iloc[i + 1]
        rows.append({
            'y1': d.index[i] >= cut_1y,
            'dh': (nxt['High'] / ec - 1) * 100,
            'dc': nxt['pct']
        })

R = pd.DataFrame(rows)
R1 = R[R['y1']]
T = [round(0.50 + 0.25 * k, 2) for k in range(23)]

s8 = [np.where(R['dh'] >= t, t, R['dc']).mean() for t in T]
s1 = [np.where(R1['dh'] >= t, t, R1['dc']).mean() for t in T]
b8 = T[int(np.argmax(s8))]
b1 = T[int(np.argmax(s1))]

print(f"\n=== STRICT G4 (Pct_D4 > Pct_D3) + 3-INDEX SYNC + VOL GATE | 8-Yr Trades: {len(R)} | Last 1-Yr Trades: {len(R1)} ===")
print(f"{'Target':<8} | {'8Yr Hit%':>8} | {'8Yr AvgRet':>10} | {'8Yr Cumul%':>10} | {'1Yr Hit%':>8} | {'1Yr AvgRet':>10} | {'1Yr Cumul%':>10}")
print('-' * 82)
for t in T:
    h8 = (R['dh'] >= t).mean() * 100
    a8 = np.where(R['dh'] >= t, t, R['dc']).mean()
    c8 = np.where(R['dh'] >= t, t, R['dc']).sum()
    h1 = (R1['dh'] >= t).mean() * 100
    a1 = np.where(R1['dh'] >= t, t, R1['dc']).mean()
    c1 = np.where(R1['dh'] >= t, t, R1['dc']).sum()
    tag = (' <-- PEAK 8YR' if t == b8 else '') + (' <-- PEAK 1YR' if t == b1 else '')
    print(f"+{t:<6.2f}% | {h8:>7.1f}% | {a8:>+9.2f}% | {c8:>+9.1f}% | {h1:>7.1f}% | {a1:>+9.2f}% | {c1:>+9.1f}%{tag}")
