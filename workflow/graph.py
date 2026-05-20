from langgraph.graph import StateGraph, END
from agents.state import TradingState
from agents.decision_maker import decision_agent_node
from agents.risk_manager import risk_agent_node
from core.market_data import MarketDataAnalyzer
from core.ig_client import IGClient

def fetch_perception_node(state: TradingState) -> TradingState:
    # 1. 資金データの取得
    ig = IGClient()
    current_equity, available_funds, roi = ig.get_account_details()
    state["current_equity"] = current_equity
    state["available_funds"] = available_funds
    state["current_roi"] = roi
    
    # 2. 市場データの取得と選定
    market_data = MarketDataAnalyzer.select_best_market()
    state["target_ticker"] = market_data["target_ticker"]
    state["standard_epic"] = market_data["standard_epic"]
    state["mini_epic"] = market_data["mini_epic"]
    
    # 【修正箇所】: "atr" ではなく "asset_atr" を使用する
    state["asset_atr"] = market_data["asset_atr"] 
    state["news_data"] = market_data["news_data"]
    state["backtest_data"] = market_data["backtest_data"] # 【追加】
    
    return state

def execute_action_node(state: TradingState) -> TradingState:
    params = state.get("trade_params", {})
    if not params or state.get("decision") == "NEUTRAL":
        state["execution_status"] = "Skipped"
        return state

    print(f"\n[Action] 注文処理を開始します...")
    ig = IGClient()
    
    # 【追加】: 現在の銘柄（ticker）から、Live口座で有効なEPICを検索する
    search_term = "Gold" if "GC" in state["target_ticker"] else state["target_ticker"].replace("=X", "")
    valid_epic = ig.search_market_epic(search_term)
    
    # 検索で見つからなかった場合は、Risk Agentが指定したものをフォールバックとして使用
    final_epic = valid_epic if valid_epic else params.get("target_epic", "")

    success = ig.execute_order(
        direction="BUY" if state["decision"] == "BULLISH" else "SELL",
        epic=final_epic,
        size=params.get("position_size", 0.1) # Risk Agentの計算結果
    )
    
    state["execution_status"] = "Success" if success else "Failed"
    return state

def build_workflow():
    workflow = StateGraph(TradingState)
    
    # ノードの定義
    workflow.add_node("perception", fetch_perception_node)
    workflow.add_node("decision_brain", decision_agent_node)
    workflow.add_node("risk_brain", risk_agent_node)
    workflow.add_node("action", execute_action_node)
    
    # フローの接続
    workflow.set_entry_point("perception")
    workflow.add_edge("perception", "decision_brain")
    workflow.add_edge("decision_brain", "risk_brain")
    workflow.add_edge("risk_brain", "action")
    workflow.add_edge("action", END)
    
    return workflow.compile()