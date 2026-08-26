import yfinance as yf, pandas as pd, requests, os, datetime, time

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

PAIRS = {
    "EURUSD": "EURUSD=X", "GBPUSD": "GBPUSD=X", "USDJPY": "USDJPY=X",
    "AUDUSD": "AUDUSD=X", "NZDUSD": "NZDUSD=X", "USDCAD": "USDCAD=X",
    "USDCHF": "USDCHF=X", "EURJPY": "EURJPY=X", "GBPJPY": "GBPJPY=X",
    "EURGBP": "EURGBP=X", "GOLD": "GC=F", "BTCUSD": "BTC-USD"
}

def get_session():
    h = datetime.datetime.utcnow().hour
    if 0 <= h < 8: return "ASIA"
    if 8 <= h < 13: return "LONDON"
    if 13 <= h < 16: return "LONDON/NY OVERLAP 🔥"
    if 16 <= h < 22: return "NY"
    return "ASIA"

def send(msg):
    requests.post(TELEGRAM_URL, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}, timeout=15)

def get_data(symbol):
    try:
        df = yf.download(symbol, period="2d", interval="15m", progress=False)
        if df.empty: return None
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except:
        return None

def detect_smc(df):
    if df is None or len(df) < 30: return None
    last = df.iloc[-1]
    prev20 = df.iloc[-21:-1]
    high20 = prev20['High'].max()
    low20 = prev20['Low'].min()
    
    bos_bull = last['Close'] > high20
    bos_bear = last['Close'] < low20
    ob_bull = df.iloc[-3]['Close'] < df.iloc[-3]['Open'] and last['Close'] > df.iloc[-3]['High']
    ob_bear = df.iloc[-3]['Close'] > df.iloc[-3]['Open'] and last['Close'] < df.iloc[-3]['Low']
    fvg_bull = df.iloc[-2]['Low'] > df.iloc[-3]['High']
    fvg_bear = df.iloc[-2]['High'] < df.iloc[-3]['Low']
    sweep_bull = last['Low'] < low20 and last['Close'] > low20
    sweep_bear = last['High'] > high20 and last['Close'] < high20
    
    session = get_session()
    bonus = 1 if "OVERLAP" in session else 0
    
    score_bull = sum([bos_bull, ob_bull, fvg_bull, sweep_bull]) + bonus
    score_bear = sum([bos_bear, ob_bear, fvg_bear, sweep_bear]) + bonus
    
    if score_bull >= 3: return "BUY", score_bull, last['Close'], session
    if score_bear >= 3: return "SELL", score_bear, last['Close'], session
    return None

def main():
    session = get_session()
    minute = datetime.datetime.utcnow().minute
    found = 0
    for name, sym in PAIRS.items():
        df = get_data(sym)
        res = detect_smc(df)
        if res:
            side, score, price, sess = res
            sl = price * 0.998 if side=="BUY" else price * 1.002
            tp = price * 1.004 if side=="BUY" else price * 0.996
            msg = f"💎 *SMC {name} {side}* | {sess}\nPrice: {round(price,5)} | Conf: {score}/4\nSL: {round(sl,5)} | TP: {round(tp,5)}"
            send(msg)
            found += 1
            time.sleep(2)
    
    # Heartbeat only at hour 0 (once per hour)
    if found == 0 and minute < 15:
        send(f"✅ *SMC Alive* | {session}\nScanned 12 pairs - Waiting for setup...")

if __name__ == "__main__":
    main()
