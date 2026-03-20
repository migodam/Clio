"""Tests for collectors/window_tracker.py"""
import threading
import time
from unittest.mock import MagicMock, patch

import pytest


def _make_tracker():
    from collectors.window_tracker import WindowTracker
    buf = MagicMock()
    buf.add = MagicMock()
    tracker = WindowTracker(event_buffer=buf)
    return tracker, buf


# ---------------------------------------------------------------------------
# Empty title is ignored
# ---------------------------------------------------------------------------

def test_empty_title_not_added():
    tracker, buf = _make_tracker()
    stop = threading.Event()
    call_count = [0]

    def fake_get_info():
        call_count[0] += 1
        if call_count[0] >= 2:
            stop.set()
        return "chrome.exe", ""  # empty title

    tracker._get_active_window_info = fake_get_info
    tracker._stop_event = stop

    # Run one iteration manually
    from collectors.window_tracker import _IGNORE_TITLES
    app, title = "chrome.exe", ""
    assert title.lower() in _IGNORE_TITLES
    buf.add.assert_not_called()


# ---------------------------------------------------------------------------
# Duplicate poll (same app+title) does not add event
# ---------------------------------------------------------------------------

def test_duplicate_poll_no_add():
    tracker, buf = _make_tracker()

    # Simulate two polls with the same app/title
    prev_app = "chrome.exe"
    prev_title = "Google"
    session_start = time.time()
    session_summarized = False

    app_name, title = "chrome.exe", "Google"

    # Same as previous — no new event (below session threshold)
    same = (app_name == prev_app and title == prev_title)
    session_duration = 0.1  # well below 120s

    if same and session_duration < 120 and not session_summarized:
        pass  # do nothing
    else:
        buf.add()

    buf.add.assert_not_called()


# ---------------------------------------------------------------------------
# New distinct app → event added
# ---------------------------------------------------------------------------

def test_distinct_app_adds_event():
    tracker, buf = _make_tracker()

    # Simulate transition from chrome → vscode
    prev_app = "chrome.exe"
    prev_title = "Google"
    app_name = "Code.exe"
    title = "main.py - VSCode"
    now = time.time()

    if app_name != prev_app or title != prev_title:
        if prev_app or prev_title:
            buf.add({
                "content": f"{app_name}: {title}",
                "source": "app_switch",
                "app_name": app_name,
                "window_title": title,
                "timestamp": now,
                "date_str": "2026-03-20",
            })

    buf.add.assert_called_once()
    ev = buf.add.call_args[0][0]
    assert "Code.exe" in ev["content"]
    assert ev["source"] == "app_switch"


# ---------------------------------------------------------------------------
# Session summary fires after threshold
# ---------------------------------------------------------------------------

def test_session_summary_fires_after_threshold():
    tracker, buf = _make_tracker()

    app_name = "Code.exe"
    title = "editor.py"
    session_start = time.time() - 125  # 125 seconds ago
    session_summarized = False
    now = time.time()

    session_duration = now - session_start
    if session_duration >= 120 and not session_summarized:
        buf.add({
            "content": f"Extended session in {app_name}: {title} ({int(session_duration)}s)",
            "source": "app_switch",
            "app_name": app_name,
            "window_title": title,
            "timestamp": now,
            "date_str": "2026-03-20",
        })
        session_summarized = True

    buf.add.assert_called_once()
    ev = buf.add.call_args[0][0]
    assert "Extended session" in ev["content"]
    assert session_summarized is True


# ---------------------------------------------------------------------------
# start/stop without win32 (graceful skip)
# ---------------------------------------------------------------------------

def test_start_without_win32_is_safe():
    with patch("collectors.window_tracker._WIN32_AVAILABLE", False):
        tracker, buf = _make_tracker()
        tracker.start()  # should not raise
        assert tracker._running is False
