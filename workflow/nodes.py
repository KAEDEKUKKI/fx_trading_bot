from core.market_data import fetch_market_data
from core.llm_client import call_ollama
from core.prompts import DECISION_USER_PROMPT, RISK_USER_PROMPT
import config

def perception_node(state: dict, ig_client) -> dict:
    print("\n" + "="*50)
    print("[フェーズ 1: 市場感知と口座情報の取得]")
    
    # 1. 口座残高の取得と表示
    account_info = ig_client.get_account_balance()
    if account_info:
        balance = account_info.get('balance', 0)
        available = account_info.get('available', 0)
        print(f"  -> 口座残高: {balance} USD")
        print(f"  -> 利用可能証拠金: {available} USD")
        state["account_info"] = account_info
    else:
        state["account_info"] = {"balance": 10000.0, "available": 10000.0} # Fallback
        
    # 2. 複数通貨ペアのデータ取得
    market_data_list = []
    for pair in config.FX_WATCHLIST:
        data = fetch_market_data(pair["symbol"], pair["name"])
        if data:
            # 標準とミニの両方のEPICを保存
            data["standard_epic"] = pair["standard_epic"]
            data["mini_epic"] = pair["mini_epic"]
            market_data_list.append(data)
            
    state["market_data_list"] = market_data_list
    return state

def decision_node(state: dict) -> dict:
    print("\n" + "="*50)
    print("[フェーズ 2: AIによる基本面・技術面の総合分析]")
    
    evaluations = []
    
    # すべての監視通貨ペアを分析
    for data in state.get("market_data_list", []):
        prompt = DECISION_USER_PROMPT.format(
            name=data["name"],
            current_price=round(data["current_price"], 5),
            rsi=round(data["rsi"], 2),
            macd=round(data["macd_histogram"], 5),
            upper_bb=round(data["upper_bb"], 5),
            lower_bb=round(data["lower_bb"], 5),
            atr=round(data["atr"], 5),
            news_summary=data["news_summary"]
        )
        
        decision = call_ollama("alpha_decision_brain", prompt)
        
        if decision:
            score = decision.get("score", 0)
            direction = decision.get("direction", "NEUTRAL")
            print(f"\n--- 銘柄: {data['name']} ---")
            print(f"  方向性: {direction} | 投資期待値スコア: {score}/100")
            print("  [AI 分析ロジック]:")
            for point in decision.get("analysis_points", []):
                print(f"    * {point}")
            print(f"  [AI 提案]: {decision.get('recommendation', '')}")
            
            evaluations.append({
                "market_data": data,
                "decision": decision,
                "score": score
            })

    # 最もスコアが高い（投資報酬率が高い）通貨ペアを自動選定
    if evaluations:
        evaluations.sort(key=lambda x: x["score"], reverse=True)
        best_trade = evaluations[0]
        
        print("\n" + "*"*50)
        print(f"[システム選定] 最適な取引対象は 【{best_trade['market_data']['name']}】 (スコア: {best_trade['score']}) です。")
        print("*"*50)
        
        state["selected_trade"] = best_trade
    else:
        state["selected_trade"] = None
        
    return state

def risk_node(state: dict) -> dict:
    print("\n" + "="*50)
    print("[フェーズ 3: 資金管理とリスク計算]")
    
    best_trade = state.get("selected_trade")
    if not best_trade or best_trade["decision"].get("direction") == "NEUTRAL" or best_trade["score"] < 60:
        print("[システム] 取引基準を満たす銘柄がないため、今回の取引を見送ります。")
        state["risk_data"] = None
        return state
        
    available_funds = float(state["account_info"].get("available", 0))

    # 1. 絶対的な資金不足の事前チェック（例：利用可能証拠金が50 USD未満）
    if available_funds < 10.0:
        print(f"[警告] 利用可能証拠金（{available_funds} USD）が極端に低いため、資金不足（Insufficient Funds）として取引を中止します。")
        state["risk_data"] = None
        return state

    market_data = best_trade["market_data"]
    decision = best_trade["decision"]
    
    # 実際の口座残高を使用してポジションサイズを計算
    prompt = RISK_USER_PROMPT.format(
        account_balance=state["account_info"].get("balance", 10000.0),
        risk_percentage=0.02, # 2%のリスク
        entry_price=market_data["current_price"],
        direction=decision["direction"],
        sl_pips=30, # FXの標準的なストップロス幅
        tp_pips=60,
        pip_value=10 # 標準ロット基準のPip価値
    )
    
    risk_data = call_ollama("alpha_risk_brain", prompt)
    state["risk_data"] = risk_data
    
    if risk_data:
        raw_size = float(risk_data.get('position_size', 0))
        contract_type = risk_data.get('contract_type', 'STANDARD')
        
        # 2. 自動ダウングレード・ロジック（標準 -> ミニ）
        # AIが計算した標準ロットが1.0未満、または利用可能証拠金が500未満の場合は強制的にミニ口座に切り替え
        if raw_size < 1.0 or available_funds < 500.0:
            print("[システム] 資金管理ロジックにより、ミニ合約（Mini Contract）への自動切り替えを行います。")
            contract_type = "MINI"
            # 標準1ロット = ミニ10ロットに相当するため、サイズを10倍に変換
            if risk_data.get('contract_type') == 'STANDARD':
                raw_size = raw_size * 10.0

        # IG証券の最小取引単位（通常0.5ロット）に基づく最終チェック
        formatted_size = round(raw_size, 1)
        if formatted_size < 0.5:
            print(f"[警告] 計算されたミニロットサイズ（{formatted_size}）が最小取引単位を満たしません。資金不足として取引を中止します。")
            state["risk_data"] = None
            return state

        # 調整されたデータを保存
        risk_data['position_size'] = formatted_size
        risk_data['contract_type'] = contract_type
        state["risk_data"] = risk_data
        
        print(f"  -> 採用する合約タイプ: {contract_type}")
        print(f"  -> 計算されたポジションサイズ: {formatted_size} ロット")
        print(f"  -> 損切り価格(SL): {risk_data.get('stop_loss_price')}")
        print(f"  -> 利確価格(TP): {risk_data.get('take_profit_price')}")
        
    return state

def execution_node(state: dict, ig_client) -> dict:
    print("\n" + "="*50)
    print("[フェーズ 4: IG APIを通じた注文実行]")
    
    risk_data = state.get("risk_data")
    best_trade = state.get("selected_trade")
    
    if not risk_data or not best_trade:
        print("[システム] 取引データがない、または資金不足のため、注文実行フェーズをスキップします。")
        state["trade_result"] = "SKIPPED"
        return state
        
    # 合約タイプに基づいて正しいEPICを選択
    if risk_data["contract_type"] == "MINI":
        epic = best_trade["market_data"]["mini_epic"]
    else:
        epic = best_trade["market_data"]["standard_epic"]
        
    direction = "BUY" if best_trade["decision"]["direction"] == "BULLISH" else "SELL"

    raw_size = float(risk_data.get("position_size", 0))
    final_size = max(0.1, round(raw_size * 10) / 10)

    print(f"[システム] 対象EPIC: {epic}")
    print(f"[システム] 方向: {direction} | 注文サイズ: {final_size} (正規化済み)")
    
    result = ig_client.create_position(
        epic=epic,
        direction=direction,
        size=final_size,
        stop_level=risk_data.get("stop_loss_price"),
        limit_level=risk_data.get("take_profit_price")
    )
    
    if result:
        state["trade_result"] = "SUCCESS"
        state["deal_reference"] = result.get("dealReference")
    else:
        state["trade_result"] = "FAILED"
        
    return state