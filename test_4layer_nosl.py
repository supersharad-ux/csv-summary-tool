import yfinance as yf
import pandas as pd
import numpy as np

STOCKS = [
    ('POONAWALLA.NS', 'M150'), ('EXIDEIND.NS', 'S250'), ('CYIENT.NS', 'S250'),
    ('LUPIN.NS', 'M150'), ('KAYNES.NS', 'M150'), ('KPITTECH.NS', 'M150'), ('CDSL.NS', 'M150'),
    ('BEL.NS', 'M150'), ('TRENT.NS', 'M150'), ('PERSISTENT.NS', 'M150'), ('POLYCAB.NS', 'M150'),
    ('DIXON.NS', 'M150'), ('AUROPHARMA.NS', 'M150'), ('FEDERALBNK.NS', 'M150'),
    ('ASHOKLEY.NS', 'M150'), ('BHARATFORG.NS', 'M150'), ('CUMMINSIND.NS', 'M150'),
    ('INDHOTEL.NS', 'M150'), ('MPHASIS.NS', 'M150'), ('MUTHOOTFIN.NS', 'M150')
]

def load_idx(tk, pfx):
    d = yf.download(tk, start='2018-01-01', progress=False, auto_adjust=True)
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

rows = []
for tk, _ in STOCKS:
    df = yf.download(tk, start='2018-01-01', progress=False, auto_adjust=True)
    if df.empty: continue
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    df.index = df.index.tz_localize(None)
    df = df.join(idx[['all3_sync']], how='inner')
    df['pct'] = df['Close'].pct_change() * 100
    df['h_pct'] = (df['High'] / df['Close'].shift(1) - 1) * 100

    g4 = (df['pct'].shift(4) < 0) & (df['pct'].shift(3) > 0) & (df['pct'].shift(2) > 0) & (df['pct'].shift(1) > 0) & (df['pct'] > 0) & df['all3_sync']
    for i in np.flatnonzero(g4):
        if i + 1 >= len(df): continue
        d3, d4 = df['pct'].iloc[i-1], df['pct'].iloc[i]
        nxt = df.iloc[i+1]
        h, c = nxt['h_pct'], nxt['pct']
        if d4 > d3:
            tier = 'Tier 1: ACCEL-G4 (D4 > D3)'
            ret = 4.50 if h >= 4.50 else c
        else:
            tier = 'Tier 2: STEADY-G4 (D4 <= D3)'
            ret = 1.75 if h >= 1.75 else c
        rows.append({'tier': tier, 'ret': ret, 'win': ret > 0, 'hit_tgt': (h >= 4.50 if d4 > d3 else h >= 1.75)})

res = pd.DataFrame(rows)
print(f"\n=== 4-LAYER SYNC (NO INTRADAY SL — TARGET OR 3:20 PM CLOSE | N={len(res)}) ===")
for t, g in res.groupby('tier'):
    print(f"{t:<28} | N={len(g):>3} | Win Rate: {g['win'].mean()*100:5.1f}% | Hit Target: {g['hit_tgt'].mean()*100:5.1f}% | Avg Ret/Trade: {g['ret'].mean():+.2f}% | Cumul: {g['ret'].sum():+6.1f}%")

# Part 2: Verify exact intraday clock time when BTST stocks hit their Intraday High (5-min bars, last 59 days)
peak_times = []
for tk, _ in STOCKS[:10]:
    m5 = yf.download(tk, period='59d', interval='5m', progress=False, auto_adjust=True)
    if m5.empty: continue
    if isinstance(m5.columns, pd.MultiIndex): m5.columns = m5.columns.get_level_values(0)
    m5.index = m5.index.tz_convert('Asia/Kolkata')
    for d, grp in m5.groupby(m5.index.date):
        pk_ts = grp['High'].idxmax()
        peak_times.append(pk_ts.strftime('%H:%M'))

pt = pd.Series(peak_times)
in_915_930 = pt.between('09:15', '09:30').mean() * 100
in_925_930 = pt.between('09:25', '09:30').mean() * 100
print(f"\n=== INTRADAY HIGH CLOCK CHECK (5-MIN BARS, LAST 59 DAYS | N={len(pt)}) ===")
print(f"Peak High in 09:15-09:30 AM: {in_915_930:.1f}% | Peak High specifically in 09:25-09:30 AM: {in_925_930:.1f}%")
print("Top 5 Exact 5-Min Peak Buckets:\n", pt.value_counts().head(5).to_string())
