"""
Dual-track RAG retriever.

Combines timeline events (Track A) and file content (Track B) with
Pinned Memory priority boosting.
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Optional

from config import settings
from models.embedding import embedding_client
from storage.lance_store import search_events, search_files

logger = logging.getLogger(__name__)

# Time keywords for auto time-range detection
_TODAY_KW = {"today", "今天"}
_YESTERDAY_KW = {"yesterday", "昨天"}
_THIS_WEEK_KW = {"this week", "本周", "这周"}
_LAST_WEEK_KW = {"last week", "上周", "上个星期"}
_LAST_3_DAYS_KW = {"最近3天", "last 3 days", "past 3 days"}
_THIS_MONTH_KW = {"这个月", "this month"}
_MORNING_KW = {"上午", "this morning"}
_AFTERNOON_KW = {"下午", "this afternoon"}
_EVENING_KW = {"今晚", "tonight", "this evening"}


def _parse_time_range(query: str) -> Optional[tuple[float, float]]:
    """
    Detect time keywords in the query and return (start_unix_ts, end_unix_ts).
    Returns None if no time keyword is found.
    """
    q_lower = query.lower()

    now = datetime.now()
    today_midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # "today" / "今天"
    for kw in _TODAY_KW:
        if kw in q_lower:
            start = today_midnight.timestamp()
            end = now.timestamp()
            return (start, end)

    # "yesterday" / "昨天"
    for kw in _YESTERDAY_KW:
        if kw in q_lower:
            yesterday_midnight = today_midnight - timedelta(days=1)
            start = yesterday_midnight.timestamp()
            end = today_midnight.timestamp()
            return (start, end)

    # "this week" / "本周" / "这周"
    for kw in _THIS_WEEK_KW:
        if kw in q_lower:
            days_since_monday = now.weekday()  # Monday=0
            this_monday = today_midnight - timedelta(days=days_since_monday)
            start = this_monday.timestamp()
            end = now.timestamp()
            return (start, end)

    # "last week" / "上周" / "上个星期"
    for kw in _LAST_WEEK_KW:
        if kw in q_lower:
            days_since_monday = now.weekday()
            this_monday = today_midnight - timedelta(days=days_since_monday)
            last_monday = this_monday - timedelta(weeks=1)
            start = last_monday.timestamp()
            end = this_monday.timestamp()
            return (start, end)

    # "最近3天" / "last 3 days" / "past 3 days"
    for kw in _LAST_3_DAYS_KW:
        if kw in q_lower:
            start = (now - timedelta(hours=72)).timestamp()
            end = now.timestamp()
            return (start, end)

    # "这个月" / "this month"
    for kw in _THIS_MONTH_KW:
        if kw in q_lower:
            first_of_month = today_midnight.replace(day=1)
            start = first_of_month.timestamp()
            end = now.timestamp()
            return (start, end)

    # "上午" / "this morning" → today 00:00 to today 12:00
    for kw in _MORNING_KW:
        if kw in q_lower:
            start = today_midnight.timestamp()
            end = today_midnight.replace(hour=12).timestamp()
            return (start, end)

    # "下午" / "this afternoon" → today 12:00 to today 18:00
    for kw in _AFTERNOON_KW:
        if kw in q_lower:
            start = today_midnight.replace(hour=12).timestamp()
            end = today_midnight.replace(hour=18).timestamp()
            return (start, end)

    # "今晚" / "tonight" / "this evening" → today 18:00 to now
    for kw in _EVENING_KW:
        if kw in q_lower:
            start = today_midnight.replace(hour=18).timestamp()
            end = now.timestamp()
            return (start, end)

    return None


async def retrieve(
    query: str,
    time_range: Optional[tuple[float, float]] = None,
    top_k: int = None,
) -> list[dict]:
    """
    Retrieve relevant chunks from both RAG tracks.

    Args:
        query: Natural language question from the user.
        time_range: Optional (start_unix_ts, end_unix_ts) for timeline filtering.
                    Pass None to let the retriever auto-detect from query keywords.
        top_k: Max results to return. Defaults to settings.TOP_K.

    Returns:
        List of chunk dicts with keys: content, source, score, and optional
        metadata fields. Sorted by score ascending (lower distance = better).
        Pinned items are boosted by their pinned_priority multiplier.
    """
    # Step 1 — Resolve top_k
    top_k = top_k or settings.TOP_K

    # Step 2 — Parse time intent from query (only if no explicit time_range given)
    if time_range is None:
        time_range = _parse_time_range(query)

    # Step 3 — Embed query
    try:
        vectors = await embedding_client.embed([query])
        query_vector = vectors[0]
    except Exception as exc:
        logger.error(f"retriever.retrieve — embedding failed: {exc}", exc_info=True)
        return []

    # Step 4 — Parallel dual-track search
    async def safe_search_events():
        try:
            return await search_events(query_vector, time_range, top_k)
        except Exception as exc:
            logger.error(f"retriever.retrieve — search_events failed: {exc}", exc_info=True)
            return []

    async def safe_search_files():
        try:
            return await search_files(query_vector, top_k)
        except Exception as exc:
            logger.error(f"retriever.retrieve — search_files failed: {exc}", exc_info=True)
            return []

    results_events, results_files = await asyncio.gather(
        safe_search_events(),
        safe_search_files(),
    )

    # Step 5 — Apply pinned boost to file results
    for item in results_files:
        if item.get("is_pinned") and item.get("pinned_priority", 1.0) > 1.0:
            item["score"] = item.get("score", 0) * item["pinned_priority"]

    # Step 6 — Merge + deduplicate
    combined = results_events + results_files
    # Sort ascending by score (lower distance = better in LanceDB)
    combined.sort(key=lambda x: x.get("score", float("inf")))

    seen_contents: set[str] = set()
    deduped: list[dict] = []
    for item in combined:
        content = item.get("content", "")
        if content in seen_contents:
            continue
        seen_contents.add(content)
        deduped.append(item)

    # Step 7 — Normalize output fields
    normalized: list[dict] = []
    for item in deduped[:top_k]:
        result: dict = {
            "content": item.get("content", ""),
            "source": item.get("source", "file"),
            "score": item.get("score", 0.0),
        }
        # Carry over optional metadata fields when present
        for field in ("file_path", "timestamp", "app_name", "file_name",
                      "file_type", "chunk_index", "is_pinned", "pinned_priority",
                      "date_str", "modified_at", "id"):
            if field in item:
                result[field] = item[field]
        normalized.append(result)

    return normalized
