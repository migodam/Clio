"""
FileWatcher — monitors directories for file create/modify/delete events.

Uses watchdog library. Feeds events to EventBuffer.
Phase 2 TODO: implement actual file watching + parse + embed pipeline.
"""
import logging

logger = logging.getLogger(__name__)


class FileWatcher:
    """Watches configured WATCH_DIRS for file system changes."""

    def __init__(self):
        self._observer = None

    def start(self) -> None:
        """
        Start watching configured directories.
        Reads WATCH_DIRS from config.settings at startup.

        TODO Phase 2:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler
            - Create Observer, schedule handlers for each dir in settings.WATCH_DIRS
            - On file create/modify: pass to event_buffer.add()
        """
        logger.info("FileWatcher.start() — stub, not yet implemented")

    def stop(self) -> None:
        """Stop the file system observer."""
        logger.info("FileWatcher.stop() — stub")
        if self._observer:
            self._observer.stop()
            self._observer.join()
