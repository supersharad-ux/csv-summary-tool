import os
import sys
import urllib.request
import webbrowser
import datetime as dt
import yfinance as yf
import pandas as pd

sys.path.append(r'D:\TradingAgent')
yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')
from full_400_time_regime import UNIVERSE as RAW_UNI

UNIVERSE = [(tk.replace('.NS', ''), tk, uni) for tk, uni in RAW_UNI]
IDXS = [('NIFTY 50', '^NSEI'), ('MIDCAP 150', '^NSEMDCP50'), ('SMALLCAP 250', 'NIFTYSMLCAP250.NS')]

def fetch_ban():
    try:
        req = urllib.request.Request('https://nseindia.com', headers={'User-Agent': 'Mozilla/5.0'})
        txt = urllib.request.urlopen(req, timeout=8).read().decode('utf-8')
        return {line.split(',')[-1].strip().upper() for line in txt.splitlines()[1:] if line.strip()}
    except Exception:
        return set()

ts_now = dt.datetime.now().strftime('%d-%m-%Y %H:%M:%S IST')
banned = fetch_ban()
print(f"\n[{ts_now}] Scanning live CMP across {len(UNIVERSE)} NSE Midcap 150 & Smallcap 250 stocks...")

syms = [tk for _, tk, _ in UNIVERSE] + [tk for _, tk in IDXS]
raw = yf.download(syms, period='3mo', interval='1d', group_by='ticker', progress=False, auto_adjust=True, threads=True)

def eval_idx(tk):
    d = raw[tk].dropna().copy()
    p = d['Close'].pct_change() * 100
    st = 0
    for v in reversed(p.dropna().tolist()):
        if v > 0: st += 1
        else: break
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    sums = [('S2.5', s25), ('S3', p.rolling(3).sum()), ('S5', p.rolling(5).sum()),
            ('S10', p.rolling(10).sum()), ('S15', p.rolling(15).sum()), ('S20', p.rolling(20).sum())]
    ris = [lbl for lbl, s in sums if s.iat[-1] > 0 and s.iat[-1] > s.iat[-2]]
    return float(d['Close'].iat[-1]), float(p.iat[-1]), st, ris, (st >= 3 and len(ris) >= 2)

print('=' * 98)
print(f'  NIFTY ALL-IN-ONE BTST PORTFOLIO AGENT  |  TIMESTAMP: [{ts_now}]')
print('  PRIORITY: Live CMP % Gain First | Excludes T2T / Z / F&O Ban | Idle Slots: LIQUIDCASE / LIQUIDBEES')
print('=' * 98)

idx_rows, all_ok = [], True
for name, tk in IDXS:
    cls, pct, st, ris, ok = eval_idx(tk)
    all_ok = all_ok and ok
    idx_rows.append((name, cls, pct, st, ris, ok))
    print(f"  {name:<14}: {cls:>9,.2f} ({pct:>+6.2f}%) | Streak: G{st:<2} | Rising ({len(ris)}/6): {', '.join(ris) if ris else 'None'} -> {'PASS' if ok else 'WAIT'}")

gate_msg = 'ACTIVE - EXECUTE 15:20 PM CNC ENTRIES (TOP 5 SLOTS)' if all_ok else 'STAND BY - KEEP 100% CAPITAL IN LIQUIDCASE / LIQUIDBEES'
print('-' * 98)
print(f'  3-INDEX GATE [{ts_now}]: {gate_msg}')
print('=' * 98 + '\n')

branch_a, branch_b = [], []
top_lvl = set(raw.columns.get_level_values(0))
for sym, tk, uni in UNIVERSE:
    if sym in banned or tk not in top_lvl: continue
    d = raw[tk].dropna().copy()
    if len(d) < 15: continue
    last5 = (d['Close'].pct_change() * 100).tail(5).tolist()
    if len(last5) < 5: continue
    d0, d1, d2, d3_p, d4_p = last5
    if d0 < 0 and d1 > 0 and d2 > 0 and d3_p > 0 and d4_p > 0:
        vx = float(d['Volume'].iat[-1] / d['Volume'].iloc[-11:-1].mean())
        cmp_px = float(d['Close'].iat[-1])
        to_cr = float((cmp_px * d['Volume'].iat[-1]) / 1e7)
        if vx >= (1.4 if uni == 'S250' else 1.2) and to_cr >= 15.0:
            if d4_p > d3_p:
                branch_a.append((sym, uni, cmp_px, d3_p, d4_p, vx, to_cr, round(cmp_px * 1.0250, 2)))
            else:
                branch_b.append((sym, uni, cmp_px, d3_p, d4_p, vx, to_cr, round(cmp_px * 1.0175, 2)))

branch_a.sort(key=lambda x: (x[4], x[5]), reverse=True)
branch_b.sort(key=lambda x: (x[4], x[5]), reverse=True)
selected = [('A (+2.50% GTT)',) + r for r in branch_a[:5]]
if len(selected) < 5:
    selected += [('B (+1.75% GTT)',) + r for r in branch_b[:5 - len(selected)]]

print(f"  TOP 5 PRIORITY SLOTS BY LIVE CMP % GAIN [{ts_now}] (Branch A: {len(branch_a)} | Branch B: {len(branch_b)}):")
for rk, (br, sym, uni, cmp_px, d3, d4, vx, to_cr, tgt) in enumerate(selected, 1):
    print(f"  Slot #{rk} [{br}] | {sym:<12} ({uni}) | CMP: Rs.{cmp_px:>8,.2f} ({d4:>+5.2f}% vs D3 {d3:>+5.2f}%) | VolX:{vx:>4.1f}x | TO:Rs.{to_cr:>5.0f}Cr | GTT: Rs.{tgt:>8,.2f}")
if len(selected) < 5:
    print(f"  * Remaining {5 - len(selected)}/5 Capital Slots -> Park in LIQUIDCASE / LIQUIDBEES.")

idx_html = "".join(f"<tr><td>{n}</td><td>{c:,.2f}</td><td>{p:+.2f}%</td><td>G{st}</td><td>{', '.join(r) if r else 'None'} ({len(r)}/6)</td><td class={'ok' if o else 'wait'}>{'PASS' if o else 'WAIT'}</td></tr>" for n,c,p,st,r,o in idx_rows)
sel_html = "".join(f"<tr><td><b>#{i}</b></td><td>{br}</td><td><b>{s}</b></td><td>{u}</td><td>&#8377;{c:,.2f}</td><td>{d3:+.2f}% &rarr; <b>{d4:+.2f}%</b></td><td>{v:.1f}x</td><td>&#8377;{t:.0f}Cr</td><td class=ok>&#8377;{g:,.2f}</td></tr>" for i,(br,s,u,c,d3,d4,v,t,g) in enumerate(selected,1)) or "<tr><td colspan=9>No stocks qualified at latest CMP. Keep 100% in LIQUIDCASE / LIQUIDBEES.</td></tr>"

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Nifty BTST Agent [{ts_now}]</title><style>body{{font-family:system-ui,sans-serif;background:#0b1120;color:#e2e8f0;padding:18px;max-width:1080px;margin:auto}}h1{{font-size:19px;color:#38bdf8}}.sub{{color:#94a3b8;font-size:13px;margin-bottom:14px}}.box{{background:#1e293b;border-radius:10px;padding:14px;margin-bottom:14px;border:1px solid #334155}}.ok{{color:#4ade80;font-weight:700}}.wait{{color:#f87171;font-weight:700}}table{{width:100%;border-collapse:collapse;font-size:13px}}th,td{{padding:8px;border-bottom:1px solid #334155;text-align:left}}th{{color:#94a3b8}}</style></head><body><h1>NIFTY ALL-IN-ONE BTST PORTFOLIO AGENT &mdash; [{ts_now}]</h1><div class="sub"><b>Protocol:</b> Scan <b>15:18 PM</b> &rarr; Top 5 Slots by <b>Live CMP % Gain</b> (T2T/Z/Ban excluded) at <b>15:20 PM CNC</b> &rarr; <b>GTT Limit Sell</b> at <b>15:35 PM</b> (A: <b>+2.50%</b> | B: <b>+1.75%</b>) &rarr; Unconditional <b>15:20 PM</b> Close | Idle: <b>LIQUIDCASE</b>.</div><div class="box"><div>3-Index Gate [{ts_now}]: <span class="{'ok' if all_ok else 'wait'}">{gate_msg}</span></div><br><table><tr><th>Index</th><th>Live Level</th><th>% Chg</th><th>Streak</th><th>Rising Sums</th><th>Gate</th></tr>{idx_html}</table></div><div class="box"><b>Top 5 Priority Slots [{ts_now}] (Active: {len(selected)}/5 | Idle in LIQUIDCASE: {5-len(selected)}/5)</b><br><br><table><tr><th>Slot</th><th>Branch</th><th>Stock</th><th>Uni</th><th>Live CMP</th><th>D3 &rarr; Live %</th><th>VolX</th><th>TO</th><th>GTT Sell</th></tr>{sel_html}</table></div></body></html>"""
out_html = r'D:\TradingAgent\dashboard.html'
open(out_html, 'w', encoding='utf-8').write(html)
webbrowser.open('file:///' + out_html.replace('\\', '/'))
def evaluate_sys2_flip(today_pct, prev_pct, today_gq, prev_gq, s3, s5):
    """
    SYS 2 FLIP Qualification (Checked at 03:10 PM IST -> Executed at 03:15 PM IST):
      Gate 1 (Primary): Opposite-direction today_pct completely engulfs prev_pct.
      Gate 2 (Backup):  Col GQ (Avg of Sums) flips sign across zero (- <-> +).
    """
    is_opposite_dir = (today_pct > 0 and prev_pct < 0) or (today_pct < 0 and prev_pct > 0)
    gate1_engulfment = is_opposite_dir and (abs(today_pct) >= abs(prev_pct))
    gate2_gq_sign_flip = (today_gq > 0 and prev_gq < 0) or (today_gq < 0 and prev_gq > 0)

    if gate1_engulfment or gate2_gq_sign_flip:
        trigger_reason = "GATE_1_ENGULFMENT" if gate1_engulfment else "GATE_2_GQ_SIGN_FLIP"
        return True, f"GO_TRADE ({trigger_reason} | S3={s3:.2f}, S5={s5:.2f})"
    
    return False, f"NO_TRADE (No Engulfment & No GQ Sign Flip | S3={s3:.2f}, S5={s5:.2f})"
if __name__ == "__main__":
    nifty_p = raw['^NSEI']['Close'].dropna().pct_change().dropna() * 100
    today_pct = float(nifty_p.iloc[-1])
    prev_pct = float(nifty_p.iloc[-2])
    s25_now = float(nifty_p.iloc[-3:].sum() - 0.5 * nifty_p.iloc[-3])
    s25_prev = float(nifty_p.iloc[-4:-1].sum() - 0.5 * nifty_p.iloc[-4])
    s3_now, s3_prev = float(nifty_p.iloc[-3:].sum()), float(nifty_p.iloc[-4:-1].sum())
    s5_now, s5_prev = float(nifty_p.iloc[-5:].sum()), float(nifty_p.iloc[-6:-1].sum())
    s10_now, s10_prev = float(nifty_p.iloc[-10:].sum()), float(nifty_p.iloc[-11:-1].sum())
    s15_now, s15_prev = float(nifty_p.iloc[-15:].sum()), float(nifty_p.iloc[-16:-1].sum())
    s20_now, s20_prev = float(nifty_p.iloc[-20:].sum()), float(nifty_p.iloc[-21:-1].sum())
    today_gq = (s25_now + s3_now + s5_now + s10_now + s15_now + s20_now) / 6.0
    prev_gq = (s25_prev + s3_prev + s5_prev + s10_prev + s15_prev + s20_prev) / 6.0
    ok, msg = evaluate_sys2_flip(today_pct, prev_pct, today_gq, prev_gq, s3_now, s5_now)
    print(f"\n--- SYS 2 FLIP ({ts_now}) | Today={today_pct:+.2f}% vs Prev={prev_pct:+.2f}% | GQ={today_gq:+.2f} (Prev {prev_gq:+.2f}) -> {msg} ---")

