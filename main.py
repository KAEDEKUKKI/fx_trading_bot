from workflow.graph import build_workflow

def main():
    print("=== 量化自動取引システムを起動します ===")
    
    # ワークフローの構築
    app = build_workflow()
    
    # 初期状態の定義（実行中に各ノードで上書きされます）
    initial_state = {
        "current_equity": 0.0,
        "available_funds": 0.0,
        "current_roi": 0.0,
        "target_ticker": "",
        "standard_epic": "",
        "mini_epic": "",
        "asset_atr": 0.0,
        "news_data": "",
        "analysis_points": [],
        "decision": "",
        "trade_params": {},
        "execution_status": ""
    }
    
    # グラフの実行
    final_state = app.invoke(initial_state)
    
    print("\n=== システム実行完了 ===")
    print(f"対象銘柄: {final_state.get('target_ticker')}")
    print(f"最終決定: {final_state.get('decision')}")
    print(f"実行ステータス: {final_state.get('execution_status')}")
    print("========================================")

if __name__ == "__main__":
    main()