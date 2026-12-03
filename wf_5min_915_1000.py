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
    ('INDIAMART.NS','S250'), ('DEEPAKNTR.NS','S250'), ('NAVINFLUOR.NS','S250'), ('AARTIIND.NS','S250'),
    ('TATACHEM.NS','S250'), ('BATAINDIA.NS','S250'), ('ESCORTS.NS','M150'), ('LICHSGFIN.NS','M150'),
    ('CANBK.NS','M150'), ('BANKBARODA.NS','M150'), ('PNB.NS','M150'), ('UNIONBANK.NS','M150'),
    ('CONCOR.NS','M150'), ('PETRONET.NS','M150'), ('IGL.NS','S250'), ('MGL.NS','S250')
]

syms = [tk for tk, _ in UNIVERSE]
raw_idx = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], period='6mo', interval='1d', group_by='ticker', progress=False, auto_adjust=True)
raw_d   = yf.download(syms, period='59d', interval='1d', group_by='ticker', progress=False, auto_adjust=True)
raw_m   = yf.download(syms, period='59d', interval='5m', group_by='ticker', progress=False, auto_adjust=True)

def load_idx(tk):
    d = raw_idx[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    sums = [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()]
    # Minimum 2 of the 6 sums (2.5, 3, 5, 10, 15, 20) > 0 AND rising above prior day's value / prior integer floor
    ris = sum(((s > 0) & (s > s.shift(1)) & (np.floor(s) >= np.floor(s.shift(1)))).astype(int) for s in sums)
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s':'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s':'m'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s':'s'}), how='left')
idx['sync'] = idx['n'] & idx['m'].fillna(idx['n']) & idx['s'].fillna(idx['m'].fillna(idx['n']))

TICKS = ['09:20', '09:25', '09:30', '09:35', '09:40', '09:45', '09:50', '09:55', '10:00', '15:20']
rows = []

for tk, uni in UNIVERSE:
    d = raw_d[tk].dropna().copy()
    m = raw_m[tk].dropna().copy()
    if len(d) < 15 or m.empty:
        continue
    d.index = d.index.tz_localize(None)
    m.index = m.index.tz_convert('Asia/Kolkata')
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    min_vx = 1.4 if uni == 'S250' else 1.2

    # Strict G4 + VolX + 3-Index Sync (G3+ & >=2/6 Rising Sums over prior integer)
    cond = (
        (d['pct'].shift(4) < 0) &
        (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) &
        (d['pct'] > d['pct'].shift(1)) &
        (d['vx'] >= min_vx) & d['sync']
    )
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d):
            continue
        ec = float(d['Close'].iloc[i])
        ndt = d.index[i+1].date()
        bars = m[m.index.date == ndt]
        if len(bars) < 10:
            continue
        rec = {}
        for t_str in TICKS:
            hh, mm = map(int, t_str.split(':'))
            end_m = mm - 1 if mm > 0 else 59
            end_h = hh if mm > 0 else hh - 1
            sub = bars.between_time('09:15', f'{end_h:02d}:{end_m:02d}')
            rec[f'max_{t_str}'] = (float(sub['High'].max()) / ec - 1) * 100 if len(sub) else np.nan
            rec[f'cls_{t_str}'] = (float(sub['Close'].iloc[-1]) / ec - 1) * 100 if len(sub) else np.nan
        rows.append(rec)

R = pd.DataFrame(rows)
print(f"\n=== 5-MIN GRANULARITY (09:20-10:00 AM + 15:20 PM | 3-INDEX >=2/6 RISING SUMS + STRICT G4 + VOLX | N={len(R)}) ===")
if len(R) == 0:
    print("0 setups occurred inside the last 59 calendar days where all 3 indices simultaneously met G3+ & >=2/6 rising sums.")
else:
    hdr = "Target  | " + " | ".join(f"{t:>11}" for t in TICKS)
    print(hdr)
    print('-' * len(hdr))
    for tgt in [1.00, 1.25, 1.50, 1.75, 2.00, 2.25, 2.50]:
        cells = []
        for t_str in TICKS:
            hp = (R[f'max_{t_str}'] >= tgt).mean() * 100
            ar = np.where(R[f'max_{t_str}'] >= tgt, tgt, R['cls_15:20']).mean()
            cells.append(f"{hp:4.0f}%({ar:+.2f})")
        print(f"+{tgt:<6.2f}% | " + " | ".join(f"{c:>11}" for c in cells))
