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
    "NATCOPHARM.NS", "LAURUSLABS.NS", "GRANULES.NS", "GLENMARK.NS", "JBCHEPHARM.NS",
    "CENTRALBK.NS", "INDIANB.NS", "MAHABANK.NS", "UCOBANK.NS", "KARURVYSYA.NS",
    "CUB.NS", "RBLBANK.NS", "MANAPPURAM.NS", "IIFL.NS", "NUVAMA.NS",
    "CAMS.NS", "KFINTECH.NS", "IEX.NS", "SONACOMS.NS", "UNOMINDA.NS",
    "IREDA.NS", "PNB.NS", "SAILIFE.NS", "KALYANKJIL.NS", "GLAND.NS"
]

TOTAL_CAPITAL = 100000
MAX_PER_STOCK = 35000
TOP_N_STOCKS = 4
ROUND_TRIP_COST_PCT = 0.15

print("Downloading 60-day daily + exact 9:15 AM & 9:30 AM intraday bars...")
n_daily = yf.download("^NSEI", period="90d", interval="1d", progress=False)
if isinstance(n_daily.columns, pd.MultiIndex):
    n_daily.columns = n_daily.columns.get_level_values(0)

s_daily = yf.download(POOL, period="90d", interval="1d", progress=False)
closes = s_daily["Close"]
opens = s_daily["Open"]
vols = s_daily["Volume"]

s_15m = yf.download(POOL, period="59d", interval="15m", progress=False)["Close"]
s_15m.index = s_15m.index.tz_convert("Asia/Kolkata")
bar_930 = s_15m[s_15m.index.strftime("%H:%M") == "09:15"].copy()
bar_930.index = bar_930.index.date

n_ret = n_daily["Close"].pct_change() * 100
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

dates = [d for d in closes.index if d.date() in bar_930.index]
rows = []

for i in range(5, len(dates) - 1):
    dt = dates[i]
    next_dt = dates[i + 1].date()
    if n_streak.loc[dt] < 3:
        continue

    qual = []
    for sym in closes.columns:
        if pd.isna(s_ret.loc[dt, sym]) or sym not in bar_930.columns:
            continue
        exit_915 = opens.loc[dates[i + 1], sym]
        exit_930 = bar_930.loc[next_dt, sym]
        if isinstance(exit_930, pd.Series):
            exit_930 = exit_930.iloc[0]
        if pd.isna(exit_915) or pd.isna(exit_930):
            continue

        if (
            s_streak.loc[dt, sym] >= 4
            and s_ret.loc[dt, sym] > s_ret.iloc[i - 1][sym] > 0
            and vols.loc[dt, sym] > 1.2 * vol_avg5.loc[dt, sym]
            and turnover.loc[dt, sym] >= 150000000
        ):
            r_915 = ((exit_915 - closes.loc[dt, sym]) / closes.loc[dt, sym]) * 100
            r_930 = ((exit_930 - closes.loc[dt, sym]) / closes.loc[dt, sym]) * 100
            qual.append((sym.replace(".NS", ""), s_ret.loc[dt, sym], r_915, r_930))

    if not qual:
        continue

    qual.sort(key=lambda x: x[1], reverse=True)
    top4 = qual[:TOP_N_STOCKS]
    deployed = min(TOTAL_CAPITAL, len(top4) * MAX_PER_STOCK)

    net_915_pct = (sum(x[2] for x in top4) / len(top4)) - ROUND_TRIP_COST_PCT
    net_930_pct = (sum(x[3] for x in top4) / len(top4)) - ROUND_TRIP_COST_PCT

    pnl_915 = deployed * (net_915_pct / 100)
    pnl_930 = deployed * (net_930_pct / 100)

    rows.append({
        "Date": dt.strftime("%Y-%m-%d"),
        "Stocks": len(top4),
        "Deployed": int(deployed),
        "Net_915_%": round(net_915_pct, 2),
        "Net_930_%": round(net_930_pct, 2),
        "PnL_915_Rs": round(pnl_915, 0),
        "PnL_930_Rs": round(pnl_930, 0),
        "Diff_930_vs_915": round(pnl_930 - pnl_915, 0)
    })

df = pd.DataFrame(rows)
print("\n" + "=" * 88)
print(f"HEAD-TO-HEAD TOP-4 CASH BTST: 9:15 AM EXIT vs. 9:30 AM EXIT (LAST 60 DAYS | {len(df)} BASKETS)")
print("=" * 88)
if len(df) > 0:
    print(f"9:15 AM Open Exit -> Win Rate: {(df['Net_915_%'] > 0).mean()*100:.1f}% | Net PnL: Rs {df['PnL_915_Rs'].sum():+,.0f}")
    print(f"9:30 AM Bar Exit  -> Win Rate: {(df['Net_930_%'] > 0).mean()*100:.1f}% | Net PnL: Rs {df['PnL_930_Rs'].sum():+,.0f}")
    print(f"Net Difference (9:30 AM minus 9:15 AM): Rs {df['Diff_930_vs_915'].sum():+,.0f}")
    print("\nDAY-BY-DAY COMPARISON:")
    print(df.to_string(index=False))
