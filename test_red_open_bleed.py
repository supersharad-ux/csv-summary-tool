import glob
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

reds = []
for fp in sorted(glob.glob(r'D:\Datas\NSE_5Min\*.parquet')):
    df = pd.read_parquet(fp)
    df['ts'] = pd.to_datetime(df['timestamp'])
    df['dt'] = df['ts'].dt.normalize()
    df['hm'] = df['ts'].dt.strftime('%H:%M')
    d_grp = df.groupby('dt')
    daily = pd.DataFrame({'Close': d_grp['close'].last(), 'Volume': d_grp['volume'].sum()})
    daily['ec'] = df[df['hm'] <= '15:20'].groupby('dt')['close'].last().fillna(daily['Close'])
    daily = daily.join(ix[['gate']], how='inner')
    if len(daily) < 20:
        continue
    daily['pct'] = daily['Close'].pct_change() * 100
    daily['vx']  = daily['Volume'] / daily['Volume'].rolling(10).mean().shift(1)
    daily['to']  = (daily['Close'] * daily['Volume']) / 1e7
    cond = (daily['pct'].shift(4) < 0) & (daily['pct'].shift(3) > 0) & (daily['pct'].shift(2) > 0) & (daily['pct'].shift(1) > 0) & (daily['pct'] > 0) & (daily['vx'] >= 1.2) & (daily['to'] >= 15.0) & daily['gate']
    idxs = np.flatnonzero(cond)
    if len(idxs) == 0:
        continue
    day_map = {k: v for k, v in df.groupby('dt')}
    for i in idxs:
        if i + 1 >= len(daily):
            continue
        ec = float(daily['ec'].iat[i])
        mb = day_map.get(daily.index[i + 1])
        if mb is None or len(mb) < 20:
            continue
        r_open = (float(next(iter(mb['open']))) / ec - 1) * 100
        if r_open < 0:
            rec = {'09:15_Open': r_open}
            for t in ['09:15', '09:20', '09:25', '10:15', '15:20']:
                sub = mb[mb['hm'] <= t]
                rec[t] = (float(sub['close'].iat[-1]) / ec - 1) * 100
            sub_1015 = mb[mb['hm'] <= '10:15']
            min_1015 = (float(sub_1015['low'].min()) / ec - 1) * 100
            rec['Worst_Low_By_1015'] = min_1015
            rec['10:15_With_-2.50%_SL'] = min(r_open, -2.50) if min_1015 <= -2.50 else rec['10:15']
            reds.append(rec)

R = pd.DataFrame(reds)
print(f"\n=== RED-OPENING TRADES (OPEN < ENTRY | N={len(R)} OF 69 TRADES | GROSS % BEFORE 0.34% COST) ===")
if len(R) > 0:
    print(R.mean().round(2).to_string())
    print(f"\nWorst Single Trade Loss at 10:15 AM Without SL : {R['10:15'].min():.2f}%")
    print(f"Worst Single Trade Loss at 10:15 AM With -2.5% SL: {R['10:15_With_-2.50%_SL'].min():.2f}%")
else:
    print("0 trades opened below prior 15:20 PM entry price.")
