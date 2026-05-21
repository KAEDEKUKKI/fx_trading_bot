import requests
import json
from datetime import datetime, timedelta

class IGClient:
    def __init__(self, api_key, identifier, password, api_url="https://api.ig.com/gateway/deal"):
        self.api_url = api_url
        self.api_key = api_key
        self.identifier = identifier
        self.password = password
        self.session = requests.Session()
        
        # OAuthセッション管理用変数
        self.access_token = None
        self.refresh_token = None
        self.token_expiry = None
        self.account_id = None

    def login(self) -> bool:
        """OAuthログイン処理（Version 3）"""
        url = f"{self.api_url}/session"
        headers = {
            'X-IG-API-KEY': self.api_key,
            'Version': '3',
            'Content-Type': 'application/json'
        }
        payload = {
            "identifier": self.identifier,
            "password": self.password
        }

        try:
            response = self.session.post(url, headers=headers, json=payload)

            if response.status_code == 200:
                data = response.json()
                self._update_tokens(data)
                self.account_id = data.get("accountId")
                print("[システム] IG APIへのログイン(OAuth)に成功しました。")
                return True
            else:
                print(f"[エラー] ログイン失敗: {response.text}")
                return False
        except requests.RequestException as e:
            print(f"[エラー] リクエストエラー: {str(e)}")
            return False

    def refresh_session(self):
        # リフレッシュトークンを使用してセッションを更新
        if not self.refresh_token:
            print("[エラー] リフレッシュトークンが存在しません。再ログインが必要です。")
            return self.login()

        url = f"{self.api_url}/session/refresh-token"
        headers = {
            'X-IG-API-KEY': self.api_key,
            'Version': '1',
            'Content-Type': 'application/json'
        }
        payload = {
            "refresh_token": self.refresh_token
        }
        
        try:
            response = self.session.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                data = response.json()
                self._update_tokens(data)
                print("[システム] トークンの自動リフレッシュに成功しました。")
                return True
            else:
                print(f"[警告] トークンのリフレッシュに失敗しました。完全な再ログインを試みます。")
                return self.login()
        except requests.RequestException as e:
            print(f"[エラー] リクエストエラー: {str(e)}")
            return False

    def _update_tokens(self, data):
        # トークンと有効期限を安全なバッファ（-10秒）を設けて保存
        oauth_token = data.get("oauthToken", {})
        self.access_token = oauth_token.get("access_token")
        self.refresh_token = oauth_token.get("refresh_token")
        
        expires_in = int(oauth_token.get("expires_in", 60))
        self.token_expiry = datetime.now() + timedelta(seconds=expires_in - 10)

    def _ensure_valid_token(self):
        # リクエスト実行前にトークンの期限を監視し、必要なら更新する
        if self.token_expiry is None:
            self.login()
        elif datetime.now() >= self.token_expiry:
            self.refresh_session()

    def _get_headers(self, version="1"):
        # OAuth 2.0 に準拠した動的ヘッダー生成
        self._ensure_valid_token()
        
        headers = {
            'X-IG-API-KEY': self.api_key,
            'Authorization': f'Bearer {self.access_token}',
            'Version': version,
            'Content-Type': 'application/json',
            'Accept': 'application/json; charset=UTF-8'
        }
        
        if self.account_id:
            headers['IG-ACCOUNT-ID'] = self.account_id
            
        return headers

    def get_current_price(self, epic: str) -> dict:
        # 現在価格の取得（/markets/{epic} を使用）
        url = f"{self.api_url}/markets/{epic}"
        headers = self._get_headers(version="1") 
        
        response = self.session.get(url, headers=headers)
        
        try:
            response = self.session.get(url, headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                snapshot = data.get("snapshot", {})
                return {
                    "bid": snapshot.get("bid"),
                    "offer": snapshot.get("offer"),
                    "marketStatus": snapshot.get("marketStatus")
                }
            else:
                print(f"[エラー] 価格取得失敗: {response.status_code} - {response.text}")
                return None
        except requests.RequestException as e:
            print(f"[エラー] リクエストエラー: {str(e)}")
            return None

    def create_position(self, epic: str, direction: str, size: float, 
                        stop_level: float = None, limit_level: float = None) -> dict:
        # 注文送信（停損と利確を絶対価格で指定）
        url = f"{self.api_url}/positions/otc"
        headers = self._get_headers(version="2")
        
        payload = {
            "epic": epic,
            "expiry": "-",           
            "direction": direction,  
            "size": str(size),
            "orderType": "MARKET",
            "timeInForce": "EXECUTE_AND_ELIMINATE",
            "guaranteedStop": False, 
            "currencyCode": "USD",
            "forceOpen": True        
        }

        if stop_level is not None:
            payload["stopLevel"] = str(stop_level)
            
        if limit_level is not None:
            payload["limitLevel"] = str(limit_level)

        try:
            response = self.session.post(url, headers=headers, data=json.dumps(payload))
            
            if response.status_code == 200:
                data = response.json()
                print(f"[成功] 注文が送信されました。Deal Reference: {data.get('dealReference')}")
                return data
            else:
                print(f"[エラー] 注文失敗: {response.status_code} - {response.text}")
                return None
        except requests.RequestException as e:
            print(f"[エラー] リクエストエラー: {str(e)}")
            return None

    def get_account_balance(self) -> dict:
        """
        現在の口座残高、利用可能証拠金などのアカウント情報を取得します。
        """
        url = f"{self.api_url}/accounts"
        headers = self._get_headers(version="1")
        
        try:
            response = self.session.get(url, headers=headers)
            
            if response.status_code == 200:
                accounts = response.json().get("accounts", [])
                for acc in accounts:
                    if acc.get("accountId") == self.account_id:
                        balance_info = acc.get("balance", {})
                        return {
                            "balance": balance_info.get("balance"),
                            "available": balance_info.get("available")
                        }
                return None
            else:
                print(f"[エラー] 口座情報の取得に失敗しました: {response.status_code}")
                return None
        except requests.RequestException as e:
            print(f"[エラー] リクエストエラー: {str(e)}")
            return None