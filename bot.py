import os
import csv
import re
import time
import datetime as dt
from functools import lru_cache
import numpy as np
import pandas as pd
import requests
import yfinance as yf

# ------------------------- TELEGRAM CONFIG -------------------------
TELEGRAM_BOT_TOKEN = (os.getenv("TELEGRAM_TOKEN") or "9060320504:AAGmdFIW6jy9E3InqN88oLCiYHpbwKGWtMk").strip()
TELEGRAM_CHAT_ID = (os.getenv("TELEGRAM_CHAT_ID") or "8614440597").strip()


def send_telegram(msg):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    try:
        r = requests.post(
            url,
            json={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "HTML"},
            timeout=10
        )
        if r.status_code == 200:
            print("Telegram par report send ho gayi!")
        else:
            print(f"Telegram Error ({r.status_code}): {r.text}")
    except Exception as e:
        print(f"Telegram Connection Error: {e}")


SUFFIX = os.getenv("SUFFIX", ".NS")
CAPITAL = float(os.getenv("CAPITAL", 100000))
RISK_PCT = float(os.getenv("RISK_PCT", 1))
BUY_AT, SELL_AT = 5, -5
INDEX_MAP = {".NS": "^NSEI", "": "^GSPC", "-USD": "BTC-USD", ".KA": "^KSE"}
VIX_MAP = {".NS": "^INDIAVIX", "": "^VIX"}

# ==================== FULL 500 NSE STOCKS WATCHLIST ====================
WATCHLIST = [
    # --- LARGE CAP (105) ---
    "ABB", "ADANIENSOL", "ADANIENT", "ADANIGREEN", "ADANIPORTS", "ADANIPOWER", "AMBUJACEM",
    "APOLLOHOSP", "ASIANPAINT", "AXISBANK", "BAJAJ-AUTO", "BAJAJFINSV", "BAJAJHLDNG",
    "BAJFINANCE", "BANKBARODA", "BEL", "BHARTIARTL", "BOSCHLTD", "BPCL", "BRITANNIA",
    "CANBK", "CGPOWER", "CHOLAFIN", "CIPLA", "COALINDIA", "DABUR", "DIVISLAB", "DLF",
    "DMART", "DRREDDY", "EICHERMOT", "ETERNAL", "GAIL", "GODREJCP", "GRASIM", "HAL",
    "HAVELLS", "HCLTECH", "HDFCAMC", "HDFCBANK", "HDFCLIFE", "HEROMOTOCO", "HINDALCO",
    "HINDUNILVR", "HINDZINC", "ICICIBANK", "ICICIGI", "ICICIPRULI", "INDHOTEL", "INDIGO",
    "INDUSINDBK", "INFY", "IOC", "IRCTC", "IRFC", "ITC", "JINDALSTEL", "JIOFIN",
    "JSWENERGY", "JSWSTEEL", "KOTAKBANK", "LICI", "LODHA", "LT", "LTIM", "M&M",
    "MARICO", "MARUTI", "MAXHEALTH", "MAZDOCK", "MOTHERSON", "NAUKRI", "NESTLEIND",
    "NHPC", "NTPC", "ONGC", "PFC", "PIDILITIND", "PNB", "POWERGRID", "RECLTD",
    "RELIANCE", "SBILIFE", "SBIN", "SHREECEM", "SHRIRAMFIN", "SIEMENS", "SOLARINDS",
    "SUNPHARMA", "TATACONSUM", "TATAPOWER", "TATASTEEL", "TCS", "TECHM", "TITAN",
    "TORNTPHARM", "TRENT", "TVSMOTOR", "ULTRACEMCO", "UNIONBANK", "UNITDSPR", "VBL",
    "VEDL", "WIPRO", "ZYDUSLIFE",

    # --- MID CAP (106) ---
    "ABCAPITAL", "ACC", "AJANTPHARM", "ALKEM", "APLAPOLLO", "ASHOKLEY", "ASTRAL",
    "ATGL", "AUBANK", "AUROPHARMA", "BALKRISIND", "BANDHANBNK", "BANKINDIA", "BERGEPAINT",
    "BHARATFORG", "BHEL", "BIOCON", "BLUESTARCO", "BSE", "COFORGE", "COLPAL",
    "CONCOR", "COROMANDEL", "CUMMINSIND", "DALBHARAT", "DEEPAKNTR", "DELHIVERY", "DIXON",
    "ENDURANCE", "ESCORTS", "EXIDEIND", "FEDERALBNK", "FORTIS", "GLAND", "GLENMARK",
    "GMRAIRPORT", "GODREJPROP", "GUJGASLTD", "HINDCOPPER", "HINDPETRO", "HONAUT", "HUDCO",
    "IDFCFIRSTB", "IGL", "INDIANB", "INDUSTOWER", "IPCALAB", "IREDA", "JKCEMENT",
    "JUBLFOOD", "KALYANKJIL", "KEI", "KPITTECH", "LALPATHLAB", "LAURUSLABS", "LICHSGFIN",
    "LTF", "LTTS", "LUPIN", "M&MFIN", "MAHABANK", "MANKIND", "MFSL",
    "MPHASIS", "MRF", "MUTHOOTFIN", "NATIONALUM", "NMDC", "NYKAA", "OBEROIRLTY",
    "OFSS", "OIL", "PAGEIND", "PATANJALI", "PAYTM", "PERSISTENT", "PETRONET",
    "PHOENIXLTD", "PIIND", "PNBHOUSING", "POLICYBZR", "POLYCAB", "POONAWALLA", "PRESTIGE",
    "RVNL", "SAIL", "SBICARD", "SJVN", "SONACOMS", "SRF", "STARHEALTH",
    "SUNDARMFIN", "SUPREMEIND", "SUZLON", "SYNGENE", "TATACHEM", "TATACOMM", "TATAELXSI",
    "TATATECH", "THERMAX", "TIINDIA", "TORNTPOWER", "UBL", "UPL", "VOLTAS",
    "YESBANK",

    # --- SMALL CAP HIGH LIQUIDITY (110) ---
    "AARTIIND", "ACE", "AEGISLOG", "AFFLE", "AMARAJABAT", "AMBER", "ANGELONE",
    "APARINDS", "APTUS", "ASTERDM", "AVANTIFEED", "BALRAMCHIN", "BATAINDIA", "BEML",
    "BIRLACORPN", "BLS", "BRIGADE", "BSOFT", "CAMPUS", "CANFINHOME", "CASTROLIND",
    "CEATLTD", "CDSL", "CENTURYTEX", "CESC", "CHAMBLFERT", "CHOLAHLDNG", "COCHINSHIP",
    "CRAFTSMAN", "CROMPTON", "CUB", "CYIENT", "DATAPATTNS", "DEEPAKFERT", "DEVYANI",
    "ECLERX", "EIDPARRY", "ELECON", "ELGIEQUIP", "EMAMILTD", "ENGINERSIN", "EQUITASBNK",
    "FINCABLES", "FINPIPE", "FSL", "GILLETTE", "GMDCLTD", "GNFC", "GPPL",
    "GRANULES", "GRAPHITE", "GRSE", "GSPL", "HBLENGINE", "HEG", "HFCL",
    "IDBI", "IEX", "IFCI", "IIFL", "INTELLECT", "IRB", "ITI",
    "J&KBANK", "JBCHEPHARM", "JINDALSAW", "JMFINANCIL", "JSL", "JWL", "KAJARIACER",
    "KALPATPOWR", "KARURVYSYA", "KFINTECH", "KIRLOSENG", "KPIL", "KSB", "LATENTVIEW",
    "MANAPPURAM", "MCX", "METROPOLIS", "MGL", "MINDACORP", "NATCOPHARM", "NBCC",
    "NCC", "NLCINDIA", "OLECTRA", "PCBL", "PPLPHARMA", "RADICO", "RAILTEL",
    "RBLBANK", "REDINGTON", "RITES", "ROUTE", "SAREGAMA", "SONATSOFTW", "SWANENERGY",
    "TANLA", "TEJASNET", "TITAGARH", "TRIDENT", "TRIVENI", "TTML", "UCOBANK",
    "USHAMART", "WELCORP", "WELSPUNLIV", "ZENSARTECH",

    # --- NIFTY 500 EXPANSION PACK (179 STOCKS -> TOTAL 500) ---
    "360ONE", "3MINDIA", "AAVAS", "ABBOTINDIA", "ABREL", "ABSLAMC", "ADANIWILMAR",
    "AIAENG", "AKUMS", "ALOKINDS", "ANANDRATHI", "ANANTRAJ", "ARVIND", "ASAHIINDIA",
    "ASTRAZEN", "ATUL", "AWL", "BASF", "BAYERCROP", "BECTORFOOD", "BELRISE",
    "BIKAJI", "BLUEDART", "BORORENEW", "CAMS", "CAPLIPOINT", "CARBORUNIV", "CCL",
    "CENTRALBK", "CENTURYPLY", "CERA", "CHALET", "CHENNPETRO", "CIEINDIA", "CLEAN",
    "CONCORDBIO", "CREDITACC", "CRISIL", "DABUR", "DCMSHRIRAM", "DEEPAKNI", "DELTACORP",
    "DHANI", "DOMS", "EASEMYTRIP", "EDELWEISS", "EIHOTEL", "EMBDL", "EMCURE",
    "ENRIN", "ERIS", "ESABINDIA", "FACT", "FINOPB", "FIRSTCRY", "FLUOROCHEM",
    "FORCEMOT", "GALAXYSURF", "GARFIBRES", "GESHIP", "GICRE", "GILLETTE", "GLAXO",
    "GODFRYPHLP", "GODIGIT", "GOKEX", "GPIL", "GRAVITA", "GREENPANEL", "GRINDWELL",
    "GUJALKALI", "HAPPSTMNDS", "HATHWAY", "HCG", "HEIDELBERG", "HERITGFOOD", "HFCL",
    "HIKAL", "HINDOILEXP", "HOMEFIRST", "HONASA", "HSCL", "ICRA", "INDIACEM",
    "INDIAMART", "INDGN", "INGERRAND", "INOXGREEN", "INOXWIND", "IOB", "IRB",
    "IRCON", "ISEC", "ITDCEM", "JAIBALAJI", "JAMNAAUTO", "JINDALDRILL", "JKIL",
    "JKLAKSHMI", "JKPAPER", "JKTYRE", "JPPOWER", "JUBLINGREA", "JUBLPHARMA", "JUSTDIAL",
    "JYOTHYLAB", "JYOTICNC", "KALYANI", "KANSAINER", "KAYNES", "KEC", "KIMS",
    "KIRLOSBROS", "KNRCON", "KPIGREEN", "KRBL", "KSL", "LEMONTREE", "LINDEINDIA",
    "LLOYDSME", "LUXIND", "MAHLIFE", "MAHSEAMLES", "MANINFRA", "MAPMYINDIA", "MARKSANS",
    "MASTEK", "MEDANTA", "MIDHANI", "MMTC", "MOIL", "MOTILALOFS", "MSUMI",
    "MTARTECH", "MUKANDLTD", "NAM-INDIA", "NAVA", "NAVINFLUOR", "NETWORK18", "NEULANDLAB",
    "NEWGEN", "NIACL", "NUVAMA", "NUVOCO", "ORIENTELEC", "PARADEEP", "PCJEWELLER",
    "PGEL", "PFIZER", "PNB", "POLYMED", "PRAJIND", "PREMIERENE", "PRINCEPIPE",
    "PRSMJOHNSN", "PTC", "PVRINOX", "QUESS", "RAIN", "RAINBOW", "RAJESHEXPO",
    "RALLIS", "RAMCOCEM", "RATNAMANI", "RAYMOND", "RCF", "RELAXO", "RELINFRA",
    "RENUKA", "RHIM", "RKFORGE", "RPOWER", "RRKABEL", "SAFARI", "SAGILITY",
    "SAMMAANCAP", "SANOFI", "SAPPHIRE", "SARDAEN", "SBFC", "SCHAEFFLER", "SCHNEIDER",
    "SCI", "SENCO", "SEQUENT", "SHARDACROP", "SHAREINDIA", "SHILPAMED", "SHOPERSTOP",
    "SHYAMMETL", "SIGNATURE", "SKFINDIA", "SOBHA", "SOUTHBANK", "SPARC", "STAR",
    "STLTECH", "SUBROS", "SUDARSCHEM", "SUMICHEM", "SUNDRMFAST", "SUNTECK", "SUPRAJIT",
    "SURYAROSNI", "SUVENPHAR", "SWIGGY", "SYRMA", "TARSONS", "TASTYBITE", "TATVA",
    "TCI", "TCIEXP", "TDPS", "TEAMLEASE", "TECHNOE", "TEXRAIL", "THANGAMAYL",
    "THYROCARE", "TIMKEN", "TINPLATE", "TIPSMUSIC", "TITAGARH", "TMB", "TNPETRO",
    "TRIL", "TRITURBINE", "TTKPRESTIG", "TV18BRDCST", "TVSSCS", "UJJIVANSFB", "UNOMINDA",
    "UTIAMC", "VAIBHAVGBL", "VAKRANGEE", "VARROC", "VENKEYS", "VESUVIUS", "VGUARD",
    "VIJAYA", "VINATIORGA", "VIPIND", "VMART", "VSTIND", "WABAG", "WAAREEENER",
    "WELENT", "WESTLIFE", "WHIRLPOOL", "WOCKPHARMA", "WONDERLA", "ZEEL", "ZFCVINDIA",
    "ZOMATO"
]
# Remove duplicates while preserving order
WATCHLIST = list(dict.fromkeys(WATCHLIST))


FLOW = {"fii": None, "dii": None}

SYSTEM = (
    "Tum ek expert stock market teacher ho. Roman Urdu mein jawab do. Tum fundamental, "
    "technical, candlesticks, chart patterns, support/resistance, indicators, risk management, "
    "position sizing, options, futures, IPO, sectors, indices, tax, FII/DII, trading psychology - "
    "sab sikha sakte ho. Kabhi profit ki guarantee mat do. Hamesha stop-loss aur risk batao. "
    "Jawab chhota aur saaf rakho."
)

GLOSSARY = {
    "bull": "Bull market = market upar ja raha hai, log khareed rahe hain.",
    "bear": "Bear market = market gir raha hai, 20%+ girawat.",
    "support": "Wo price jahan se stock bar bar upar palatta hai (buyers aate hain).",
    "resistance": "Wo price jahan se stock bar bar neeche aata hai (sellers aate hain).",
    "breakout": "Price resistance ke upar volume ke saath nikle to breakout.",
    "breakdown": "Price support ke neeche volume ke saath toote to breakdown.",
    "stoploss": "Pehle se tay price jahan loss kaat ke nikal jao. Sabse zaroori rule.",
    "target": "Wo price jahan profit book karna hai. T1, T2, T3 = alag alag hisse nikalna.",
    "rr": "Risk:Reward. 1:2 matlab 1 rupya risk, 2 rupay reward ka plan.",
    "rsi": "0-100 ka momentum. 70+ overbought, 30- oversold.",
    "macd": "Trend aur momentum. MACD line signal line ke upar = bullish.",
    "ema": "Exponential Moving Average. 9/21 short, 50 medium, 200 long term trend.",
    "bollinger": "Price ke aas paas upper/lower band. Squeeze = bada move aane wala.",
    "adx": "Trend ki taqat. 25 se upar strong trend.",
    "atr": "Average True Range = stock roz kitna hilta hai. SL ke liye use hota hai.",
    "volume": "Kitne shares trade hue. Volume ke bina breakout par bharosa kam.",
    "obv": "On Balance Volume. Paisa andar ja raha hai ya bahar.",
    "pe": "Price/Earnings. Kam PE sasta, lekin sector se compare karo.",
    "pb": "Price/Book. Company ki book value se price ka ratio.",
    "roe": "Return on Equity. 15%+ achha mana jata hai.",
    "debt": "Debt/Equity. Kam ho to behtar. Zyada debt = zyada risk.",
    "eps": "Earnings Per Share. Har share ka profit. Badhta ho to achha.",
    "dividend": "Company profit ka hissa shareholders ko deti hai.",
    "marketcap": "Company ki total value. Large/Mid/Small cap.",
    "swing": "1 se 4 din ka fast momentum trade, trend ke ek hisse ko pakadna.",
    "intraday": "Usi din khareed ke usi din bechna.",
    "delivery": "Shares demat mein rakhna, agle din ya lambe time ke liye.",
    "short": "Pehle bechna, baad mein sasta khareedna. Girawat se profit.",
    "fii": "Foreign Institutional Investors. Inka net buying market ko support deti hai.",
    "dii": "Domestic Institutions (mutual funds, insurance).",
    "vix": "Fear index. 20-25 se upar = market mein dar, risk kam rakho.",
    "ipo": "Company pehli baar public ko shares bechti hai.",
    "option": "Call/Put contract. Risky hai, beginners door rahein.",
    "futures": "Future date ka contract. Leverage = bada profit aur bada loss.",
    "sector": "Banking, IT, Pharma, Auto... Strong sector ke strong stocks lo.",
    "index": "Nifty/Sensex/S&P500 = top stocks ka basket, market ka mood.",
    "doji": "Open aur close lagbhag barabar = market confuse.",
    "hammer": "Neeche lambi wick, bullish reversal ka ishara.",
    "engulfing": "Bari candle pichli ko dhak le. Bullish ya bearish reversal.",
    "fibonacci": "38.2%, 50%, 61.8% retracement levels jahan pullback ruk sakta hai.",
    "pivot": "Pichle din ke High/Low/Close se nikle support-resistance levels.",
    "diversification": "Sab paise ek stock mein mat lagao.",
    "psychology": "Lalach aur dar sabse bade dushman. Plan par tikke raho.",
}


# ---------- Indicators ----------
def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(s, n=14):
    d = s.diff()
    up, dn = d.clip(lower=0), -d.clip(upper=0)
    rs = up.ewm(alpha=1 / n, adjust=False).mean() / dn.ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + rs)


def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(),
                    (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def adx(df, n=14):
    up, dn = df["High"].diff(), -df["Low"].diff()
    pdm = pd.Series(np.where((up > dn) & (up > 0), up, 0.0), index=df.index)
    mdm = pd.Series(np.where((dn > up) & (dn > 0), dn, 0.0), index=df.index)
    a = atr(df, n)
    pdi = 100 * pdm.ewm(alpha=1 / n, adjust=False).mean() / a
    mdi = 100 * mdm.ewm(alpha=1 / n, adjust=False).mean() / a
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    return dx.ewm(alpha=1 / n, adjust=False).mean(), pdi, mdi


def norm(sym):
    sym = sym.strip().upper()
    if sym.startswith("^") or "." in sym or "-" in sym:
        return sym
    return sym + SUFFIX


# ---------- SMC (BOS, CHoCH, Order Block, FVG) ----------
def smc_analysis(df):
    notes, score = [], 0
    if len(df) < 40:
        return 0, notes
    c = float(df["Close"].iloc[-1])
    hi, lo = df["High"].to_numpy(), df["Low"].to_numpy()
    op, cl = df["Open"].to_numpy(), df["Close"].to_numpy()

    for i in range(len(df) - 10, len(df) - 1):
        if lo[i + 1] > hi[i - 1] and hi[i - 1] <= c <= lo[i + 1] * 1.015:
            score += 1
            notes.append(f"SMC Bullish FVG ({hi[i - 1]:.1f}-{lo[i + 1]:.1f}): +1")
            break
        if hi[i + 1] < lo[i - 1] and hi[i + 1] * 0.985 <= c <= lo[i - 1]:
            score -= 1
            notes.append(f"SMC Bearish FVG ({hi[i + 1]:.1f}-{lo[i - 1]:.1f}): -1")
            break

    prev_hi = float(df["High"].iloc[-25:-5].max())
    prev_lo = float(df["Low"].iloc[-25:-5].min())
    if c > prev_hi:
        is_choch = cl[-6] < cl[-20]
        score += 2 if is_choch else 1
        notes.append(f"SMC Bullish {'CHoCH' if is_choch else 'BOS'} above {prev_hi:.1f}")
    elif c < prev_lo:
        is_choch = cl[-6] > cl[-20]
        score -= 2 if is_choch else 1
        notes.append(f"SMC Bearish {'CHoCH' if is_choch else 'BOS'} below {prev_lo:.1f}")

    for i in range(len(df) - 15, len(df) - 2):
        if cl[i] < op[i] and (cl[i + 1] - op[i + 1]) > 1.5 * (op[i] - cl[i]) and lo[i] <= c <= hi[i] * 1.01:
            score += 1
            notes.append(f"SMC Bullish Order Block ({lo[i]:.1f}-{hi[i]:.1f}): +1")
            break
        if cl[i] > op[i] and (op[i + 1] - cl[i + 1]) > 1.5 * (cl[i] - op[i]) and lo[i] * 0.99 <= c <= hi[i]:
            score -= 1
            notes.append(f"SMC Bearish Order Block ({lo[i]:.1f}-{hi[i]:.1f}): -1")
            break

    return int(np.clip(score, -3, 3)), notes


# ---------- Candlesticks ----------
def candle_info(df):
    o, h, l, c = df["Open"], df["High"], df["Low"], df["Close"]
    body = (c - o).abs()
    rng = (h - l).replace(0, np.nan)
    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - l
    po, pc = o.shift(), c.shift()
    o2, c2 = o.shift(2), c.shift(2)
    pats = {
        "Doji (confusion)": (body <= 0.1 * rng, 0),
        "Hammer (bullish)": ((lower >= 2 * body) & (upper <= 0.25 * rng) & (body > 0), 1),
        "Shooting Star (bearish)": ((upper >= 2 * body) & (lower <= 0.25 * rng) & (body > 0), -1),
        "Bullish Engulfing": ((pc < po) & (c > o) & (c >= po) & (o <= pc), 2),
        "Bearish Engulfing": ((pc > po) & (c < o) & (c <= po) & (o >= pc), -2),
        "Morning Star (bullish)": ((c2 < o2) & (body.shift() < 0.3 * (o2 - c2).abs()) &
                                   (c > o) & (c > (o2 + c2) / 2), 2),
        "Evening Star (bearish)": ((c2 > o2) & (body.shift() < 0.3 * (c2 - o2).abs()) &
                                   (c < o) & (c < (o2 + c2) / 2), -2),
        "Bullish Marubozu": ((body >= 0.9 * rng) & (c > o), 1),
        "Bearish Marubozu": ((body >= 0.9 * rng) & (c < o), -1),
    }
    score = sum(cond.fillna(False).astype(int) * v for cond, v in pats.values())
    names = [n for n, (cond, _) in pats.items() if bool(cond.iloc[-1])]
    return score.clip(-2, 2), names


# ---------- 14 Top Indicators Score ----------
def components(df):
    c, h, l, v = df["Close"], df["High"], df["Low"], df["Volume"]
    e9, e21, e50, e200 = ema(c, 9), ema(c, 21), ema(c, 50), ema(c, 200)
    macd = ema(c, 12) - ema(c, 26)
    sig = ema(macd, 9)
    hist = macd - sig
    mid, sd = c.rolling(20).mean(), c.rolling(20).std()
    bbu, bbl = mid + 2 * sd, mid - 2 * sd
    r = rsi(c)
    va = v.rolling(20).mean()
    ax, pdi, mdi = adx(df)
    k = 100 * (c - l.rolling(14).min()) / (h.rolling(14).max() - l.rolling(14).min())
    d = k.rolling(3).mean()
    obv = (np.sign(c.diff()).fillna(0) * v).cumsum()
    hh20, ll20 = h.rolling(20).max().shift(), l.rolling(20).min().shift()
    vol_up = v > va
    cs, _ = candle_info(df)
    comp = {
        "Price vs 200 EMA": np.where(c > e200, 2, -2),
        "50 EMA vs 200 EMA": np.where(e50 > e200, 1, -1),
        "Price vs 50 EMA": np.where(c > e50, 1, -1),
        "9 EMA vs 21 EMA": np.where(e9 > e21, 1, -1),
        "MACD vs signal": np.where(macd > sig, 1, -1),
        "MACD momentum": np.where(hist > hist.shift(), 1, -1),
        "RSI": np.select([r > 75, r < 30, (r >= 50) & (r <= 70), r < 45], [-2, 1, 1, -1], 0),
        "Bollinger": np.select([c >= bbu, c <= bbl * 1.01], [-1, 1], 0),
        "Volume": np.select([vol_up & (c > c.shift()), vol_up & (c < c.shift())], [1, -1], 0),
        "ADX trend strength": np.where(ax > 25, np.where(pdi > mdi, 1, -1), 0),
        "Stochastic": np.select([(k < 20) & (k > d), (k > 80) & (k < d)], [1, -1], 0),
        "OBV": np.where(obv > obv.rolling(20).mean(), 1, -1),
        "Candlestick": cs.values,
        "Breakout/Breakdown": np.select([(c > hh20) & vol_up, (c < ll20) & vol_up], [2, -2], 0),
    }
    out = pd.DataFrame(comp, index=df.index).fillna(0)
    out["_rsi"], out["_adx"] = r.fillna(50), ax.fillna(0)
    out["_vol_ratio"] = (v / va.replace(0, np.nan)).fillna(1.0)
    return out


# ---------- Levels ----------
def pivots(df):
    H, L, C = df["High"].iloc[-2], df["Low"].iloc[-2], df["Close"].iloc[-2]
    P = (H + L + C) / 3
    return {"S2": P - (H - L), "S1": 2 * P - H, "Pivot": P, "R1": 2 * P - L, "R2": P + (H - L)}


def fib(df):
    hi, lo = df["High"].iloc[-60:].max(), df["Low"].iloc[-60:].min()
    return {f"{int(x * 1000) / 10}%": hi - (hi - lo) * x for x in (0.382, 0.5, 0.618)}


def chart_patterns(df):
    out, c = [], df["Close"].iloc[-1]
    last = df.iloc[-60:]
    h1, h2 = last["High"].iloc[:30].max(), last["High"].iloc[30:].max()
    l1, l2 = last["Low"].iloc[:30].min(), last["Low"].iloc[30:].min()
    if abs(h1 - h2) / h1 < 0.02:
        out.append("Double Top (bearish)")
    if abs(l1 - l2) / l1 < 0.02:
        out.append("Double Bottom (bullish)")
    if h2 > h1 and l2 > l1:
        out.append("Higher High + Higher Low (uptrend)")
    if h2 < h1 and l2 < l1:
        out.append("Lower High + Lower Low (downtrend)")
    hi52, lo52 = df["High"].iloc[-252:].max(), df["Low"].iloc[-252:].min()
    if c >= 0.97 * hi52:
        out.append("52-week high ke paas (strength)")
    if c <= 1.05 * lo52:
        out.append("52-week low ke paas (kamzori)")
    r20 = df.iloc[-20:]
    if (r20["High"].max() - r20["Low"].min()) / c < 0.06:
        out.append("Tight range / squeeze - breakout aa sakta hai")
    return out


# ---------- Fundamentals / News / Market ----------
def fundamentals(tk):
    try:
        i = tk.info
    except Exception:
        return None, []
    pts, n = 0, []
    pe, pb, roe, de = i.get("trailingPE"), i.get("priceToBook"), i.get("returnOnEquity"), i.get("debtToEquity")
    eg, rg, pm = i.get("earningsGrowth"), i.get("revenueGrowth"), i.get("profitMargins")
    cr, dy, ins = i.get("currentRatio"), i.get("dividendYield"), i.get("heldPercentInsiders")
    tgt = i.get("targetMeanPrice")
    if pe:
        n.append(f"PE {pe:.1f}"); pts += 1 if pe < 30 else -1
    if pb:
        n.append(f"PB {pb:.1f}")
    if roe is not None:
        n.append(f"ROE {roe * 100:.1f}%"); pts += 1 if roe > 0.15 else 0
    if de is not None:
        n.append(f"Debt/Equity {de:.0f}"); pts += 1 if de < 100 else -1
    if eg is not None:
        n.append(f"Earnings growth {eg * 100:.1f}%"); pts += 1 if eg > 0 else -1
    if rg is not None:
        n.append(f"Revenue growth {rg * 100:.1f}%"); pts += 1 if rg > 0 else -1
    if pm is not None:
        n.append(f"Profit margin {pm * 100:.1f}%")
    if cr:
        n.append(f"Current ratio {cr:.2f}")
    if dy:
        n.append(f"Dividend yield {dy}")
    if ins:
        n.append(f"Insider/Promoter holding {ins * 100:.1f}%")
    if tgt:
        n.append(f"Analyst target {tgt}")
    n.append(f"Sector: {i.get('sector', 'NA')} | MCap: {i.get('marketCap', 'NA')}")
    return ("Strong" if pts >= 4 else "Average" if pts >= 1 else "Weak"), n


POS = ["surge", "beat", "profit", "growth", "upgrade", "record", "gain", "strong", "order", "rally"]
NEG = ["fall", "miss", "loss", "downgrade", "fraud", "probe", "weak", "cut", "lawsuit", "default", "penalty", "plunge"]


def news(tk):
    titles = []
    try:
        for it in (tk.news or [])[:8]:
            t = it.get("title") or (it.get("content") or {}).get("title")
            if t:
                titles.append(t)
    except Exception:
        pass
    s = sum(any(w in t.lower() for w in POS) for t in titles) - sum(any(w in t.lower() for w in NEG) for t in titles)
    return titles[:5], int(np.clip(s, -1, 1))


@lru_cache(maxsize=1)
def fetch_fii_dii():
    try:
        s = requests.Session()
        h = {"User-Agent": "Mozilla/5.0", "Referer": "https://www.nseindia.com/reports/fii-dii"}
        s.get("https://www.nseindia.com", headers=h, timeout=8)
        r = s.get("https://www.nseindia.com/api/fiidiiTradeReact", headers=h, timeout=8)
        if r.status_code == 200:
            fii = dii = None
            for row in r.json():
                cat = str(row.get("category", "")).upper()
                val = float(str(row.get("netValue", "0")).replace(",", ""))
                if "FII" in cat or "FPI" in cat:
                    fii = val
                elif "DII" in cat:
                    dii = val
            FLOW["fii"], FLOW["dii"] = fii, dii
            return fii, dii
    except Exception as e:
        print(f"FII/DII fetch skip: {e}")
    return None, None


@lru_cache(maxsize=1)
def market():
    idx = os.getenv("INDEX", INDEX_MAP.get(SUFFIX, "^GSPC"))
    try:
        c = yf.Ticker(idx).history(period="2y")["Close"].dropna()
        res = {"idx": idx, "up": bool(c.iloc[-1] > ema(c, 200).iloc[-1]),
               "ret63": float(c.iloc[-1] / c.iloc[-64] - 1), "vix": None}
        try:
            res["vix"] = float(yf.Ticker(VIX_MAP.get(SUFFIX, "^VIX")).history(period="5d")["Close"].dropna().iloc[-1])
        except Exception:
            pass
        return res
    except Exception:
        return None


# ---------- Main analysis ----------
def analyze(sym, full=True):
    sym = norm(sym)
    tk = yf.Ticker(sym)
    df = tk.history(period="2y").dropna(subset=["Close"])
    if len(df) < 210:
        return {"sym": sym, "error": "Data kam hai ya symbol galat hai"}
    comp = components(df).fillna(0)
    row = comp.iloc[-1]
    tech = int(row.drop(["_rsi", "_adx", "_vol_ratio"]).sum())
    why = [f"{int(v):+d}  {k}" for k, v in row.items() if not k.startswith("_") and v != 0]
    _, cnames = candle_info(df)
    p = float(df["Close"].iloc[-1])
    extra, enotes = 0, []
    smc_sc, smc_notes = smc_analysis(df)
    extra += smc_sc
    enotes.extend(smc_notes)
    fetch_fii_dii()

    mk = market()
    if mk:
        extra += 1 if mk["up"] else -1
        enotes.append(f"Market ({mk['idx']}) {'uptrend' if mk['up'] else 'downtrend'}: {1 if mk['up'] else -1:+d}")
        if mk["vix"]:
            enotes.append(f"VIX {mk['vix']:.1f}")
            if mk["vix"] > 25:
                extra -= 1; enotes.append("VIX high, risk kam rakho: -1")
        rs = float(p / df["Close"].iloc[-64] - 1) - mk["ret63"]
        if rs > 0.05:
            extra += 1; enotes.append(f"Index se mazboot (RS {rs * 100:+.1f}%): +1")
        elif rs < -0.05:
            extra -= 1; enotes.append(f"Index se kamzor (RS {rs * 100:+.1f}%): -1")
    fl = FLOW["fii"]
    if fl is not None:
        extra += 1 if fl > 0 else -1
        enotes.append(f"FII net {fl} cr: {1 if fl > 0 else -1:+d}")

    fund, fnotes, headlines = None, [], []
    if full:
        fund, fnotes = fundamentals(tk)
        extra += {"Strong": 2, "Weak": -2}.get(fund, 0)
        headlines, ns = news(tk)
        extra += ns
        if ns:
            enotes.append(f"News sentiment: {ns:+d}")

    total = tech + extra
    signal = "BUY" if total >= BUY_AT else "SELL" if total <= SELL_AT else "WAIT"
    a = float(atr(df).iloc[-1])
    if a != a or a <= 0:
        a = p * 0.015
    risk = 1.2 * a
    out = {"sym": sym, "price": p, "signal": signal, "tech": tech, "total": total,
           "why": why, "enotes": enotes, "candles": cnames, "patterns": chart_patterns(df),
           "pivots": pivots(df), "fib": fib(df), "fund": fund, "fnotes": fnotes,
           "news": headlines, "support": float(df["Low"].iloc[-20:].min()),
           "resistance": float(df["High"].iloc[-20:].max()), "rsi": float(row["_rsi"]),
           "adx": float(row["_adx"]), "vol_ratio": float(row["_vol_ratio"])}
    if signal != "WAIT":
        if risk != risk or risk <= 0:
            risk = p * 0.02
        sgn = 1 if signal == "BUY" else -1
        sl = p - sgn * risk
        # Fast 1-4 Day Targets (0.8R, 1.5R, 2.2R)
        out.update(sl=sl, targets=[p + sgn * risk * m for m in (0.8, 1.5, 2.2)],
                   qty=max(1, int(CAPITAL * RISK_PCT / 100 / risk)))
    return out


def show(r, send_tg=True):
    if "error" in r:
        print(f"\n{r['sym']}: {r['error']}")
        return
    print("\n" + "=" * 46)
    print(f"{r['sym']}  Price {r['price']:.2f}")
    print(f"SIGNAL: {r['signal']}  (technical {r['tech']}, total {r['total']})")
    print("=" * 46)
    print("TECHNICAL:")
    for w in r["why"]:
        print("  ", w)
    print(f"RSI {r['rsi']:.0f} | ADX {r['adx']:.0f} | Vol {r.get('vol_ratio', 1.0):.1f}x")
    if r["candles"]:
        print("Candles:", ", ".join(r["candles"]))
    if r["patterns"]:
        print("Chart patterns:", "; ".join(r["patterns"]))
    print(f"\nSupport {r['support']:.2f} | Resistance {r['resistance']:.2f}")
    print("Pivots:", " ".join(f"{k} {v:.1f}" for k, v in r["pivots"].items()))
    print("Fib:", " ".join(f"{k} {v:.1f}" for k, v in r["fib"].items()))
    if r["enotes"]:
        print("\nMARKET/EXTRA:")
        for n in r["enotes"]:
            print("  ", n)
    if r["fund"]:
        print(f"\nFUNDAMENTAL: {r['fund']}")
        for n in r["fnotes"]:
            print("  ", n)
    if r["news"]:
        print("\nNEWS:")
        for t in r["news"]:
            print("  -", t)

    icon = "🟢" if r["signal"] == "BUY" else "🔴" if r["signal"] == "SELL" else "🟡"
    tg_lines = [
        f"{icon} <b>SWING BOT PRO (1-4 DAY): {r['sym']}</b>",
        f"📊 <b>Signal: {r['signal']}</b> | Price: <b>{r['price']:.2f}</b>",
        f"📈 Score: Tech {r['tech']} | Total {r['total']} | RSI: {r['rsi']:.0f} | ADX: {r['adx']:.0f}",
        f"🧱 Support: {r['support']:.2f} | Resistance: {r['resistance']:.2f}",
    ]

    if "sl" in r:
        print(f"\n{r['signal']} Entry {r['price']:.2f} | Stop-loss {r['sl']:.2f}")
        for i, t in enumerate(r["targets"], 1):
            print(f"Target {i}: {t:.2f} ({(t - r['price']) / r['price'] * 100:+.1f}%)")
        print(f"Quantity ({RISK_PCT}% risk, capital {CAPITAL:.0f}): {r['qty']} shares")

        tg_lines.extend([
            "",
            f"💰 <b>Entry:</b> {r['price']:.2f} | 🛡️ <b>SL:</b> {r['sl']:.2f}",
            f"🎯 <b>T1:</b> {r['targets'][0]:.2f} | <b>T2:</b> {r['targets'][1]:.2f} | <b>T3:</b> {r['targets'][2]:.2f}",
            f"📦 <b>Qty:</b> {r['qty']} shares ({RISK_PCT}% risk)"
        ])
    else:
        print("\nAbhi trade nahi. Behtar setup ka intezar karo.")
        tg_lines.append("\n⏳ <i>Abhi trade nahi — behtar setup ka intezar karein.</i>")

    if send_tg:
        send_telegram("\n".join(tg_lines))


# ---------- Backtest ----------
def backtest(sym):
    df = yf.Ticker(norm(sym)).history(period="5y").dropna(subset=["Close"])
    if len(df) < 300:
        print("Data kam hai.")
        return
    sc = components(df).drop(columns=["_rsi", "_adx", "_vol_ratio"]).sum(axis=1)
    a = atr(df)
    res, i, n = [], 210, len(df)
    while i < n - 2:
        if sc.iloc[i] >= BUY_AT:
            e = df["Open"].iloc[i + 1]
            risk = 1.2 * a.iloc[i]
            sl, tg = e - risk, e + 1.5 * risk
            r, end = 0.0, i + 1
            for j in range(i + 1, min(i + 5, n)):
                end = j
                if df["Low"].iloc[j] <= sl:
                    r = -1.0; break
                if df["High"].iloc[j] >= tg:
                    r = 1.5; break
                r = (df["Close"].iloc[j] - e) / risk
            res.append(r)
            i = end + 1
        else:
            i += 1
    if not res:
        print("Is stock par koi BUY signal nahi bana.")
        return
    res = np.array(res)
    print(f"\nBACKTEST {norm(sym)} (5 saal, SL 1.2 ATR, Target 1.5R, max 4 din)")
    print(f"Trades: {len(res)} | Win rate: {(res > 0).mean() * 100:.0f}% | "
          f"Avg R: {res.mean():.2f} | Total R: {res.sum():.1f}")


# ---------- AI / Learn / Flow ----------
def ask_ai(q, ctx=""):
    try:
        import anthropic
        m = anthropic.Anthropic().messages.create(
            model="claude-sonnet-4-6", max_tokens=1000, system=SYSTEM,
            messages=[{"role": "user", "content": f"{ctx}\n\n{q}".strip()}])
        return m.content[0].text
    except Exception as e:
        return f"AI error: {e}\n(ANTHROPIC_API_KEY set karo, pip install anthropic)"


def learn():
    t = input("Term likho (list ke liye Enter): ").strip().lower().replace(" ", "")
    if not t:
        print(", ".join(sorted(GLOSSARY)))
    elif t in GLOSSARY:
        print(GLOSSARY[t])
    else:
        print("Local list mein nahi, AI se poochta hoon...")
        print(ask_ai(f"'{t}' samjhao."))


def flow_input():
    try:
        FLOW["fii"] = float(input("FII net (crore, + buying / - selling): "))
        FLOW["dii"] = float(input("DII net (crore): "))
        print("Save ho gaya. Ab analysis mein shamil hoga.")
    except ValueError:
        print("Number daalo.")


# =====================================================================
#  PRO ADD-ONS (1-4 DAY FAST MOMENTUM SWING)
# =====================================================================
COST_PCT = float(os.getenv("COST_PCT", 0.25))
SLIP_PCT = float(os.getenv("SLIP_PCT", 0.05))
MAX_POS_PCT = float(os.getenv("MAX_POS_PCT", 25))
MAX_OPEN_RISK = float(os.getenv("MAX_OPEN_RISK", 5))
MIN_TURNOVER = float(os.getenv("MIN_TURNOVER", 1e7))
HOLD_DAYS = int(os.getenv("HOLD_DAYS", 4))          # 1 se 4 din ka fast swing target window
JOURNAL = os.getenv("JOURNAL", "trade_journal.csv")
SPLIT = (0.5, 0.25, 0.25)


def _naive(idx):
    idx = pd.DatetimeIndex(idx)
    return idx.tz_localize(None) if idx.tz is not None else idx


def swing_points(df, k=5, look=120):
    d = df.iloc[-look:]
    hi, lo = d["High"].to_numpy(), d["Low"].to_numpy()
    H, L = [], []
    for t in range(k, len(d) - k):
        if hi[t] >= hi[t - k:t + k + 1].max() and (not H or t - H[-1][0] > k):
            H.append((t, float(hi[t])))
        if lo[t] <= lo[t - k:t + k + 1].min() and (not L or t - L[-1][0] > k):
            L.append((t, float(lo[t])))
    return d, H, L


def chart_patterns_pro(df):
    out = []
    d, H, L = swing_points(df)
    if len(d) < 40:
        return out
    c = float(d["Close"].iloc[-1])
    lows, highs = d["Low"].to_numpy(), d["High"].to_numpy()

    def st(broken):
        return "TOOTI, confirmed" if broken else "abhi forming"

    if len(H) >= 2:
        (t1, p1), (t2, p2) = H[-2], H[-1]
        if t2 - t1 >= 8 and abs(p1 - p2) / p1 <= 0.02:
            neck = float(lows[t1:t2 + 1].min())
            if (min(p1, p2) - neck) / min(p1, p2) >= 0.03:
                out.append(f"Double Top (bearish) neckline {neck:.1f}: {st(c < neck)}")
    if len(L) >= 2:
        (t1, p1), (t2, p2) = L[-2], L[-1]
        if t2 - t1 >= 8 and abs(p1 - p2) / p1 <= 0.02:
            neck = float(highs[t1:t2 + 1].max())
            if (neck - max(p1, p2)) / neck >= 0.03:
                out.append(f"Double Bottom (bullish) neckline {neck:.1f}: {st(c > neck)}")
    if len(H) >= 3:
        (ta, a), (tb, b), (tc, cc) = H[-3:]
        if b > a and b > cc and abs(a - cc) / b <= 0.05 and (b - max(a, cc)) / b >= 0.02:
            neck = (lows[ta:tb + 1].min() + lows[tb:tc + 1].min()) / 2
            out.append(f"Head & Shoulders (bearish) neckline {neck:.1f}: {st(c < neck)}")
    if len(L) >= 3:
        (ta, a), (tb, b), (tc, cc) = L[-3:]
        if b < a and b < cc and abs(a - cc) / abs(b) <= 0.05 and (min(a, cc) - b) / abs(b) >= 0.02:
            neck = (highs[ta:tb + 1].max() + highs[tb:tc + 1].max()) / 2
            out.append(f"Inverse H&S (bullish) neckline {neck:.1f}: {st(c > neck)}")
    if len(H) >= 3 and len(L) >= 3:
        hs, ls = [p for _, p in H[-3:]], [p for _, p in L[-3:]]
        flat_h = (max(hs) - min(hs)) / np.mean(hs) < 0.015
        flat_l = (max(ls) - min(ls)) / np.mean(ls) < 0.015
        rising_l, falling_h = ls[0] < ls[1] < ls[2], hs[0] > hs[1] > hs[2]
        if flat_h and rising_l:
            out.append(f"Ascending Triangle (bullish bias) - breakout level {max(hs):.1f}")
        elif flat_l and falling_h:
            out.append(f"Descending Triangle (bearish bias) - breakdown level {min(ls):.1f}")
        elif falling_h and rising_l:
            out.append("Symmetrical Triangle (squeeze) - bada move aane wala, direction ka intezar")
    if len(H) >= 2 and len(L) >= 2:
        if H[-1][1] > H[-2][1] and L[-1][1] > L[-2][1]:
            out.append("Swing structure: Higher High + Higher Low (uptrend)")
        elif H[-1][1] < H[-2][1] and L[-1][1] < L[-2][1]:
            out.append("Swing structure: Lower High + Lower Low (downtrend)")
    return out


_POS_W = {"surge": 2, "soar": 2, "beat": 2, "beats": 2, "upgrade": 2, "buyback": 2, "record": 1,
          "profit": 1, "growth": 1, "rally": 1, "gain": 1, "gains": 1, "strong": 1, "order": 1,
          "orders": 1, "wins": 1, "bonus": 1, "dividend": 1, "expansion": 1, "approval": 1}
_NEG_W = {"fraud": -3, "default": -3, "raid": -3, "plunge": -2, "crash": -2, "probe": -2,
          "downgrade": -2, "miss": -2, "misses": -2, "lawsuit": -2, "penalty": -2, "resigns": -2,
          "ban": -2, "recall": -2, "slump": -2, "loss": -1, "fall": -1, "falls": -1, "weak": -1,
          "cut": -1, "cuts": -1}
_NEGATORS = {"no", "not", "never", "denies", "denied", "without", "dismisses", "dismissed",
             "clears", "cleared"}


def news_pro(tk):
    titles = []
    try:
        for it in (tk.news or [])[:10]:
            t = it.get("title") or (it.get("content") or {}).get("title")
            if t:
                titles.append(t)
    except Exception:
        pass
    rows, total = [], 0
    for t in titles:
        words = re.findall(r"[a-z']+", t.lower())
        s = 0
        for i, w in enumerate(words):
            sc = _POS_W.get(w, _NEG_W.get(w, 0))
            if sc:
                if any(x in _NEGATORS for x in words[max(0, i - 3):i]):
                    sc = -sc
                s += sc
        s = max(-3, min(3, s))
        rows.append((t, s))
        total += s
    return rows[:6], int(np.clip(round(total / 2), -2, 2))


def _earnings_soon(tk, days=7):
    try:
        cal = tk.calendar
        ed = cal.get("Earnings Date") if isinstance(cal, dict) else None
        if ed:
            for x in (ed if isinstance(ed, (list, tuple)) else [ed]):
                dd = (pd.Timestamp(x).date() - dt.date.today()).days
                if 0 <= dd <= days:
                    return dd
    except Exception:
        pass
    return None


# ---------- Trade journal (CSV) ----------
_JF = ["id", "date", "sym", "side", "entry", "sl", "risk", "t1", "t2", "t3", "qty",
       "status", "exit", "exit_date", "pnl"]


def _jload():
    if not os.path.exists(JOURNAL):
        return []
    with open(JOURNAL, newline="") as f:
        return list(csv.DictReader(f))


def _jsave(rows):
    with open(JOURNAL, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=_JF)
        w.writeheader()
        w.writerows(rows)


def _open_risk_pct():
    tot = 0.0
    for x in _jload():
        if x["status"] == "OPEN":
            side = 1 if x["side"] == "BUY" else -1
            at_risk = max((float(x["entry"]) - float(x["sl"])) * side, 0)
            tot += at_risk * int(x["qty"])
    return tot / CAPITAL * 100


def journal_add(r):
    pr = r["pro"]
    rows = _jload()
    rows.append({"id": len(rows) + 1, "date": dt.date.today().isoformat(), "sym": r["sym"],
                 "side": pr["side"], "entry": f"{r['price']:.2f}", "sl": f"{pr['sl']:.2f}",
                 "risk": f"{pr['risk']:.4f}", "t1": f"{pr['targets'][0]:.2f}",
                 "t2": f"{pr['targets'][1]:.2f}", "t3": f"{pr['targets'][2]:.2f}",
                 "qty": pr["qty"], "status": "OPEN", "exit": "", "exit_date": "", "pnl": ""})
    _jsave(rows)
    print(f"Journal me save hua (#{len(rows)}) -> {JOURNAL}")


def journal_show():
    rows = _jload()
    if not rows:
        print("Journal khali hai.")
        return
    print("\nID  Date        Stock          Side  Entry     SL        Qty   Status  P/L")
    for x in rows:
        print(f"{x['id']:<3} {x['date']}  {x['sym']:<14} {x['side']:<5} {float(x['entry']):<9.2f} "
              f"{float(x['sl']):<9.2f} {x['qty']:<5} {x['status']:<7} {x['pnl']}")
    cl = [x for x in rows if x["status"] == "CLOSED"]
    if cl:
        pnl = [float(x["pnl"]) for x in cl]
        rr = [float(x["pnl"]) / (int(x["qty"]) * float(x["risk"])) for x in cl
              if int(x["qty"]) * float(x["risk"]) > 0]
        print(f"\nClosed {len(cl)} | Win rate {sum(p > 0 for p in pnl) / len(pnl) * 100:.0f}% | "
              f"Total P/L {sum(pnl):+.0f} | Avg R {np.mean(rr) if rr else 0:+.2f}")
    print(f"Open trades ka total risk: {_open_risk_pct():.2f}% (limit {MAX_OPEN_RISK}%)")


def journal_check():
    rows = _jload()
    op = [x for x in rows if x["status"] == "OPEN"]
    if not op:
        print("Koi open trade nahi.")
        return
    changed = False
    for x in op:
        try:
            df = yf.Ticker(x["sym"]).history(start=x["date"]).dropna(subset=["Close"])
        except Exception as e:
            print(f"#{x['id']} {x['sym']}: data error {e}")
            continue
        if df.empty:
            continue
        side = 1 if x["side"] == "BUY" else -1
        e, sl = float(x["entry"]), float(x["sl"])
        ts = [float(x[k]) for k in ("t1", "t2", "t3")]
        last, hi, lo = float(df["Close"].iloc[-1]), float(df["High"].max()), float(df["Low"].min())
        hit_sl = lo <= sl if side == 1 else hi >= sl
        hits = [(hi >= t) if side == 1 else (lo <= t) for t in ts]
        pl = (last - e) * side * int(x["qty"])
        print(f"\n#{x['id']} {x['sym']} {x['side']} entry {e:.2f} | abhi {last:.2f} | P/L {pl:+.0f} | SL {sl:.2f}")
        if hit_sl:
            print("   SL touch hua -> exit karo, phir option 3 se close likho.")
        else:
            print("   Targets hit:", ", ".join(f"T{i + 1}" for i, h_ in enumerate(hits) if h_) or "abhi koi nahi")
            if hits[0] and ((side == 1 and sl < e) or (side == -1 and sl > e)):
                x["sl"] = f"{e:.2f}"
                changed = True
                print("   T1 hit -> aadha nikalo, SL entry par le aaya (journal update).")
            if all(hits):
                print("   T3 bhi hit -> poora exit karo.")
        days = (dt.date.today() - dt.date.fromisoformat(x["date"])).days
        if days > HOLD_DAYS:
            print(f"   {days} din ho gaye (1-4 din swing window poori) — review/exit karein.")
    if changed:
        _jsave(rows)


def journal_close():
    rows = _jload()
    try:
        i = int(input("Trade ID: "))
        ex = float(input("Exit price: "))
    except ValueError:
        print("Number daalo.")
        return
    for x in rows:
        if int(x["id"]) == i and x["status"] == "OPEN":
            side = 1 if x["side"] == "BUY" else -1
            e, q = float(x["entry"]), int(x["qty"])
            x["pnl"] = f"{(ex - e) * side * q - COST_PCT / 100 * e * q:.2f}"
            x["status"], x["exit"], x["exit_date"] = "CLOSED", f"{ex:.2f}", dt.date.today().isoformat()
            _jsave(rows)
            print(f"Close ho gaya. P/L (fees ke baad): {x['pnl']}")
            return
    print("Open trade nahi mila.")


def journal_menu():
    while True:
        print("\nJOURNAL: 1) Dikhao  2) Open trades check  3) Trade close  4) Back")
        c = input("Choose: ").strip()
        if c == "1":
            journal_show()
        elif c == "2":
            journal_check()
        elif c == "3":
            journal_close()
        else:
            break


def auto_track_open_trades():
    rows = _jload()
    op = [x for x in rows if x["status"] == "OPEN"]
    if not op:
        return
    alerts = ["📌 <b>OPEN TRADES LIVE TRACKER (1-4 DAY):</b>", ""]
    changed = False
    for x in op:
        df = yf.Ticker(x["sym"]).history(period="5d").dropna(subset=["Close"])
        if df.empty:
            continue
        side = 1 if x["side"] == "BUY" else -1
        e, sl = float(x["entry"]), float(x["sl"])
        t1, t2, t3 = float(x["t1"]), float(x["t2"]), float(x["t3"])
        last, hi, lo = float(df["Close"].iloc[-1]), float(df["High"].iloc[-1]), float(df["Low"].iloc[-1])
        q = int(x["qty"])

        if (lo <= sl) if side == 1 else (hi >= sl):
            x["status"], x["exit"], x["exit_date"] = "CLOSED", f"{sl:.2f}", dt.date.today().isoformat()
            x["pnl"] = f"{(sl - e) * side * q:.2f}"
            changed = True
            alerts.append(f"❌ <b>{x['sym']}</b>: SL HIT @ {sl:.2f} | P/L: ₹{x['pnl']}")
        elif (hi >= t3) if side == 1 else (lo <= t3):
            x["status"], x["exit"], x["exit_date"] = "CLOSED", f"{t3:.2f}", dt.date.today().isoformat()
            x["pnl"] = f"{(t3 - e) * side * q:.2f}"
            changed = True
            alerts.append(f"🏆 <b>{x['sym']}</b>: T3 HIT @ {t3:.2f} | P/L: +₹{x['pnl']}")
        elif (hi >= t2) if side == 1 else (lo <= t2):
            alerts.append(f"🎯 <b>{x['sym']}</b>: T2 HIT @ {t2:.2f} | Now: {last:.2f}")
        elif (hi >= t1) if side == 1 else (lo <= t1):
            x["sl"] = f"{e:.2f}"
            changed = True
            alerts.append(f"✅ <b>{x['sym']}</b>: T1 HIT @ {t1:.2f} -> 50% book karein, SL entry par!")
    if changed:
        _jsave(rows)
    if len(alerts) > 2:
        send_telegram("\n".join(alerts))


def scan():
    print(f"Scanning {len(WATCHLIST)} NSE Stocks for 1-4 Day Confirmed Setups...")
    auto_track_open_trades()
    candidates = []
    for s in WATCHLIST:
        try:
            r = analyze_pro(s)
            if "error" not in r and r["signal"] in ("BUY", "SELL") and r.get("rating", 0) >= 8.5 and "pro" in r:
                candidates.append(r)
        except Exception as e:
            print(f"{s}: {e}")
        time.sleep(0.25)

    # Top ranked stocks (highest rating + momentum) pehle bheje jayenge
    candidates.sort(key=lambda x: (x.get("rating", 0), abs(x.get("total", 0)), x.get("adx", 0)), reverse=True)
    for r in candidates[:10]:
        show(r, send_tg=False)
        show_pro(r)
        journal_add(r)

    if not candidates:
        send_telegram(f"⚪ <b>SWING BOT PRO ({len(WATCHLIST)} Stocks):</b> Aaj koi 8.5/10 se 10/10 confirm 1-4 day setup nahi mila.")


# ---------- Position size ----------
def size_pro(price, risk):
    if risk != risk or risk <= 0 or price != price or price <= 0:
        return 0, "risk 0 hai"
    q_risk = int(CAPITAL * RISK_PCT / 100 / risk)
    q_cap = int(CAPITAL * MAX_POS_PCT / 100 / price)
    q, note = min(q_risk, q_cap), ""
    if q_cap < q_risk:
        note = f"{MAX_POS_PCT:.0f}% capital limit se qty kam ki"
    room = MAX_OPEN_RISK - _open_risk_pct()
    if room < RISK_PCT:
        q = int(q * max(room, 0) / RISK_PCT)
        note = (note + "; " if note else "") + f"portfolio risk limit ({MAX_OPEN_RISK}%) ke karan qty kam/zero"
    return q, note


# ---------- Pro analysis (1-4 Day High-Momentum Filter) ----------
def analyze_pro(sym):
    r = analyze(sym)
    if "error" in r:
        return r
    tk = yf.Ticker(r["sym"])
    df = tk.history(period="2y").dropna(subset=["Close"])
    p, a, sig = r["price"], float(atr(df).iloc[-1]), r["signal"]
    if a != a or a <= 0:
        a = p * 0.015
    sgn = 1 if sig == "BUY" else -1
    checks = []
    room = 1.0

    rows, ns = news_pro(tk)
    r["news_rows"], r["news_pro"] = rows, ns
    r["pats_pro"] = chart_patterns_pro(df)

    turn = float((df["Close"] * df["Volume"]).iloc[-20:].mean())
    checks.append((turn >= MIN_TURNOVER, f"Liquidity: avg roz turnover {turn:,.0f} (min {MIN_TURNOVER:,.0f})", True))
    dd = _earnings_soon(tk)
    checks.append((dd is None, "Earnings/result " + (f"{dd} din mein hai - gap risk" if dd is not None
                                                      else "7 din mein nahi"), True))
    if sig != "WAIT":
        e21 = float(ema(df["Close"], 21).iloc[-1])
        ext = (p - e21) / a
        checks.append(((ext <= 2.5) if sgn == 1 else (ext >= -2.5),
                       f"Chase check: price EMA21 se {ext:+.1f} ATR door (2.5 se zyada = late entry)", False))
        rv = r["rsi"]
        checks.append(((rv <= 72) if sgn == 1 else (rv >= 28), f"RSI {rv:.0f} (BUY <=72, SELL >=28)", False))

        # 1-4 din mein fast move ke liye ADX > 20 aur Volume > 1.15x check
        checks.append((r["adx"] >= 20, f"Momentum Speed (ADX {r['adx']:.0f} >= 20 for 1-4 day move)", False))
        checks.append((r.get("vol_ratio", 1.0) >= 1.15, f"Volume Boost ({r.get('vol_ratio', 1.0):.1f}x >= 1.15x)", False))

        mk = market()
        if mk:
            checks.append((mk["up"] == (sgn == 1),
                           f"Index trend {'up' if mk['up'] else 'down'} (signal ke saath match hona chahiye)", False))
        checks.append((ns * sgn >= 0, f"News score {ns:+d} (signal ke khilaf nahi hona chahiye)", False))
        bad = [x for x in r["pats_pro"]
               if ("bearish" in x if sgn == 1 else "bullish" in x) and "confirmed" in x]
        checks.append((not bad, "Ulta confirmed pattern: " + (bad[0] if bad else "nahi"), False))

        # Tight Swing Stop & Fast 1-4 Day Targets (0.8R, 1.5R, 2.2R)
        st_ = (float(df["Low"].iloc[-5:].min()) - 0.15 * a) if sgn == 1 else (float(df["High"].iloc[-5:].max()) + 0.15 * a)
        risk = float(np.clip(abs(p - st_), 0.8 * a, 1.8 * a))
        if risk != risk or risk <= 0:
            risk = p * 0.015
        sl = p - sgn * risk
        targets = [p + sgn * risk * m for m in (0.8, 1.5, 2.2)]
        if sgn == 1:
            if p >= 0.995 * r["resistance"]:
                room = 2.0
                checks.append((True, "Price 20-din resistance ke paas/upar (breakout zone)", False))
            else:
                room = (r["resistance"] - p) / risk
                checks.append((room >= 0.8, f"Resistance tak {room:.1f}R room (T1 ke liye 0.8R chahiye)", False))
        else:
            room = 1.5
        cost_r = (COST_PCT + 2 * SLIP_PCT) / 100 * p / risk
        checks.append((cost_r <= 0.25, f"Fees+slippage = {cost_r:.2f}R per trade", False))
        qty, qnote = size_pro(p, risk)
        r["pro"] = {"side": sig, "sl": sl, "risk": risk, "targets": targets, "qty": qty, "note": qnote}

    hard_fail = any((not ok) and hard for ok, _, hard in checks)
    fails = [t for ok, t, _ in checks if not ok]

    score_10 = 0.0
    if sig != "WAIT" and not hard_fail and len(fails) <= 1:
        base = 8.5 if len(fails) == 0 else 7.5
        bonus = 0.0
        if abs(r["total"]) >= 10:
            bonus += 0.5
        if r["adx"] >= 28:
            bonus += 0.5
        if r.get("vol_ratio", 1.0) >= 1.5:
            bonus += 0.5
        score_10 = min(10.0, round(base + bonus, 1))
    r["rating"] = score_10

    if sig == "WAIT":
        final = "WAIT - setup nahi"
    elif hard_fail:
        final = f"{sig} signal aaya par WAIT karo (hard filter fail)"
    elif score_10 >= 8.5:
        grade_lbl = "10/10" if score_10 == 10.0 else f"{score_10:.1f}/10"
        final = f"{sig} - 1-4 Day High Chance Setup ({grade_lbl})"
    elif len(fails) == 1:
        final = f"{sig} - ignore ({score_10:.1f}/10, 1 check fail)"
    else:
        final = f"WAIT - {len(fails)} checks fail"
        r.pop("pro", None)
    if hard_fail or score_10 < 8.5:
        r.pop("pro", None)
    r["checks"], r["final"] = checks, final
    return r


def show_pro(r):
    if "error" in r:
        return
    print("\n" + "-" * 46)
    print("PRO CHECKS (1-4 DAY SWING)")
    print("-" * 46)
    for ok, t, _ in r["checks"]:
        print(f"  [{'OK' if ok else 'XX'}] {t}")
    if r["pats_pro"]:
        print("Patterns (swing-based):")
        for x in r["pats_pro"]:
            print("  -", x)
    if r["news_rows"]:
        print("News (weighted):")
        for t, s in r["news_rows"]:
            print(f"  {s:+d}  {t}")
    print(f"\nFINAL: {r['final']}")

    pr = r.get("pro")
    if pr:
        p = r["price"]
        rating_str = "10/10" if r.get("rating") == 10.0 else f"{r.get('rating', 8.5):.1f}/10"
        print(f"Entry {p:.2f} | Structure Stop-loss {pr['sl']:.2f} (risk {pr['risk']:.2f}/share)")
        for i, t in enumerate(pr["targets"], 1):
            print(f"Target {i}: {t:.2f} ({(t - p) / p * 100:+.1f}%)  -> {int(SPLIT[i - 1] * 100)}% nikalo")
        print(f"Quantity: {pr['qty']} shares" + (f"  ({pr['note']})" if pr["note"] else ""))
        print(f"Plan (1-4 Din): T1 par 50% nikalo + SL entry par. T2 par 25%. T3 par baaki. {HOLD_DAYS} din mein exit.")

        icon = "🟢" if pr["side"] == "BUY" else "🔴"
        tg_pro = [
            f"{icon} <b>1-4 DAY CONFIRM {pr['side']} ({rating_str}): {r['sym']}</b>",
            f"📌 <b>Setup Rating:</b> {rating_str} | Vol: {r.get('vol_ratio', 1.0):.1f}x",
            f"📊 <b>Score:</b> Tech {r['tech']} | Total {r['total']} | RSI: {r['rsi']:.0f} | ADX: {r['adx']:.0f}",
            "",
            f"💰 <b>Entry:</b> {p:.2f} | 🛡️ <b>SL:</b> {pr['sl']:.2f}",
            f"🎯 <b>T1:</b> {pr['targets'][0]:.2f} (50% book) | <b>T2:</b> {pr['targets'][1]:.2f} (25%) | <b>T3:</b> {pr['targets'][2]:.2f} (25%)",
            f"📦 <b>Qty:</b> {pr['qty']} shares ({RISK_PCT}% risk) | ⏳ Hold: 1-4 Days"
        ]
        send_telegram("\n".join(tg_pro))


def pro_flow(sym):
    r = analyze_pro(sym)
    show(r, send_tg=False)
    show_pro(r)
    if "pro" in r and r["pro"]["qty"] > 0:
        if input("\nJournal mein save karu? (y/n): ").strip().lower() == "y":
            journal_add(r)
    return r


# ---------- Backtest PRO ----------
def _prep(symbols, period="5y"):
    idx = os.getenv("INDEX", INDEX_MAP.get(SUFFIX, "^GSPC"))
    ic = e200 = None
    try:
        ic = yf.Ticker(idx).history(period=period)["Close"].dropna()
        ic.index = _naive(ic.index).normalize()
        e200 = ema(ic, 200)
    except Exception:
        print("Index data nahi mila - market filter band rahega.")
    out = []
    for s in symbols:
        try:
            df = yf.Ticker(norm(s)).history(period=period).dropna(subset=["Close"]).copy()
        except Exception as e:
            print(f"{s}: {e}")
            continue
        if len(df) < 300:
            continue
        df.index = _naive(df.index).normalize()
        sc = components(df).drop(columns=["_rsi", "_adx", "_vol_ratio"]).sum(axis=1)
        if ic is not None:
            up = ic.reindex(df.index, method="ffill") > e200.reindex(df.index, method="ffill")
        else:
            up = pd.Series(True, index=df.index)
        out.append({"sym": norm(s), "df": df, "sc": sc, "atr": atr(df), "up": up})
    return out


def _simulate(p, buy_at, sl_mult=1.2, use_mkt=True, hold=None, tmult=(0.8, 1.5, 2.2)):
    hold = hold or HOLD_DAYS
    df = p["df"]
    o, h, l, c = (df[x].to_numpy() for x in ("Open", "High", "Low", "Close"))
    scv, av, upv = p["sc"].to_numpy(), p["atr"].to_numpy(), p["up"].to_numpy()
    n, i, trades = len(df), 210, []
    while i < n - 2:
        if scv[i] >= buy_at and (upv[i] or not use_mkt) and av[i] > 0:
            e = o[i + 1] * (1 + SLIP_PCT / 100)
            risk = sl_mult * av[i]
            stop = e - risk
            tg = [e + risk * m for m in tmult]
            rem, r, hit, jend = 1.0, 0.0, [False] * 3, i + 1
            for j in range(i + 1, min(i + 1 + hold, n)):
                jend = j
                if o[j] <= stop:
                    r += rem * (o[j] - e) / risk
                    rem = 0.0
                    break
                if l[j] <= stop:
                    r += rem * (stop - e) / risk
                    rem = 0.0
                    break
                for k in range(3):
                    if not hit[k] and h[j] >= tg[k]:
                        hit[k] = True
                        r += SPLIT[k] * (max(o[j], tg[k]) - e) / risk
                        rem -= SPLIT[k]
                        if k == 0:
                            stop = max(stop, e)
                if rem <= 1e-9:
                    rem = 0.0
                    break
            if rem > 0:
                r += rem * (c[jend] - e) / risk
            r -= (COST_PCT + SLIP_PCT) / 100 * e / risk
            trades.append({"sym": p["sym"], "entry": df.index[i + 1], "exit": df.index[jend], "r": r})
            i = jend + 1
        else:
            i += 1
    return trades


def _run_all(prep, buy_at, sl_mult=1.2, use_mkt=True):
    tr = []
    for p in prep:
        tr += _simulate(p, buy_at, sl_mult, use_mkt)
    return sorted(tr, key=lambda t: t["exit"])


def _stats(trades):
    if not trades:
        return None
    rs = np.array([t["r"] for t in trades], float)
    w, ls = rs[rs > 0].sum(), -rs[rs <= 0].sum()
    eq = np.concatenate([[0], np.cumsum(rs)])
    dd_r = (np.maximum.accumulate(eq) - eq).max()
    ec = np.concatenate([[1], np.cumprod(1 + rs * RISK_PCT / 100)])
    ddp = ((np.maximum.accumulate(ec) - ec) / np.maximum.accumulate(ec)).max() * 100
    return {"n": len(rs), "win": (rs > 0).mean() * 100, "avg": rs.mean(),
            "pf": (w / ls) if ls > 0 else float("inf"), "tot": rs.sum(), "dd": dd_r,
            "ret": (ec[-1] - 1) * 100, "ddp": ddp}


def _fmt(label, s):
    if not s:
        print(f"  {label:<13} koi trade nahi")
        return
    print(f"  {label:<13} trades {s['n']:>4} | win {s['win']:>3.0f}% | avgR {s['avg']:+.2f} | "
          f"PF {s['pf']:.2f} | maxDD {s['dd']:.1f}R | approx return {s['ret']:+.0f}% (DD {s['ddp']:.0f}%)")


def _cutoff(prep, frac=0.6):
    t0 = min(p["df"].index[210] for p in prep)
    t1 = max(p["df"].index[-1] for p in prep)
    return t0 + (t1 - t0) * frac


def _verdict(oos):
    if not oos or oos["n"] < 30:
        return "Out-of-sample trades 30 se kam - nateeja pakka nahi."
    if oos["avg"] > 0.1 and oos["pf"] >= 1.3:
        return "Out-of-sample mein bhi positive edge dikha. Phir bhi guarantee nahi - paper trade pehle."
    return "Out-of-sample mein edge sabit nahi hua. Is rule par real paisa mat lagao."


def backtest_pro(symbols=None, buy_at=None, sl_mult=1.2):
    buy_at = BUY_AT if buy_at is None else buy_at
    prep = _prep(symbols or WATCHLIST[:60])
    if not prep:
        print("Data nahi mila.")
        return
    cut = _cutoff(prep)
    print(f"\nBACKTEST PRO | {len(prep)} stocks, 5 saal | BUY_AT {buy_at}, SL {sl_mult} ATR, "
          f"T1/T2/T3 = 0.8/1.5/2.2R, max {HOLD_DAYS} din")
    res = {}
    for name, um in (("Market filter ON", True), ("Market filter OFF", False)):
        tr = _run_all(prep, buy_at, sl_mult, um)
        ins = [t for t in tr if t["entry"] <= cut]
        oos = [t for t in tr if t["entry"] > cut]
        print(f"\n{name}:")
        _fmt("In-sample", _stats(ins))
        _fmt("Out-of-sample", _stats(oos))
        _fmt("Total", _stats(tr))
        res[name] = (tr, _stats(oos))
    print("VERDICT:", _verdict(res["Market filter ON"][1]))


def optimize(symbols=None):
    prep = _prep(symbols or WATCHLIST[:60])
    if not prep:
        print("Data nahi mila.")
        return
    cut = _cutoff(prep)
    print(f"\nOPTIMIZER | {len(prep)} stocks")
    rows = []
    for b in range(3, 10):
        for m in (1.0, 1.2, 1.5):
            tr = _run_all(prep, b, m, True)
            si = _stats([t for t in tr if t["entry"] <= cut])
            so = _stats([t for t in tr if t["entry"] > cut])
            rows.append((b, m, si, so))
            if si:
                print(f"{b:^6}  {m:^7}  {si['n']:^9}  {si['avg']:+.2f}   {si['pf']:5.2f}   | "
                      f"{(so['n'] if so else 0):^10}  {(so['avg'] if so else 0):+.2f}    {(so['pf'] if so else 0):5.2f}")
    ok = [x for x in rows if x[2] and x[2]["n"] >= 30]
    if not ok:
        print("Kisi setting par kaafi trades nahi bane.")
        return
    b, m, si, so = max(ok, key=lambda x: x[2]["avg"])
    print(f"\nIn-sample best: BUY_AT {b}, SL {m} ATR (avgR {si['avg']:+.2f})")
    print("VERDICT:", _verdict(so))


def main():
    import sys
    if "--scan" in sys.argv:
        scan()
        return

    print(f"SWING BOT PRO ({len(WATCHLIST)} Stocks | 1-4 Day Mode) | Stop-loss zaroor lagao.")
    last = None
    while True:
        print("\n1) Full analysis  2) 500 Stocks Watchlist Scan  3) Backtest  4) AI se poocho")
        print("5) Last stock AI se samjho  6) Learn (A-Z glossary)  7) FII/DII daalo  8) Exit")
        print("PRO: 9) Pro analysis (filters + journal)  10) Backtest PRO (multi-stock, fees)")
        print("     11) Optimizer (overfit check)  12) Trade journal")
        ch = input("Choose: ").strip()
        if ch == "1":
            last = analyze(input("Symbol (e.g. TCS): "))
            show(last)
        elif ch == "2":
            scan()
        elif ch == "3":
            backtest(input("Symbol: "))
        elif ch == "4":
            print(ask_ai(input("Sawal: ")))
        elif ch == "5" and last and "error" not in last:
            ctx = {k: last[k] for k in ("sym", "price", "signal", "tech", "total", "why", "candles",
                                         "patterns", "enotes", "fund", "fnotes", "news")}
            print(ask_ai("Is analysis ko beginner ko samjhao, risks ke saath.", str(ctx)))
        elif ch == "6":
            learn()
        elif ch == "7":
            flow_input()
        elif ch == "9":
            last = pro_flow(input("Symbol (e.g. TCS): "))
        elif ch == "10":
            t = input("Symbols comma se (Enter = watchlist): ").strip()
            backtest_pro([x for x in t.split(",") if x.strip()] or None)
        elif ch == "11":
            t = input("Symbols comma se (Enter = watchlist): ").strip()
            optimize([x for x in t.split(",") if x.strip()] or None)
        elif ch == "12":
            journal_menu()
        elif ch == "8":
            break


if __name__ == "__main__":
    main()
