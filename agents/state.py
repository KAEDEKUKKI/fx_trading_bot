from typing import TypedDict, Dict, List, Any

class TradingState(TypedDict):
    # 資金とパフォーマンス
    current_equity: float
    available_funds: float
    current_roi: float
    
    # 市場データ
    target_ticker: str
    standard_epic: str
    mini_epic: str
    asset_atr: float
    news_data: str
    backtest_data: str  # 【新規追加】バックテストの結果を保持するフィールド
    
    # AIの意思決定と分析
    analysis_points: List[Dict[str, str]]
    decision: str
    
    # リスクパラメータと実行
    trade_params: Dict[str, Any]
    execution_status: str