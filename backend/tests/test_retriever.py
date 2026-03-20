"""
Tests for rag/retriever.py

All real I/O (search_events, search_files, embedding_client.embed) is mocked.
"""
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

import pytest

try:
    from freezegun import freeze_time
    _FREEZEGUN_AVAILABLE = True
except ImportError:
    _FREEZEGUN_AVAILABLE = False
    # Provide a no-op decorator so tests are skipped gracefully
    def freeze_time(dt):
        import functools
        def decorator(fn):
            @functools.wraps(fn)
            def wrapper(*args, **kwargs):
                pytest.skip("freezegun not installed")
            return wrapper
        return decorator


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_event(id_: str, content: str, score: float = 0.1, **kwargs) -> dict:
    return {"id": id_, "content": content, "source": "ocr", "score": score, **kwargs}


def _make_file(id_: str, content: str, score: float = 0.2,
               is_pinned: bool = False, pinned_priority: float = 1.0,
               **kwargs) -> dict:
    return {
        "id": id_,
        "content": content,
        "source": "file",
        "score": score,
        "is_pinned": is_pinned,
        "pinned_priority": pinned_priority,
        **kwargs,
    }


_FAKE_VECTOR = [[0.1] * 1024]


# ---------------------------------------------------------------------------
# 1. Both tracks merged
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_returns_both_tracks():
    mock_events = [_make_event("e1", "wrote code")]
    mock_files = [_make_file("f1", "readme text")]

    with patch("rag.retriever.search_events", AsyncMock(return_value=mock_events)), \
         patch("rag.retriever.search_files", AsyncMock(return_value=mock_files)), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("what did I do?")

    assert len(results) == 2
    contents = {r["content"] for r in results}
    assert "wrote code" in contents
    assert "readme text" in contents
    assert all("content" in r for r in results)
    assert all("score" in r for r in results)
    assert all("source" in r for r in results)


# ---------------------------------------------------------------------------
# 2. Pinned boost applied
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_pinned_boost():
    base_score = 0.4
    priority = 1.5
    mock_events = []
    mock_files = [_make_file("f1", "pinned doc", score=base_score,
                             is_pinned=True, pinned_priority=priority)]

    with patch("rag.retriever.search_events", AsyncMock(return_value=mock_events)), \
         patch("rag.retriever.search_files", AsyncMock(return_value=mock_files)), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("show me pinned docs")

    assert len(results) == 1
    assert results[0]["score"] == pytest.approx(base_score * priority)


# ---------------------------------------------------------------------------
# 3. Duplicate content deduplication
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_dedup_same_content():
    shared_content = "duplicate chunk"
    mock_events = [_make_event("e1", shared_content, score=0.1)]
    mock_files = [_make_file("f1", shared_content, score=0.2)]

    with patch("rag.retriever.search_events", AsyncMock(return_value=mock_events)), \
         patch("rag.retriever.search_files", AsyncMock(return_value=mock_files)), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("find duplicates")

    assert len(results) == 1
    assert results[0]["content"] == shared_content


# ---------------------------------------------------------------------------
# 4. Time keyword "today" → correct date bounds passed to search_events
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_time_keyword_today():
    captured = {}

    async def fake_search_events(query_vector, time_range, top_k):
        captured["time_range"] = time_range
        return []

    with patch("rag.retriever.search_events", fake_search_events), \
         patch("rag.retriever.search_files", AsyncMock(return_value=[])), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        await retriever.retrieve("what did I do today?")

    tr = captured["time_range"]
    assert tr is not None, "Expected a time_range for 'today'"

    now = datetime.now()
    today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    assert tr[0] == pytest.approx(today_midnight.timestamp(), abs=1)
    # end should be close to now (within 5 seconds)
    assert abs(tr[1] - now.timestamp()) < 5


# ---------------------------------------------------------------------------
# 5. Time keyword "昨天" (yesterday) → yesterday's date bounds
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_time_keyword_yesterday():
    captured = {}

    async def fake_search_events(query_vector, time_range, top_k):
        captured["time_range"] = time_range
        return []

    with patch("rag.retriever.search_events", fake_search_events), \
         patch("rag.retriever.search_files", AsyncMock(return_value=[])), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        await retriever.retrieve("昨天我做了什么?")

    tr = captured["time_range"]
    assert tr is not None, "Expected a time_range for '昨天'"

    now = datetime.now()
    today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    yesterday_midnight = today_midnight - timedelta(days=1)

    assert tr[0] == pytest.approx(yesterday_midnight.timestamp(), abs=1)
    assert tr[1] == pytest.approx(today_midnight.timestamp(), abs=1)


# ---------------------------------------------------------------------------
# 6. No time keyword → time_range=None passed to search_events
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_no_time_keyword():
    captured = {}

    async def fake_search_events(query_vector, time_range, top_k):
        captured["time_range"] = time_range
        return []

    with patch("rag.retriever.search_events", fake_search_events), \
         patch("rag.retriever.search_files", AsyncMock(return_value=[])), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        await retriever.retrieve("what is the project about?")

    assert captured["time_range"] is None, (
        f"Expected None time_range for a query with no time keywords, "
        f"got {captured['time_range']}"
    )


# ---------------------------------------------------------------------------
# 7. Error resilience — one track failing returns the other track's results
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_resilient_when_search_events_fails():
    mock_files = [_make_file("f1", "file content", score=0.3)]

    async def failing_search_events(*args, **kwargs):
        raise RuntimeError("LanceDB not ready")

    with patch("rag.retriever.search_events", failing_search_events), \
         patch("rag.retriever.search_files", AsyncMock(return_value=mock_files)), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("anything")

    assert len(results) == 1
    assert results[0]["content"] == "file content"


@pytest.mark.asyncio
async def test_retrieve_resilient_when_search_files_fails():
    mock_events = [_make_event("e1", "event content", score=0.1)]

    async def failing_search_files(*args, **kwargs):
        raise RuntimeError("LanceDB not ready")

    with patch("rag.retriever.search_events", AsyncMock(return_value=mock_events)), \
         patch("rag.retriever.search_files", failing_search_files), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("anything")

    assert len(results) == 1
    assert results[0]["content"] == "event content"


# ---------------------------------------------------------------------------
# 8. top_k limit respected
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_retrieve_respects_top_k():
    mock_events = [_make_event(f"e{i}", f"event {i}", score=float(i) * 0.1)
                   for i in range(5)]
    mock_files = [_make_file(f"f{i}", f"file {i}", score=float(i) * 0.15)
                  for i in range(5)]

    with patch("rag.retriever.search_events", AsyncMock(return_value=mock_events)), \
         patch("rag.retriever.search_files", AsyncMock(return_value=mock_files)), \
         patch("rag.retriever.embedding_client.embed", AsyncMock(return_value=_FAKE_VECTOR)):

        import rag.retriever as retriever
        results = await retriever.retrieve("show me stuff", top_k=3)

    assert len(results) <= 3


# ---------------------------------------------------------------------------
# 9. Extended time keywords (Phase 2)
# ---------------------------------------------------------------------------

_FROZEN_DT = "2026-03-20 14:30:00"  # Friday, 14:30


@freeze_time(_FROZEN_DT)
def test_retrieve_extended_time_keywords():
    from rag.retriever import _parse_time_range
    from datetime import datetime

    now = datetime(2026, 3, 20, 14, 30, 0)
    today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # last 3 days
    tr = _parse_time_range("最近3天的活动")
    assert tr is not None
    assert abs(tr[0] - (now.timestamp() - 72 * 3600)) < 5
    assert abs(tr[1] - now.timestamp()) < 5

    tr = _parse_time_range("last 3 days summary")
    assert tr is not None

    tr = _parse_time_range("past 3 days")
    assert tr is not None

    # this month
    tr = _parse_time_range("这个月做了什么")
    assert tr is not None
    first_of_month = today_midnight.replace(day=1)
    assert abs(tr[0] - first_of_month.timestamp()) < 5
    assert abs(tr[1] - now.timestamp()) < 5

    tr = _parse_time_range("this month report")
    assert tr is not None

    # this morning → 00:00 to 12:00
    tr = _parse_time_range("上午我做了什么")
    assert tr is not None
    assert abs(tr[0] - today_midnight.timestamp()) < 5
    assert abs(tr[1] - today_midnight.replace(hour=12).timestamp()) < 5

    tr = _parse_time_range("this morning activity")
    assert tr is not None

    # this afternoon → 12:00 to 18:00
    tr = _parse_time_range("下午有什么")
    assert tr is not None
    assert abs(tr[0] - today_midnight.replace(hour=12).timestamp()) < 5
    assert abs(tr[1] - today_midnight.replace(hour=18).timestamp()) < 5

    tr = _parse_time_range("this afternoon")
    assert tr is not None

    # tonight / this evening → 18:00 to now
    tr = _parse_time_range("今晚我看了什么")
    assert tr is not None
    assert abs(tr[0] - today_midnight.replace(hour=18).timestamp()) < 5
    assert abs(tr[1] - now.timestamp()) < 5

    tr = _parse_time_range("tonight plans")
    assert tr is not None

    tr = _parse_time_range("this evening activity")
    assert tr is not None
