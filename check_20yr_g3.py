import glob
import os
import pandas as pd

print("=== CHECKING AVAILABLE 20-YR DATA FOLDERS ON D: ===")
for root_dir in [r"D:\Datas", r"D:\TradingAgent"]:
    if os.path.exists(root_dir):
        subs = [d for d in os.listdir(root_dir) if os.path.isdir(os.path.join(root_dir, d))]
        csvs = [f for f in os.listdir(root_dir) if f.endswith((".csv", ".parquet", ".xlsx"))]
        print(root_dir, "-> Subdirs:", subs, "| Files:", csvs[:12])

def add_g3_sums(df_close):
    p = df_close.pct_change() * 100
    s25 = p.rolling(2).sum() + 0.5 * p.shift(2)
    s3 = p.rolling(3).sum()
    s5 = p.rolling(5).sum()
    s10 = p.rolling(10).sum()
    s15 = p.rolling(15).sum()
    s20 = p.rolling(20).sum()

    near_pos = (s25 > 0) & (s3 > 0) & (s5 > 0) & (s10 > 0)
    long_red = (s15 <= 0) | (s20 <= 0)

    st = list(range(len(p)))
    st.__setitem__(0, 0)
    pv = p.tolist()
    for i in range(1, len(pv)):
        st[i] = ((st[i - 1] + 1) if pv[i - 1] > 0 else 1) if pv[i] > 0 else 0

    return pd.Series(st, index=df_close.index), (near_pos & long_red)

def load_idx(sym_candidates):
    for sym in sym_candidates:
        fp = rf"D:\Datas\NSE_5Min\{sym}.parquet"
        if os.path.exists(fp):
            df = pd.read_parquet(fp)
            df["ts"] = pd.to_datetime(df["timestamp"])
            df["dt"] = df["ts"].dt.normalize()
            d = df.groupby("dt")["close"].last().to_frame("c")
            d["st"], d["cond"] = add_g3_sums(d["c"])
            return d[["st", "cond"]]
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

idx["gate_g3_div"] = st_ok & idx[[c for c in idx.columns if c.endswith("cond")]].all(axis=1)

rows = []
for fp in sorted(glob.glob(r"D:\Datas\NSE_5Min\*.parquet")):
    df = pd.read_parquet(fp)
    df["ts"] = pd.to_datetime(df["timestamp"])
    df["dt"] = df["ts"].dt.normalize()
    df["hm"] = df["ts"].dt.strftime("%H:%M")

    d_grp = df.groupby("dt")
    daily = pd.DataFrame({"Close": d_grp["close"].last(), "Volume": d_grp["volume"].sum()})
    if len(daily) < 25:
        continue

    daily["Entry_1520"] = df[df["hm"] <= "15:20"].groupby("dt")["close"].last().reindex(daily.index).fillna(daily["Close"])
    daily["vx"] = daily["Volume"] / daily["Volume"].rolling(10).mean().shift(1)
    daily["to"] = (daily["Close"] * daily["Volume"]) / 1e7
    daily["stk_st"], daily["stk_cond"] = add_g3_sums(daily["Close"])
    daily = daily.join(idx[["gate_g3_div"]], how="inner")

    dmap = {k: v for k, v in df.groupby("dt")}
    for i in range(20, len(daily) - 1):
        if daily["stk_st"].iat[i] != 3:
            continue
        if daily["vx"].iat[i] < 1.2 or daily["to"].iat[i] < 15.0:
            continue
        if not (bool(daily["gate_g3_div"].iat[i]) and bool(daily["stk_cond"].iat[i])):
            continue

        ec = float(daily["Entry_1520"].iat[i])
        ndt = daily.index[i + 1]
        mb = dmap.get(ndt)
        if mb is None or len(mb) < 10:
            continue

        pre = mb[mb["hm"] <= "09:14"]
        op = float(pre["close"].iloc[-1]) if len(pre) else float(mb["open"].head(1).squeeze())
        op_r = (op / ec - 1) * 100

        sub = mb[(mb["hm"] >= "09:15") & (mb["hm"] <= "09:25")]
        c25 = (float(sub["close"].iloc[-1]) / ec - 1) * 100 if len(sub) else op_r
        hi25 = (float(sub["high"].max()) / ec - 1) * 100 if len(sub) else op_r
        lo25 = (float(sub["low"].min()) / ec - 1) * 100 if len(sub) else op_r

        if op_r <= -2.25:
            ret_flat = op_r
        elif lo25 <= -2.50:
            ret_flat = -2.50
        else:
            ret_flat = 2.50 if hi25 >= 2.50 else c25

        rows.append({"RedOpen": int(op_r < 0), "AvgOpen": op_r, "Net0925": ret_flat - 0.25})

res = pd.DataFrame(rows)
print("\n=== G3 STOCK + 3-2-2 INDEX + S2.5..S10 POS BUT S15/S20 RED (09:25 AM EXIT) ===")
if len(res) == 0:
    print("0 trades matched.")
else:
    print(f"Trades: {len(res)} | RedOpens: {res['RedOpen'].mean()*100:.1f}% | AvgOpen: {res['AvgOpen'].mean():+.3f}% | Net@09:25 (+2.50% GTT): {res['Net0925'].mean():+.3f}%")
	