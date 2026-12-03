import time, yfinance as yf
def dl(t, **kw):
    for _ in range(3):
        try:
            d = dl(t, **kw)
            if not d.empty: return d
        except Exception: pass
        time.sleep(1)
    return dl(t, **kw)
import pandas as pd
import numpy as np

UNIVERSE = [
    ('POONAWALLA','POONAWALLA.NS','M150'), ('LUPIN','LUPIN.NS','M150'), ('KAYNES','KAYNES.NS','M150'),
    ('KPITTECH','KPITTECH.NS','M150'), ('CDSL','CDSL.NS','M150'), ('BEL','BEL.NS','M150'),
    ('TRENT','TRENT.NS','M150'), ('PERSISTENT','PERSISTENT.NS','M150'), ('POLYCAB','POLYCAB.NS','M150'),
    ('DIXON','DIXON.NS','M150'), ('AUROPHARMA','AUROPHARMA.NS','M150'), ('FEDERALBNK','FEDERALBNK.NS','M150'),
    ('ASHOKLEY','ASHOKLEY.NS','M150'), ('BHARATFORG','BHARATFORG.NS','M150'), ('CUMMINSIND','CUMMINSIND.NS','M150'),
    ('INDHOTEL','INDHOTEL.NS','M150'), ('MPHASIS','MPHASIS.NS','M150'), ('MUTHOOTFIN','MUTHOOTFIN.NS','M150'),
    ('COFORGE','COFORGE.NS','M150'), ('SUZLON','SUZLON.NS','M150'), ('PRESTIGE','PRESTIGE.NS','M150'),
    ('OBEROIRLTY','OBEROIRLTY.NS','M150'), ('PHOENIXLTD','PHOENIXLTD.NS','M150'), ('MAXHEALTH','MAXHEALTH.NS','M150'),
    ('FORTIS','FORTIS.NS','M150'), ('LALPATHLAB','LALPATHLAB.NS','M150'), ('ASTRAL','ASTRAL.NS','M150'),
    ('SUPREMEIND','SUPREMEIND.NS','M150'), ('VOLTAS','VOLTAS.NS','M150'), ('BLUESTARCO','BLUESTARCO.NS','M150'),
    ('IDFCFIRSTB','IDFCFIRSTB.NS','M150'), ('AUBANK','AUBANK.NS','M150'), ('BSE','BSE.NS','M150'),
    ('MCX','MCX.NS','M150'), ('ANGELONE','ANGELONE.NS','M150'),
    ('EXIDEIND','EXIDEIND.NS','S250'), ('CYIENT','CYIENT.NS','S250'), ('SONACOMS','SONACOMS.NS','S250'),
    ('KPIL','KPIL.NS','S250'), ('KEC','KEC.NS','S250'), ('NCC','NCC.NS','S250'),
    ('NBCC','NBCC.NS','S250'), ('HUDCO','HUDCO.NS','S250'), ('IRCON','IRCON.NS','S250'),
    ('RVNL','RVNL.NS','S250'), ('MAZDOCK','MAZDOCK.NS','S250'), ('COCHINSHIP','COCHINSHIP.NS','S250'),
    ('GRSE','GRSE.NS','S250'), ('DATAPATTNS','DATAPATTNS.NS','S250'), ('PARAS','PARAS.NS','S250'),
    ('ZENTEC','ZENTEC.NS','S250'), ('HAPPSTMNDS','HAPPSTMNDS.NS','S250'), ('LATENTVIEW','LATENTVIEW.NS','S250'),
    ('TANLA','TANLA.NS','S250'), ('AFFLE','AFFLE.NS','S250'), ('ROUTE','ROUTE.NS','S250'),
    ('INDIAMART','INDIAMART.NS','S250'), ('DEEPAKNTR','DEEPAKNTR.NS','S250'), ('NAVINFLUOR','NAVINFLUOR.NS','S250'),
    ('AARTIIND','AARTIIND.NS','S250')
]

def load_idx(tk, pfx):
    d = dl(tk, period='15mo', progress=False, auto_adjust=True)
    if isinstance(d.columns, pd.MultiIndex): d.columns = d.columns.get_level_values(0)
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    sums = [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()]
    rising_cnt = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in sums)
    return pd.DataFrame({f'{pfx}_sync': g3 & (rising_cnt >= 2)}, index=d.index)

idx = load_idx('^NSEI', 'n').join(load_idx('^NSEMDCP50', 'm'), how='left').join(load_idx('NIFTYSMLCAP250.NS', 's'), how='left')
idx['m_sync'] = idx['m_sync'].fillna(idx['n_sync'])
idx['s_sync'] = idx['s_sync'].fillna(idx['m_sync'])
idx['all3_sync'] = idx['n_sync'] & idx['m_sync'] & idx['s_sync']

idx_1y = idx.tail(252)
print(f"\n=== 1-YEAR ROLLING INDEX SYNC ({idx_1y.index.min().strftime('%d-%b-%Y')} to {idx_1y.index.min()[-1].strftime('%d-%b-%Y')} | 252 Days) ===")
print(f"Days ALL 3 Indices (Nifty + Midcap + Smallcap) met G3+ & >=2/6 Rising Sums: {int(idx_1y['all3_sync'].sum())} days")

TARGETS = [0.75, 1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50, 2.75, 3.00, 3.50, 4.00, 4.50]
rows_1y, rows_930 = [], []

for sym, tk, uni in UNIVERSE:
    df = dl(tk, period='15mo', progress=False, auto_adjust=True)
    if df.empty: continue
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df.index = df.index.tz_localize(None)
    df = df.join(idx[['all3_sync']], how='inner')
    df['pct'] = df['Close'].pct_change() * 100
    df['vx'] = df['Volume'] / df['Volume'].rolling(10).mean().shift(1)
    df['to_cr'] = (df['Close'] * df['Volume']) / 1e7

    h1 = dl(tk, period='1y', interval='1h', progress=False, auto_adjust=True)
    fh_map = {}
    if not h1.empty:
        if isinstance(h1.columns, pd.MultiIndex): h1.columns = h1.columns.get_level_values(0)
        h1.index = h1.index.tz_convert('Asia/Kolkata')
        for dt_v, grp in h1.groupby(h1.index.date):
            fh_map[pd.Timestamp(dt_v)] = grp['High'].max()

    m5 = dl(tk, period='59d', interval='5m', progress=False, auto_adjust=True)
    p930_map = {}
    if not m5.empty:
        if isinstance(m5.columns, pd.MultiIndex): m5.columns = m5.columns.get_level_values(0)
        m5.index = m5.index.tz_convert('Asia/Kolkata')
        for dt_v, grp in m5.groupby(m5.index.date):
            sub_930 = grp.between_time('09:15', '09:29')
            if not sub_930.empty:
                p930_map[pd.Timestamp(dt_v)] = sub_930['High'].max()

    mask_1y = df.index >= idx_1y.index.min()
    cond = (df['pct'].shift(4) < 0) & (df['pct'].shift(3) > 0) & (df['pct'].shift(2) > 0) & (df['pct'].shift(1) > 0) & (df['pct'] > 0) & df['all3_sync'] & mask_1y
    min_vx = 1.4 if uni == 'S250' else 1.2

    for i in np.flatnonzero(cond):
        if i + 1 >= len(df): continue
        vol_ok = (df['vx'].iloc[i] >= min_vx) and (df['to_cr'].iloc[i] >= 15.0)
        d3, d4 = df['pct'].iloc[i-1], df['pct'].iloc[i]
        kind = 'G4' if d4 > d3 else 'G3'
        ec = df['Close'].iloc[i]
        nxt = df.iloc[i+1]
        ndt = df.index[i+1]
        fh_val = fh_map.get(ndt, np.nan)
        rows_1y.append({
            'kind': kind, 'vol_ok': vol_ok,
            'day_high': (nxt['High'] / ec - 1) * 100,
            'fh_high': (fh_val / ec - 1) * 100 if not pd.isna(fh_val) else np.nan,
            'day_close': nxt['pct']
        })
        if ndt in p930_map:
            rows_930.append({'kind': kind, 'vol_ok': vol_ok, 'p930_high': (p930_map[ndt] / ec - 1) * 100})

r1 = pd.DataFrame(rows_1y)
r9 = pd.DataFrame(rows_930)

print(f"\n=== 1-YEAR ROLLING TRIGGER COUNTS (60-STOCK UNIVERSE) ===")
print(f"Total 4-Day Green Setups (3-Index Sync Met): {len(r1)} | With Strict Volume Gate (VolX >= 1.2x/1.4x & TO >= 15Cr): {int(r1['vol_ok'].sum())}")
for k in ['G4', 'G3']:
    sub_k = r1[r1['kind'] == k]
    lbl = 'G4 (D4 > D3 Accel)' if k == 'G4' else 'G3 (D4 <= D3 Steady)'
    print(f"  * {lbl:<22}: All = {len(sub_k):>3} trades | With Vol Gate = {int(sub_k['vol_ok'].sum()):>3} trades")

use_vol = r1['vol_ok'].sum() >= 15
s1 = r1[r1['vol_ok']] if use_vol else r1
s9 = r9[r9['vol_ok']] if (use_vol and len(r9) > 0 and r9['vol_ok'].sum() >= 5) else r9
tag = "WITH STRICT VOL GATE" if use_vol else "ALL 3-INDEX SYNCED SETUPS"

print(f"\n=== TARGET FULFILLMENT LADDER ({tag} | 1-Yr N={len(s1)} | Pre-9:30 N={len(s9)}) ===")
print(f"{'Target %':<8} | {'G4 Pre9:30':>10} | {'G3 Pre9:30':>10} | {'G4 1stHr':>9} | {'G3 1stHr':>9} | {'G4 AvgRet':>9} | {'G3 AvgRet':>9}")
print('-' * 78)
for t in TARGETS:
    g4_9, g3_9 = s9[s9['kind']=='G4'], s9[s9['kind']=='G3']
    g4_1, g3_1 = s1[s1['kind']=='G4'], s1[s1['kind']=='G3']
    p4_9 = (g4_9['p930_high'] >= t).mean()*100 if len(g4_9) else np.nan
    p3_9 = (g3_9['p930_high'] >= t).mean()*100 if len(g3_9) else np.nan
    p4_1 = (g4_1['fh_high'].dropna() >= t).mean()*100 if len(g4_1) else np.nan
    p3_1 = (g3_1['fh_high'].dropna() >= t).mean()*100 if len(g3_1) else np.nan
    r4   = np.where(g4_1['day_high'] >= t, t, g4_1['day_close']).mean() if len(g4_1) else np.nan
    r3   = np.where(g3_1['day_high'] >= t, t, g3_1['day_close']).mean() if len(g3_1) else np.nan
    print(f"+{t:<6.2f}% | {p4_9:>9.1f}% | {p3_9:>9.1f}% | {p4_1:>8.1f}% | {p3_1:>8.1f}% | {r4:>+8.2f}% | {r3:>+8.2f}%")
