import os
from dotenv import load_dotenv

# 環境変数の読み込み
load_dotenv()

IG_API_KEY = os.getenv("IG_API_KEY")
IG_IDENTIFIER = os.getenv("IG_IDENTIFIER")
IG_PASSWORD = os.getenv("IG_PASSWORD")
IG_API_URL = os.getenv("IG_API_URL", "https://demo-api.ig.com/gateway/deal")

# 監視するFX通貨ペアのリスト
# IG証券では、標準（Standard）とミニ（Mini）でEPICコードが異なります
# 例として、ミニ銘柄には通常「MINI」が含まれます（実際の正確なEPICはIGのプラットフォームで確認してください）
FX_WATCHLIST = [
    {
        "symbol": "EURUSD=X", 
        "name": "EUR/USD", 
        "standard_epic": "CS.D.EURUSD.TODAY.IP", 
        "mini_epic": "CS.D.EURUSD.MINI.IP"
    },
    {
        "symbol": "GBPUSD=X", 
        "name": "GBP/USD", 
        "standard_epic": "CS.D.GBPUSD.TODAY.IP", 
        "mini_epic": "CS.D.GBPUSD.MINI.IP"
    },
    {
        "symbol": "JPY=X",    
        "name": "USD/JPY", 
        "standard_epic": "CS.D.USDJPY.TODAY.IP", 
        "mini_epic": "CS.D.USDJPY.MINI.IP"
    }
]