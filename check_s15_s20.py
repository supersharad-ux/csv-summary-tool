import glob
import os
import pandas as pd

def add_col_gq(df_close):
    p = df_close.pct_change() * 100
    s25 = p.rolling(2).sum() + 0.5 * p.shift(2)
    s3 = p.rolling(3).sum()
    s5 = p.rolling(5).sum()
    s10 = p.rolling(10).sum()
    s15 = p.rolling(15).sum()
    s20 = p.rolling(20).sum()

    col_gq = (s25 + s3 + s5 + s10 + s15 + s20) / 6.0
    gq_rising = (col_gq > 0) & (col_gq.shift(1) > 0) & (col_gq > col_gq.shift(1))
    s15_20_pos = (s15 > 0) & (s20 > 0)

    st = list(range(len(p)))
    st.__setitem__(0, 0)
    pv = p.tolist()
    for i in range(1, len(pv)):
        st[i] = ((st[i - 1] + 1) if pv[i - 1] > 0 else 1) if pv[i] > 0 else 0

    return pd.Series(st, index=df_close.index), gq_rising, (gq_rising & s15_20_pos)

def load_idx(sym_candidates):
    for sym in sym_candidates:
        fp = rf"D:\Datas\NSE_5Min\{sym}.parquet"
        if os.path.exists(fp):
            df = pd.read_parquet(fp)
            df["ts"] = pd.to_datetime(df["timestamp"])
            df["dt"] = df["ts"].dt.normalize()
            d = df.groupby("dt")["close"].last().to_frame("c")
            d["st"], d["gq"], d["gq_s1520"] = add_col_gq(d["c"])
            return d[["st", "gq", "gq_s1520"]]
    return None

nf = load_idx(["BSLNIFTY", "NIFTYBEES", "SETFNIF50"])
mid = load_idx(["MID150BEES", "MOTILALMID", "HDFCMID150"])
sml = load_idx(["HDFCSML250", "SML250BEES", "ABSML250"])

idx = nf.add_prefix("n_")
if mid is not None:
    idx = idx.join(mid.add_prefix("m_"), how="inner")
if sml is not None:
    idx = idx.join(sml.add_prefix("s_"), how="inner")

st_ok = idx["n_st"] >= 3
if "m_st" in idx.columns:
    st_ok = st_ok & (idx["m_st"] >= 2)
if "s_st" in idx.columns:
    st_ok = st_ok & (idx["s_st"] >= 2)

idx["gate_gq"] = st_ok & idx[[c for c in idx.columns if c.endswith("_gq")]].all(axis=1)
idx["gate_gq_s1520"] = st_ok & idx[[c for c in idx.columns if c.endswith("_gq_s1520")]].all(axis=1)

rows = []
for fp in sorted(glob.glob(r"D:\Datas\NSE_5Min\*.parquet")):
    df = pd.read_parquet(fp)
    df["ts"] = pd.to_datetime(df["timestamp"])
    df["dt"] = df["ts"].dt.normalize()
    df["hm"] = df["ts"].dt.strftime("%H:%M")

    df_5m = df.set_index("ts").resample("5min", label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    ).dropna(subset=["close"]).reset_index()
    df_5m["dt"] = df_5m["ts"].dt.normalize()
    df_5m["hm"] = df_5m["ts"].dt.strftime("%H:%M")

    d_grp = df_5m.groupby("dt")
    daily = pd.DataFrame({"Close": d_grp["close"].last(), "Volume": d_grp["volume"].sum()})
    if len(daily) < 25:
        continue

    daily["Entry_1520"] = df_5m[df_5m["hm"] <= "15:20"].groupby("dt")["close"].last().reindex(daily.index).fillna(daily["Close"])
    daily["vx"] = daily["Volume"] / daily["Volume"].rolling(10).mean().shift(1)
    daily["to"] = (daily["Close"] * daily["Volume"]) / 1e7
    daily["stk_st"], daily["stk_gq"], daily["stk_gq_s1520"] = add_col_gq(daily["Close"])
    daily = daily.join(idx[["gate_gq", "gate_gq_s1520"]], how="inner")

    dmap = {k: v for k, v in df_5m.groupby("dt")}
    for i in range(20, len(daily) - 1):
        if daily["stk_st"].iat[i] < 4 or daily["vx"].iat[i] < 1.2 or daily["to"].iat[i] < 15.0:
            continue

        c1 = bool(daily["gate_gq"].iat[i]) and bool(daily["stk_gq"].iat[i])
        c2 = bool(daily["gate_gq_s1520"].iat[i]) and bool(daily["stk_gq_s1520"].iat[i])
        if not (c1 or c2):
            continue

        ec = float(daily["Entry_1520"].iat[i])
        ndt = daily.index[i + 1]
        mb = dmap.get(ndt)
        if mb is None or len(mb) < 3:
            continue

        pre = mb[mb["hm"] <= "09:10"]
        op = float(pre["close"].iloc[-1]) if len(pre) else float(mb["open"].head(1).squeeze())
        op_r = (op / ec - 1) * 100

        sub = mb[(mb["hm"] >= "09:15") & (mb["hm"] <= "09:20")]
        c25 = (float(sub["close"].iloc[-1]) / ec - 1) * 100 if len(sub) else op_r
        hi25 = (float(sub["high"].max()) / ec - 1) * 100 if len(sub) else op_r
        lo25 = (float(sub["low"].min()) / ec - 1) * 100 if len(sub) else op_r

        if op_r <= -2.25:
            ret_250 = op_r
            ret_210 = op_r
        elif lo25 <= -2.50:
            ret_250 = -2.50
            ret_210 = -2.50
        else:
            ret_250 = 2.50 if hi25 >= 2.50 else c25
            ret_210 = 2.10 if hi25 >= 2.10 else c25

        net_250 = ret_250 - 0.25
        net_210 = ret_210 - 0.25

        if c1:
            rows.append({"Rule": "1_322_+_G4+_+_Col_GQ_Avg_Rising", "RedOpen": int(op_r < 0), "Win250": int(net_250 > 0), "Win210": int(net_210 > 0), "Net250": net_250, "Net210": net_210})
        if c2:
            rows.append({"Rule": "2_322_+_G4+_+_Col_GQ_Rising_+_S15_S20_Pos", "RedOpen": int(op_r < 0), "Win250": int(net_250 > 0), "Win210": int(net_210 > 0), "Net250": net_250, "Net210": net_210})

res = pd.DataFrame(rows)
print("=== 5-MIN CASH BTST REGRESSION (2021-2026 T+1 ERA | 15:20 PM -> 09:25 AM | NET OF 0.25% COSTS) ===")
for rule, g in res.groupby("Rule"):
    print(f"{rule:42s} | Trades: {len(g):3d} | RedOpens: {g['RedOpen'].mean()*100:4.1f}% | +2.50% GTT -> Wins: {g['Win250'].sum():3d} ({g['Win250'].mean()*100:4.1f}%), AvgNet: {g['Net250'].mean():+.3f}% | +2.10% GTT -> Wins: {g['Win210'].sum():3d} ({g['Win210'].mean()*100:4.1f}%), AvgNet: {g['Net210'].mean():+.3f}%")
