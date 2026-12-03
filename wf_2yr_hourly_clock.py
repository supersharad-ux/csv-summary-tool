import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')

STOCKS = [
    'LUPIN.NS','AUROPHARMA.NS','FEDERALBNK.NS','ASHOKLEY.NS','BHARATFORG.NS','CUMMINSIND.NS',
    'INDHOTEL.NS','MPHASIS.NS','MUTHOOTFIN.NS','COFORGE.NS','PRESTIGE.NS','OBEROIRLTY.NS',
    'PHOENIXLTD.NS','FORTIS.NS','ASTRAL.NS','SUPREMEIND.NS','VOLTAS.NS','BLUESTARCO.NS',
    'BEL.NS','TRENT.NS','PERSISTENT.NS','EXIDEIND.NS','CYIENT.NS','KPIL.NS','KEC.NS',
    'NCC.NS','NBCC.NS','IRCON.NS','DEEPAKNTR.NS','NAVINFLUOR.NS','AARTIIND.NS',
    'TATACHEM.NS','BATAINDIA.NS','ESCORTS.NS','LICHSGFIN.NS','CANBK.NS','BANKBARODA.NS',
    'PNB.NS','UNIONBANK.NS','INDIANB.NS','CONCOR.NS','PETRONET.NS','IGL.NS','MGL.NS','GSPL.NS'
]

raw_d = yf.download(STOCKS + ['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], period='730d', interval='1d', group_by='ticker', progress=False, auto_adjust=True)
raw_h = yf.download(STOCKS, period='730d', interval='1h', group_by='ticker', progress=False, auto_adjust=True)

def load_idx(tk):
    d = raw_d[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s':'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s':'m'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s':'s'}), how='left')
idx['sync'] = idx['n'] & idx['m'].fillna(idx['n']) & idx['s'].fillna(idx['m'].fillna(idx['n']))

SLABS = [('By 10:15 AM (Hr 1)', '10:15'), ('By 11:15 AM (Hr 2)', '11:15'), ('By 13:15 PM (Mid)', '13:15'), ('By 15:20 PM (Close)', '15:30')]
rows = []

for tk in STOCKS:
    d = raw_d[tk].dropna().copy()
    h = raw_h[tk].dropna().copy()
    if len(d) < 30 or h.empty:
        continue
    d.index = d.index.tz_localize(None)
    h.index = h.index.tz_convert('Asia/Kolkata')
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)

    cond = (
        (d['pct'].shift(4) < 0) &
        (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) &
        (d['pct'] > d['pct'].shift(1)) &
        (d['vx'] >= 1.2) & d['sync']
    )
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d):
            continue
        ec = float(d['Close'].iloc[i])
        ndt = d.index[i+1].date()
        hb = h[h.index.date == ndt]
        if len(hb) < 4:
            continue
        rec = {}
        for lbl, cutoff in SLABS:
            sub = hb.between_time('09:15', cutoff)
            rec[f'max_{lbl}'] = (float(sub['High'].max()) / ec - 1) * 100 if len(sub) else np.nan
            rec[f'cls_{lbl}'] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
        rows.append(rec)

R = pd.DataFrame(rows)
print(f"\n=== 2-YEAR (730-DAY) TIME-BIFURCATED STRICT G4 VALIDATION (N={len(R)} TRADES) ===")
print(f"{'Target':<8} | {'By 10:15 AM (Hr 1)':<21} | {'By 11:15 AM (Hr 2)':<21} | {'By 13:15 PM (Mid)':<21} | {'By 15:20 PM (Close)':<21}")
print('-' * 102)
for t in [1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50]:
    vals = []
    for lbl, _ in SLABS:
        hp = (R[f'max_{lbl}'] >= t).mean() * 100
        ar = np.where(R[f'max_{lbl}'] >= t, t, R[f'cls_{lbl}']).mean()
        vals.append(f"{hp:5.1f}% ({ar:+.2f}%)")
    row_str = " | ".join(f"{v:<21}" for v in vals)
    print(f"+{t:<6.2f}% | {row_str}")
