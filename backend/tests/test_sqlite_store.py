"""
Tests for storage/sqlite_store.py

Each test runs against a fresh SQLite DB in a tmp_path, patching
storage.sqlite_store.settings so the module uses the temp DB.
"""
import json
import sqlite3
import time

import pytest

from storage.init_db import init_db
from config import Settings
import storage.sqlite_store as ss


@pytest.fixture(autouse=True)
def setup_db(tmp_path, monkeypatch):
    """Create a fresh DB for every test and redirect sqlite_store.settings."""
    cfg = Settings(
        LANCEDB_PATH=str(tmp_path / "lancedb"),
        SQLITE_PATH=str(tmp_path / "test.db"),
    )
    init_db(cfg)
    monkeypatch.setattr(ss, "settings", cfg)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_file(suffix: str = "") -> dict:
    return {
        "id": f"file-{suffix or 'a'}",
        "file_path": f"/tmp/doc{suffix}.txt",
        "file_name": f"doc{suffix}.txt",
        "file_type": "txt",
        "file_size": 1024,
        "created_at": 1_700_000_000.0,
        "modified_at": 1_700_000_001.0,
        "last_accessed": time.time(),
        "is_pinned": 0,
        "summary": None,
    }


def _make_event(suffix: str = "") -> dict:
    return {
        "id": f"evt-{suffix or 'a'}",
        "event_type": "app_switch",
        "app_name": "Notepad",
        "window_title": "untitled",
        "timestamp": 1_700_000_010.0,
        "date_str": "2023-11-15",
        "raw_content": "hello world",
        "lance_id": f"lance-{suffix or 'a'}",
    }


def _make_pinned(suffix: str = "", lance_ids=None) -> dict:
    if lance_ids is None:
        lance_ids = ["lv-1", "lv-2"]
    return {
        "id": f"pin-{suffix or 'a'}",
        "source_type": "file",
        "source_path": f"/tmp/doc{suffix}.txt",
        "display_name": f"doc{suffix}",
        "created_at": 1_700_000_020.0,
        "lance_ids": json.dumps(lance_ids),
    }


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_upsert_file(setup_db):
    """upsert_file stores a file and get_recent_files returns it."""
    f = _make_file("1")
    returned_id = await ss.upsert_file(f)
    assert returned_id == f["id"]

    rows = await ss.get_recent_files()
    assert len(rows) == 1
    assert rows[0]["id"] == f["id"]
    assert rows[0]["file_path"] == f["file_path"]


@pytest.mark.asyncio
async def test_upsert_file_replace(setup_db, tmp_path):
    """Upserting the same file_path twice leaves only one row in the DB."""
    f = _make_file("dup")
    await ss.upsert_file(f)

    f_updated = dict(f, summary="updated summary")
    await ss.upsert_file(f_updated)

    rows = await ss.get_recent_files()
    assert len(rows) == 1
    assert rows[0]["summary"] == "updated summary"


@pytest.mark.asyncio
async def test_log_event(setup_db, tmp_path):
    """log_event inserts a row that is visible via direct sqlite3 query."""
    e = _make_event("e1")
    returned_id = await ss.log_event(e)
    assert returned_id == e["id"]

    # Verify directly through sqlite3
    conn = sqlite3.connect(ss.settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.execute("SELECT * FROM events WHERE id = ?", (e["id"],))
    row = cur.fetchone()
    conn.close()

    assert row is not None
    assert row["event_type"] == "app_switch"
    assert row["app_name"] == "Notepad"
    assert row["lance_id"] == e["lance_id"]


@pytest.mark.asyncio
async def test_add_and_get_pinned(setup_db):
    """add_pinned stores a record; get_pinned_all returns it with lance_ids as list."""
    p = _make_pinned("p1", lance_ids=["lv-10", "lv-11"])
    returned_id = await ss.add_pinned(p)
    assert returned_id == p["id"]

    rows = await ss.get_pinned_all()
    assert len(rows) == 1
    assert rows[0]["id"] == p["id"]
    assert isinstance(rows[0]["lance_ids"], list)
    assert rows[0]["lance_ids"] == ["lv-10", "lv-11"]


@pytest.mark.asyncio
async def test_remove_pinned_found(setup_db):
    """remove_pinned returns True and the record is gone afterward."""
    p = _make_pinned("del")
    await ss.add_pinned(p)

    result = await ss.remove_pinned(p["id"])
    assert result is True

    rows = await ss.get_pinned_all()
    assert rows == []


@pytest.mark.asyncio
async def test_remove_pinned_not_found(setup_db):
    """remove_pinned returns False when the id does not exist."""
    result = await ss.remove_pinned("nonexistent-id")
    assert result is False


@pytest.mark.asyncio
async def test_get_recent_files_limit(setup_db):
    """Inserting 5 files and requesting limit=3 returns exactly 3 rows."""
    base_time = time.time()
    for i in range(5):
        f = {
            "id": f"file-{i}",
            "file_path": f"/tmp/file{i}.txt",
            "file_name": f"file{i}.txt",
            "file_type": "txt",
            "file_size": 100,
            "created_at": base_time,
            "modified_at": base_time,
            "last_accessed": base_time + i,  # different access times
            "is_pinned": 0,
            "summary": None,
        }
        await ss.upsert_file(f)

    rows = await ss.get_recent_files(limit=3)
    assert len(rows) == 3
    # Most recently accessed file should be first
    assert rows[0]["id"] == "file-4"
