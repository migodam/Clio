"""
EventBuffer — in-memory event queue with short-window deduplication and batch flushing.

Collectors call add() synchronously. A background asyncio task flushes the
queue every EMBED_BATCH_INTERVAL seconds (or when size hits EMBED_BATCH_SIZE).

On flush: calls embedding_client.embed() + writes to LanceDB + SQLite.
"""
import asyncio
import logging
import time
from collections import deque
from datetime import datetime, timezone
from uuid import uuid4

from config import Settings, settings as _default_settings
from models.embedding import embedding_client
from storage.lance_store import insert_event
from storage.sqlite_store import log_event

logger = logging.getLogger(__name__)

DEDUP_WINDOW_SECONDS = 5.0


class EventBuffer:
    def __init__(self, cfg: Settings = None):
        self._cfg = cfg or _default_settings
        self._queue: list[dict] = []
        # (source, app_name, window_title, content) → last_seen Unix timestamp
        self._dedup_cache: dict[tuple[str, str, str, str], float] = {}
        self._lock = asyncio.Lock()
        self._task: asyncio.Task | None = None
        self._last_flush: str | None = None        # ISO timestamp of last flush
        self._flush_times: deque[float] = deque(maxlen=10) # last 10 flush durations in ms

    # ── Public API ────────────────────────────────────────────────────────────

    def add(self, event: dict) -> None:
        """
        Add an event to the buffer.

        Synchronous — safe to call from any context (collectors, API routes).
        Silently drops near-immediate duplicates within DEDUP_WINDOW_SECONDS.

        Args:
            event: Dict with at least {"content": str}. Other keys vary by source.
        """
        content = event.get("content", "")
        dedup_key = (
            str(event.get("source", "")),
            str(event.get("app_name", "")),
            str(event.get("window_title", "")),
            content,
        )
        now = time.time()

        last_seen = self._dedup_cache.get(dedup_key)
        if last_seen is not None and (now - last_seen) < DEDUP_WINDOW_SECONDS:
            return

        self._dedup_cache[dedup_key] = now
        self._queue.append(event)

        # Prune stale dedup cache entries to prevent unbounded growth
        cutoff = now - DEDUP_WINDOW_SECONDS * 2
        self._dedup_cache = {k: v for k, v in self._dedup_cache.items() if v > cutoff}

        # Size-based early flush — don't wait for the timer if queue is full
        if len(self._queue) >= self._cfg.EMBED_BATCH_SIZE and self._task is not None:
            asyncio.ensure_future(self.flush())

    async def flush(self) -> None:
        """
        Flush all queued events.

        Thread-safe via asyncio.Lock. Called by the background task or manually.
        Embeds queued events and persists them to LanceDB + SQLite.
        """
        async with self._lock:
            if not self._queue:
                return
            batch = self._queue.copy()
            self._queue.clear()

        t0 = time.time()
        logger.info(f"EventBuffer: flushing {len(batch)} events")
        for event in batch:
            logger.debug(
                f"  [{event.get('source', '?')}] {event.get('content', '')[:80]}"
            )
        texts = [e["content"] for e in batch]
        try:
            vectors = await embedding_client.embed(texts)
            for event, vector in zip(batch, vectors):
                event_id = str(uuid4())
                ts = event.get("timestamp", time.time())
                lance_data = {
                    "id": event_id,
                    "vector": vector,
                    "content": event.get("content", ""),
                    "source": event.get("source", "manual"),
                    "app_name": event.get("app_name", ""),
                    "timestamp": ts,
                    "date_str": datetime.fromtimestamp(ts).strftime("%Y-%m-%d"),
                }
                sqlite_data = {
                    "id": event_id,
                    "event_type": event.get("source", "manual"),
                    "app_name": event.get("app_name", ""),
                    "window_title": event.get("window_title", ""),
                    "timestamp": ts,
                    "date_str": datetime.fromtimestamp(ts).strftime("%Y-%m-%d"),
                    "raw_content": event.get("content", ""),
                    "lance_id": event_id,
                }
                await insert_event(lance_data)
                await log_event(sqlite_data)
            elapsed_ms = (time.time() - t0) * 1000
            self._flush_times.append(elapsed_ms)
            self._last_flush = datetime.now(timezone.utc).isoformat(timespec="seconds")
            logger.info(f"EventBuffer: persisted {len(batch)} events")
        except Exception as exc:
            logger.error(f"EventBuffer flush error: {exc}", exc_info=True)
            # Don't re-queue — drop batch to avoid infinite retry loop

    def start(self) -> None:
        """
        Start the background flush loop. Call from FastAPI startup lifespan.
        Must be called inside a running asyncio event loop.
        """
        self._task = asyncio.create_task(self._flush_loop())
        logger.info(
            f"EventBuffer started — interval={self._cfg.EMBED_BATCH_INTERVAL}s, "
            f"batch_size={self._cfg.EMBED_BATCH_SIZE}"
        )

    def stop(self) -> None:
        """Cancel the background task. Call from FastAPI shutdown lifespan."""
        if self._task:
            self._task.cancel()
            logger.info("EventBuffer stopped")

    @property
    def size(self) -> int:
        return len(self._queue)

    @property
    def queue_stats(self) -> dict:
        avg = sum(self._flush_times) / len(self._flush_times) if self._flush_times else 0
        return {
            "buffered": self.size,
            "last_flush": self._last_flush,
            "avg_flush_time_ms": round(avg),
        }

    # ── Internal ──────────────────────────────────────────────────────────────

    async def _flush_loop(self) -> None:
        while True:
            try:
                await asyncio.sleep(self._cfg.EMBED_BATCH_INTERVAL)
                await self.flush()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.error(f"EventBuffer flush error: {exc}", exc_info=True)


# Module-level singleton — use this in collectors and API routes
event_buffer = EventBuffer()
