import os
import re
import requests

# 使用するモデルの定義
MODEL_NAME = "qwen2.5-coder:14b"
OLLAMA_URL = "http://localhost:11434/api/generate"

# 監査対象のディレクトリとファイルの定義
TARGET_DIRS = ["config", "core", "agents", "workflow"]
TARGET_FILES = ["main.py"]
OUTPUT_TMP_DIR = "tmp"

def bundle_project_context():
    """
    プロジェクトのディレクトリ構造と全ソースコードを1つのテキストにまとめる関数
    """
    context = "Here is my quantitative trading bot project structure and source code.\n\n"
    
    context += "=== PROJECT STRUCTURE ===\n"
    for root, dirs, files in os.walk("."):
        if any(p in root for p in [".venv", "__pycache__", ".git", OUTPUT_TMP_DIR]):
            continue
        level = root.count(os.sep)
        indent = " " * 4 * (level)
        context += f"{indent}{os.path.basename(root)}/\n"
        sub_indent = " " * 4 * (level + 1)
        for f in files:
            if f.endswith(".py") and f != "code_auditor.py":
                context += f"{sub_indent}{f}\n"
                
    context += "\n=== SOURCE CODE ===\n"
    
    all_paths = []
    for d in TARGET_DIRS:
        if os.path.exists(d):
            for f in os.listdir(d):
                if f.endswith(".py"):
                    all_paths.append(os.path.join(d, f))
    for f in TARGET_FILES:
        if os.path.exists(f):
            all_paths.append(f)
            
    for path in all_paths:
        context += f"\n--- File: {path} ---\n"
        with open(path, "r", encoding="utf-8") as file:
            context += file.read()
            
    return context

def parse_and_save_optimized_files(response_text):
    """
    Ollamaからの応答からカスタムタグを検出し、修正が必要な部分のみを含んだファイルをtmp/に生成する関数
    """
    pattern = re.compile(r'<<<START_FILE:\s*(.*?)\s*>>>\n([\s\S]*?)<<<END_FILE:\s*\1\s*>>>')
    matches = pattern.findall(response_text)
    
    if not matches:
        print("[-] 修正が必要なファイルのコードブロックが検出されませんでした。生成が途中で切れていないか確認してください。")
        return
        
    print(f"[*] 修正が必要なファイルを {OUTPUT_TMP_DIR}/ にエクスポートしています...")
    os.makedirs(OUTPUT_TMP_DIR, exist_ok=True)
    
    for file_path, code_content in matches:
        file_path = file_path.strip()
        
        clean_code = code_content.strip()
        clean_code = re.sub(r'^```python\n', '', clean_code)
        clean_code = re.sub(r'\n```$', '', clean_code)
        
        target_path = os.path.join(OUTPUT_TMP_DIR, file_path)
        os.makedirs(os.path.dirname(target_path), exist_ok=True)
        
        with open(target_path, "w", encoding="utf-8") as f:
            f.write(clean_code)
            
        print(f"[+] ファイルを保存しました: {target_path}")

def execute_project_audit():
    """
    出力制限を回避するため、修正箇所のみをピンポイントで抽出・保存させるメイン関数
    """
    print("[*] プロジェクト構造とソースコードをスキャン中...")
    project_code = bundle_project_context()
    
    # 修正箇所のみの出力、およびコメントの保持を厳格に要求するプロンプト
    system_prompt = (
        "You are an elite Enterprise Quantitative Trading Systems Architect.\n"
        "Review the provided Python trading bot project for security vulnerabilities, async performance bottlenecks, "
        "and lack of advanced order/risk controls (Limit/Stop orders, mandatory Stop-Loss/Take-Profit).\n\n"
        
        "CRITICAL REQUIREMENTS FOR YOUR OUTPUT:\n"
        "1. Provide a concise text summary of required fixes in Japanese.\n"
        "2. Do NOT output the entire file content. ONLY output the specific functions, classes, or code blocks that NEED modification.\n"
        "3. You MUST preserve all existing original comments and docstrings within those modified blocks. Do NOT delete or alter any comments.\n"
        "4. Wrap ONLY the modified portions of each file with these structural tags:\n"
        "<<<START_FILE:relative_path_of_file>>>\n"
        "[Insert ONLY the revised functions, classes, or code blocks here. Keep original comments intact.]\n"
        "<<<END_FILE:relative_path_of_file>>>\n\n"
        
        "Example Output Format:\n"
        "### core/ig_client.py の修正箇所\n"
        "- 注文メソッドに損切り設定を追加し、非同期化します。\n"
        "<<<START_FILE:core/ig_client.py>>>\n"
        "async def create_order(self, symbol, order_type, limit_price=None, stop_loss=None):\n"
        "    # 既存のコメントもそのまま保持\n"
        "    # ... 修正されたロジック ...\n"
        "    pass\n"
        "<<<END_FILE:core/ig_client.py>>>"
    )
    
    payload = {
        "model": MODEL_NAME,
        "system": system_prompt,
        "prompt": project_code,
        "stream": False,
        "options": {
            "temperature": 0.1,
            "num_ctx": 32768      # 入力コンテキストは広く維持
        }
    }
    
    print(f"[*] Ollama API ({MODEL_NAME}) へ修正箇所限定の監査リクエストを送信中...")
    try:
        response = requests.post(OLLAMA_URL, json=payload)
        response.raise_for_status()
        result = response.json()
        
        response_text = result.get("response", "")
        
        print("\n==================================================")
        print(response_text)
        print("==================================================")
        
        parse_and_save_optimized_files(response_text)
        print("[+] 修正箇所の監査、および差分ファイルの自動生成が完了しました。")
        
    except Exception as e:
        print(f"[-] Ollama APIとの通信に失敗しました: {e}")

if __name__ == "__main__":
    execute_project_audit()