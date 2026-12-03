# MASTER TRADING SYSTEMS RULEBOOK & SEQUENTIAL LEADERBOARD (1997-2026)

## Core Execution & Risk Rules
- **Capital & Lot Size:** Rs 1,00,000 | 1 Lot = 65 Qty
- **Options Entry (03:15 PM IST):** Always BUY outer protection wings FIRST, WRITE inner OTM short legs SECOND.
- **Options Exit (Next Morning 09:16-09:20 AM IST):** Always COVER written short legs FIRST, SELL outer wings SECOND. 100% flat by 09:20 AM.
- **Options Benchmark Target:** 0.05% favorable move (vs. 0.15% for Cash BTST).
- **SYS-3 Cash BTST Exit Clock:** Symmetric +/-1.75% (Group B: D4<=D3) and +/-2.50% (Group A) Targets & Stops (close ASAP at 09:15 AM open if stop breached); unconditional close of all middlings at 09:25:00 AM IST sharp.

## Sequential Systems Leaderboard (8 GREEN First -> 6 YELLOW Second | Sorted by Opportunities -> Win %)
```
 Rank          Status                      System                                                                                            Description  Opportunities_29Yr  Trades_Per_Yr  Win_Rate_Pct     Avg_0915_Move
    1    GREEN (STAY)                   IC ENGULF        Opposite-color flip where |Today %| >= |Prev %| -> Overnight Iron Condor (03:15 PM -> 09:20 AM)                1686           58.1         94.80         0.27% abs
    2    GREEN (STAY)    L1. SYS-1: 3+ Green Days                                 Nifty closes Green 3+ consecutive days -> Write Bull Put Credit Spread                1267           43.7         95.19           +0.099%
    3    GREEN (STAY)      IC SYSTEM REVERBERATES                 Today %<> wave pulls Col GQ (6-sum avg) across zero (+ <-> -) -> Overnight Iron Condor                 858           29.6         95.20         0.28% abs
    4    GREEN (STAY)    L2. SYS-1: 4+ Green Days                                 Nifty closes Green 4+ consecutive days -> Write Bull Put Credit Spread                 718           24.8         95.54           +0.096%
    5    GREEN (STAY) L5. S2.5 & S3 Rise + GQ > 0                         Both S2.5 & S3 > 0, rising, same prior integer + Col GQ > 0 -> Bull Put Spread                 202            7.0         94.55           +0.094%
    6    GREEN (STAY)                  L3. ANOM-L    S2.5 & S3 or S3 & S5 rise inside same prior integer while PV < 0 or S15/S20 dips -> Bull Put Spread                 142            4.9         93.66           +0.105%
    7    GREEN (STAY) S5. S2.5 & S3 Fall + GQ < 0                   Both S2.5 & S3 < 0, falling, same prior integer + Col GQ < 0 -> OTM Bear Call Spread                 108            3.7         88.89      +0.013% drop
    8    GREEN (STAY)                  S3. ANOM-S Both S2.5 & S3 fall inside same prior integer while PV > 0 or S15/S20 ticks up -> OTM Bear Call Spread                  75            2.6         86.67      +0.006% drop
    9 YELLOW (LET GO)      S1. SYS-1: 3+ Red Days               Unfiltered 3+ consecutive Red closes (Let Go - gaps UP against written Call at 09:15 AM)                 876           30.2         84.25 -0.037% (Gaps Up)
   10 YELLOW (LET GO)     S6. Blow-Off Exhaustion                         Nifty surges >= +1.50% in a single day (Let Go - gaps UP -0.114% next morning)                 738           25.4         84.55 -0.114% (Gaps Up)
   11 YELLOW (LET GO)           L6. Crash Rebound              Nifty plunges <= -1.50% in a single day (Let Go - coin-flip 49.3% gap-up with crash risk)                 671           23.1         91.51  +0.037% (49% Up)
   12 YELLOW (LET GO)      S2. SYS-1: 4+ Red Days                  Unfiltered 4+ consecutive Red closes (Let Go - snap-backs gap UP -0.050% at 09:15 AM)                 458           15.8         83.62 -0.050% (Gaps Up)
   13 YELLOW (LET GO) L4. All 3 Rise (S2.5+S3+S5)                 All 3 sums > 0, rising, same prior integer (Let Go - lower 85.71% win rate & tiny gap)                  42            1.4         85.71           +0.030%
   14 YELLOW (LET GO) S4. All 3 Fall (S2.5+S3+S5)                All 3 sums < 0, falling, same prior integer (Let Go - small 24 sample & gaps mildly UP)                  24            0.8         83.33 -0.010% (Gaps Up)
```
