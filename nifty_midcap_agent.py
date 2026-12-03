import datetime, io, urllib.request, http.cookiejar
import pandas as pd
import yfinance as yf

TOTAL_CAPITAL = 100000
MAX_PER_STOCK = 35000
TOP_N_STOCKS = 4

def build_nse_opener():
    cj = http.cookiejar.CookieJar()
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))
    opener.addheaders = [
        ("User-Agent", "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"),
        ("Accept", "text/csv,application/json,*/*"),
        ("Referer", "https://nseindia.com")
    ]
    try:
        opener.open("https://nseindia.com", timeout=8)
    except Exception:
        pass
    return opener

def fetch_nse_csv(opener, url):
    with opener.open(url, timeout=12) as resp:
        df = pd.read_csv(io.BytesIO(resp.read()))
    df.columns = [c.strip().upper() for c in df.columns]
    return df

def get_live_universe():
    try:
        opener = build_nse_opener()
        eq_df = fetch_nse_csv(opener, "https://nseindia.com")
        eq_set = set(eq_df[eq_df["SERIES"].str.strip() == "EQ"]["SYMBOL"].str.strip())

        n50_df = fetch_nse_csv(opener, "https://nseindia.com")
        n50_set = set(n50_df["SYMBOL"].str.strip())

        mid_df = fetch_nse_csv(opener, "https://nseindia.com")
        sml_df = fetch_nse_csv(opener, "https://nseindia.com")

        raw_pool = set(mid_df["SYMBOL"].str.strip()) | set(sml_df["SYMBOL"].str.strip())
        clean_tickers = sorted([f"{s}.NS" for s in raw_pool if s in eq_set and s not in n50_set])
        return clean_tickers, len(raw_pool) - len(clean_tickers), True
    except Exception:
        fallback = [
            "SUZLON", "MAXHEALTH", "PERSISTENT", "CUMMINSIND", "DIXON", "INDHOTEL",
            "FEDERALBNK", "POLYCAB", "COFORGE", "MPHASIS", "AUBANK", "MUTHOOTFIN",
            "AUROPHARMA", "ASHOKLEY", "PIIND", "LUPIN", "HDFCAMC", "GODREJPROP",
            "OBEROIRLTY", "PRESTIGE", "PHOENIXLTD", "BHARATFORG", "VOLTAS", "ASTRAL",
            "SUPREMEIND", "IDFCFIRSTB", "BANDHANBNK", "BSE", "CDSL", "MCX",
            "ANGELONE", "KPITTECH", "TATATECH", "TATAELXSI", "LTTS", "OFSS",
            "BIOCON", "ALKEM", "TORNTPHARM", "ABCAPITAL", "LTF", "M&MFIN",
            "POONAWALLA", "SUNDARMFIN", "BALKRISIND", "APOLLOTYRE", "ESCORTS",
            "EXIDEIND", "ARE&M", "KEI", "KAYNES", "AMBER", "DATAPATTNS",
            "MAZDOCK", "COCHINSHIP", "GRSE", "RVNL", "IRCON", "NBCC", "HUDCO",
            "NATCOPHARM", "LAURUSLABS", "GRANULES", "GLENMARK", "JBCHEPHARM",
            "CENTRALBK", "INDIANB", "MAHABANK", "UCOBANK", "KARURVYSYA", "CUB",
            "RBLBANK", "MANAPPURAM", "IIFL", "NUVAMA", "CAMS", "KFINTECH", "IEX",
            "SONACOMS", "UNOMINDA", "IREDA", "PNB", "SAILIFE", "KALYANKJIL", "GLAND"
        ]
        return [f"{s}.NS" for s in fallback], 0, False

def is_circuit_frozen(live_price, day_high, today_pct):
    if day_high <= 0:
        return False
    at_high = live_price >= (day_high * 0.998)
    near_band = any(abs(today_pct - band) <= 0.35 for band in (5.0, 10.0, 20.0))
    return at_high and near_band

def streak(closes):
    c = 0
    for i in range(len(closes) - 1, 0, -1):
        if closes.iloc[i] > closes.iloc[i - 1]:
            c += 1
        else:
            break
    return c

def run_agent():
    clean, excluded_cnt, is_live = get_live_universe()
    status = "LIVE NSE MIDCAP+SMALLCAP EQ VERIFIED" if is_live else "FALLBACK EQ LIST"

    print("\n" + "=" * 82)
    print(f"2:30 PM TOP-{TOP_N_STOCKS} MIDCAP & SMALLCAP AGENT (NO T2T/Z/FREEZE) | {datetime.datetime.now():%Y-%m-%d %H:%M:%S}")
    print("=" * 82)
    print(f"Active Universe: {len(clean)} EQ Midcap/Smallcap stocks ({excluded_cnt} T2T/Z/Nifty50 removed | {status})")

    nifty = yf.Ticker("^NSEI").history(period="15d", interval="1d")
    today = datetime.date.today()
    n_prior = nifty["Close"].iloc[:-1] if nifty.index[-1].date() == today else nifty["Close"]
    n_live = nifty["Close"].iloc[-1] if nifty.index[-1].date() == today else yf.Ticker("^NSEI").fast_info["last_price"]
    n_prev = n_prior.iloc[-1]
    n_pct = ((n_live - n_prev) / n_prev) * 100
    n_str = streak(n_prior)
    n_days = (n_str + 1) if n_pct > 0 else 0

    print(f"NIFTY 50 Live: {n_live:,.2f} | Prior Close: {n_prev:,.2f} | Today: {n_pct:+.2f}% | Green Days: {n_days}")

    if not (n_str >= 2 and n_pct > 0):
        print("\n[NO TRADE SIGNAL] Nifty needs 3+ continuous green days + positive today move. Action: Stay in CASH.")
        return

    print(f"\n[NIFTY PASSED | DAY {n_days} GREEN] Scanning {len(clean)} EQ Midcap & Smallcap stocks...")
    raw = yf.download(clean, period="15d", interval="1d", progress=False)
    res = []

    for t in clean:
        if t not in raw["Close"].columns:
            continue
        s = raw["Close"][t].dropna()
        h = raw["High"][t].dropna()
        v = raw["Volume"][t].dropna()
        if len(s) < 6:
            continue
        is_tod = (s.index[-1].date() == today)
        s_p = s.iloc[:-1] if is_tod else s
        s_l = s.iloc[-1] if is_tod else yf.Ticker(t).fast_info["last_price"]
        d_h = h.iloc[-1] if is_tod else s_l
        t_v = v.iloc[-1] if is_tod else 0
        a_v = v.iloc[:-1].tail(5).mean() if is_tod else v.tail(5).mean()

        if (a_v * s_l) < 150000000:
            continue

        p1, p2 = s_p.iloc[-1], s_p.iloc[-2]
        prev_pct = ((p1 - p2) / p2) * 100
        tod_pct = ((s_l - p1) / p1) * 100
        st = streak(s_p)

        if is_circuit_frozen(s_l, d_h, tod_pct):
            continue

        if st >= 3 and prev_pct > 0 and tod_pct > prev_pct and t_v > (1.2 * a_v):
            res.append({
                "Symbol": t.replace(".NS", ""),
                "Prev_Close": round(p1, 2),
                "Price_230PM": round(s_l, 2),
                "Prev_%": round(prev_pct, 2),
                "Today_%": round(tod_pct, 2),
                "Vol_Ratio": round(t_v / a_v, 2),
                "Green_Days": st + 1
            })

    if not res:
        print("\n[NO STOCKS QUALIFIED] 0 unrestricted EQ Midcap/Smallcap stocks met all filters today.")
        return

    df = pd.DataFrame(res).sort_values(by="Today_%", ascending=False).head(TOP_N_STOCKS)
    alloc_per_stock = min(TOTAL_CAPITAL / len(df), MAX_PER_STOCK)
    df["Alloc_Rs"] = round(alloc_per_stock, 0).astype(int)
    df["Qty_To_Buy"] = (alloc_per_stock // df["Price_230PM"]).astype(int)

    print(f"\nTOP {len(df)} UNRESTRICTED EQ MIDCAP/SMALLCAP STOCKS (BUY BEFORE 3:15 PM | SELL TOMORROW 9:30 AM):\n" + df.to_string(index=False))

    out_file = f"D:\\TradingAgent\\signal_top4_{today}.csv"
    df.to_csv(out_file, index=False)
    print(f"\nSaved concentrated Top-{TOP_N_STOCKS} CSV report to: {out_file}")

if __name__ == "__main__":
    run_agent()
