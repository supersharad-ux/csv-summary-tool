import shutil

src = r'D:\TradingAgent\app.py'
bak = r'D:\TradingAgent\app_51abb76_backup.py'

shutil.copy2(bak, src)
txt = open(src, encoding='utf-8').read()
txt = txt.replace("'t1': round(cmp * 1.0055, 2), 't2': round(cmp * 1.0075, 2)", "'t1': round(cmp * 1.0175, 2), 't2': round(cmp * 1.0250, 2)")
txt = txt.replace('if s["g_streak"] >= 3', 'if s["g_streak"] >= 4')
txt = txt.replace('+0.55 / +0.75%', '+1.75% / +2.50%')
lines = txt.splitlines(keepends=True)

new_212 = '    <div class="pos" style="font-size:11.8px;margin-bottom:3px">SYS-3: CASH BTST &mdash; TIME-PRECEDENCE GATEKEEPER (Index Gate: Nifty &ge;3G + Midcap &ge;2G + Smallcap &ge;2G &amp; &ge;2/6 Rising Sums | Stocks: 4+ Green Days)</div>\n'
new_213 = (
    '    &bull; <b>Active 3:20 PM Picks (G4+):</b> <span class="pos">'
    '{", ".join([f"{s[\'sym\']} (G{s[\'g_streak\']} | {\'Grp A +2.50%\' if s[\'pcts\'][-1] > s[\'pcts\'][-2] else \'Grp B +1.75%\'})" '
    'for s in sorted(stk_list, key=lambda x: x[\'pcts\'][-1], reverse=True) if s[\'g_streak\'] >= 4]) '
    'or "NONE (All Tracked Stocks &lt; 4 Consecutive Green Days)"}</span> &nbsp;|&nbsp; <b>Idle Slots:</b> LIQUIDCASE / LIQUIDBEES<br>\n'
    '    &bull; <b>Entry Clock:</b> <b>15:18 PM</b> Index Gate &rarr; <b>15:20 PM</b> CNC Buy (Top 5 by Live CMP % Gain; excl. T2T/Z/Ban) &rarr; '
    '<b>15:35 PM</b> Arm GTT Sell (<b>Grp A</b> Today%&gt;Prior%: <b>+2.50%</b> | <b>Grp B</b> Today%&le;Prior%: <b>+1.75%</b>)<br>\n'
    '    &bull; <b>Morning Exit Clock (Time Overrides Price):</b> '
    '<b>1) Red Open -2.25% to -2.50%+:</b> Close <b>ASAP</b> at 09:15 AM open; '
    '<b>2) Red Open up to -1.50% (-2.24%):</b> Hold only till <b>09:25 AM</b> &mdash; <b>if NOT in green (&gt;0%) by or before 09:25 AM, close at 09:25 AM</b>; '
    '<b>3) Green/Flat Open:</b> GTT (+1.75% / +2.50%) active &rarr; <b>Unconditional 10:15 AM Hard Close</b>.\n'
)

lines.__setitem__(211, new_212)
lines.__setitem__(212, new_213)
open(src, 'w', encoding='utf-8').writelines(lines)
print("FIXED: Exact lines 212-213 updated cleanly!")
