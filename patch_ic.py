p = r'D:\TradingAgent\Nifty_AllInOne_Agent.py'
lines = open(p, encoding='utf-8').readlines()
out = []
for line in lines:
    if '5-DAY CLOSING IRON CONDOR' in line:
        out.append('  <div><span class="warn">5-DAY CLOSING IRON CONDOR (1.50x Corridor = ±{band_150} pts | 65 Qty/Lot | Book: 55% Credit | SL: Close &lt; {ic_short_pe} or &gt; {ic_short_ce}):</span><br>\n')
        out.append('  • <b>IC-1: IC-(COMPRESSED S3/S5 + FLIP) — Win Rate: 85.5% (82.3% Safe):</b> <span class="{\'pos\' if (\'STANDBY\' in sig and ic_comp) else \'warn\'}">{\'ACTIVE\' if (\'STANDBY\' in sig and ic_comp) else \'STANDBY\'}</span> | <i>Rule:</i> |S3| &lt; 1.0% &amp; |S5| &lt; 1.5% + Flip (No 2 Consec Same) [Now: S3={s3_val:+.2f}%, S5={last_n[\'s5\']:+.2f}%]<br>\n')
        out.append('  • <b>IC-2: IC-(DIVERGENT S3/S5 + FLIP) — Win Rate: 83.0% (79.2% Safe):</b> <span class="{\'pos\' if (\'STANDBY\' in sig and ic_div) else \'warn\'}">{\'ACTIVE\' if (\'STANDBY\' in sig and ic_div) else \'STANDBY\'}</span> | <i>Rule:</i> S3 &amp; S5 Opposite Signs + Flip (No 2 Consec Same) [Now: S3={s3_val:+.2f}%, S5={last_n[\'s5\']:+.2f}%]<br>\n')
    elif '5D IRON CONDOR' in line and 'print(' in line:
        out.append('print(f"{Y}5D IRON CONDOR (1.50x = ±{band_150} pts | 65 Qty | Book 55% Credit | SL Close < {ic_short_pe} or > {ic_short_ce}):{W}")\n')
        out.append('print(f"  • IC-(COMPRESSED S3/S5 + FLIP) [Win: 85.5% | Safe: 82.3%]: {(G+\'ACTIVE\'+W) if (\'STANDBY\' in sig and ic_comp) else (Y+\'STANDBY\'+W)} | Rule: |S3|<1.0% & |S5|<1.5% + Flip (S3:{s3_val:+.2f}%, S5:{last_n[\'s5\']:+.2f}%)")\n')
        out.append('print(f"  • IC-(DIVERGENT S3/S5 + FLIP)  [Win: 83.0% | Safe: 79.2%]: {(G+\'ACTIVE\'+W) if (\'STANDBY\' in sig and ic_div) else (Y+\'STANDBY\'+W)} | Rule: S3 & S5 Opposite Signs + Flip (S3:{s3_val:+.2f}%, S5:{last_n[\'s5\']:+.2f}%)")\n')
        out.append('print(f"  • 4-Leg Sequence: 1) BUY {ic_long_pe} PE + BUY {ic_long_ce} CE -> 2) SELL {B}{ic_short_pe} PE / {ic_short_ce} CE{W}")\n')
    else:
        out.append(line)

open(p, 'w', encoding='utf-8').writelines(out)
print('BOTH IC STRATEGIES EXPANDED CLEANLY!')
