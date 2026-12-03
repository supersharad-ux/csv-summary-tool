import sys
import yfinance as yf
import pandas as pd
import numpy as np

sys.path.append(r'D:\TradingAgent')
yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
from universe_444 import UNIVERSE

COST = 0.34  # 0.20% STT + 0.04% statutory + 0.10% slippage
syms = [tk for tk, _ in UNIVERSE]

print("1/3 Downloading 2-Yr (750d) Daily + 729d Hourly + 21-Yr Daily across 444 NSE stocks...")
raw_idx_21 = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True)
raw_d_21   = yf.download(syms, start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True, threads=True)
raw_h_2y   = yf.download(syms, period='729d', interval='1h', group_by='ticker', progress=False, auto_adjust=True, threads=True)

def idx_metrics(tk):
    d = raw_idx_21[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    # Exact consecutive green streak ending each day
    st = []
    c = 0
    for v in p.fillna(0):
        c = c + 1 if v > 0 else 0
        st.append(c)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'st': st, 'ris': ris}, index=d.index)

n = idx_metrics('^NSEI').rename(columns={'st':'nst', 'ris':'nris'})
m = idx_metrics('^NSEMDCP50').rename(columns={'st':'mst', 'ris':'mris'})
s = idx_metrics('NIFTYSMLCAP250.NS').rename(columns={'st':'sst', 'ris':'sris'})
ix = n.join(m, how='inner').join(s, how='inner')

# Regime 1: Strict 3-3-3 Sync (All 3 indices >= 3G & >= 2/6 rising sums)
ix['g_333'] = (ix['nst'] >= 3) & (ix['mst'] >= 3) & (ix['sst'] >= 3) & (ix['nris'] >= 2) & (ix['mris'] >= 2) & (ix['sris'] >= 2)

# Regime 2: 3-2-2 Broadening Catch-Up (Nifty >= 3G, while Midcap == 2G AND Smallcap == 2G from prior red, with >= 2/6 rising sums)
ix['g_322'] = (ix['nst'] >= 3) & (ix['mst'] == 2) & (ix['sst'] == 2) & (ix['nris'] >= 2) & (ix['mris'] >= 2) & (ix['sris'] >= 2)

print(f"\nTrigger Days Found (Since Midcap/Smallcap Index Inception): Strict 3-3-3 = {ix['g_333'].sum()} days | 3-2-2 Catch-Up = {ix['g_322'].sum()} days")

rows_21, rows_2y = [], []
top_d = set(raw_d_21.columns.get_level_values(0))
top_h = set(raw_h_2y.columns.get_level_values(0))
H_SLABS = [('By 10:15 AM', '10:15'), ('By 11:15 AM', '11:15'), ('By 13:15 PM', '13:15'), ('By 15:20 PM', '15:30')]

for tk, uni in UNIVERSE:
    if tk not in top_d: continue
    d = raw_d_21[tk].dropna().copy()
    if len(d) < 60: continue
    d.index = d.index.tz_localize(None)
    d = d.join(ix[['g_333', 'g_322']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    d['to']  = (d['Close'] * d['Volume']) / 1e7
    min_vx = 1.4 if uni == 'S250' else 1.2

    stk_ok = (d['pct'].shift(4)<0)&(d['pct'].shift(3)>0)&(d['pct'].shift(2)>0)&(d['pct'].shift(1)>0)&(d['pct']>0)&(d['vx']>=min_vx)&(d['to']>=15.0)
    hb_all = raw_h_2y[tk].dropna().copy() if tk in top_h else pd.DataFrame()
    if not hb_all.empty:
        hb_all.index = hb_all.index.tz_convert('Asia/Kolkata')

    for mode, col in [('Strict 3-3-3 Sync', 'g_333'), ('3-2-2 Broadening (Nifty 3G / Mid&Sml 2G)', 'g_322')]:
        for i in np.flatnonzero(stk_ok & d[col]):
            if i + 1 >= len(d): continue
            ec = float(d['Close'].iloc[i])
            nxt = d.iloc[i+1]
            rows_21.append({'Mode': mode, 'dh': (float(nxt['High'])/ec - 1)*100, 'dc': float(nxt['pct'])})
            if not hb_all.empty:
                hb = hb_all[hb_all.index.date == d.index[i+1].date()]
                if len(hb) >= 4:
                    rec = {'Mode': mode}
                    for lbl, cut in H_SLABS:
                        sub = hb.between_time('09:15', cut)
                        rec[f'max_{lbl}'] = (float(sub['High'].max())/ec - 1)*100
                        rec[f'cls_{lbl}'] = (float(sub['Close'].iloc[-1])/ec - 1)*100
                    rows_2y.append(rec)

D21 = pd.DataFrame(rows_21)
print("\n=== 2/3: FULL MULTI-YEAR DAILY COMPARISON (NET OF 0.34% CNC COST) ===")
for mode in ['Strict 3-3-3 Sync', '3-2-2 Broadening (Nifty 3G / Mid&Sml 2G)']:
    sub = D21[D21['Mode'] == mode]
    if len(sub) == 0:
        print(f"{mode}: 0 trades")
        continue
    h175 = (sub['dh'] >= 1.75).mean()*100
    n175 = (np.where(sub['dh'] >= 1.75, 1.75, sub['dc']) - COST).mean()
    h250 = (sub['dh'] >= 2.50).mean()*100
    n250 = (np.where(sub['dh'] >= 2.50, 2.50, sub['dc']) - COST).mean()
    print(f"{mode:<42} | Trades: {len(sub):>4} | +1.75% Hit:{h175:>5.1f}% Net:{n175:>+6.2f}% | +2.50% Hit:{h250:>5.1f}% Net:{n250:>+6.2f}%")

H2 = pd.DataFrame(rows_2y)
print("\n=== 3/3: 2-YEAR (729d) HOURLY TIME-CLOSURE COMPARISON (NET OF 0.34% COST) ===")
for mode in ['Strict 3-3-3 Sync', '3-2-2 Broadening (Nifty 3G / Mid&Sml 2G)']:
    sub = H2[H2['Mode'] == mode]
    print(f"\n--- {mode} (N={len(sub)} Trades) ---")
    if len(sub) == 0: continue
    for t in [1.75, 2.50]:
        parts = []
        for lbl, _ in H_SLABS:
            hp = (sub[f'max_{lbl}'] >= t).mean()*100
            ar = (np.where(sub[f'max_{lbl}'] >= t, t, sub[f'cls_{lbl}']) - COST).mean()
            parts.append(f"{lbl}: {hp:4.1f}% ({ar:+.2f}%)")
        print(f"  +{t:.2f}% GTT -> " + " | ".join(parts))
