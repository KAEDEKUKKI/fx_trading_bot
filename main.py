import config
from core.ig_client import IGClient
from workflow.graph import build_workflow

def main():
    print("[システム] FX自動取引システムを起動します。")

    # IG クライアントの初期化とログイン（OAuth 2.0）
    ig_client = IGClient(
        api_key=config.IG_API_KEY,
        identifier=config.IG_IDENTIFIER,
        password=config.IG_PASSWORD,
        api_url=config.IG_API_URL
    )

    if not ig_client.login():
        print("[エラー] システムを終了します。")
        return

    # ワークフローの構築
    app = build_workflow(ig_client)

    # 初期状態の設定
    initial_state = {
        "market_data": None,
        "decision_data": None,
        "risk_data": None,
        "trade_result": None,
        "deal_reference": None
    }

    # ワークフローの実行
    print("[システム] 取引ワークフローを開始します...")
    final_state = app.invoke(initial_state)

    print("[システム] ワークフロー完了。最終状態:")
    print(f"  結果: {final_state.get('trade_result')}")
    if final_state.get('deal_reference'):
        print(f"  参照番号: {final_state.get('deal_reference')}")

if __name__ == "__main__":
    main()