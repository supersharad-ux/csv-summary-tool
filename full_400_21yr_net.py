import os
import yfinance as yf
import pandas as pd
import numpy as np

os.makedirs(r'D:\TradingAgent', exist_ok=True)
yf.set_tz_cache_location(r'D:\TradingAgent\tz_cache')

M150_SYMS = [
    'ABCAPITAL','ABFRL','ACC','ADANIPOWER','AJANTPHARM','ALKEM','APLAPOLLO','AUBANK',
    'AUROPHARMA','ASHOKLEY','ASTRAL','ATUL','AVANTIFEED','BALKRISIND','BANDHANBNK','BANKBARODA',
    'BANKINDIA','BATAINDIA','BEL','BHARATFORG','BHEL','BIOCON','BLUESTARCO','BSE',
    'CANBK','CASTROLIND','CDSL','CESC','CGPOWER','CHAMBLFERT','CHOLAFIN','COFORGE',
    'COLPAL','CONCOR','COROMANDEL','CROMPTON','CUMMINSIND','DALBHARAT','DEEPAKNTR','DELHIVERY',
    'DEVYANI','DIXON','DLF','EMAMILTD','ENDURANCE','ESCORTS','EXIDEIND','FEDERALBNK',
    'FORTIS','GAIL','GICRE','GLAND','GLAXO','GMRINFRA','GODREJPROP','GRANULES',
    'GUJGASLTD','HAL','HAVELLS','HDFCAMC','HINDPETRO','HONAUT','HUDCO','IDFCFIRSTB',
    'IGL','INDHOTEL','INDIANB','INDUSTOWER','IOC','IPCALAB','IRCTC','IRFC',
    'JINDALSTEL','JKCEMENT','JSL','JSWENERGY','JUBLFOOD','KALYANKJIL','KAYNES','KEI',
    'KPITTECH','LALPATHLAB','LAURUSLABS','LICHSGFIN','LINDEINDIA','LTIM','LTTS','LUPIN',
    'MAHABANK','MANAPPURAM','MANKIND','MARICO','MAXHEALTH','MAZDOCK','MCX','METROBRAND',
    'MFSL','MGL','MOTHERSON','MPHASIS','MRF','MUTHOOTFIN','NAM-INDIA','NATIONALUM',
    'NAUKRI','NAVINFLUOR','NHPC','NIACL','NLCINDIA','NMDC','OBEROIRLTY','OFSS',
    'OIL','PAGEIND','PATANJALI','PAYTM','PERSISTENT','PETRONET','PFC','PHOENIXLTD',
    'PIIND','PNB','POLICYBZR','POLYCAB','POONAWALLA','PRESTIGE','PVRINOX','RAMCOCEM',
    'RECLTD','RVNL','SAIL','SBICARD','SCHAEFFLER','SJVN','SOLARINDS','SONACOMS',
    'SRF','STARHEALTH','SUNDARMFIN','SUNDRMFAST','SUPREMEIND','SUZLON','SYNGENE','TATACHEM',
    'TATACOMM','TATAELXSI','TATAINVEST','TATATECH','TECHM','THERMAX','TIINDIA','TIMKEN',
    'TORNTPOWER','TRENT','TVSMOTOR','UBL','UNIONBANK','UNITDSPR','UPL','VEDL',
    'VOLTAS','WHIRLPOOL','YESBANK','ZEEL','ZOMATO','ZYDUSLIFE'
]

S250_SYMS = [
    '360ONE','AAVAS','ABREL','ACE','AEGISLOG','AFFLE','AIAENG','ALOKINDS',
    'AMBER','ANANDRATHI','ANGELONE','ANURAS','APARINDS','APTUS','ASAHIINDIA','ASTERDM',
    'ASTRAMICRO','ATGL','AWL','BALAMINES','BALRAMCHIN','BASF','BAYERCROP','BBTC',
    'BDL','BEML','BIKAJI','BIRLACORPN','BLUEDART','BORORENEW','BRIGADE','BSOFT',
    'CAMPUS','CANFINHOME','CAPLIPOINT','CARBORUNIV','CEATLTD','CENTRALBK','CENTURYPLY','CERA',
    'CHALET','CHEMPLASTS','CHENNPETRO','CIEINDIA','CLEAN','COCHINSHIP','CRAFTSMAN','CREDITACC',
    'CRISIL','CSBBANK','CYIENT','DATAPATTNS','DCMSHRIRAM','DEEPAKFERT','DELTACORP','DEVYANI',
    'DHANI','DOMS','EASEMYTRIP','ECLERX','EDELWEISS','EIDPARRY','EIHOTEL','ELECON',
    'ELGIEQUIP','EMUDHRA','ENGINERSIN','EQUITASBNK','ERIS','FDC','FINCABLES','FINPIPE',
    'FIRSTSOURCE','FIVESTAR','FLUOROCHEM','FSL','GAEL','GALAXYSURF','GARFIBRES','GATEWAY',
    'GESHIP','GHCL','GILLETTE','GLENMARK','GMDCLTD','GNFC','GODFRYPHLP','GPIL',
    'GPPL','GRAPHITE','GRINDWELL','GRSE','GSFC','GSPL','GUJALKALI','HAPPSTMNDS',
    'HATHWAY','HBLENGINE','HCC','HEG','HEIDELBERG','HEMIPROP','HERITGFOOD','HFCL',
    'HINDCOPPER','HINDZINC','HOMEFIRST','HONASA','HSCL','IBREALEST','IDBI','IDEA',
    'IEX','IFCI','IIFL','INDIACEM','INDIAMART','INDIGOPNTS','INDOCO','INDOSTAR',
    'INFIBEAM','INGERRAND','INOXWIND','INTELLECT','IOB','IRB','IRCON','ISEC',
    'ITI','J&KBANK','JAIBALAJI','JAMNAAUTO','JBCHEPHARM','JBMA','JINDALSAW','JKLAKSHMI',
    'JKPAPER','JKTYRE','JMFINANCIL','JPPOWER','JUBLINGREA','JUBLPHARMA','JUSTDIAL','JYOTHYLAB',
    'KAJARIACER','KALPATARU','KANSAINER','KARURVYSYA','KCP','KEC','KENNAMETAL','KFINTECH',
    'KIMS','KIRLOSBROS','KIRLOSENG','KNRCON','KPIL','KRBL','KSB','L&TFH',
    'LATENTVIEW','LEMONTREE','LLOYDSME','LUXIND','MAHLIFE','MAHLOG','MAHSEAMLES','MANINFRA',
    'MAPMYINDIA','MASTEK','MEDPLUS','METROPOLIS','MHRIL','MIDHANI','MINDACORP','MMTC',
    'MOIL','MOTILALOFS','MSTCLTD','MTARTECH','MUKANDLTD','NATCOPHARM','NBCC','NCC',
    'NESCO','NETWORK18','NEWGEN','NFL','NH','NIITMTS','NLCINDIA','NOCIL',
    'NSLNISP','NUVOCO','OLECTRA','ORIENTCEM','PARAS','PCBL','PDSL','PGEL',
    'PNBHOUSING','PNCINFRA','POLYMED','POWERINDIA','PRAJIND','PRICOLLTD','PRINCEPIPE','PRSMJOHNSN',
    'QUESS','RADICO','RAILTEL','RAIN','RAJESHEXPO','RALLIS','RATEGAIN','RATNAMANI',
    'RAYMOND','RBA','RBLBANK','RCF','REDINGTON','RELAXO','RELINFRA','RENUKA',
    'RHIM','RITES','RKFORGE','ROUTE','RPOWER','RTNINDIA','RTNPOWER','SAFARI',
    'SANOFI','SAPPHIRE','SARDAEN','SAREGAMA','SBFC','SCI','SHARDACROP','SHAREINDIA',
    'SHILPAMED','SHOPERSTOP','SHYAMMETL','SIGNATURE','SOBHA','SONATSOFTW','SOUTHBANK','SPANDANA',
    'SPARC','STAR','STLTECH','SUDARSCHEM','SUMICHEM','SUNFLAG','SUNTECK','SUPRAJIT',
    'SURYAROSNI','SUZLON','SWANENERGY','SYRMA','TANLA','TARSONS','TASTYBITE','TATACOFFEE',
    'TCI','TCIEXP','TEJASNET','THYROCARE','TIMETECHNO','TITAGARH','TMB','TRITURBINE',
    'TRIVENI','TTKPRESTIG','TV18BRDCST','UCOBANK','UJJIVANSFB','UNOMINDA','USHAMART','UTIAMC',
    'VAIBHAVGBL','VARROC','VGUARD','VIJAYA','VINATIORGA','VIPIND','VMART','VOLTAMP',
    'VSTIND','WELCORP','WELENT','WESTLIFE','WOCKPHARMA','ZENSARTECH','ZENTEC'
]

UNIVERSE = [(s + '.NS', 'M150') for s in dict.fromkeys(M150_SYMS)] + [(s + '.NS', 'S250') for s in dict.fromkeys(S250_SYMS) if s not in M150_SYMS]
print(f"1/4 Loaded {len(UNIVERSE)} official NSE Midcap 150 + Smallcap 250 stocks.")

syms = [tk for tk, _ in UNIVERSE]
raw_idx = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True)

def load_idx(tk):
    d = raw_idx[tk].dropna().copy()
    d.index = d.index.tz_localize(None)
    p = d['Close'].pct_change() * 100
    g3 = (p > 0) & (p.shift(1) > 0) & (p.shift(2) > 0)
    s25 = p + p.shift(1) + 0.5 * p.shift(2)
    ris = sum(((s > 0) & (s > s.shift(1))).astype(int) for s in [s25, p.rolling(3).sum(), p.rolling(5).sum(), p.rolling(10).sum(), p.rolling(15).sum(), p.rolling(20).sum()])
    return pd.DataFrame({'s': g3 & (ris >= 2)}, index=d.index)

idx = load_idx('^NSEI').rename(columns={'s':'n'}).join(load_idx('^NSEMDCP50').rename(columns={'s':'m'}), how='left').join(load_idx('NIFTYSMLCAP250.NS').rename(columns={'s':'s'}), how='left')
idx['sync'] = idx['n'] & idx['m'].fillna(True) & idx['s'].fillna(True)

print("2/4 Downloading 21-year daily history (2005-2026) for all 400 NSE stocks (~25s)...")
raw = yf.download(syms, start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True, threads=True)

def map_regime(yr):
    if yr <= 2007: return '1. 2005-2007 (Pre-GFC Boom)'
    if yr <= 2009: return '2. 2008-2009 (Global Financial Crisis)'
    if yr <= 2015: return '3. 2010-2015 (Post-GFC & Taper Cycle)'
    if yr <= 2019: return '4. 2016-2019 (DeMon / GST / IL&FS)'
    if yr <= 2021: return '5. 2020-2021 (COVID Crash & Boom)'
    if yr <= 2023: return '6. 2022-2023 (Rate-Hike & T+1 Shift)'
    return '7. 2024-2026 (Modern Algo / Current)'

rows = []
top_lvl = set(raw.columns.get_level_values(0))
for tk, uni in UNIVERSE:
    if tk not in top_lvl:
        continue
    d = raw[tk].dropna().copy()
    if len(d) < 60:
        continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    d['to']  = (d['Close'] * d['Volume']) / 1e7
    min_vx = 1.4 if uni == 'S250' else 1.2

    cond = (
        (d['pct'].shift(4) < 0) &
        (d['pct'].shift(3) > 0) & (d['pct'].shift(2) > 0) & (d['pct'].shift(1) > 0) & (d['pct'] > 0) &
        (d['pct'] > d['pct'].shift(1)) &
        (d['vx'] >= min_vx) & (d['to'] >= 15.0) & d['sync']
    )
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d):
            continue
        ec = float(d['Close'].iloc[i])
        nxt = d.iloc[i+1]
        yr = int(d.index[i].year)
        rows.append({
            'Date': d.index[i].strftime('%Y-%m-%d'),
            'Year': yr,
            'Regime': map_regime(yr),
            'OOS': yr >= 2016,
            'Symbol': tk.replace('.NS', ''),
            'Universe': uni,
            'D3_Pct': round(float(d['pct'].iloc[i-1]), 2),
            'D4_Pct': round(float(d['pct'].iloc[i]), 2),
            'VolX': round(float(d['vx'].iloc[i]), 2),
            'Turnover_Cr': round(float(d['to'].iloc[i]), 1),
            'Day5_High_Pct': round((float(nxt['High']) / ec - 1) * 100, 2),
            'Day5_Low_Pct': round((float(nxt['Low']) / ec - 1) * 100, 2),
            'Day5_Close_Pct': round(float(nxt['pct']), 2)
        })

R = pd.DataFrame(rows)
trades_csv = r'D:\TradingAgent\Full_400_21Yr_Trades.csv'
R.to_csv(trades_csv, index=False)

COST = 0.34  # 0.20% STT + 0.04% statutory + 0.10% slippage
IS  = R[~R['OOS']]
OOS = R[R['OOS']]

print(f"\n3/4 FULL 400-STOCK x 21-YEAR WALK-FORWARD (NET OF 0.34% CNC COST | TOTAL TRADES: {len(R)})")
print(f"    In-Sample (2005-2015): {len(IS)} trades  |  Blind Out-of-Sample (2016-2026): {len(OOS)} trades\n")
print(f"{'GTT Target':<10} | {'IS Hit%':>8} | {'IS Net/Trd':>10} | {'OOS Hit%':>8} | {'OOS Net/Trd':>11} | {'OOS Net Cumul':>13}")
print('-' * 74)
for t in [1.25, 1.50, 1.75, 2.00, 2.25, 2.50]:
    is_h  = (IS['Day5_High_Pct'] >= t).mean() * 100
    is_r  = (np.where(IS['Day5_High_Pct'] >= t, t, IS['Day5_Close_Pct']) - COST).mean()
    oos_h = (OOS['Day5_High_Pct'] >= t).mean() * 100
    oos_r = (np.where(OOS['Day5_High_Pct'] >= t, t, OOS['Day5_Close_Pct']) - COST).mean()
    oos_c = (np.where(OOS['Day5_High_Pct'] >= t, t, OOS['Day5_Close_Pct']) - COST).sum()
    print(f"+{t:<8.2f}% | {is_h:>7.1f}% | {is_r:>+9.2f}% | {oos_h:>7.1f}% | {oos_r:>+10.2f}% | {oos_c:>+12.1f}%")

print(f"\n4/4 STRUCTURAL MARKET REGIME BREAKDOWN (+1.75% & +2.00% GTT | NET OF 0.34% CNC COST)")
