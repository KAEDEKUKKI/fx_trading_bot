import json
import re
from core.llm_client import OllamaClient
from core.prompts import DECISION_MAKER_PROMPT
from agents.state import TradingState
from config import settings

def decision_agent_node(state: TradingState) -> TradingState:
    print(f"[Brain: Decision] {settings.NLP_MODEL} がファンダメンタルズとテクニカル指標の深層分析を実行しています...")
    llm = OllamaClient()
    
    prompt = DECISION_MAKER_PROMPT.format(
        ticker=state['target_ticker'],
        atr=state['asset_atr'],
        backtest_data=state.get('backtest_data', 'No backtest data available.'),
        news=state['news_data']
    )
    
    response = llm.generate(model_name=settings.NLP_MODEL, prompt=prompt)
    
    # ----------------------------------------------------
    # デバッグ用: AIの生の出力を確認したい場合はここのコメントを解除してください
    # print("\n--- [Debug] hermes3 生の出力 ---")
    # print(response)
    # print("---------------------------------\n")
    # ----------------------------------------------------

    # LLMの出力からテキストやMarkdownタグを削ぎ落とし、JSON部分だけを安全に抽出
    cleaned_response = response.strip()
    match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
    
    if match:
        json_str = match.group(0)
    else:
        json_str = cleaned_response
        
    try:
        # クレンジング済みの文字列でJSONパースを実行
        result = json.loads(json_str)
        state["decision"] = result.get("decision", "NEUTRAL").upper()
        state["analysis_points"] = result.get("analysis_details", [])
        
        print("\n=== AI 詳細分析レポート (Explainable AI) ===")
        if not state["analysis_points"]:
            print(" 詳細な分析データが生成されませんでした。")
            
        for idx, item in enumerate(state["analysis_points"], 1):
            reason = item.get("reason", "理由の抽出に失敗しました")
            source = item.get("source", "出処不明")
            print(f" {idx}. 【推論】 {reason}")
            print(f"    【出処】 {source}\n")
            
        print(f" ► 最終方向性 (Decision): {state['decision']}")
        print("============================================\n")
        
    except json.JSONDecodeError as e:
        print(f"[警告] AIの応答解析に失敗しました: {e}")
        print("安全のため意思決定を NEUTRAL とします。")
        state["decision"] = "NEUTRAL"
        state["analysis_points"] = [{"reason": "JSON parsing failed.", "source": "System Error"}]
        
    return state