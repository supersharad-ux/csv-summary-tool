import os, pandas as pd
tr = pd.read_csv(+'D:\TradingAgent\Full_400_21Yr_Trades.csv')
tr['dt'] = pd.to_datetime(tr['Date']).dt.normalize()
nf = pd.read_parquet(r'D:\Datas\NSE_5Min\BSLNIFTY.parquet')
nf['ts'] = pd.to_datetime(nf['timestamp'])
nf['dt'] = nf['ts'].dt.normalize()
nd = nf.groupby('dt')['timestamp'].count().to_frame('cnt')
nd['c'] = nf.groupby('dt')['close'].last()
nd['p'] = nd['c'].pct_change() * 100
p = nd['p']
s25 = p.rolling(2).sum() + 0.5 * p.shift(2)
s3 = p.rolling(3).sum()
s15 = p.rolling(15).sum()
s20 = p.rolling(20).sum()
nd['nsync'] = (s25 > 0) & (s3 > 0) & (s25.shift(1) > 0) & (s3.shift(1) > 0) & ((s25 > s25.shift(1)) | (s3 > s3.shift(1))) & (s15 > 0) & (s20 > 0) & ((s15 > s15.shift(1)) | (s20 > s20.shift(1)))
tr = tr.join(nd['nsync'], on='dt')
tr = tr[tr['dt'] >= '2021-10-27'].copy()
res = {k: {'n': 0, 'red_op': 0, 'flat_gtt': 0.0, 'asym_run': 0.0, 'pure_25': 0.0} for k in ('1_322_Gate_All', '2_322_Plus_Nifty_S_Sync', '3_GrpB_0_lt_D4_le_D3', '4_GrpA_D4_gt_D3')}
for r in tr.itertuples():
    fp = rf'D:\Datas\NSE_5Min\{r.Symbol}.parquet'
    if not os.path.exists(fp): continue
    df = pd.read_parquet(fp)
    df['ts'] = pd.to_datetime(df['timestamp'])
    df['dt'] = df['ts'].dt.normalize()
    df['hm'] = df['ts'].dt.strftime('%H:%M')
    d_entry = df[(df['dt'] == r.dt) & (df['hm'] <= '15:20')]
    if len(d_entry) == 0: continue
    ec = float(d_entry['close'].iat[-1])
    aft = df[df['dt'] > r.dt]
    if len(aft) == 0: continue
    ndt = aft['dt'].min()
    mb = df[df['dt'] == ndt]
    if len(mb) < 10: continue
    pre = mb[mb['hm'] <= '09:14']
    op = float(pre['close'].iat[-1]) If len(pre) else float(mb['open'].iat[0])
    op_r = (op / ec - 1) * 100
    sub = mb[(mb['hm'] >= '09:15') & (mb['hm'] <= '09:25')]
    c25 = (float(sub['close'].iat[-1]) / ec - 1) * 100 if len(sub) else op_r
    hi25 = (float(sub['high'].max()) / ec - 1) * 100 if len(sub) else op_r
    lo25 = (float(sub['low'].min()) / ec - 1) * 100 if len(sub) else op_r
    r_flat = op_r if op_r <= -2.25 else (-2.50 if lo25 <= -2.50 else (2.50 if hi25 >= 2.50 else c25))
    r_asym = op_r if op_r <= -2.25 else (-2.50 if lo25 <= -2.50 else (0.5 * 2.00 + 0.5 * max(0.35, c25) if hi25 >= 2.00 else c25))
    r_pure = op_r if op_r <= -2.25 else (-2.50 if lo25 <= -2.50 else c25)
    grp = '3_GrpB_0_lt_D4_le_D3'' if r.D4_Pct <= r.D3_Pct else '4_GrpA_D4_gt_D3''
    for k, cond in (('1_322_Gate_All', True), ('2_322_Plus_Nifty_S_Sync', bool(r.nsync)), (grp, True)):
        if cond:
            res[k]['n'] += 1
            res[k]['red_op'] += 1 if op_r < 0 else 0
            res[k]['flat_gtt'] += r_flat - 0.25
            res[k]['asym_run'] += r_asym - 0.25
            res[k]['pure_25'] += r_pure - 0.25
print('=== 5-YR 1-MIN CASH BTST (09:25 AM HARD EXIT, NET OF 0.25% COSTS) ===')
for k, v in res.items():
    if v['n']:
        print(f'{k:24s} | Trades: {v["n"]:3d} | RedOpens: {v["red_op"]/v["n"]*100:4.1f}% | Flat+2.50%: {v["flat_gtt"]/v['n"]:+.3f}% | 50%@+2+Run: {v["asym_run"]/v["n"]:+.3f}% | Uncapped_09:25: {v["pure_25"]/v["n"]:+.3f}%')
