#!/usr/bin/env python3
"""
Clio Setup Script
Checks Ollama installation, pulls required models, and initializes databases.
Run from the project root: python scripts/setup.py
"""
import subprocess
import sys
import os
import time
import urllib.request
from pathlib import Path

REQUIRED_MODELS = ["qwen3:8b", "bge-m3"]
OLLAMA_DOWNLOAD_URL = "https://ollama.com/download/windows"
BACKEND_DIR = Path(__file__).parent.parent / "backend"


def check_ollama() -> bool:
    print("\n[1/4] Checking Ollama installation...")
    try:
        result = subprocess.run(["ollama", "--version"], capture_output=True, text=True)
        print(f"  ✅ Ollama found: {result.stdout.strip()}")
        return True
    except FileNotFoundError:
        print("  ❌ Ollama not found.")
        print(f"     Please install from: {OLLAMA_DOWNLOAD_URL}")
        print("     After installing, run this script again.")
        return False


def check_ollama_running() -> bool:
    print("\n[2/4] Checking Ollama service...")
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=3)
        print("  ✅ Ollama service is running")
        return True
    except Exception:
        print("  ⚡ Ollama service not running. Attempting to start it...")
        subprocess.Popen(
            ["ollama", "serve"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        time.sleep(4)
        try:
            urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5)
            print("  ✅ Ollama service started")
            return True
        except Exception:
            print("  ❌ Could not start Ollama. Please run 'ollama serve' manually in another terminal.")
            return False


def pull_models() -> None:
    print("\n[3/4] Pulling required models (first run may take several minutes)...")
    for model in REQUIRED_MODELS:
        print(f"  Pulling {model} ...")
        result = subprocess.run(["ollama", "pull", model])
        if result.returncode == 0:
            print(f"  ✅ {model} ready")
        else:
            print(f"  ❌ Failed to pull {model} — check Ollama logs")


def init_databases() -> None:
    print("\n[4/4] Initializing databases...")

    # Create .env from .env.example if absent
    env_file = BACKEND_DIR.parent / ".env"
    env_example = BACKEND_DIR.parent / ".env.example"
    if not env_file.exists() and env_example.exists():
        env_file.write_text(env_example.read_text(encoding="utf-8"), encoding="utf-8")
        print("  ✅ Created .env from .env.example (edit as needed)")

    sys.path.insert(0, str(BACKEND_DIR))
    os.chdir(BACKEND_DIR)

    try:
        from storage.init_db import init_db
        init_db()
    except Exception as e:
        print(f"  ❌ DB init failed: {e}")
        raise


def main() -> None:
    print("=" * 52)
    print("  Clio — First-Time Setup")
    print("=" * 52)

    if not check_ollama():
        sys.exit(1)
    if not check_ollama_running():
        sys.exit(1)
    pull_models()
    init_databases()

    print("\n" + "=" * 52)
    print("  ✅ Setup complete!")
    print()
    print("  To start the backend:")
    print("    cd backend")
    print("    venv\\Scripts\\activate   # Windows")
    print("    uvicorn main:app --port 8765 --reload")
    print("=" * 52)


if __name__ == "__main__":
    main()
