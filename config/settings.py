# config/settings.py
import os

from dotenv import load_dotenv
load_dotenv()


# IG API設定
IG_API_URL = os.getenv("IG_API_URL", "https://api.ig.com/gateway/deal")
IG_API_KEY = os.getenv("IG_API_KEY")

if not IG_API_KEY:
    raise ValueError("IG_API_KEY must be set in environment variables.")

# 新しい OAuth 3.0 認証用の設定
IG_IDENTIFIER = os.getenv("IG_IDENTIFIER")
IG_PASSWORD = os.getenv("IG_PASSWORD")
IG_ACCOUNT_ID = os.getenv("IG_ACCOUNT_ID")

if not IG_IDENTIFIER or not IG_PASSWORD or not IG_ACCOUNT_ID:
    raise ValueError("IG_IDENTIFIER, IG_PASSWORD, and IG_ACCOUNT_ID must be set in environment variables.")

# Ollama API設定
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")

if not OLLAMA_URL:
    raise ValueError("OLLAMA_URL must be set in environment variables.")

# モデル定義
NLP_MODEL = "hermes3"
MATH_MODEL = "qwen2-math:7b"