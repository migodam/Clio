"""
WindowTracker — tracks active window title and app switches on Windows.

Uses pywin32 (Windows only). Feeds app-switch events to EventBuffer.
Phase 2 TODO: implement polling loop.
"""
import sys
import logging

logger = logging.getLogger(__name__)

# pywin32 is Windows-only — guard import
try:
    import win32gui
    import win32process
    _WIN32_AVAILABLE = True
except ImportError:
    _WIN32_AVAILABLE = False
    logger.warning("pywin32 not available — WindowTracker is disabled")


class WindowTracker:
    """Polls the active window every few seconds and logs app switches."""

    def __init__(self):
        self._running = False
        self._task = None

    def start(self) -> None:
        """
        Start the window polling loop (Windows only).

        TODO Phase 2:
            - Async polling every ~2s using asyncio.create_task
            - Detect window title / process name changes
            - Feed to event_buffer.add({"source": "app_switch", ...})
        """
        if not _WIN32_AVAILABLE:
            logger.info("WindowTracker: pywin32 unavailable, skipping")
            return
        logger.info("WindowTracker.start() — stub, not yet implemented")

    def stop(self) -> None:
        """Stop the polling loop."""
        self._running = False
        logger.info("WindowTracker.stop() — stub")
