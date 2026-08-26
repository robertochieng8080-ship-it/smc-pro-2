import yfinance as yf, pandas as pd, requests, os, datetime

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
TELEGRAM_URL = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"

PAIRS = {
    "EURUSD": "EURUSD=X",
    "GBPUSD": "GBPUSD=X", 
    "USDJPY": "USDJPY=X",
    "GOLD": "GC=F"
}

def send(msg):
    requests.post(TELEGRAM_URL, json={"chat_id": CHAT_ID, "text": msg, "parse_mode": "Markdown"}, timeout=15)

def get_data(symbol):
    df = yf.download(symbol, period="2d", interval="15m", progress=False)
    if isinstance(df.columns, pd.MultiIndex): df.columns = df.columns.get_level_values(0)
    return df.dropna()

def detect_smc(df):
    if len(df) < 30: return None
    last = df.iloc[-1]
    prev20 = df.iloc[-21:-1]
    
    # 1. BOS
    high20 = prev20['High'].max(); low20 = prev20['Low'].min()
    bos_bull = last['Close'] > high20
    bos_bear = last['Close'] < low20
    
    # 2. Order Block
    ob_bull = df.iloc[-3]['Close'] < df.iloc[-3]['Open'] and last['Close'] > df.iloc[-3]['High']
    ob_bear = df.iloc[-3]['Close'] > df.iloc[-3]['Open'] and last['Close'] < df.iloc[-3]['Low']
    
    # 3. FVG
    fvg_bull = df.iloc[-2]['Low'] > df.iloc[-3]['High']
    fvg_bear = df.iloc[-2]['High'] < df.iloc[-3]['Low']
    
    # 4. Liquidity Sweep
    sweep_bull = last['Low'] < low20 and last['Close'] > low20
    sweep_bear = last['High'] > high20 and last['Close'] < high20
    
    # 5. Session - London 8-12 UTC
    hour = datetime.datetime.utcnow().hour
    london = 8 <= hour <= 12
    
    score_bull = sum([bos_bull, ob_bull, fvg_bull, sweep_bull, london])
    score_bear = sum([bos_bear, ob_bear, fvg_bear, sweep_bear, london])
    
    if score_bull >= 3:
        return "BUY", score_bull, last['Close']
    if score_bear >= 3:
        return "SELL", score_bear, last['Close']
    return None

def main():
    for name, sym in PAIRS.items():
        df = get_data(sym)
        res = detect_smc(df)
        if res:
            side, score, price = res
            sl = price * 0.998 if side=="BUY" else price * 1.002 # ~20 pips
            tp = price * 1.004 if side=="BUY" else price * 0.996 # ~40 pips
            msg = f"💎 *SMC PRO MAX - {name}*\n\n"
            msg += f"Signal: *{side}*\nPrice: {round(price,5)}\n"
            msg += f"Confluence: {score}/5 ✅\nSL: {round(sl,5)}\nTP: {round(tp,5)}\n"
            msg += f"London Session | BOS+OB+FVG+Sweep"
            send(msg)
            print(f"Sent {name} {side}")

if __name__ == "__main__":
    main()
