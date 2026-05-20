# AI-Driven FX & Commodity Quantitative Trading System

本システムは、ローカル大言語モデル（Ollama）と多層型エージェントワークフロー（LangGraph）を組み合わせ、IG証券のREST APIを介して完全自動取引を行う次世代型量化取引システムです。

市場データのスクリーニングから、MACD/RSIを用いたマルチインジケータバックテスト、LLMによるファンダメンタルズ統合分析、および数学特化モデルによる高度なリスク管理とポジションサイジングまでを完全自動化しています。

---

## 🛠️ システムアーキテクチャ（系統架構）

システムは FinRobot に着想を得た「**Perception（感知）** ➔ **Brain（思考）** ➔ **Action（執行）**」の3層構造（Multi-Agent System）で設計されています。

1. **Perception Node (市場感知)**
   - IG証券のREST API（`/prices`）からリアルタイムのK線データを直接取得。
   - 11つの主要市場（主要通貨ペア・クロス円・ゴールド）をスキャンし、NATR（正規化ATR）で市場の活発度を公平に比較。
   - 選定された市場に対し、ローカル環境で「MACD & RSI 戦略」のバックテスト（過去60期間）を高速実行。
2. **Decision Brain Node (意思決定)**
   - ローカルLLM **`hermes3`** を使用。
   - バックテストの定量データと `yfinance` から取得した最新のニュース（定性データ）をクロス検証し、方向性（BULLISH / BEARISH / NEUTRAL）を決定。
   - ブラックボックス化を防ぐため、詳細な推論理由（Reason）とデータの出処（Source）を明記した「説明可能なAI（Explainable AI）」レポートを出力。
3. **Risk Management Brain Node (資金管理)**
   - 数学特化型モデル **`qwen2-math:7b`** を使用。
   - 総資産の厳格な **2%ルール** に基づき、許容リスク額、ATRベースの損切り距離（1.5 * ATR）および利確距離（3.0 * ATR）を計算。
   - 必要証拠金（Margin Requirement）のシミュレーションを行い、基準値を超える場合は自動的に「ミニ契約（MINI）」を選択する防呆（ファン・ダイ/リスク中立）ロジックを搭載。
4. **Action Node (注文執行)**
   - IG証券の最新の **OAuth 2.0 (v3) 認証** を採用。毎回セッションを生成する旧式（CST/X-SECURITY-TOKEN）を廃止し、高速かつ安定した高速パケット通信を実現。
   - 成行注文（MARKET）と同時に、サーバー側へ損切り幅（`stopDistance`）と利確幅（`limitDistance`）を正確に自動付与して発注。

---

## 📦 ディレクトリ構造（專案結構）

```text
fx_trading_bot/
├── .venv/                  # Python 仮想環境
├── config/
│   └── settings.py         # 環境変数・モデル環境設定
├── core/
│   ├── ig_client.py        # IG証券 REST API クライアント (OAuth v3)
│   ├── market_data.py      # テクニカル指標算出 & バックテストマシーン
│   └── prompts.py          # AIエージェント専用のシステムプロンプト群
├── agents/
│   ├── state.py            # LangGraph 全局状態定義 (TradingState)
│   ├── decision_maker.py   # 意思決定エージェント (hermes3)
│   └── risk_manager.py     # リスク管理エージェント (qwen2-math:7b)
├── workflow/
│   └── graph.py            # LangGraph エージェントワークフローの定義
├── main.py                 # システム起動エントリーポイント
├── .env                    # 機密情報 (API KEY、パスワード等 ※Git対象外)
├── .gitignore              # 認証情報アップロード防止用フィルター
└── README.md               # 本ドキュメント
```

---

## ⚙️ セットアップと実行方法

1. 前提条件
ローカル環境に Ollama がインストールされ、バックエンドサービスが起動している必要があります。

Bash
# 必要モデルの事前ダウンロード
```text
ollama pull hermes3
ollama pull qwen2-math:7b
```
2. 環境変数の設定
プロジェクトのルートディレクトリに .env 檔案を作成し、以下のテンプレートに従って実際の認証情報を入力してください。（⚠️注意：.env は絶対にGitHub等に公開しないでください）
```text
IG_API_URL=[https://api.ig.com/gateway/deal](https://api.ig.com/gateway/deal)
X_IG_API_KEY=your_actual_api_key
IG_USERNAME=your_username
IG_PASSWORD=your_password
IG_ACC_NUMBER=your_target_account_id
```
---

## 🛡️ 安全性と堅牢性のための設計（防弾・防呆機能）

Defensive Parsing（スタッククレンジング解析）：ローカルLLM特有のハルシネーション（余計な解説文やMarkdownタグの追加出力）による JSONDecodeError を防ぐため、中括弧のペア数をカウントして純粋なJSONオブジェクトのみをピンポイントで切り出すスタック解析アルゴリズムを導入。

Account Verification（誤発注防止）：初回認証成功時、操作対象の口座IDと名称をターミナルに明示的に表示。填写した口座IDが存在しない、または権限がない場合は即座にシステムを強制停止させ、誤発注を100%防止。

Fault-Tolerant Backtesting（エラー耐性）：市場クローズ時やAPI制限により不規則なデータ（価格変動ゼロや空データ）が返却された場合でも、PandasがKeyError等でクラッシュしないよう、inf / NaN データの完全除去とコモディティの王様であるゴールド（Gold）への自動フォールバック機能を実装。
---

## 📄 免責事項 (Disclaimer)
本システムは研究および教育目的で構築されたオープンソースプロジェクトです。実際の資金を用いた運用（Live取引）はすべて自己責任で行ってください。開発者は本システムによって生じた一切の金銭的損失に対して責任を負いません。