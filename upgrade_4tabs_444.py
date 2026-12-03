import shutil

src = r'D:\TradingAgent\app.py'
bak = r'D:\TradingAgent\app_51abb76_backup.py'
shutil.copy2(bak, src)

ns = {}
exec(open(r'D:\TradingAgent\universe_444.py', encoding='utf-8').read(), ns)
uni_repr = repr(ns['UNIVERSE'])

code = f"""import math, io, datetime as dt
import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(page_title='Nifty All-In-One Agent', layout='wide')
st.markdown('''<style>
.block-container{{padding:0.25rem 0.5rem !important;max-width:100% !important}}
header,footer{{visibility:hidden}}
div.stButton > button{{background:#1e293b;color:#38bdf8;border:1px solid #38bdf8;border-radius:4px;padding:1px 10px;font-size:11px;font-weight:700;height:24px;min-height:24px;float:right}}
div.stButton > button:hover{{background:#38bdf8;color:#0b1120}}
.stTabs [data-baseweb="tab-list"]{{gap:6px;margin-bottom:4px}}
.stTabs [data-baseweb="tab"]{{padding:2px 10px;font-size:11px;font-weight:700}}
</style>''', unsafe_allow_html=True)

c1, c2 = st.columns(2)
with c1:
    st.markdown("<div style='color:#38bdf8;font-size:13px;font-weight:700;padding-top:2px'>NIFTY ALL-IN-ONE AGENT</div>", unsafe_allow_html=True)
with c2:
    if st.button('🔄 Refresh'):
        st.cache_data.clear()
        st.rerun()

INDICES = {{'Nifty 50': '^NSEI', 'Midcap 150': '^NSEMDCP50', 'Smlcap 250': 'NIFTYSMLCAP250.NS'}}
UNIVERSE_444 = {uni_repr}

@st.cache_data(ttl=60)
def get_hist(ticker, period='15mo'):
    df = yf.download(ticker, period=period, interval='1d', progress=False, auto_adjust=True)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df.dropna(subset=['Close'])

@st.cache_data(ttl=120)
def scan_444_btst():
    syms = [tk for tk, _ in UNIVERSE_444]
    raw = yf.download(syms, period='25d', interval='1d', group_by='ticker', progress=False, auto_adjust=True, threads=True)
    if raw is None or raw.empty:
        return pd.DataFrame()
    top_syms = set(raw.columns.get_level_values(0)) if isinstance(raw.columns, pd.MultiIndex) else set()
    qual = []
    for tk, uni in UNIVERSE_444:
        if tk not in top_syms:
            continue
        df = raw[tk].dropna().copy()
        if len(df) < 12:
            continue
        df['pct'] = df['Close'].pct_change() * 100
        g_streak = 0
        for p in df['pct'].fillna(0):
            g_streak = (g_streak + 1) if p > 0 else 0
        if g_streak < 4:
            continue
        avg_v10 = df['Volume'].iloc[-11:-1].mean()
        vol_x = (df['Volume'].iloc[-1] / avg_v10) if (pd.notna(avg_v10) and avg_v10 > 0) else 0.0
        min_vx = 1.4 if uni == 'S250' else 1.2
        cmp = float(df['Close'].iloc[-1])
        to_cr = (cmp * float(df['Volume'].iloc[-1])) / 1e7
        if vol_x < min_vx or to_cr < 15.0:
            continue
        d4_pct = float(df['pct'].iloc[-1])
        d3_pct = float(df['pct'].iloc[-2])
        grp = 'A' if d4_pct > d3_pct else 'B'
        tgt_pct = 2.50 if grp == 'A' else 1.75
        qual.append({{
            'sym': tk.replace('.NS', ''),
            'uni': uni,
            'cmp': cmp,
            'qty': max(1, int(35000 // cmp)),
            'g_streak': g_streak,
            'grp': grp,
            'tgt_pct': tgt_pct,
            'tgt_px': round(cmp * (1.0 + tgt_pct / 100.0), 2),
            'sl_px': round(cmp * (1.0 - 0.0250), 2),
            'd4_pct': d4_pct,
            'd3_pct': d3_pct,
            'vol_m': float(df['Volume'].iloc[-1]) / 1e6,
            'vol_x': vol_x,
            'to_cr': to_cr,
            's25': float(df['pct'].iloc[-1] + df['pct'].iloc[-2] + 0.5 * df['pct'].iloc[-3]),
            's5': float(df['pct'].iloc[-5:].sum()),
            's10': float(df['pct'].iloc[-10:].sum()),
            's15': float(df['pct'].iloc[-15:].sum()),
            'pcts': df['pct'].tail(6).tolist(),
            'closes': df['Close'].tail(6).tolist(),
            'dates': df.tail(6).index.strftime('%Y-%m-%d').tolist(),
        }})
    if not qual:
        return pd.DataFrame()
    qdf = pd.DataFrame(qual)
    qdf['grp_rank'] = np.where(qdf['grp'] == 'A', 0, 1)
    qdf = qdf.sort_values(['grp_rank', 'd4_pct'], ascending=[True, False]).reset_index(drop=True)
    return qdf

def compute_sums(df):
    d = df.copy()
    d['pct'] = d['Close'].pct_change() * 100
    d['s25'] = d['pct'] + d['pct'].shift(1) + 0.5 * d['pct'].shift(2)
    for w in (3, 5, 10, 15, 20):
        d[f's{{w}}'] = d['pct'].rolling(w).sum()
    return d

ist_now = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=5, minutes=30)).strftime('%Y-%m-%d %H:%M:%S')

idx_data = {{}}
idx_gate_details = {{}}
all_idx_gate_ok = True

for name, tk in INDICES.items():
    df = compute_sums(get_hist(tk, '15mo'))
    idx_data[name] = df.tail(6)
    if name == 'Nifty 50':
        full_nifty_df = df
    st_cnt = 0
    for v in df['pct'].fillna(0):
        st_cnt = (st_cnt + 1) if v > 0 else 0
    sum_cols = ['s25', 's3', 's5', 's10', 's15', 's20']
    ris_cnt = sum(bool((df[c].iloc[-1] > 0) and (df[c].iloc[-1] > df[c].iloc[-2])) for c in sum_cols)
    min_st = 3 if name == 'Nifty 50' else 2
    ok = (st_cnt >= min_st) and (ris_cnt >= 2)
    if not ok:
        all_idx_gate_ok = False
    idx_gate_details[name] = {{'streak': st_cnt, 'min_st': min_st, 'ris': ris_cnt, 'ok': ok}}

last_n = full_nifty_df.iloc[-1]
s3, s5 = float(last_n['s3']), float(last_n['s5'])
streak = 0
for v in full_nifty_df['pct'].fillna(0):
    if v > 0:
        streak = streak + 1 if streak > 0 else 1
    elif v < 0:
        streak = streak - 1 if streak < 0 else -1
    else:
        streak = 0

side = 'GREEN' if streak > 0 else ('RED' if streak < 0 else 'FLAT')
sig = f'STANDBY (Day {{abs(streak)}} {{side}}) -- Day 1 & 2 = Cash | Day 3+ Unidirectional = Trade'

bull_aligned = (full_nifty_df['s3'] > 0) & (full_nifty_df['s5'] > 0) & (full_nifty_df['s10'] > 0) & (full_nifty_df['s15'] > 0) & (full_nifty_df['s20'] > 0)
bear_aligned = (full_nifty_df['s3'] < 0) & (full_nifty_df['s5'] < 0) & (full_nifty_df['s10'] < 0) & (full_nifty_df['s15'] < 0) & (full_nifty_df['s20'] < 0)

regime_days, regime_start = 0, ''
if bull_aligned.iloc[-1]:
    for idx_dt, val in reversed(list(bull_aligned.items())):
        if val:
            regime_days += 1
            regime_start = idx_dt.strftime('%Y-%m-%d')
        else:
            break
    bias_txt, bias_cls = f'STRONG UPWARD BIAS (ALL 5 SUMS > 0 | {{regime_days}} Sessions since {{regime_start}})', 'pos'
elif bear_aligned.iloc[-1]:
    for idx_dt, val in reversed(list(bear_aligned.items())):
        if val:
            regime_days += 1
            regime_start = idx_dt.strftime('%Y-%m-%d')
        else:
            break
    bias_txt, bias_cls = f'STRONG DOWNWARD BIAS (ALL 5 SUMS < 0 | {{regime_days}} Sessions since {{regime_start}})', 'neg'
else:
    pos_cnt = sum([last_n['s3'] > 0, last_n['s5'] > 0, last_n['s10'] > 0, last_n['s15'] > 0, last_n['s20'] > 0])
    bias_txt, bias_cls = f'MIXED / TRANSITION ({{pos_cnt}}/5 Sums Positive)', 'warn'

S_now = float(last_n['Close'])
atm = int(round(S_now / 50.0) * 50)
rv = float(full_nifty_df['Close'].pct_change().rolling(252).std().iloc[-1] * math.sqrt(252))
if pd.isna(rv) or rv <= 0:
    rv = 0.16
band = S_now * rv * math.sqrt(5.0 / 252.0) * 1.50
ic_sh_pe = int(math.floor((S_now - band) / 50.0) * 50)
ic_lo_pe = ic_sh_pe - 500
ic_sh_ce = int(math.ceil((S_now + band) / 50.0) * 50)
ic_lo_ce = ic_sh_ce + 500

ic_comp = f'ACTIVE: SELL {{ic_sh_pe}} PE / {{ic_sh_ce}} CE + BUY {{ic_lo_pe}} PE / {{ic_lo_ce}} CE' if (abs(s3) < 1.0 and abs(s5) < 1.5) else f'STANDBY | Rule: |S3| < 1.0% & |S5| < 1.5% + Flip [Now: S3={{s3:+.2f}}%, S5={{s5:+.2f}}%]'
ic_div = f'ACTIVE: SELL {{ic_sh_pe}} PE / {{ic_sh_ce}} CE + BUY {{ic_lo_pe}} PE / {{ic_lo_ce}} CE' if ((s3 * s5) < 0) else f'STANDBY | Rule: S3 & S5 Opposite Signs + Flip [Now: S3={{s3:+.2f}}%, S5={{s5:+.2f}}%]'

def cell_cls(v):
    return 'neg-cell' if v < 0 else ('pos-cell' if v > 0 else '')

ohlc_rows = ''
for iname in ('Nifty 50', 'Midcap 150', 'Smlcap 250'):
    idf = idx_data[iname]
    prev_c = idf.iloc[-2]['Close']
    cur = idf.iloc[-1]
    c_cls = 'pos' if cur['pct'] > 0 else ('neg' if cur['pct'] < 0 else '')
    ohlc_rows += f"<tr><td><b>{{iname}}</b></td><td>{{prev_c:,.1f}}</td><td>{{cur['Open']:,.1f}}</td><td class='pos'>{{cur['High']:,.1f}}</td><td class='neg'>{{cur['Low']:,.1f}}</td><td class='{{c_cls}}'>{{cur['Close']:,.1f}}</td><td class='{{cell_cls(cur[\"pct\"])}}'>{{cur['pct']:+.2f}}%</td></tr>"

date_rows_html = ''
n_df, m_df, s_df = idx_data['Nifty 50'], idx_data['Midcap 150'], idx_data['Smlcap 250']
for idx_i in range(len(n_df)):
    dt_lbl = n_df.index[idx_i].strftime('%Y-%m-%d')
    if idx_i == len(n_df) - 1:
        dt_lbl += ' (Now)'
    rn, rm, rs = n_df.iloc[idx_i], m_df.iloc[idx_i], s_df.iloc[idx_i]
    date_rows_html += (
        f"<tr><td><b>{{dt_lbl}}</b></td>"
        f"<td>{{rn['Close']:,.1f}}</td><td class='{{cell_cls(rn[\"pct\"])}}'>{{rn['pct']:+.2f}}%</td>"
        f"<td class='{{cell_cls(rn[\"s3\"])}}'>{{rn['s3']:+.2f}}%</td><td class='{{cell_cls(rn[\"s5\"])}}'>{{rn['s5']:+.2f}}%</td>"
        f"<td class='{{cell_cls(rn[\"s10\"])}}'>{{rn['s10']:+.2f}}%</td><td class='{{cell_cls(rn[\"s15\"])}}'>{{rn['s15']:+.2f}}%</td><td class='{{cell_cls(rn[\"s20\"])}}'>{{rn['s20']:+.2f}}%</td>"
        f"<td class='wdiv'>{{rm['Close']:,.1f}}</td><td class='{{cell_cls(rm[\"pct\"])}}'>{{rm['pct']:+.2f}}%</td>"
        f"<td class='{{cell_cls(rm[\"s3\"])}}'>{{rm['s3']:+.2f}}%</td><td class='{{cell_cls(rm[\"s5\"])}}'>{{rm['s5']:+.2f}}%</td>"
        f"<td class='{{cell_cls(rm[\"s10\"])}}'>{{rm['s10']:+.2f}}%</td><td class='{{cell_cls(rm[\"s15\"])}}'>{{rm['s15']:+.2f}}%</td><td class='{{cell_cls(rm[\"s20\"])}}'>{{rm['s20']:+.2f}}%</td>"
        f"<td class='wdiv'>{{rs['Close']:,.1f}}</td><td class='{{cell_cls(rs[\"pct\"])}}'>{{rs['pct']:+.2f}}%</td>"
        f"<td class='{{cell_cls(rs[\"s3\"])}}'>{{rs['s3']:+.2f}}%</td><td class='{{cell_cls(rs[\"s5\"])}}'>{{rs['s5']:+.2f}}%</td>"
