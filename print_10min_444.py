import os, sys
sys.path.append(r"D:\TradingAgent")
import shutil
import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
from full_400_time_regime import UNIVERSE, COST

syms = [tk for tk, _ in UNIVERSE]
print(f"1/3 Downloading 2-Yr (750d) Daily + 729d Hourly + 59d 5-Min Intraday across {len(syms)} NSE stocks...")
raw_idx = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], period='750d', interval='1d', group_by='ticker', progress=False, auto_adjust=True)
raw_d   = yf.download(syms, period='750d', interval='1d', group_by='ticker', progress=False, auto_adjust=True, threads=True)
raw_h   = yf.download(syms, period='729d', interval='1h', group_by='ticker', progress=False, auto_adjust=True, threads=True)
raw_m   = yf.download(syms, period='59d',  interval='5m', group_by='ticker', progress=False, auto_adjust=True, threads=True)

def load_idx(tk):
    d = raw_idx[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s':'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s':'m'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s':'s'}), how='left')
idx['sync'] = idx['n'] & idx['m'].fillna(idx['n']) & idx['s'].fillna(idx['m'].fillna(idx['n']))

H_SLABS = [('By 10:15 AM (Hr 1)', '10:15'), ('By 11:15 AM (Hr 2)', '11:15'), ('By 13:15 PM (Mid)', '13:15'), ('By 15:20 PM (Close)', '15:30')]
M_SLABS = ['09:20','09:30','09:40','09:50','10:00','10:15','10:30','11:00','12:00','13:00','14:00','15:00','15:20']

h_rows, m_rows = [], []
top_d = set(raw_d.columns.get_level_values(0))
top_h = set(raw_h.columns.get_level_values(0))
top_m = set(raw_m.columns.get_level_values(0))

for tk, uni in UNIVERSE:
    if tk not in top_d: continue
    d = raw_d[tk].dropna().copy()
    if len(d) < 30: continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    d['to']  = (d['Close'] * d['Volume']) / 1e7
    min_vx = 1.4 if uni == 'S250' else 1.2
    cond = (d['pct'].shift(4)<0)&(d['pct'].shift(3)>0)&(d['pct'].shift(2)>0)&(d['pct'].shift(1)>0)&(d['pct']>0)&(d['pct']>d['pct'].shift(1))&(d['vx']>=min_vx)&(d['to']>=15.0)&d['sync']
    idxs = np.flatnonzero(cond)
    if len(idxs) == 0: continue

    if tk in top_h:
        hb_all = raw_h[tk].dropna().copy()
        if not hb_all.empty:
            hb_all.index = hb_all.index.tz_convert('Asia/Kolkata')
            for i in idxs:
                if i + 1 >= len(d): continue
                ec = float(d['Close'].iloc[i])
                hb = hb_all[hb_all.index.date == d.index[i+1].date()]
                if len(hb) < 4: continue
                rec = {}
                for lbl, cut in H_SLABS:
                    sub = hb.between_time('09:15', cut)
                    rec[f'max_{lbl}'] = (float(sub['High'].max()) / ec - 1) * 100 if len(sub) else np.nan
                    rec[f'cls_{lbl}'] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
                h_rows.append(rec)

    if tk in top_m:
        mb_all = raw_m[tk].dropna().copy()
        if not mb_all.empty:
            mb_all.index = mb_all.index.tz_convert('Asia/Kolkata')
            for i in idxs:
                if i + 1 >= len(d): continue
                ec = float(d['Close'].iloc[i])
                mb = mb_all[mb_all.index.date == d.index[i+1].date()]
                if len(mb) < 10: continue
                rec = {}
                for ts in M_SLABS:
                    hh, mm = map(int, ts.split(':'))
                    em = mm - 1 if mm > 0 else 59
                    eh = hh if mm > 0 else hh - 1
                    sub = mb.between_time('09:15', f'{eh:02d}:{em:02d}')
                    rec[f'max_{ts}'] = (float(sub['High'].max()) / ec - 1) * 100 if len(sub) else np.nan
                    rec[f'cls_{ts}'] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
                m_rows.append(rec)

H = pd.DataFrame(h_rows)
print(f"\n=== 2/3: 2-YEAR (729d) HOURLY TIME BIFURCATION ACROSS 444 STOCKS (N={len(H)} | NET OF 0.34% COST) ===")
print(f"{'Target':<8} | {'By 10:15 AM (Hr 1)':<21} | {'By 11:15 AM (Hr 2)':<21} | {'By 13:15 PM (Mid)':<21} | {'By 15:20 PM (Close)':<21}")
print('-' * 102)
h_out = []
for t in [1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50]:
    vals, row_d = [], {'Target': f'+{t:.2f}%'}
    for lbl, _ in H_SLABS:
        hp = (H[f'max_{lbl}'] >= t).mean() * 100
        ar = (np.where(H[f'max_{lbl}'] >= t, t, H[f'cls_{lbl}']) - COST).mean()
        s_val = f"{hp:5.1f}% ({ar:+.2f}%)"
        vals.append(s_val)
        row_d[lbl] = s_val
    h_out.append(row_d)
    print(f"+{t:<6.2f}% | " + " | ".join(f"{v:<21}" for v in vals))

f_hr = r'D:\TradingAgent\Full_444_2Yr_Hourly_Net.csv'
pd.DataFrame(h_out).to_csv(f_hr, index=False)

M = pd.DataFrame(m_rows)
print(f"\n=== 3/3: 10-MINUTE FULL-DAY GRANULARITY ACROSS 444 STOCKS (N={len(M)} | NET OF 0.34% COST) ===")
if len(M) > 0:
    print("Target  | " + " | ".join(f"{t:>11}" for t in M_SLABS))
    print('-' * (10 + 14 * len(M_SLABS)))
    m_out = []
    for t in [1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50]:
        cells, row_m = [], {'Target': f'+{t:.2f}%'}
        for ts in M_SLABS:
            hp = (M[f'max_{ts}'] >= t).mean() * 100
            ar = (np.where(M[f'max_{ts}'] >= t, t, M['cls_15:20']) - COST).mean()
            s_val = f"{hp:4.0f}%({ar:+.2f})"
            cells.append(s_val)
            row_m[ts] = s_val
        m_out.append(row_m)
        print(f"+{t:<6.2f}% | " + " | ".join(f"{c:>11}" for c in cells))
    f_10m = r'D:\TradingAgent\Full_444_10Min_FullDay_Net.csv'
    pd.DataFrame(m_out).to_csv(f_10m, index=False)
    shutil.copy2(f_10m, os.path.join(os.path.expanduser('~'), 'Desktop', 'Full_444_10Min_FullDay_Net.csv'))

shutil.copy2(f_hr, os.path.join(os.path.expanduser('~'), 'Desktop', 'Full_444_2Yr_Hourly_Net.csv'))
print("\n[SAVED TO D:\\TradingAgent\\ & DESKTOP]\n  * Full_444_2Yr_Hourly_Net.csv\n  * Full_444_10Min_FullDay_Net.csv")
