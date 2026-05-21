# 意思決定モデル用のプロンプトテンプレート
DECISION_USER_PROMPT = """
Analyze the following Forex data (Fundamental & Technical) and determine the trading potential.
Score it from 0 to 100 based on ROI potential and technical alignment.

[Forex Pair]: {name}
[Current Price]: {current_price}

[Technical Indicators]
RSI (14): {rsi} (Over 70 is overbought, under 30 is oversold)
MACD Histogram: {macd} (Positive means bullish momentum)
Bollinger Bands: Upper={upper_bb}, Lower={lower_bb}
ATR (Volatility): {atr}

[Fundamental Analysis Context]
{news_summary}

Expected JSON format ONLY:
{{
  "direction": "BULLISH" | "BEARISH" | "NEUTRAL",
  "score": <int between 0 and 100>,
  "analysis_points": [
    "<Technical analysis reasoning>",
    "<Fundamental macro reasoning>"
  ],
  "recommendation": "<Your final strategic advice for this pair>"
}}
"""

# リスク管理モデル用のプロンプトテンプレート
RISK_USER_PROMPT = """
Calculate the trade execution parameters based on the following inputs.
Evaluate all math internally and output ONLY the final JSON.

[Account & Trade Inputs]
Account Balance: {account_balance}
Risk Percentage per Trade: {risk_percentage}
Entry Price: {entry_price}
Trade Direction: {direction}
Stop Loss Distance (Pips): {sl_pips}
Take Profit Distance (Pips): {tp_pips}
Pip Value (Standard Lot): {pip_value}

Expected JSON format:
{{
  "contract_type": "STANDARD" | "MINI",
  "position_size": <float>,
  "stop_loss_price": <float>,
  "take_profit_price": <float>,
  "max_loss_amount": <float>
}}
"""