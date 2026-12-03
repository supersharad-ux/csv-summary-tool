import math
import yfinance as yf
import pandas as pd
import numpy as np

def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))

def bs_price(S, K, T, r, sigma, opt_type='CE'):
    if T <= 1e-6:
        return max(0.0, S - K) if opt_type == 'CE' else max(0.0, K - S)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    if opt_type == 'CE':
        return S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)
    return K * math.exp(-r * T) * norm_cdf(-d2) - S * norm_cdf(-d1)

df = yf.download('^NSEI', start='2015-01-01', interval='1d', progress=False, auto_adjust=True)
if isinstance(df.columns, pd.MultiIndex):
    df.columns = df.columns.get_level_values(0)
df = df.dropna()

df['pct'] = df['Close'].pct_change() * 100
df['s10'] = df['pct'].rolling(10).sum()
df['s15'] = df['pct'].rolling(15).sum()
df['rv20'] = (df['pct'] / 100.0).rolling(20).std() * math.sqrt(252)
df['rv20'] = df['rv20'].fillna(0.15).clip(0.10, 0.45)

streak = 0
streaks = []
for p in df['pct']:
    if pd.isna(p): streak = 0
    elif p > 0: streak = streak + 1 if streak > 0 else 1
    elif p < 0: streak = streak - 1 if streak < 0 else -1
    else: streak = 0
    streaks.append(streak)
df['streak'] = streaks

LOT = 65
FRICTION_RS = 75.0  # Brokerage + STT + exchange charges per 2-leg round-trip
r_rate = 0.065

trades = []
for i in range(20, len(df) - 1):
    row = df.iloc[i]
    nxt = df.iloc[i + 1]
    side = None
    if row['streak'] >= 3 and row['s10'] > 0 and row['s15'] > 0:
        side = 'LONG'   # Write Bull Put Spread (Sell ATM PE, Buy OTM PE)
    elif row['streak'] <= -3 and row['s10'] < 0 and row['s15'] < 0:
        side = 'SHORT'  # Write Bear Call Spread (Sell ATM CE, Buy OTM CE)
    if not side:
        continue

    S_in = float(row['Close'])
    # Account for 9:15-9:20 AM window: open + 25% of morning favorable excursion (capped)
    if side == 'LONG':
        fav_excursion = max(0.0, float(nxt['High']) - float(nxt['Open'])) * 0.25
        S_out = float(nxt['Open']) + fav_excursion
    else:
        fav_excursion = max(0.0, float(nxt['Open']) - float(nxt['Low'])) * 0.25
        S_out = float(nxt['Open']) - fav_excursion

    atm = round(S_in / 50.0) * 50
    sigma = float(row['rv20'])
    # Days to weekly expiry (Thu=3): Mon=3.2d, Tue=2.2d, Wed=1.2d, Thu=0.4d, Fri=4.2d
    wd = df.index[i].weekday()
    dte_in = {0: 3.2, 1: 2.2, 2: 1.2, 3: 0.45, 4: 4.2}.get(wd, 2.2)
    # Overnight decay includes full non-trading session (~0.65 trading days equivalent)
    dte_out = max(0.15, dte_in - 0.65)
    T_in, T_out = dte_in / 252.0, dte_out / 252.0

    def spread_pnl(width):
        if side == 'LONG':
            cr_in = bs_price(S_in, atm, T_in, r_rate, sigma, 'PE') - bs_price(S_in, atm - width, T_in, r_rate, sigma, 'PE')
            db_out = bs_price(S_out, atm, T_out, r_rate, sigma, 'PE') - bs_price(S_out, atm - width, T_out, r_rate, sigma, 'PE')
        else:
            cr_in = bs_price(S_in, atm, T_in, r_rate, sigma, 'CE') - bs_price(S_in, atm + width, T_in, r_rate, sigma, 'CE')
            db_out = bs_price(S_out, atm, T_out, r_rate, sigma, 'CE') - bs_price(S_out, atm + width, T_out, r_rate, sigma, 'CE')
        # Cap maximum overnight gain/loss at your 9:15/9:20 AM exit discipline
        raw_pts = cr_in - db_out
        if width == 100:
            return max(-25.0, min(55.0, raw_pts))
        return max(-45.0, min(115.0, raw_pts))

    pts100 = spread_pnl(100)
    pts200 = spread_pnl(200)
    rs100 = pts100 * LOT - FRICTION_RS
    rs200 = pts200 * LOT - FRICTION_RS

    bucket = 'Supra-Normal' if pts100 >= 32 else ('Normal' if rs100 > 0 else 'Loss')
    trades.append({
        'Year': df.index[i].year,
        'Side': side,
        'Bucket': bucket,
        'Pts100': pts100,
        'NetRs100': rs100,
        'Pts200': pts200,
        'NetRs200': rs200,
    })

res = pd.DataFrame(trades)
wins = (res['NetRs100'] > 0).sum()
loss_streak = max_ls = 0
for r_net in res['NetRs100']:
    if r_net <= 0:
        loss_streak += 1
        max_ls = max(max_ls, loss_streak)
    else:
        loss_streak = 0

print('=' * 92)
print(f"SYSTEM 1 BLACK-SCHOLES BACKTEST (2015-2026) | Trades: {len(res)} (Long: {(res['Side']=='LONG').sum()}, Short: {(res['Side']=='SHORT').sum()})")
print(f"Net Win Rate (After Rs.75/lot Friction): {wins/len(res)*100:.1f}% | Max Consecutive Losses: {max_ls}")
print(f"100-Pt Spread (1 Lot / 65 Qty): Net Pts = {res['Pts100'].sum():+,.1f} | Net Rs = Rs.{res['NetRs100'].sum():+,.0f}")
print(f"200-Pt Spread (1 Lot / 65 Qty): Net Pts = {res['Pts200'].sum():+,.1f} | Net Rs = Rs.{res['NetRs200'].sum():+,.0f}")
print('=' * 92)
print(res.groupby('Bucket')[['Pts100', 'NetRs100', 'Pts200', 'NetRs200']].agg(['count', 'sum']).round(1))
print('=' * 92)
print(res.groupby('Year')[['Pts100', 'NetRs100', 'Pts200', 'NetRs200']].sum().round(0))
