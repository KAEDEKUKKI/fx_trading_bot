import requests
from config import settings

class OllamaClient:
    def __init__(self):
        self.base_url = settings.OLLAMA_URL

    def generate(self, model_name: str, prompt: str) -> str:
        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False
        }
        try:
            response = requests.post(self.base_url, json=payload)
            response.raise_for_status()
            return response.json().get("response", "").strip()
        except requests.RequestException as e:
            print(f"[エラー] Ollama API通信エラー ({model_name}): {e}")
            return ""
