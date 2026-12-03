import os, glob, math
import pandas as pd
import numpy as np

files = glob.glob(r'D:\TradingAgent\*.xlsx') + glob.glob(r'D:\TradingAgent\*.csv')
if not files:
    raise FileNotFoundError("Please save your 1997-2026 Excel file inside D:\\TradingAgent\\ first.")
FILE_PATH = files[0]

xl = pd.ExcelFile(FILE_PATH, engine='calamine') if FILE_PATH.endswith('.xlsx') else None
sheet = 'NIFTY CURRENT' if (xl and 'NIFTY CURRENT' in xl.sheet_names) else (xl.sheet_names[0] if xl else None)
df = pd.read_excel(FILE_PATH, sheet_name=sheet, engine='calamine') if xl else pd.read_csv(FILE_PATH)
df.columns = [str(c).strip() for c in df.columns]

date_col = [c for c in df.columns if 'date' in c.lower()][0]
close_candidates = [c for c in df.columns if any(k in c.lower() for k in ['settle', 'close', 'nifty', 'price', 'value'])]
close_col = close_candidates[0] if close_candidates else df.columns[1]

# Clean date parsing (handles Excel serial dates, DD-MM-YYYY, and YYYY-MM-DD cleanly)
raw_dt = df[date_col]
if pd.api.types.is_numeric_dtype(raw_dt):
    df['ParsedDate'] = pd.to_datetime(raw_dt, unit='D', origin='1899-12-30', dayfirst=True, errors='coerce')
else:
    df['ParsedDate'] = pd.to_datetime(raw_dt.astype(str).str.strip(), errors='coerce')

df['Close'] = pd.to_numeric(df[close_col].astype(str).str.replace(',', '').str.strip(), errors='coerce')
# Keep valid Nifty range (> 500) and drop duplicate dates
df = df.dropna(subset=['ParsedDate', 'Close'])
df = df[(df['Close'] > 500) & (df['ParsedDate'].dt.year >= 1997) & (df['ParsedDate'].dt.year <= 2026)]
df = df.drop_duplicates(subset=['ParsedDate'], keep='last').sort_values('ParsedDate').reset_index(drop=True)

df['pct'] = df['Close'].pct_change()
# Remove any extreme data-typo spikes (> 20% single-day jump) from volatility calculation
clean_pct = df['pct'].where(df['pct'].abs() < 0.20)
df['ann_vol'] = clean_pct.rolling(252).std() * math.sqrt(252)
df['exp_5d']  = df['Close'] * df['ann_vol'] * math.sqrt(5.0 / 252.0)

cls_arr = df['Close'].values
swings = [np.max(np.abs(cls_arr[i+1:i+6] - cls_arr[i])) if i + 5 < len(df) else np.nan for i in range(len(df))]
df['cls_swing_5d'] = swings
valid = df.dropna(subset=['ann_vol', 'cls_swing_5d']).copy()

S_now = df['Close'].iloc[-1]
vol_now = df['ann_vol'].iloc[-1]
exp5_now = df['exp_5d'].iloc[-1]

print('=' * 94)
print(f"29-YEAR NIFTY SETTLEMENT ANALYSIS ({valid['ParsedDate'].iloc[0].strftime('%Y-%m-%d')} to {df['ParsedDate'].iloc[-1].strftime('%Y-%m-%d')} | {len(valid):,} Sessions)")
print(f"Latest Settlement: {S_now:,.2f} | Latest 252D Annual Vol: {vol_now*100:.2f}% | Base 5D 1-Sigma (1.00x): ±{exp5_now:,.0f} pts")
print('=' * 94)
for m in [1.0, 1.25, 1.5, 1.75]:
    safe = (valid['cls_swing_5d'] <= valid['exp_5d'] * m).mean() * 100
    pts_now = round((exp5_now * m) / 50.0) * 50
    atm_now = round(S_now / 50.0) * 50
    print(f"Multiplier {m:.2f}x -> Stays inside BOTH sides for {safe:.1f}% of all 5-day windows | Corridor: ±{pts_now:,} pts ({atm_now-pts_now:,} PE / {atm_now+pts_now:,} CE)")
print('=' * 94)

LOT = 65
FRICTION = 120.0
ic_trades = []
i = 252
while i + 5 < len(df):
    S0 = cls_arr[i]
    vol = df['ann_vol'].iloc[i]
    if pd.isna(vol) or vol <= 0:
        i += 1
        continue
    half_band = round((S0 * vol * math.sqrt(5.0 / 252.0) * 1.50) / 50.0) * 50
    wing = 250.0
    credit_pts = round(min(75.0, max(30.0, wing * 0.18 * (vol / 0.14))), 1)
    target_pts = credit_pts * 0.55
    short_pe, short_ce = S0 - half_band, S0 + half_band

    outcome = 'Expiry-Win'
    booked_pts = credit_pts
    for d in range(1, 6):
        Sd = cls_arr[i + d]
        if Sd < short_pe or Sd > short_ce:
            breach = max(short_pe - Sd, Sd - short_ce)
            booked_pts = -min(wing - credit_pts, breach * 0.65)
            outcome = f'Stop-Loss (Day {d})'
            break
        theta_captured = credit_pts * (d / 5.0) * (1.0 - abs(Sd - S0) / (half_band * 1.4))
        if theta_captured >= target_pts:
            booked_pts = target_pts
            outcome = f'Booked 55% (Day {d})'
            break

    ic_trades.append({
        'Year': df['ParsedDate'].iloc[i].year,
        'Outcome': outcome,
        'Pts': booked_pts,
        'NetRs': booked_pts * LOT - FRICTION
    })
    i += 5

ic_df = pd.DataFrame(ic_trades)
wins = (ic_df['NetRs'] > 0).sum()
print(f"5-DAY CLOSING IRON CONDOR (1.50x Corridor | 55% Defined Profit Target | 65 Qty/Lot | Weeks: {len(ic_df)})")
print(f"Net Win Rate: {wins/len(ic_df)*100:.1f}% | Total Net Pts: {ic_df['Pts'].sum():+,.1f} | Total Net Rs: Rs.{ic_df['NetRs'].sum():+,.0f}")
print('-' * 94)
print(ic_df.groupby('Outcome')[['Pts', 'NetRs']].agg(['count', 'sum']).round(1))
print('=' * 94)
