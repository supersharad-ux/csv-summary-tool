import os
import glob
import shutil
import yfinance as yf
import pandas as pd
import numpy as np

yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
COST = 0.34  # Real Indian CNC friction: 0.20% STT + 0.04% statutory + 0.10% slippage

print("1/3 Downloading 2021-2026 Daily Index Series (Nifty 50, Midcap 150, Smallcap 250)...")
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
print(f"    Total Gated Days (2021-2026): {int(ix['gate'].sum())} days")

files = sorted(glob.glob(r'D:\Datas\NSE_5Min\*.parquet'))
print(f"2/3 Processing {len(files)} local 5-Year 1-Minute Parquet files (2021-10-27 to 2026-09-30)...")

TICKS = ['09:08 (PreOpen)', '09:15', '09:20', '09:25', '09:30', '09:35', '09:40', '09:45', '09:50', '09:55', '10:00', '10:05', '10:10', '10:15']
rows = []

for fp in files:
    sym = os.path.splitext(os.path.basename(fp))[0]
    df = pd.read_parquet(fp)
    df['ts'] = pd.to_datetime(df['timestamp'])
    df['dt'] = df['ts'].dt.normalize()
    df['hm'] = df['ts'].dt.strftime('%H:%M')

    # Build daily OHLCV directly from exact 1-minute bars (3:20 PM entry price + daily close/volume)
    d_grp = df.groupby('dt')
    daily = pd.DataFrame({
        'Close': d_grp['close'].last(),
        'Volume': d_grp['volume'].sum()
    })
    # Exact 15:20 PM entry price on each day
    p1520 = df[df['hm'] <= '15:20'].groupby('dt')['close'].last()
    daily['Entry_1520'] = p1520.fillna(daily['Close'])

    daily = daily.join(ix[['gate']], how='inner')
    if len(daily) < 20:
        continue
    daily['pct'] = daily['Close'].pct_change() * 100
    daily['vx']  = daily['Volume'] / daily['Volume'].rolling(10).mean().shift(1)
    daily['to']  = (daily['Close'] * daily['Volume']) / 1e7

    cond = (
        (daily['pct'].shift(4) < 0) &
        (daily['pct'].shift(3) > 0) & (daily['pct'].shift(2) > 0) & (daily['pct'].shift(1) > 0) & (daily['pct'] > 0) &
        (daily['vx'] >= 1.2) & (daily['to'] >= 15.0) & daily['gate']
    )
    idxs = np.flatnonzero(cond)
    if len(idxs) == 0:
        continue

    day_map = {dt_k: grp_df for dt_k, grp_df in df.groupby('dt')}
    for i in idxs:
        if i + 1 >= len(daily):
            continue
        ec = float(daily['Entry_1520'].iat[i])
        ndt = daily.index[i + 1]
        mb = day_map.get(ndt)
        if mb is None or len(mb) < 20:
            continue

        grp = 'A' if float(daily['pct'].iat[i]) > float(daily['pct'].iat[i - 1]) else 'B'
        rec = {'Date': str(ndt.date()), 'Symbol': sym, 'Group': grp}

        # 09:08 Pre-open equilibrium price
        pre = mb[mb['hm'] <= '09:14']
        op_px = float(pre['close'].iat[-1]) if len(pre) else float(mb['open'].iat[0])
        rec['max_09:08 (PreOpen)'] = (op_px / ec - 1) * 100
        rec['cls_09:08 (PreOpen)'] = (op_px / ec - 1) * 100

        for ts in TICKS[1:]:
            sub = mb[(mb['hm'] >= '09:08') & (mb['hm'] <= ts)]
            if len(sub) == 0:
                rec[f'max_{ts}'] = np.nan
                rec[f'cls_{ts}'] = np.nan
            else:
                rec[f'max_{ts}'] = (float(sub['high'].max()) / ec - 1) * 100
                rec[f'cls_{ts}'] = (float(sub['close'].iat[-1]) / ec - 1) * 100
        rows.append(rec)

R = pd.DataFrame(rows).dropna()
print(f"\n=== 3/3: 5-YEAR (2021-2026) 5-MINUTE REGRESSION & CREDIT-DEBIT MATRIX (N={len(R)} GATED TRADES) ===")

excel_sheets = {}
for lbl, sub in [('ALL_GATED_AB', R), ('GROUP_A_D4_GT_D3', R[R['Group'] == 'A']), ('GROUP_B_D4_LE_D3', R[R['Group'] == 'B'])]:
    if len(sub) == 0:
        continue
    print(f"\n--- {lbl} (N={len(sub)} Trades | Exact 15:20 PM Entry | Net of 0.34% CNC Cost) ---")
    print(f"{'Exit Clock':<16} | {'+1.50% Hit (Net)':<18} | {'+1.75% Hit (Net)':<18} | {'+2.00% Hit (Net)':<18} | {'+2.50% Hit (Net)':<18}")
    print('-' * 96)
    s_rows = []
    for ts in TICKS:
        row_d = {'Exit_Clock': ts, 'Trades': len(sub)}
        cols = []
        for tgt in [1.50, 1.75, 2.00, 2.50]:
            hp = (sub[f'max_{ts}'] >= tgt).mean() * 100
            net = (np.where(sub[f'max_{ts}'] >= tgt, tgt, sub[f'cls_{ts}']) - COST).mean()
            cols.append(f"{hp:5.1f}% ({net:+.2f}%)")
            row_d[f'Hit_{tgt:.2f}%'] = round(hp, 1)
            row_d[f'Net_{tgt:.2f}%'] = round(net, 2)
        s_rows.append(row_d)
        print(f"{ts:<16} | " + " | ".join(f"{c:<18}" for c in cols))
    excel_sheets[lbl] = pd.DataFrame(s_rows)

t_idx = np.arange(len(TICKS))
nets_175 = [(np.where(R[f'max_{ts}'] >= 1.75, 1.75, R[f'cls_{ts}']) - COST).mean() for ts in TICKS]
slope, _ = np.polyfit(t_idx, nets_175, 1)
best_i = int(np.argmax(nets_175))
print(f"\n=== OLS REGRESSION VERDICT (+1.75% TARGET | 2021-2026) ===")
print(f"  * Regression Slope per 5-Min Step : {slope:+.4f}% per 5 mins ({slope*12:+.3f}% per hour)")
print(f"  * Peak Credit-Debit Clock Mark    : {TICKS[best_i]} -> Net Return = {nets_175[best_i]:+.2f}% per trade")

out_xlsx = r'D:\TradingAgent\Regression_5Yr_5Min_SweetSpot.xlsx'
with pd.ExcelWriter(out_xlsx) as w:
    for sh, df_sh in excel_sheets.items():
        df_sh.to_excel(w, sheet_name=sh, index=False)
shutil.copy2(out_xlsx, os.path.join(os.path.expanduser('~'), 'Desktop', 'Regression_5Yr_5Min_SweetSpot.xlsx'))
os.startfile(out_xlsx)
