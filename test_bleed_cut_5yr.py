import os, glob
import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
COST = 0.34

raw_idx = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2021-09-01', end='2026-10-05', group_by='ticker', progress=False, auto_adjust=True)
def idx_m(tk):
    d = raw_idx[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    st, c = [], 0
    for v in p.fillna(0):
        c = c + 1 if v > 0 else 0
        st.append(c)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'st': st, 'ris': ris}, index=d.index)

ix = idx_m('^NSEI').add_prefix('n_').join(idx_m('^NSEMDCP50').add_prefix('m_'), how='inner').join(idx_m('NIFTYSMLCAP250.NS').add_prefix('s_'), how='inner')
ix['gate'] = (ix['n_st'] >= 3) & (ix['m_st'] >= 2) & (ix['s_st'] >= 2) & (ix['n_ris'] >= 2) & (ix['m_ris'] >= 2) & (ix['s_ris'] >= 2)

rows = []
for fp in sorted(glob.glob(r'D:\Datas\NSE_5Min\*.parquet')):
    df = pd.read_parquet(fp)
    df['ts'] = pd.to_datetime(df['timestamp'])
    df['dt'] = df['ts'].dt.normalize()
    df['hm'] = df['ts'].dt.strftime('%H:%M')
    d_grp = df.groupby('dt')
    daily = pd.DataFrame({'Close': d_grp['close'].last(), 'Volume': d_grp['volume'].sum()})
    daily['Entry_1520'] = df[df['hm'] <= '15:20'].groupby('dt')['close'].last().fillna(daily['Close'])
    daily = daily.join(ix[['gate']], how='inner')
    if len(daily) < 20: continue
    daily['pct'] = daily['Close'].pct_change() * 100
    daily['vx']  = daily['Volume'] / daily['Volume'].rolling(10).mean().shift(1)
    daily['to']  = (daily['Close'] * daily['Volume']) / 1e7
    cond = (daily['pct'].shift(4)<0)&(daily['pct'].shift(3)>0)&(daily['pct'].shift(2)>0)&(daily['pct'].shift(1)>0)&(daily['pct']>0)&(daily['vx']>=1.2)&(daily['to']>=15.0)&daily['gate']
    idxs = np.flatnonzero(cond)
    if len(idxs) == 0: continue
    day_map = {k: v for k, v in df.groupby('dt')}
    for i in idxs:
        if i + 1 >= len(daily): continue
        ec = float(daily['Entry_1520'].iat[i])
        mb = day_map.get(daily.index[i+1])
        if mb is None or len(mb) < 20: continue
        grp = 'A' if float(daily['pct'].iat[i]) > float(daily['pct'].iat[i-1]) else 'B'
        pre = mb[mb['hm'] <= '09:14']
        p908 = (float(pre['close'].iat[-1]) / ec - 1)*100 if len(pre) else (float(mb['open'].iat[0]) / ec - 1)*100
        def slc(t):
            s = mb[(mb['hm'] >= '09:08') & (mb['hm'] <= t)]
            return (float(s['high'].max())/ec - 1)*100, (float(s['close'].iat[-1])/ec - 1)*100
        h920, c920 = slc('09:20')
        h925, c925 = slc('09:25')
        h1015, c1015 = slc('10:15')
        rows.append({'Grp': grp, 'r908': p908, 'h920': h920, 'c920': c920, 'h925': h925, 'c925': c925, 'h1015': h1015, 'c1015': c1015})

R = pd.DataFrame(rows)
print(f"\n=== BLEED-CUT & 09:08 PRE-OPEN EXIT COMPARISON (2021-2026 | N={len(R)} TRADES | NET OF 0.34% COST) ===")
for g_lbl, sub in [('ALL GATED (A+B)', R), ('GROUP A (D4 > D3)', R[R['Grp']=='A']), ('GROUP B (D4 <= D3)', R[R['Grp']=='B'])]:
    print(f"\n--- {g_lbl} (N={len(sub)}) ---")
    n_908 = (sub['r908'] - COST).mean()
    r_cut920_175 = np.where(sub['h920'] >= 1.75, 1.75, np.where(sub['c920'] < 0, sub['c920'], np.where(sub['h925'] >= 1.75, 1.75, sub['c925']))) - COST
    r_cut920_1015 = np.where(sub['h920'] >= 1.75, 1.75, np.where(sub['c920'] < 0, sub['c920'], np.where(sub['h1015'] >= 1.75, 1.75, sub['c1015']))) - COST
    r_cut920_250 = np.where(sub['h920'] >= 2.50, 2.50, np.where(sub['c920'] < 0, sub['c920'], np.where(sub['h1015'] >= 2.50, 2.50, sub['c1015']))) - COST
    r_raw925 = np.where(sub['h925'] >= 1.75, 1.75, sub['c925']) - COST
    print(f"  1. Pure 09:08 Pre-Open Exit (No GTT)             : {n_908:>+6.2f}% net/trade")
    print(f"  2. +1.75% GTT + 09:25 AM Close (No Bleed Cut)    : {r_raw925.mean():>+6.2f}% net/trade")
    print(f"  3. +1.75% GTT + Cut Red at 09:20 AM -> 09:25 AM  : {r_cut920_175.mean():>+6.2f}% net/trade")
    print(f"  4. +1.75% GTT + Cut Red at 09:20 AM -> 10:15 AM  : {r_cut920_1015.mean():>+6.2f}% net/trade")
    print(f"  5. +2.50% GTT + Cut Red at 09:20 AM -> 10:15 AM  : {r_cut920_250.mean():>+6.2f}% net/trade")
