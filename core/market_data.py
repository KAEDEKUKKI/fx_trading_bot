import yfinance as yf
import pandas as pd

def fetch_market_data(symbol: str, name: str) -> dict:
    print(f"[システム] {name} の基本面（ニュース）および技術面（TA）データを取得中...")
    ticker = yf.Ticker(symbol)
    
    # 過去60日分のデータを取得（移動平均やMACDの計算に必要）
    hist = ticker.history(period="60d")
    
    if hist.empty or len(hist) < 30:
        print(f"[エラー] {name} のデータ取得に失敗しました。")
        return None

    # 現在の価格
    current_price = float(hist['Close'].iloc[-1])
    
    # ATR (14日間)
    hist['H-L'] = hist['High'] - hist['Low']
    hist['H-PC'] = abs(hist['High'] - hist['Close'].shift(1))
    hist['L-PC'] = abs(hist['Low'] - hist['Close'].shift(1))
    hist['TR'] = hist[['H-L', 'H-PC', 'L-PC']].max(axis=1)
    atr = float(hist['TR'].rolling(window=14).mean().iloc[-1])
    
    # RSI (14日間)
    delta = hist['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    rsi = float(100 - (100 / (1 + rs)).iloc[-1])
    
    # MACD
    exp1 = hist['Close'].ewm(span=12, adjust=False).mean()
    exp2 = hist['Close'].ewm(span=26, adjust=False).mean()
    macd_line = exp1 - exp2
    signal_line = macd_line.ewm(span=9, adjust=False).mean()
    macd_histogram = float((macd_line - signal_line).iloc[-1])
    
    # Bollinger Bands (20日間)
    sma20 = hist['Close'].rolling(window=20).mean()
    std20 = hist['Close'].rolling(window=20).std()
    upper_bb = float((sma20 + (std20 * 2)).iloc[-1])
    lower_bb = float((sma20 - (std20 * 2)).iloc[-1])
    
    # 基本面（ニュースの取得）
    news_items = ticker.news
    news_summary = ""
    if news_items:
        for idx, item in enumerate(news_items[:3]):
            news_summary += f"- {item.get('title', '')}\n"
    else:
        news_summary = "No significant macro/forex news available recently."

    return {
        "name": name,
        "symbol": symbol,
        "current_price": current_price,
        "atr": atr,
        "rsi": rsi,
        "macd_histogram": macd_histogram,
        "upper_bb": upper_bb,
        "lower_bb": lower_bb,
        "news_summary": news_summary
    }