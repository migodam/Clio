"""
FileWatcher — monitors directories for file create/modify/delete events.

Uses watchdog library. Feeds events to EventBuffer.
"""
import asyncio
import logging
import time
from datetime import datetime
from pathlib import Path

from config import settings
from collectors.privacy_filter import should_skip_content
from processors.file_parser import extract_text
from processors.chunker import chunk_text
from storage import sqlite_store

logger = logging.getLogger(__name__)

_IGNORE_EXTS = {".tmp", ".lock", ".log", ".db", ".lancedb", ".pyc"}
_IGNORE_DIRS = {"__pycache__", ".git", "node_modules", "desktop-pet/data/"}
_MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB
_DEBOUNCE_SECONDS = 30.0

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    _WATCHDOG_AVAILABLE = True
except ImportError:
    _WATCHDOG_AVAILABLE = False
    logger.warning("watchdog not available — FileWatcher is disabled")


class _Handler:
    """Watchdog event handler that feeds the event buffer."""

    def __init__(self, event_buffer, loop):
        self._buffer = event_buffer
        self._loop = loop
        # path → last processed timestamp
        self._debounce: dict[str, float] = {}

    def _should_ignore(self, path: str) -> bool:
        p = Path(path)
        if p.suffix.lower() in _IGNORE_EXTS:
            return True
        for part in p.parts:
            if part in _IGNORE_DIRS:
                return True
        for ignore_dir in _IGNORE_DIRS:
            if ignore_dir in path.replace("\\", "/"):
                return True
        try:
            if p.stat().st_size > _MAX_FILE_SIZE:
                return True
        except OSError:
            pass
        return False

    def _is_debounced(self, path: str) -> bool:
        now = time.time()
        last = self._debounce.get(path)
        if last is not None and (now - last) < _DEBOUNCE_SECONDS:
            return True
        self._debounce[path] = now
        return False

    def _process_file(self, path: str) -> None:
        if self._should_ignore(path):
            return
        if self._is_debounced(path):
            return

        text = extract_text(path)
        if not text:
            return

        p = Path(path)
        app_name = p.name
        if should_skip_content(text, app_name=app_name):
            return

        chunks = chunk_text(text, chunk_size=512, overlap=50)
        now = time.time()
        date_str = datetime.fromtimestamp(now).strftime("%Y-%m-%d")

        for chunk in chunks:
            if not chunk.strip():
                continue
            self._buffer.add({
                "content": chunk,
                "source": "file",
                "app_name": "filesystem",
                "timestamp": now,
                "date_str": date_str,
                "file_path": path,
                "file_name": p.name,
                "file_type": p.suffix.lower(),
            })

        # Upsert file metadata to SQLite
        from uuid import uuid4
        file_data = {
            "id": str(uuid4()),
            "file_path": path,
            "file_name": p.name,
            "file_type": p.suffix.lower(),
            "file_size": p.stat().st_size if p.exists() else 0,
            "created_at": now,
            "modified_at": now,
            "last_accessed": now,
            "is_pinned": 0,
            "summary": text[:200].replace("\n", " ").strip(),
        }
        try:
            asyncio.run_coroutine_threadsafe(
                sqlite_store.upsert_file(file_data), self._loop
            )
        except Exception as exc:
            logger.warning("FileWatcher: upsert_file failed: %s", exc)

    def on_created(self, event) -> None:
        if not event.is_directory:
            self._process_file(event.src_path)

    def on_modified(self, event) -> None:
        if not event.is_directory:
            self._process_file(event.src_path)

    def on_deleted(self, event) -> None:
        if event.is_directory:
            return
        p = Path(event.src_path)
        now = time.time()
        self._buffer.add({
            "content": f"File deleted: {p.name}",
            "source": "file",
            "app_name": "filesystem",
            "timestamp": now,
            "date_str": datetime.fromtimestamp(now).strftime("%Y-%m-%d"),
            "file_path": event.src_path,
            "file_name": p.name,
            "file_type": p.suffix.lower(),
        })

    def on_moved(self, event) -> None:
        if event.is_directory:
            return
        old = Path(event.src_path).name
        new = Path(event.dest_path).name
        now = time.time()
        self._buffer.add({
            "content": f"File renamed: {old} → {new}",
            "source": "file",
            "app_name": "filesystem",
            "timestamp": now,
            "date_str": datetime.fromtimestamp(now).strftime("%Y-%m-%d"),
            "file_path": event.dest_path,
            "file_name": new,
            "file_type": Path(event.dest_path).suffix.lower(),
        })


# Wrap in watchdog-compatible handler if available
if _WATCHDOG_AVAILABLE:
    class _WatchdogHandler(FileSystemEventHandler, _Handler):
        def __init__(self, event_buffer, loop):
            FileSystemEventHandler.__init__(self)
            _Handler.__init__(self, event_buffer, loop)
else:
    _WatchdogHandler = _Handler  # type: ignore[assignment,misc]


class FileWatcher:
    """Watches configured WATCH_DIRS for file system changes."""

    def __init__(self, event_buffer=None):
        if event_buffer is None:
            from collectors.event_buffer import event_buffer as _eb
            event_buffer = _eb
        self._buffer = event_buffer
        self._observer = None
        self._running = False
        self._loop = None

    def start(self) -> None:
        """Start watching configured directories."""
        if not _WATCHDOG_AVAILABLE:
            logger.warning("FileWatcher: watchdog unavailable, skipping")
            return

        self._loop = asyncio.get_event_loop()
        watch_dirs = [d.strip() for d in settings.WATCH_DIRS.split(",") if d.strip()]
        if not watch_dirs:
            logger.warning("FileWatcher: WATCH_DIRS is empty — not watching any directories")

        handler = _WatchdogHandler(self._buffer, self._loop)
        self._observer = Observer()
        for d in watch_dirs:
            p = Path(d)
            if not p.exists():
                logger.warning("FileWatcher: watch dir does not exist, skipping: %s", d)
                continue
            self._observer.schedule(handler, str(p), recursive=True)
            logger.info("FileWatcher: watching %s", d)

        self._observer.start()
        self._running = True
        logger.info("FileWatcher started")

    def stop(self) -> None:
        """Stop the file system observer."""
        self._running = False
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
        logger.info("FileWatcher stopped")
