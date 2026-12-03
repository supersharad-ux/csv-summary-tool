import pandas as pd
import yfinance as yf

POOL = [
    "SUZLON.NS", "MAXHEALTH.NS", "PERSISTENT.NS", "CUMMINSIND.NS", "DIXON.NS",
    "INDHOTEL.NS", "FEDERALBNK.NS", "POLYCAB.NS", "COFORGE.NS", "MPHASIS.NS",
    "AUBANK.NS", "MUTHOOTFIN.NS", "AUROPHARMA.NS", "ASHOKLEY.NS", "PIIND.NS",
    "LUPIN.NS", "HDFCAMC.NS", "GODREJPROP.NS", "OBEROIRLTY.NS", "PRESTIGE.NS",
    "PHOENIXLTD.NS", "BHARATFORG.NS", "VOLTAS.NS", "ASTRAL.NS", "SUPREMEIND.NS",
    "IDFCFIRSTB.NS", "BANDHANBNK.NS", "BSE.NS", "CDSL.NS", "MCX.NS",
    "ANGELONE.NS", "KPITTECH.NS", "TATATECH.NS", "TATAELXSI.NS", "LTTS.NS",
    "OFSS.NS", "BIOCON.NS", "ALKEM.NS", "TORNTPHARM.NS", "ABCAPITAL.NS",
    "LTF.NS", "M&MFIN.NS", "POONAWALLA.NS", "SUNDARMFIN.NS", "BALKRISIND.NS",
    "APOLLOTYRE.NS", "ESCORTS.NS", "EXIDEIND.NS", "ARE&M.NS", "KEI.NS",
    "KAYNES.NS", "AMBER.NS", "DATAPATTNS.NS", "MAZDOCK.NS", "COCHINSHIP.NS",
    "GRSE.NS", "RVNL.NS", "IRCON.NS", "NBCC.NS", "HUDCO.NS",
    "NATCOPHARM.NS", "LAURUSLABS.NS", "GRANULES.NS", "GLENMARK.NS",
    "CENTRALBK.NS", "INDIANB.NS", "MAHABANK.NS", "UCOBANK.NS", "KARURVYSYA.NS",
    "CUB.NS", "RBLBANK.NS", "MANAPPURAM.NS", "IIFL.NS", "NUVAMA.NS",
    "CAMS.NS", "KFINTECH.NS", "IEX.NS", "SONACOMS.NS", "UNOMINDA.NS",
    "IREDA.NS", "PNB.NS", "SAILIFE.NS", "KALYANKJIL.NS", "GLAND.NS"
]

START_DATE = "2015-01-01"
TOTAL_CAPITAL = 100000
MAX_PER_STOCK = 35000
TOP_N_STOCKS = 4
ROUND_TRIP_COST_PCT = 0.15

print("Downloading 11.8-year Nifty 50 + 84 Midcap/Smallcap history (2015 - Nov 2026)...")
nifty = yf.download("^NSEI", start=START_DATE, progress=False)
if isinstance(nifty.columns, pd.MultiIndex):
    nifty.columns = nifty.columns.get_level_values(0)

raw = yf.download(POOL, start=START_DATE, progress=False)
closes = raw["Close"]
opens = raw["Open"]
vols = raw["Volume"]

n_ret = nifty["Close"].pct_change() * 100
n_green = (n_ret > 0).astype(int)
n_streak = n_green.groupby((n_green != n_green.shift()).cumsum()).cumsum()

s_ret = closes.pct_change() * 100
s_green = (s_ret > 0).astype(int)
s_streak = pd.DataFrame(index=closes.index, columns=closes.columns, dtype=int)
for col in closes.columns:
    g = s_green[col]
    s_streak[col] = g.groupby((g != g.shift()).cumsum()).cumsum()

vol_avg5 = vols.shift(1).rolling(5).mean()
turnover = vol_avg5 * closes
next_open_ret = ((opens.shift(-1) - closes) / closes) * 100

instances = []
dates = nifty.index.intersection(closes.index)

for i in range(5, len(dates) - 1):
    dt = dates[i]
    if n_streak.loc[dt] < 3:
        continue

    qual = []
    for sym in closes.columns:
        if pd.isna(s_ret.loc[dt, sym]) or pd.isna(next_open_ret.loc[dt, sym]):
            continue
        if (
            s_streak.loc[dt, sym] >= 4
            and s_ret.loc[dt, sym] > s_ret.iloc[i - 1][sym] > 0
            and vols.loc[dt, sym] > 1.2 * vol_avg5.loc[dt, sym]
            and turnover.loc[dt, sym] >= 150000000
        ):
            qual.append((sym.replace(".NS", ""), s_ret.loc[dt, sym], next_open_ret.loc[dt, sym]))

    if not qual:
        continue

    qual.sort(key=lambda x: x, reverse=True)
    top4 = qual[:TOP_N_STOCKS]
    deployed = min(TOTAL_CAPITAL, len(top4) * MAX_PER_STOCK)
    gross_pct = sum(x[2] for x in top4) / len(top4)
    net_pct = gross_pct - ROUND_TRIP_COST_PCT
    net_pnl = deployed * (net_pct / 100)

    instances.append({
        "Date": dt.strftime("%Y-%m-%d"),
        "Year": dt.year,
        "Stocks": len(top4),
        "Deployed_Rs": int(deployed),
        "Gross_%": round(gross_pct, 2),
        "Net_%": round(net_pct, 2),
        "Net_PnL_Rs": round(net_pnl, 0)
    })

df_res = pd.DataFrame(instances)
print("\n" + "=" * 88)
print(f"11.8-YEAR TOP-4 CASH BTST BENCHMARK (2015 - NOV 2026) | TOTAL BASKETS: {len(df_res)}")
print("=" * 88)
if len(df_res) > 0:
    win_rate = (df_res["Net_%"] > 0).mean() * 100
    tot_pnl = df_res["Net_PnL_Rs"].sum()
    avg_pnl = df_res["Net_PnL_Rs"].mean()
    print(f"Overall Win Rate        : {win_rate:.1f}% ({(df_res['Net_%'] > 0).sum()} Wins / {(df_res['Net_%'] <= 0).sum()} Losses)")
    print(f"Avg Net Return / Basket : {df_res['Net_%'].mean():+.2f}% on deployed (Rs {avg_pnl:+,.0f} / basket)")
    print(f"Cumulative Net Profit   : Rs {tot_pnl:+,.0f} (Uncompounded over 11.87 yrs = {tot_pnl/11.87:+,.0f}/yr)")

    print("\nYEAR-BY-YEAR BREAKDOWN (2015 - 2026):")
    yr = df_res.groupby("Year").agg(
        Baskets=("Net_PnL_Rs", "count"),
        Win_Rate=("Net_%", lambda x: round((x > 0).mean() * 100, 1)),
        Net_PnL_Rs=("Net_PnL_Rs", "sum")
    )
    print(yr.to_string())
    df_res.to_csv(r"D:\TradingAgent\midcap_top4_11yr_backtest.csv", index=False)
    print("\nSaved full 11.8-year log to: D:\\TradingAgent\\midcap_top4_11yr_backtest.csv")
