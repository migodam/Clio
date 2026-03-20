"""
SQLite read/write operations.

All functions are async def but use synchronous sqlite3 internally
(no await needed for DB calls — just call them directly).
Never use sqlite3 directly outside this module.
"""
import json
import logging
import sqlite3

from config import settings

logger = logging.getLogger(__name__)


async def upsert_file(file_data: dict) -> str:
    """
    Insert or update a file record in the files table.

    Args:
        file_data: Dict matching files schema:
            id, file_path (unique), file_name, file_type, file_size,
            created_at, modified_at, last_accessed, is_pinned, summary

    Returns:
        The id of the upserted record.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO files
                (id, file_path, file_name, file_type, file_size,
                 created_at, modified_at, last_accessed, is_pinned, summary)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                file_data["id"],
                file_data["file_path"],
                file_data.get("file_name"),
                file_data.get("file_type"),
                file_data.get("file_size"),
                file_data.get("created_at"),
                file_data.get("modified_at"),
                file_data.get("last_accessed"),
                file_data.get("is_pinned", 0),
                file_data.get("summary"),
            ),
        )
        conn.commit()
    except Exception:
        logger.exception("upsert_file failed for id=%s", file_data.get("id"))
        raise
    finally:
        conn.close()
    return file_data["id"]


async def log_event(event_data: dict) -> str:
    """
    Insert a behavior event record into the events table.

    Args:
        event_data: Dict matching events schema:
            id, event_type, app_name, window_title, timestamp, date_str,
            raw_content, lance_id

    Returns:
        The id of the inserted record.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    try:
        conn.execute(
            """
            INSERT INTO events
                (id, event_type, app_name, window_title, timestamp,
                 date_str, raw_content, lance_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_data["id"],
                event_data.get("event_type"),
                event_data.get("app_name"),
                event_data.get("window_title"),
                event_data.get("timestamp"),
                event_data.get("date_str"),
                event_data.get("raw_content"),
                event_data.get("lance_id"),
            ),
        )
        conn.commit()
    except Exception:
        logger.exception("log_event failed for id=%s", event_data.get("id"))
        raise
    finally:
        conn.close()
    return event_data["id"]


async def add_pinned(pinned_data: dict) -> str:
    """
    Insert a pinned memory record into pinned_memory table.

    Args:
        pinned_data: Dict matching pinned_memory schema:
            id, source_type, source_path, display_name, created_at,
            lance_ids (already a JSON string — caller serializes it)

    Returns:
        The id of the inserted record.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    try:
        conn.execute(
            """
            INSERT INTO pinned_memory
                (id, source_type, source_path, display_name, created_at, lance_ids)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                pinned_data["id"],
                pinned_data.get("source_type"),
                pinned_data.get("source_path"),
                pinned_data.get("display_name"),
                pinned_data.get("created_at"),
                pinned_data.get("lance_ids"),
            ),
        )
        conn.commit()
    except Exception:
        logger.exception("add_pinned failed for id=%s", pinned_data.get("id"))
        raise
    finally:
        conn.close()
    return pinned_data["id"]


async def remove_pinned(record_id: str) -> bool:
    """
    Delete a pinned memory record by id.

    Args:
        record_id: The id to delete.

    Returns:
        True if deleted, False if not found.

    NOTE: Does NOT cascade to LanceDB — that is the API layer's responsibility.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    try:
        cursor = conn.execute(
            "DELETE FROM pinned_memory WHERE id = ?",
            (record_id,),
        )
        conn.commit()
        return cursor.rowcount > 0
    except Exception:
        logger.exception("remove_pinned failed for id=%s", record_id)
        raise
    finally:
        conn.close()


async def get_pinned_all() -> list[dict]:
    """
    Return all pinned memory records ordered by created_at descending.

    Returns:
        List of pinned_memory row dicts with lance_ids parsed back to a
        Python list. Empty list if none.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT * FROM pinned_memory ORDER BY created_at DESC"
        )
        rows = [dict(row) for row in cursor.fetchall()]
    except Exception:
        logger.exception("get_pinned_all failed")
        raise
    finally:
        conn.close()

    for row in rows:
        raw = row.get("lance_ids")
        if raw:
            try:
                row["lance_ids"] = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                logger.warning("Could not parse lance_ids JSON for id=%s", row.get("id"))
                row["lance_ids"] = []
        else:
            row["lance_ids"] = []

    return rows


async def get_events_today(date_str: str) -> list[dict]:
    """
    Return events for the given date (YYYY-MM-DD), ordered by timestamp DESC, limit 50.

    Args:
        date_str: Date string in YYYY-MM-DD format.

    Returns:
        List of events row dicts.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT * FROM events WHERE date_str = ? ORDER BY timestamp DESC LIMIT 50",
            (date_str,),
        )
        return [dict(row) for row in cursor.fetchall()]
    except Exception:
        logger.exception("get_events_today failed for date_str=%s", date_str)
        raise
    finally:
        conn.close()


async def get_events_range(start: str, end: str) -> list[dict]:
    """
    Return events in the date range [start, end] inclusive, ordered by timestamp DESC, limit 200.

    Args:
        start: Start date string in YYYY-MM-DD format.
        end: End date string in YYYY-MM-DD format.

    Returns:
        List of events row dicts.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT * FROM events WHERE date_str >= ? AND date_str <= ? ORDER BY timestamp DESC LIMIT 200",
            (start, end),
        )
        return [dict(row) for row in cursor.fetchall()]
    except Exception:
        logger.exception("get_events_range failed for %s to %s", start, end)
        raise
    finally:
        conn.close()


async def get_recent_files(limit: int = 20) -> list[dict]:
    """
    Return the most recently accessed files.

    Args:
        limit: Maximum number of rows to return (default 20).

    Returns:
        List of files row dicts ordered by last_accessed descending.
    """
    conn = sqlite3.connect(settings.SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(
            "SELECT * FROM files ORDER BY last_accessed DESC LIMIT ?",
            (limit,),
        )
        return [dict(row) for row in cursor.fetchall()]
    except Exception:
        logger.exception("get_recent_files failed")
        raise
    finally:
        conn.close()
