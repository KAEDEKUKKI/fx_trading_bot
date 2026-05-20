import json
import re
from core.llm_client import OllamaClient
from core.prompts import RISK_MANAGER_PROMPT
from agents.state import TradingState
from config import settings

def risk_agent_node(state: TradingState) -> TradingState:
    if state["decision"] == "NEUTRAL":
        print("[Brain: Risk] 市場が中立のため、計算をスキップします。")
        state["trade_params"] = {}
        return state

    print(f"[Brain: Risk] {settings.MATH_MODEL} を使用して資金管理とポジションサイズを計算しています...")
    llm = OllamaClient()
    
    prompt = RISK_MANAGER_PROMPT.format(
        ticker=state['target_ticker'],
        decision=state['decision'],
        available_funds=state['available_funds'],
        atr=state['asset_atr']
    )
    
    response = llm.generate(model_name=settings.MATH_MODEL, prompt=prompt)
    
    # ----------------------------------------------------
    # デバッグ用: AIの実際の生の出力をターミナルに表示します
    # (正常に動くようになったら、この3行はコメントアウトして構いません)
    # print("\n--- [Debug] qwen2-math の生の出力 ---")
    # print(response)
    # print("-------------------------------------\n")
    # ----------------------------------------------------

    # LLMの出力から余分なテキストやMarkdownタグを削ぎ落とし、JSON部分だけを抽出するロジック
    cleaned_response = response.strip()
    match = re.search(r'\{.*\}', cleaned_response, re.DOTALL)
    
    if match:
        json_str = match.group(0)
    else:
        json_str = cleaned_response  # 正規表現で引っかからなかった場合はそのままパースを試みる
    
    try:
        # 抽出したクリーンな文字列でJSON解析を実行
        params = json.loads(json_str)
        state["trade_params"] = params
        
        if params.get("contract_type") == "MINI":
            state["trade_params"]["target_epic"] = state["mini_epic"]
            print("[Brain: Risk] 証拠金維持率の観点から【ミニ契約】を選択しました。")
        else:
            state["trade_params"]["target_epic"] = state["standard_epic"]
            print("[Brain: Risk] 【標準契約】を選択しました。")
            
        print(f" - 予定リスク額: {params.get('risk_amount')}")
        print(f" - ポジションサイズ: {params.get('position_size')}")
            
    except json.JSONDecodeError as e:
        print(f"[警告] 計算結果のJSON解析に失敗しました: {e}")
        print("取引をスキップします。")
        state["trade_params"] = {}
        
    return state