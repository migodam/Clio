# backend/tests/test_config.py
import os
import pytest
from unittest.mock import patch


def test_default_settings():
    """Settings should have sensible defaults without a .env file."""
    with patch.dict(os.environ, {}, clear=True):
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
        assert s.EMBED_BATCH_INTERVAL == 300
        assert s.EMBED_BATCH_SIZE == 50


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
