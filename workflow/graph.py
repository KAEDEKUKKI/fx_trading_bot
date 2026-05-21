from typing import TypedDict, Optional, List
from langgraph.graph import StateGraph, END
from workflow.nodes import perception_node, decision_node, risk_node, execution_node

# 状態の定義
class AgentState(TypedDict):
    account_info: Optional[dict]
    market_data_list: List[dict]
    selected_trade: Optional[dict]
    risk_data: Optional[dict]
    trade_result: Optional[str]
    deal_reference: Optional[str]

def build_workflow(ig_client):
    # ワークフローの構築
    workflow = StateGraph(AgentState)
    
    def perception_wrapper(state):
        return perception_node(state, ig_client)
    # 実行ノードはig_clientを必要とするためラップする
    def execution_wrapper(state):
        return execution_node(state, ig_client)
    
    # ノードの追加    
    workflow.add_node("perception", perception_wrapper)
    workflow.add_node("decision", decision_node)
    workflow.add_node("risk", risk_node)
    workflow.add_node("execution", execution_wrapper)
    # エッジの定義（フローの順序）
    workflow.set_entry_point("perception")
    workflow.add_edge("perception", "decision")
    workflow.add_edge("decision", "risk")
    workflow.add_edge("risk", "execution")
    workflow.add_edge("execution", END)
    
    return workflow.compile()