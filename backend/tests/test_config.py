# backend/tests/test_config.py
import os
import pytest
from unittest.mock import patch
from pathlib import Path


def test_default_settings(tmp_path):
    """Settings should have sensible defaults without a .env file."""
    override_dir = str(tmp_path / "runtime-defaults")
    with patch.dict(os.environ, {"CLIO_RUNTIME_DIR": override_dir}, clear=True):
        # Import fresh each time by bypassing module cache
        import importlib
        import config
        importlib.reload(config)
        s = config.Settings()
        assert s.LLM_MODE == "local"
        assert s.OLLAMA_BASE_URL == "http://localhost:11434"
        assert s.LLM_MODEL == "qwen3:8b"
        assert s.TOP_K == 5
        assert s.PINNED_WEIGHT == 1.5
        assert s.BACKEND_PORT == 8765
        assert s.EMBED_BATCH_INTERVAL == 15
        assert s.EMBED_BATCH_SIZE == 10
        assert Path(s.RUNTIME_DIR).name == "runtime-defaults"
        assert s.ENV_PATH.endswith(".env")


def test_env_override():
    """Env vars must override defaults."""
    overrides = {"LLM_MODE": "api", "TOP_K": "10", "API_KEY": "sk-test"}
    with patch.dict(os.environ, overrides):
        from config import Settings
        s = Settings()
        assert s.LLM_MODE == "api"
        assert s.TOP_K == 10
        assert s.API_KEY == "sk-test"


def test_settings_singleton_exists():
    """The module-level singleton must be importable."""
    from config import settings
    assert settings is not None
    assert hasattr(settings, "LLM_MODE")


def test_runtime_dir_override():
    override_dir = str(Path.cwd() / "tmp-runtime")
    with patch.dict(os.environ, {"CLIO_RUNTIME_DIR": override_dir}, clear=True):
        import importlib
        import config
        importlib.reload(config)
        s = config.Settings()
        assert s.RUNTIME_DIR == str(Path(override_dir).resolve())
        assert s.ENV_PATH == str((Path(override_dir).resolve() / ".env"))
        assert s.LANCEDB_PATH.startswith(s.RUNTIME_DIR)
        assert s.SQLITE_PATH.startswith(s.RUNTIME_DIR)
