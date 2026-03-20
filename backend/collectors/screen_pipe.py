"""
ScreenPipeCollector — polls screenpipe REST API for OCR and audio events.

screenpipe runs as a separate background service at SCREENPIPE_URL.
"""
import logging
import re
import threading
import time
from collections import deque
from datetime import datetime

from config import settings
from collectors.privacy_filter import should_skip_content

logger = logging.getLogger(__name__)

_POLL_INTERVAL = 30  # seconds between polls
_MIN_CONTENT_LEN = 20
_JUNK_PATTERN = re.compile(r'^[\d\s\W]+$')
_OVERLAP_THRESHOLD = 0.9
_RECENT_WINDOW = 60  # seconds for dedup window

try:
    import requests as _requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _requests = None  # type: ignore[assignment]
    _REQUESTS_AVAILABLE = False
    logger.warning("requests not available — ScreenPipeCollector will not poll")


def _tokenize(text: str) -> set[str]:
    """Simple whitespace tokenization for overlap dedup."""
    return set(text.lower().split())


class ScreenPipeCollector:
    """Polls screenpipe for screen OCR content and audio transcripts."""

    def __init__(self, event_buffer=None):
        if event_buffer is None:
            from collectors.event_buffer import event_buffer as _eb
            event_buffer = _eb
        self._buffer = event_buffer
        self._running = False
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._last_ts: float = 0.0
        # deque of (timestamp, tokens_set) for recent content dedup
        self._recent_contents: deque[tuple[float, set[str]]] = deque()

    def start(self) -> None:
        """Start polling screenpipe REST API for new OCR/audio events."""
        if not _REQUESTS_AVAILABLE:
            logger.warning("ScreenPipeCollector: requests library unavailable, skipping")
            return

        self._stop_event.clear()
        self._running = True
        self._thread = threading.Thread(
            target=self._poll_loop, daemon=True, name="screen-pipe"
        )
        self._thread.start()
        logger.info("ScreenPipeCollector started")

    def stop(self) -> None:
        """Stop the polling loop."""
        self._running = False
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=_POLL_INTERVAL + 2)
            self._thread = None
        logger.info("ScreenPipeCollector stopped")

    def _is_duplicate(self, tokens: set[str]) -> bool:
        """Check if new content overlaps too heavily with recent items."""
        if not tokens:
            return False
        now = time.time()
        # Prune old entries
        while self._recent_contents and (now - self._recent_contents[0][0]) > _RECENT_WINDOW:
            self._recent_contents.popleft()

        for _, recent_tokens in self._recent_contents:
            if not recent_tokens:
                continue
            overlap = len(tokens & recent_tokens) / len(tokens)
            if overlap > _OVERLAP_THRESHOLD:
                return True
        return False

    def _process_item(self, item: dict) -> None:
        content = item.get("content", {})
        if isinstance(content, dict):
            text = content.get("text", "") or content.get("transcription", "")
        else:
            text = str(content)

        app_name = item.get("app_name", "") or ""
        window_title = item.get("window_name", "") or ""

        if not text or len(text) < _MIN_CONTENT_LEN:
            return
        if _JUNK_PATTERN.match(text):
            return
        if should_skip_content(text, app_name=app_name, window_title=window_title):
            return

        tokens = _tokenize(text)
        if self._is_duplicate(tokens):
            return

        # Accept content
        now = time.time()
        self._recent_contents.append((now, tokens))
        date_str = datetime.fromtimestamp(now).strftime("%Y-%m-%d")

        self._buffer.add({
            "content": text,
            "source": "ocr",
            "app_name": app_name,
            "window_title": window_title,
            "timestamp": now,
            "date_str": date_str,
        })

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                url = f"{settings.SCREENPIPE_URL}/search"
                resp = _requests.get(
                    url,
                    params={"limit": 10, "content_type": "ocr"},
                    timeout=10,
                )
                resp.raise_for_status()
                data = resp.json()

                items = data.get("data", data) if isinstance(data, dict) else data
                if not isinstance(items, list):
                    items = []

                new_last_ts = self._last_ts
                for item in items:
                    # Extract timestamp from item
                    raw_ts = item.get("timestamp") or item.get("created_at") or ""
                    try:
                        import dateutil.parser
                        item_ts = dateutil.parser.parse(raw_ts).timestamp() if raw_ts else 0.0
                    except Exception:
                        item_ts = 0.0

                    if item_ts <= self._last_ts:
                        continue

                    self._process_item(item)
                    if item_ts > new_last_ts:
                        new_last_ts = item_ts

                self._last_ts = new_last_ts

            except Exception as exc:
                logger.warning("ScreenPipeCollector poll error: %s", exc)

            self._stop_event.wait(_POLL_INTERVAL)
