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
    'FORTIS','GAIL','GICRE','GLAND','GLAXO','GODREJPROP','GRANULES','HAL',
    'HAVELLS','HDFCAMC','HINDPETRO','HONAUT','HUDCO','IDFCFIRSTB','IGL','INDHOTEL',
    'INDIANB','INDUSTOWER','IOC','IPCALAB','IRCTC','IRFC','JINDALSTEL','JKCEMENT',
    'JSL','JSWENERGY','JUBLFOOD','KALYANKJIL','KAYNES','KEI','KPITTECH','LALPATHLAB',
    'LAURUSLABS','LICHSGFIN','LINDEINDIA','LTTS','LUPIN','MAHABANK','MANAPPURAM','MANKIND',
    'MARICO','MAXHEALTH','MAZDOCK','MCX','METROBRAND','MFSL','MGL','MOTHERSON',
    'MPHASIS','MRF','MUTHOOTFIN','NAM-INDIA','NATIONALUM','NAUKRI','NAVINFLUOR','NHPC',
    'NIACL','NLCINDIA','NMDC','OBEROIRLTY','OFSS','OIL','PAGEIND','PATANJALI',
    'PAYTM','PERSISTENT','PETRONET','PFC','PHOENIXLTD','PIIND','PNB','POLICYBZR',
    'POLYCAB','POONAWALLA','PRESTIGE','PVRINOX','RAMCOCEM','RECLTD','RVNL','SAIL',
    'SBICARD','SCHAEFFLER','SJVN','SOLARINDS','SONACOMS','SRF','STARHEALTH','SUNDARMFIN',
    'SUNDRMFAST','SUPREMEIND','SUZLON','SYNGENE','TATACHEM','TATACOMM','TATAELXSI','TATAINVEST',
    'TATATECH','TECHM','THERMAX','TIINDIA','TIMKEN','TORNTPOWER','TRENT','TVSMOTOR',
    'UBL','UNIONBANK','UNITDSPR','UPL','VEDL','VOLTAS','WHIRLPOOL','YESBANK',
    'ZEEL','ZYDUSLIFE'
]

S250_SYMS = [
    '360ONE','AAVAS','ABREL','ACE','AEGISLOG','AFFLE','AIAENG','ALOKINDS',
    'AMBER','ANANDRATHI','ANGELONE','ANURAS','APARINDS','APTUS','ASAHIINDIA','ASTERDM',
    'ASTRAMICRO','ATGL','AWL','BALAMINES','BALRAMCHIN','BASF','BAYERCROP','BBTC',
    'BDL','BEML','BIKAJI','BIRLACORPN','BLUEDART','BORORENEW','BRIGADE','BSOFT',
    'CAMPUS','CANFINHOME','CAPLIPOINT','CARBORUNIV','CEATLTD','CENTRALBK','CENTURYPLY','CERA',
    'CHALET','CHEMPLASTS','CHENNPETRO','CIEINDIA','CLEAN','COCHINSHIP','CRAFTSMAN','CREDITACC',
    'CRISIL','CSBBANK','CYIENT','DATAPATTNS','DCMSHRIRAM','DEEPAKFERT','DELTACORP','DOMS',
    'EASEMYTRIP','ECLERX','EDELWEISS','EIDPARRY','EIHOTEL','ELECON','ELGIEQUIP','EMUDHRA',
    'ENGINERSIN','EQUITASBNK','ERIS','FDC','FINCABLES','FINPIPE','FIVESTAR','FLUOROCHEM',
    'FSL','GAEL','GALAXYSURF','GARFIBRES','GATEWAY','GESHIP','GHCL','GILLETTE',
    'GLENMARK','GMDCLTD','GNFC','GODFRYPHLP','GPIL','GPPL','GRAPHITE','GRINDWELL',
    'GRSE','GSFC','GSPL','GUJALKALI','HAPPSTMNDS','HATHWAY','HBLENGINE','HCC',
    'HEG','HEIDELBERG','HEMIPROP','HERITGFOOD','HFCL','HINDCOPPER','HINDZINC','HOMEFIRST',
    'HONASA','HSCL','IDBI','IDEA','IEX','IFCI','IIFL','INDIACEM',
    'INDIAMART','INDIGOPNTS','INDOCO','INDOSTAR','INGERRAND','INOXWIND','INTELLECT','IOB',
    'IRB','IRCON','ITI','J&KBANK','JAIBALAJI','JAMNAAUTO','JBCHEPHARM','JBMA',
    'JINDALSAW','JKLAKSHMI','JKPAPER','JKTYRE','JMFINANCIL','JPPOWER','JUBLINGREA','JUBLPHARMA',
    'JUSTDIAL','JYOTHYLAB','KAJARIACER','KALPATARU','KANSAINER','KARURVYSYA','KCP','KEC',
    'KFINTECH','KIMS','KIRLOSBROS','KIRLOSENG','KNRCON','KPIL','KRBL','KSB',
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
    'SURYAROSNI','SYRMA','TANLA','TARSONS','TASTYBITE','TCI','TCIEXP','TEJASNET',
    'THYROCARE','TIMETECHNO','TITAGARH','TMB','TRITURBINE','TRIVENI','TTKPRESTIG','UCOBANK',
    'UJJIVANSFB','UNOMINDA','USHAMART','UTIAMC','VAIBHAVGBL','VARROC','VGUARD','VIJAYA',
    'VINATIORGA','VIPIND','VMART','VOLTAMP','VSTIND','WELCORP','WELENT','WESTLIFE',
    'WOCKPHARMA','ZENSARTECH','ZENTEC'
]

UNIVERSE = [(s + '.NS', 'M150') for s in dict.fromkeys(M150_SYMS)] + [(s + '.NS', 'S250') for s in dict.fromkeys(S250_SYMS) if s not in M150_SYMS]
syms = [tk for tk, _ in UNIVERSE]
COST = 0.34  # Real Indian CNC friction: 0.20% STT + 0.04% statutory + 0.10% slippage

print(f"1/3 Downloading 21-year daily history (2005-2026) across {len(UNIVERSE)} NSE stocks...")
raw_idx = yf.download(['^NSEI', '^NSEMDCP50', 'NIFTYSMLCAP250.NS'], start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True)
raw_d   = yf.download(syms, start='2005-01-01', group_by='ticker', progress=False, auto_adjust=True, threads=True)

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

def get_regime(yr):
    if yr <= 2007:
        return '1. 2005-2007 (Pre-GFC Boom)'
    elif yr <= 2009:
        return '2. 2008-2009 (Global Financial Crisis)'
    elif yr <= 2015:
        return '3. 2010-2015 (Post-GFC & Taper)'
    elif yr <= 2019:
        return '4. 2016-2019 (DeMon / GST / IL&FS)'
    elif yr <= 2021:
        return '5. 2020-2021 (COVID Crash & Boom)'
    elif yr <= 2023:
        return '6. 2022-2023 (Rate-Hike & T+1 Shift)'
    else:
        return '7. 2024-2026 (Modern Algo / Current)'

rows = []
top_d = set(raw_d.columns.get_level_values(0))
for tk, uni in UNIVERSE:
    if tk not in top_d: continue
    d = raw_d[tk].dropna().copy()
    if len(d) < 60: continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
    d['vx']  = d['Volume'] / d['Volume'].rolling(10).mean().shift(1)
    d['to']  = (d['Close'] * d['Volume']) / 1e7
    min_vx = 1.4 if uni == 'S250' else 1.2
    cond = (d['pct'].shift(4)<0)&(d['pct'].shift(3)>0)&(d['pct'].shift(2)>0)&(d['pct'].shift(1)>0)&(d['pct']>0)&(d['pct']>d['pct'].shift(1))&(d['vx']>=min_vx)&(d['to']>=15.0)&d['sync']
    for i in np.flatnonzero(cond):
        if i + 1 >= len(d): continue
        ec = float(d['Close'].iloc[i])
        nxt = d.iloc[i+1]
        yr = int(d.index[i].year)
        rows.append({
            'Date': d.index[i].strftime('%Y-%m-%d'), 'Year': yr, 'Regime': get_regime(yr),
            'Symbol': tk.replace('.NS', ''), 'Universe': uni,
            'Day5_High_Pct': (float(nxt['High']) / ec - 1) * 100,
            'Day5_Close_Pct': float(nxt['pct'])
        })

R = pd.DataFrame(rows)
print(f"\n=== A. 7 STRUCTURAL MARKET REGIMES (2005-2026 | N={len(R)} TRADES | NET OF 0.34% CNC COST) ===")
print(f"{'Structural Regime':<38} | {'Trades':>6} | {'+1.75% Hit':>10} | {'+1.75% Net':>10} | {'+2.00% Hit':>10} | {'+2.00% Net':>10}")
print('-' * 98)
reg_out = []
for reg, grp in R.groupby('Regime'):
    h175 = (grp['Day5_High_Pct'] >= 1.75).mean() * 100
    n175 = (np.where(grp['Day5_High_Pct'] >= 1.75, 1.75, grp['Day5_Close_Pct']) - COST).mean()
    h200 = (grp['Day5_High_Pct'] >= 2.00).mean() * 100
    n200 = (np.where(grp['Day5_High_Pct'] >= 2.00, 2.00, grp['Day5_Close_Pct']) - COST).mean()
    print(f"{reg:<38} | {len(grp):>6} | {h175:>9.1f}% | {n175:>+9.2f}% | {h200:>9.1f}% | {n200:>+9.2f}%")
    reg_out.append({'Regime': reg, 'Trades': len(grp), 'Hit_175': round(h175,1), 'Net_175': round(n175,2), 'Hit_200': round(h200,1), 'Net_200': round(n200,2)})
pd.DataFrame(reg_out).to_csv(r'D:\TradingAgent\Full_400_7_Regimes_Net.csv', index=False)

print(f"\n2/3 Downloading 2-Year (730d) Hourly + 59d 5-Min Intraday Bars across {len(UNIVERSE)} stocks for Time Bifurcation...")
raw_h = yf.download(syms, period='730d', interval='1h', group_by='ticker', progress=False, auto_adjust=True, threads=True)
raw_m = yf.download(syms, period='59d',  interval='5m', group_by='ticker', progress=False, auto_adjust=True, threads=True)

H_SLABS = [('By 10:15 AM (Hr 1)', '10:15'), ('By 11:15 AM (Hr 2)', '11:15'), ('By 13:15 PM (Mid)', '13:15'), ('By 15:20 PM (Close)', '15:30')]
h_rows, m_rows = [], []
top_h = set(raw_h.columns.get_level_values(0))
top_m = set(raw_m.columns.get_level_values(0))

for tk, uni in UNIVERSE:
    if tk not in top_d: continue
    d = raw_d[tk].dropna().copy()
    if len(d) < 30: continue
    d.index = d.index.tz_localize(None)
    d = d.join(idx[['sync']], how='inner')
    d['pct'] = d['Close'].pct_change() * 100
