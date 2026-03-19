# backend/tests/conftest.py
import pytest
import os

# Ensure tests use temp paths, not the real data/ directory
@pytest.fixture(autouse=True)
def isolate_settings(tmp_path, monkeypatch):
    """Redirect data paths to tmp_path for all tests."""
    monkeypatch.setenv("LANCEDB_PATH", str(tmp_path / "lancedb"))
    monkeypatch.setenv("SQLITE_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("LLM_MODE", "local")
