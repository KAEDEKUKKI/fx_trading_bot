import requests
import json

def call_ollama(model_name: str, prompt: str) -> dict:
    # OllamaローカルAPIを呼び出す
    url = "http://localhost:11434/api/generate"
    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "format": "json" # JSON出力を強制
    }
    
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            result_text = response.json().get("response", "")
            return json.loads(result_text)
        else:
            print(f"[エラー] Ollama呼び出し失敗: {response.status_code}")
            return {}
    except Exception as e:
        print(f"[エラー] Ollama接続エラー: {str(e)}")
        return {}