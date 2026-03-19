# backend/tests/conftest.py
import pytest
import os

from storage.init_db import init_db
from config import Settings

# Ensure tests use temp paths, not the real data/ directory
@pytest.fixture(autouse=True)
def isolate_settings(tmp_path, monkeypatch):
    """Redirect data paths to tmp_path for all tests and initialize test DB."""
    lancedb_path = str(tmp_path / "lancedb")
    sqlite_path = str(tmp_path / "test.db")

    monkeypatch.setenv("LANCEDB_PATH", lancedb_path)
    monkeypatch.setenv("SQLITE_PATH", sqlite_path)
    monkeypatch.setenv("LLM_MODE", "local")

    # Initialize test database with explicit paths
    test_settings = Settings(
        LANCEDB_PATH=lancedb_path,
        SQLITE_PATH=sqlite_path,
        LLM_MODE="local"
    )
    init_db(test_settings)
