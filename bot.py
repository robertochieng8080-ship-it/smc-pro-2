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

def send(msg):
    requests.post(TELEGRAM_URL, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}, timeout=15)

def get_data(symbol):
    try:
        df = yf.download(symbol, period="2d", interval="15m", progress=False)
        if df.empty: return None
        if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
        return df.dropna()
    except: return None

def detect_smc(df):
    if df is None or len(df) < 30: return None
    last = df.iloc[-1]; prev20 = df.iloc[-21:-1]
    high20 = prev20['High'].max(); low20 = prev20['Low'].min()
    
    bos_bull = last['Close'] > high20
    bos_bear = last['Close'] < low20
    ob_bull = df.iloc[-3]['Close'] < df.iloc[-3]['Open'] and last['Close'] > df.iloc[-3]['High']
    ob_bear = df.iloc[-3]['Close'] > df.iloc[-3]['Open'] and last['Close'] < df.iloc[-3]['Low']
    fvg_bull = df.iloc[-2]['Low'] > df.iloc[-3]['High']
    fvg_bear = df.iloc[-2]['High'] < df.iloc[-3]['Low']
    sweep_bull = last['Low'] < low20 and last['Close'] > low20
    sweep_bear = last['High'] > high20 and last['Close'] < high20
    hour = datetime.datetime.utcnow().hour
    london = 8 <= hour <= 12
    
    score_bull = sum([bos_bull, ob_bull, fvg_bull, sweep_bull, london])
    score_bear = sum([bos_bear, ob_bear, fvg_bear, sweep_bear, london])
    
    if score_bull >= 3: return "BUY", score_bull, last['Close']
    if score_bear >= 3: return "SELL", score_bear, last['Close']
    return None

def main():
    for name, sym in PAIRS.items():
        df = get_data(sym)
        res = detect_smc(df)
        if res:
            side, score, price = res
            sl = price * 0.998 if side=="BUY" else price * 1.002
            tp = price * 1.004 if side=="BUY" else price * 0.996
            msg = f"💎 *SMC {name} {side}*\nPrice: {round(price,5)}\nConf: {score}/5 | SL: {round(sl,5)} TP: {round(tp,5)}\nLondon+BOS+OB+FVG"
            send(msg)
            time.sleep(2)

if __name__ == "__main__": main()
