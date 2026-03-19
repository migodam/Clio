"""
ScreenPipeCollector — polls screenpipe REST API for OCR and audio events.

screenpipe runs as a separate background service at SCREENPIPE_URL.
Phase 2 TODO: implement polling + feed to EventBuffer.
"""
import logging

logger = logging.getLogger(__name__)


class ScreenPipeCollector:
    """Polls screenpipe for screen OCR content and audio transcripts."""

    def __init__(self):
        self._running = False
        self._task = None

    def start(self) -> None:
        """
        Start polling screenpipe REST API for new OCR/audio events.

        TODO Phase 2:
            - Async poll every ~10s: GET {SCREENPIPE_URL}/search?content_type=ocr&limit=10
            - Track last seen timestamp to avoid duplicates
            - Feed to event_buffer.add({"source": "ocr", "content": ..., "app_name": ...})
        """
        logger.info("ScreenPipeCollector.start() — stub, not yet implemented")

    def stop(self) -> None:
        """Stop the polling loop."""
        self._running = False
        logger.info("ScreenPipeCollector.stop() — stub")
