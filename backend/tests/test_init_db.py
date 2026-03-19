# backend/tests/test_init_db.py
import pytest
import sqlite3
import tempfile
import os
from pathlib import Path
from unittest.mock import patch


@pytest.fixture
def tmp_db_paths(tmp_path):
    """Provide temporary paths for LanceDB and SQLite."""
    return {
        "LANCEDB_PATH": str(tmp_path / "lancedb"),
        "SQLITE_PATH": str(tmp_path / "test.db"),
    }


def test_sqlite_tables_created(tmp_db_paths, monkeypatch):
    """init_db() creates all three SQLite tables."""
    for k, v in tmp_db_paths.items():
        monkeypatch.setenv(k, v)

    from config import Settings
    from storage.init_db import _init_sqlite

    _init_sqlite(Settings())

    conn = sqlite3.connect(tmp_db_paths["SQLITE_PATH"])
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = {row[0] for row in cur.fetchall()}
    conn.close()

    assert "files" in tables
    assert "events" in tables
    assert "pinned_memory" in tables


def test_sqlite_idempotent(tmp_db_paths, monkeypatch):
    """Running _init_sqlite twice does not raise."""
    for k, v in tmp_db_paths.items():
        monkeypatch.setenv(k, v)

    from config import Settings
    from storage.init_db import _init_sqlite

    s = Settings()
    _init_sqlite(s)
    _init_sqlite(s)  # second run — must not fail


def test_lancedb_tables_created(tmp_db_paths, monkeypatch):
    """init_db() creates lance_events and lance_files tables."""
    for k, v in tmp_db_paths.items():
        monkeypatch.setenv(k, v)

    from config import Settings
    from storage.init_db import _init_lancedb
    import lancedb

    s = Settings()
    _init_lancedb(s)

    db = lancedb.connect(tmp_db_paths["LANCEDB_PATH"])
    assert "lance_events" in db.list_tables().tables
    assert "lance_files" in db.list_tables().tables


def test_lancedb_idempotent(tmp_db_paths, monkeypatch):
    """Running _init_lancedb twice does not raise."""
    for k, v in tmp_db_paths.items():
        monkeypatch.setenv(k, v)

    from config import Settings
    from storage.init_db import _init_lancedb

    s = Settings()
    _init_lancedb(s)
    _init_lancedb(s)
