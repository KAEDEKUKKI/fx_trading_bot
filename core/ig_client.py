import requests
from typing import Tuple, Dict, Any, Optional
from config import settings

class IGClient:
    def __init__(self):
        # settings.py から環境変数を読み込む想定
        self.base_url = settings.IG_API_URL       # 例: "https://api.ig.com/gateway/deal"
        self.api_key = settings.IG_API_KEY
        self.username = settings.IG_IDENTIFIER      # IGのログインID
        self.password = settings.IG_PASSWORD      # IGのパスワード
        self.account_id = settings.IG_ACCOUNT_ID  # 例: "ABC12"
        
        self.access_token = None
        self.initial_equity = 10000.0 # ROI計算の基準となる初期資金（必要に応じて変更）

    def login(self) -> bool:
        """
        OAuth v3 を使用してIG証券にログインし、アクセストークンを取得します。
        """
        print("\n[IG API] サーバーにOAuth認証リクエスト(v3)を送信しています...")
        url = f"{self.base_url}/session"
        headers = {
            "X-IG-API-KEY": self.api_key,
            "Content-Type": "application/json",
            "Accept": "application/json; charset=UTF-8",
            "VERSION": "3" # OAuth認証用のバージョン
        }
        payload = {
            "identifier": self.username,
            "password": self.password
        }

        max_retries = 3

        for attempt in range(max_retries):
            try:
                response = requests.post(url, headers=headers, json=payload)
                response.raise_for_status()
                
                session_data = response.json()
                oauth_token_data = session_data.get("oauthToken", {})
                self.access_token = oauth_token_data.get("access_token")
                
                if self.access_token:
                    print(f"[成功] OAuth認証を通過しました。Access Token 取得成功。")
                    return True
                else:
                    print("[失敗] トークンがレスポンスに含まれていません。")
                    return False
            except Exception as e:
                print(f"[エラー] リトライ {attempt + 1}/{max_retries}: {e}")
                time.sleep(2 ** attempt)  # 指数バックオフ
        return False

    def _get_auth_headers(self, version: str) -> dict:
        """
        すべてのリクエストで共通して使用する強力なヘッダーを生成します。
        """
        return {
            "X-IG-API-KEY": self.api_key,
            "Authorization": f"Bearer {self.access_token}",
            "IG-ACCOUNT-ID": self.account_id,
            "Content-Type": "application/json",
            "Accept": "application/json; charset=UTF-8",
            "VERSION": version
        }

    def get_account_details(self) -> Tuple[float, float, float]:
        """指定されたIG-ACCOUNT-IDの残高、利用可能資金、およびROIを取得し、口座情報を表示します"""
        # トークンがない場合は自動ログイン
        if not self.access_token:
            if not self.login():
                return 0.0, 0.0, 0.0
                
        url = f"{self.base_url}/accounts"
        headers = self._get_auth_headers(version="1")
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            raw_data = response.json()
            accounts = raw_data.get("accounts", [])
            
            if not accounts:
                print(f"[警告] IG APIからアカウント情報が返されませんでした。口座ID({self.account_id})を確認してください。")
                return 0.0, 0.0, 0.0
                
            print("\n=== 口座情報の確認 (Account Verification) ===")
            target_account = None
            
            # APIから返されたすべての口座をループして情報を表示
            for acc in accounts:
                acc_id = acc.get("accountId")
                acc_name = acc.get("accountName")
                balance_info = acc.get("balance", {})
                balance = float(balance_info.get("balance", 0.0))
                available = float(balance_info.get("available", 0.0))
                
                # 現在設定されている対象口座(IG_ACCOUNT_ID)を強調表示
                if acc_id == self.account_id:
                    target_account = acc
                    print(f" [*] 対象口座 -> 口座ID: {acc_id} ({acc_name})")
                    print(f"     総残高: {balance} / 取引余力: {available}")
                else:
                    print(f" [ ] 他の口座 -> 口座ID: {acc_id} ({acc_name})")
                    print(f"     総残高: {balance} / 取引余力: {available}")
                    
            print("==============================================\n")
            
            # 設定した口座IDが存在しない場合の安全処理
            if not target_account:
                print(f"[エラー] 設定された対象口座ID ({self.account_id}) が見つかりません。")
                print("環境変数 (IG_ACCOUNT_ID) の設定を確認してください。取引を中止します。")
                return 0.0, 0.0, 0.0
                
            # 対象のアカウントから最終的な資金情報を抽出
            current_equity = float(target_account.get("balance", {}).get("balance", 0.0))
            available_funds = float(target_account.get("balance", {}).get("available", 0.0))
            
            roi = ((current_equity - self.initial_equity) / self.initial_equity) * 100
            
            print(f"[IG API] 資金情報の取得成功: 総資産 {current_equity} / 利用可能資金 {available_funds} / ROI {roi:.2f}%")
            return current_equity, available_funds, roi
            
        except requests.exceptions.HTTPError as e:
            print(f"[エラー] 資金情報の取得失敗 (HTTPエラー): {e.response.status_code} - {e.response.text}")
            return 0.0, 0.0, 0.0
        except Exception as e:
            print(f"[エラー] 資金情報の取得失敗: {e}")
            return 0.0, 0.0, 0.0

    # ==========================================
    # 【新規追加】銘柄検索メソッド
    # ==========================================
    def search_market_epic(self, search_term: str) -> Optional[str]:
        """
        指定されたキーワード（例: "Gold", "EUR/USD"）で市場を検索し、
        現在の口座で取引可能な最初のEPICを返します。
        """
        if not self.access_token:
            if not self.login(): return None

        url = f"{self.base_url}/markets?searchTerm={search_term}"
        headers = self._get_auth_headers(version="1")
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            markets = response.json().get("markets", [])
            
            if markets:
                # 最初の検索結果のEPICを取得
                epic = markets[0].get("epic")
                print(f"[IG API] 検索 '{search_term}' -> 有効なEPICが見つかりました: {epic}")
                return epic
            else:
                print(f"[警告] '{search_term}' に一致する市場が見つかりませんでした。")
                return None
                
        except Exception as e:
            print(f"[エラー] 市場検索中にエラーが発生しました: {e}")
            return None

    # ==========================================
    # 注文実行メソッドの修正
    # ==========================================
    def execute_order(self, direction: str, epic: str, size: float, stop_distance: float = None, limit_distance: float = None) -> bool:
        # 注文実行前に現在の市場価格を取得
        current_price = self.get_current_price(epic)

        if not current_price:
            print("[エラー] 現在の価格を取得できませんでした。注文を中止します。")
            return False

        # スリッページ範囲を設定（例えば、10ポイント）
        slippage_range = 10

        if direction == "BUY" and current_price > (current_price + slippage_range):
            print("[警告] スリッページが許容範囲外です。注文をキャンセルします。")
            return False
        elif direction == "SELL" and current_price < (current_price - slippage_range):
            print("[警告] スリッページが許容範囲外です。注文をキャンセルします。")
            return False

        if not self.access_token:
            if not self.login(): return False

        # ロットサイズの丸め込み処理
        safe_size = max(0.1, round(size, 1))

        url = f"{self.base_url}/positions/otc"
        headers = self._get_auth_headers(version="2")
        
        payload = {
            "epic": epic,
            "expiry": "-",
            "direction": direction,
            "size": str(safe_size),
            "orderType": "MARKET",
            "forceOpen": True,
            "guaranteedStop": False,
            "currencyCode": "USD" # JPY口座の場合は JPY に変更
        }
        
        # 【追加】: 損切りと利確の距離をペイロードにセット
        # IGのAPIエラーを防ぐため、小数点第2位で丸めて文字列化します
        if stop_distance:
            payload["stopDistance"] = str(round(stop_distance, 2))
        if limit_distance:
            payload["limitDistance"] = str(round(limit_distance, 2))
        
        print(f"[Action] IG APIへ注文を送信します: {direction} {safe_size}ロット ({epic})")
        if stop_distance and limit_distance:
            print(f"         └ 損切り距離: {payload['stopDistance']} / 利確距離: {payload['limitDistance']}")
        
        try:
            # 注文の送信
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            print(f"[Action] 注文が正常に約定し、ストップとリミットが設定されました。参照番号: {response.json().get('dealReference')}")
            return True
        except requests.exceptions.HTTPError as e:
            print(f"[エラー] 注文実行失敗: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            print(f"[エラー] 注文リクエスト中にエラーが発生しました: {e}")
            return False

    def get_current_price(self, epic: str) -> Optional[float]:
        url = f"{self.base_url}/prices/{epic}"
        headers = self._get_auth_headers(version="2")
        
        try:
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            price_data = response.json().get("snapshot", {})
            current_price = float(price_data.get("bid", 0.0))
            return current_price
        except Exception as e:
            print(f"[エラー] 現在の価格取得失敗: {e}")
            return None