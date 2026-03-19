"""
Tests for storage/lance_store.py

Uses tmp_path fixture to keep each test isolated from real data.
Monkeypatches storage.lance_store.settings to redirect LanceDB path.
"""
import pytest
import lancedb

from config import Settings
from storage.init_db import init_db


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_event(event_id: str, timestamp: float, vector=None) -> dict:
    """Build a minimal lance_events row."""
    if vector is None:
        vector = [0.1] * 1024
    return {
        "id": event_id,
        "vector": vector,
        "content": f"content for {event_id}",
        "source": "manual",
        "app_name": "test_app",
        "timestamp": timestamp,
        "date_str": "2026-03-20",
    }


def _make_file_chunk(chunk_id: str, vector=None) -> dict:
    """Build a minimal lance_files row."""
    if vector is None:
        vector = [0.2] * 1024
    return {
        "id": chunk_id,
        "vector": vector,
        "content": f"file content for {chunk_id}",
        "file_path": "/tmp/test.txt",
        "file_name": "test.txt",
        "file_type": "txt",
        "chunk_index": 0,
        "is_pinned": False,
        "pinned_priority": 1.0,
        "modified_at": 1742400000.0,
    }


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def db_settings(tmp_path):
    """Settings pointing at an isolated tmp_path database."""
    return Settings(
        LANCEDB_PATH=str(tmp_path / "lancedb"),
        SQLITE_PATH=str(tmp_path / "test.db"),
    )


@pytest.fixture(autouse=True)
def patch_lance_settings(db_settings, monkeypatch):
    """
    Redirect storage.lance_store.settings to the tmp_path settings.
    Also initialise the DB tables so lance_store can open them.
    """
    import storage.lance_store as ls
    monkeypatch.setattr(ls, "settings", db_settings)
    init_db(db_settings)


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_insert_and_search_event():
    """Inserting an event and searching with the same vector should return it."""
    from storage.lance_store import insert_event, search_events

    vector = [0.1] * 1024
    event = _make_event("evt-001", timestamp=1742400000.0, vector=vector)

    returned_id = await insert_event(event)
    assert returned_id == "evt-001"

    results = await search_events(vector, top_k=5)
    ids = [r["id"] for r in results]
    assert "evt-001" in ids

    # All results must have a 'score' key (renamed from _distance)
    for r in results:
        assert "score" in r
        assert "_distance" not in r


@pytest.mark.asyncio
async def test_search_events_time_filter():
    """Time-range filter should restrict results to matching timestamps."""
    from storage.lance_store import insert_event, search_events

    vector = [0.1] * 1024
    early = _make_event("evt-early", timestamp=1000.0, vector=vector)
    late = _make_event("evt-late", timestamp=9000.0, vector=vector)

    await insert_event(early)
    await insert_event(late)

    # Filter to only the early event's time window
    results = await search_events(vector, time_range=(500.0, 2000.0), top_k=5)
    ids = [r["id"] for r in results]
    assert "evt-early" in ids
    assert "evt-late" not in ids


@pytest.mark.asyncio
async def test_insert_and_search_file_chunk():
    """Inserting a file chunk and searching with the same vector should return it."""
    from storage.lance_store import insert_file_chunk, search_files

    vector = [0.2] * 1024
    chunk = _make_file_chunk("chunk-001", vector=vector)

    returned_id = await insert_file_chunk(chunk)
    assert returned_id == "chunk-001"

    results = await search_files(vector, top_k=5)
    ids = [r["id"] for r in results]
    assert "chunk-001" in ids

    for r in results:
        assert "score" in r
        assert "_distance" not in r


@pytest.mark.asyncio
async def test_delete_event_by_id():
    """After deletion, a search should no longer return the deleted event."""
    from storage.lance_store import insert_event, search_events, delete_by_id

    vector = [0.1] * 1024
    event = _make_event("evt-del", timestamp=1742400000.0, vector=vector)
    await insert_event(event)

    # Confirm it's present
    before = await search_events(vector, top_k=10)
    assert any(r["id"] == "evt-del" for r in before)

    deleted = await delete_by_id("lance_events", "evt-del")
    assert deleted is True

    # Should no longer appear
    after = await search_events(vector, top_k=10)
    assert not any(r["id"] == "evt-del" for r in after)


@pytest.mark.asyncio
async def test_delete_nonexistent_returns_true():
    """Deleting a non-existent id should still return True (LanceDB doesn't error)."""
    from storage.lance_store import delete_by_id

    result = await delete_by_id("lance_events", "does-not-exist")
    assert result is True
