# backend/tests/test_event_buffer.py
import asyncio
import pytest
import time
from unittest.mock import AsyncMock, patch


@pytest.fixture
def buffer():
    from collectors.event_buffer import EventBuffer
    from config import Settings
    s = Settings()
    s.EMBED_BATCH_INTERVAL = 9999  # disable auto-flush during tests
    s.EMBED_BATCH_SIZE = 50
    return EventBuffer(s)


def test_add_event(buffer):
    """add() puts an event in the queue."""
    buffer.add({"content": "test event", "source": "manual"})
    assert buffer.size == 1


def test_dedup_within_window(buffer):
    """Duplicate content within the short dedup window is dropped."""
    buffer.add({"content": "same content", "source": "ocr"})
    buffer.add({"content": "same content", "source": "ocr"})
    assert buffer.size == 1


def test_dedup_different_content(buffer):
    """Different content is always accepted."""
    buffer.add({"content": "content A", "source": "ocr"})
    buffer.add({"content": "content B", "source": "ocr"})
    assert buffer.size == 2


def test_dedup_after_window_expired(buffer):
    """Same content is accepted again after dedup window expires."""
    buffer.add({"content": "old content", "source": "ocr"})
    # Force expire by manipulating cache
    buffer._dedup_cache[("ocr", "", "", "old content")] = time.time() - 120
    buffer.add({"content": "old content", "source": "ocr"})
    assert buffer.size == 2


def test_dedup_allows_same_content_from_different_sources(buffer):
    buffer.add({"content": "same content", "source": "ocr"})
    buffer.add({"content": "same content", "source": "app_switch"})
    assert buffer.size == 2


@pytest.mark.asyncio
async def test_flush_clears_queue(buffer):
    """flush() empties the queue."""
    buffer.add({"content": "event 1", "source": "manual"})
    buffer.add({"content": "event 2", "source": "manual"})
    assert buffer.size == 2
    with patch("collectors.event_buffer.embedding_client.embed", new=AsyncMock(return_value=[[0.0] * 1024, [0.0] * 1024])), \
         patch("collectors.event_buffer.insert_event", new=AsyncMock(return_value="id")), \
         patch("collectors.event_buffer.log_event", new=AsyncMock(return_value="id")):
        await buffer.flush()
    assert buffer.size == 0


@pytest.mark.asyncio
async def test_flush_empty_queue_no_error(buffer):
    """flush() on empty queue does not raise."""
    await buffer.flush()  # must not raise — no mocks needed, returns early
    assert buffer.size == 0


@pytest.mark.asyncio
async def test_size_based_early_flush(monkeypatch):
    """Buffer triggers flush when EMBED_BATCH_SIZE is reached."""
    from collectors.event_buffer import EventBuffer
    from config import Settings

    flushed = []

    s = Settings()
    s.EMBED_BATCH_INTERVAL = 9999
    s.EMBED_BATCH_SIZE = 2
    buf = EventBuffer(s)

    # Patch flush to record calls without locking issues
    original_flush = buf.flush
    async def tracking_flush():
        flushed.append(True)
        await original_flush()
    buf.flush = tracking_flush

    # Simulate a started background task (sets self._task to non-None)
    buf._task = asyncio.create_task(asyncio.sleep(9999))

    with patch("collectors.event_buffer.embedding_client.embed", new=AsyncMock(return_value=[[0.0] * 1024, [0.0] * 1024])), \
         patch("collectors.event_buffer.insert_event", new=AsyncMock(return_value="id")), \
         patch("collectors.event_buffer.log_event", new=AsyncMock(return_value="id")):
        buf.add({"content": "event one", "source": "manual"})
        assert len(flushed) == 0   # not flushed yet (size < EMBED_BATCH_SIZE)

        buf.add({"content": "event two", "source": "manual"})
        await asyncio.sleep(0)     # let event loop run the ensured future
        assert len(flushed) == 1   # flush triggered at batch size

    buf._task.cancel()
