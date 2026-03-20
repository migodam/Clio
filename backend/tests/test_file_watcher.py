"""Tests for collectors/file_watcher.py"""
import asyncio
import time
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_watcher():
    """Create a FileWatcher with a mock event buffer."""
    from collectors.file_watcher import FileWatcher
    buf = MagicMock()
    buf.add = MagicMock()
    watcher = FileWatcher(event_buffer=buf)
    return watcher, buf


def _make_handler(watcher):
    """Return a _Handler instance attached to the watcher's buffer."""
    from collectors.file_watcher import _Handler
    loop = asyncio.get_event_loop()
    return _Handler(watcher._buffer, loop)


# ---------------------------------------------------------------------------
# Ignore list
# ---------------------------------------------------------------------------

def test_ignores_tmp_extension(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "file.tmp"
    f.write_text("data")
    handler._process_file(str(f))
    buf.add.assert_not_called()


def test_ignores_log_extension(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "app.log"
    f.write_text("log line")
    handler._process_file(str(f))
    buf.add.assert_not_called()


def test_ignores_pyc_extension(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "mod.pyc"
    f.write_bytes(b"\x00")
    handler._process_file(str(f))
    buf.add.assert_not_called()


def test_ignores_large_file(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "big.txt"
    # Patch stat to report large size without creating a real large file
    f.write_text("small content")
    with patch.object(Path, "stat") as mock_stat:
        mock_stat.return_value = MagicMock(st_size=60 * 1024 * 1024)
        handler._process_file(str(f))
    buf.add.assert_not_called()


# ---------------------------------------------------------------------------
# Normal file processing
# ---------------------------------------------------------------------------

def test_creates_event_for_txt_file(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "note.txt"
    f.write_text("Hello from the file watcher test")

    with patch("collectors.file_watcher.sqlite_store.upsert_file") as mock_upsert:
        mock_upsert.return_value = None
        handler._process_file(str(f))

    buf.add.assert_called()
    call_args = buf.add.call_args[0][0]
    assert call_args["source"] == "file"
    assert call_args["app_name"] == "filesystem"
    assert "Hello" in call_args["content"]


# ---------------------------------------------------------------------------
# Debounce
# ---------------------------------------------------------------------------

def test_debounce_prevents_double_call(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "note.txt"
    f.write_text("some content here to avoid empty skip")

    with patch("collectors.file_watcher.sqlite_store.upsert_file"):
        handler._process_file(str(f))
        call_count_first = buf.add.call_count
        handler._process_file(str(f))  # second call within 30s
        call_count_second = buf.add.call_count

    assert call_count_second == call_count_first  # no new calls


# ---------------------------------------------------------------------------
# Deleted file event
# ---------------------------------------------------------------------------

def test_deleted_file_adds_event():
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)

    class FakeEvent:
        is_directory = False
        src_path = "/some/path/file.txt"

    handler.on_deleted(FakeEvent())
    buf.add.assert_called_once()
    ev = buf.add.call_args[0][0]
    assert "File deleted" in ev["content"]
    assert "file.txt" in ev["content"]


# ---------------------------------------------------------------------------
# Moved file event
# ---------------------------------------------------------------------------

def test_moved_file_adds_event():
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)

    class FakeEvent:
        is_directory = False
        src_path = "/some/path/old.txt"
        dest_path = "/some/path/new.txt"

    handler.on_moved(FakeEvent())
    buf.add.assert_called_once()
    ev = buf.add.call_args[0][0]
    assert "File renamed" in ev["content"]
    assert "old.txt" in ev["content"]
    assert "new.txt" in ev["content"]


# ---------------------------------------------------------------------------
# Privacy filter integration
# ---------------------------------------------------------------------------

def test_privacy_filter_blocks_sensitive_content(tmp_path):
    watcher, buf = _make_watcher()
    handler = _make_handler(watcher)
    f = tmp_path / "secrets.txt"
    f.write_text("password=hunter2 and more stuff here to exceed limit")

    handler._process_file(str(f))
    buf.add.assert_not_called()
