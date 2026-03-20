"""
WindowTracker — tracks active window title and app switches on Windows.

Uses pywin32 (Windows only). Feeds app-switch events to EventBuffer.
"""
import logging
import sys
import threading
import time
from datetime import datetime

logger = logging.getLogger(__name__)

# pywin32 is Windows-only — guard import
try:
    import win32gui
    import win32process
    import psutil
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False
    logger.warning("pywin32/psutil not available — WindowTracker is disabled")

_POLL_INTERVAL = 5        # seconds between polls
_SESSION_THRESHOLD = 120  # seconds in same app before writing a summary
_IGNORE_TITLES = {"", "task switching", "desktop", "desktoppet"}


class WindowTracker:
    """Polls the active window every few seconds and logs app switches."""

    def __init__(self, event_buffer=None):
        if event_buffer is None:
            from collectors.event_buffer import event_buffer as _eb
            event_buffer = _eb
        self._buffer = event_buffer
        self._running = False
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._loop = None

    def start(self) -> None:
        """Start the window polling loop (Windows only)."""
        if not _WIN32_AVAILABLE:
            logger.info("WindowTracker: pywin32 unavailable, skipping")
            return

        import asyncio
        self._loop = asyncio.get_event_loop()
        self._stop_event.clear()
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="window-tracker"
        )
        self._thread.start()
        logger.info("WindowTracker started")

    def stop(self) -> None:
        """Stop the polling loop."""
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=_POLL_INTERVAL + 2)
            self._thread = None
        logger.info("WindowTracker stopped")

    def _get_active_window_info(self) -> tuple[str, str]:
        """Return (app_name, window_title) for the current foreground window."""
        try:
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            tid, pid = win32process.GetWindowThreadProcessId(hwnd)
            try:
                proc = psutil.Process(pid)
                app_name = proc.name()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                app_name = "unknown"
            return app_name, title
        except Exception:
            return "unknown", ""

    def _poll_loop(self) -> None:
        prev_app = ""
        prev_title = ""
        session_start = time.time()
        session_summarized = False

        while not self._stop_event.is_set():
            try:
                app_name, title = self._get_active_window_info()

                if title.lower() in _IGNORE_TITLES:
                    self._stop_event.wait(_POLL_INTERVAL)
                    continue

                now = time.time()
                date_str = datetime.fromtimestamp(now).strftime("%Y-%m-%d")

                if app_name == prev_app and title == prev_title:
                    # Same window — check if session threshold reached
                    session_duration = now - session_start
                    if session_duration >= _SESSION_THRESHOLD and not session_summarized:
                        self._buffer.add({
                            "content": f"Extended session in {app_name}: {title} ({int(session_duration)}s)",
                            "source": "app_switch",
                            "app_name": app_name,
                            "window_title": title,
                            "timestamp": now,
                            "date_str": date_str,
                        })
                        session_summarized = True
                else:
                    # App or title changed
                    if prev_app or prev_title:
                        # Log the new focus
                        self._buffer.add({
                            "content": f"{app_name}: {title}",
                            "source": "app_switch",
                            "app_name": app_name,
                            "window_title": title,
                            "timestamp": now,
                            "date_str": date_str,
                        })
                    prev_app = app_name
                    prev_title = title
                    session_start = now
                    session_summarized = False

            except Exception as exc:
                logger.warning("WindowTracker poll error: %s", exc)

            self._stop_event.wait(_POLL_INTERVAL)
