"""
LanceDB read/write operations.

All operations are async def but lancedb calls are synchronous — called directly.
Use settings singleton for DB path; callers must monkeypatch storage.lance_store.settings
in tests to redirect to a tmp_path database.
"""
import logging
from typing import Optional

import lancedb

from config import settings

logger = logging.getLogger(__name__)


async def insert_event(event_data: dict) -> str:
    """
    Insert a timeline event into lance_events.

    Args:
        event_data: Dict matching lance_events schema:
            id, vector (list[float] dim=1024), content, source,
            app_name, timestamp, date_str

    Returns:
        The id of the inserted record.
    """
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        tbl = db.open_table("lance_events")
        tbl.add([event_data])
        return event_data["id"]
    except Exception as exc:
        logger.error(f"lance_store.insert_event failed: {exc}", exc_info=True)
        raise


async def search_events(
    query_vector: list[float],
    time_range: Optional[tuple[float, float]] = None,
    top_k: int = 5,
) -> list[dict]:
    """
    Search lance_events by vector similarity with optional time pre-filter.

    Args:
        query_vector: Embedded query vector (dim=1024).
        time_range: Optional (start_unix_ts, end_unix_ts) to filter by timestamp.
        top_k: Maximum number of results to return.

    Returns:
        List of matching event dicts with '_distance' renamed to 'score'.
    """
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        tbl = db.open_table("lance_events")

        query = tbl.search(query_vector)
        if time_range is not None:
            start, end = time_range
            query = query.where(f"timestamp >= {start} AND timestamp <= {end}")
        query = query.limit(top_k)

        results = query.to_list()
        for row in results:
            if "_distance" in row:
                row["score"] = row.pop("_distance")
        return results
    except FileNotFoundError:
        return []
    except Exception as exc:
        if "not found" in str(exc).lower():
            logger.debug("lance_store: table not found, returning empty list")
            return []
        logger.error(f"lance_store.search_events failed: {exc}", exc_info=True)
        raise


async def insert_file_chunk(chunk_data: dict) -> str:
    """
    Insert a file content chunk into lance_files.

    Args:
        chunk_data: Dict matching lance_files schema:
            id, vector, content, file_path, file_name, file_type,
            chunk_index, is_pinned, pinned_priority, modified_at

    Returns:
        The id of the inserted record.
    """
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        tbl = db.open_table("lance_files")
        tbl.add([chunk_data])
        return chunk_data["id"]
    except Exception as exc:
        logger.error(f"lance_store.insert_file_chunk failed: {exc}", exc_info=True)
        raise


async def search_files(
    query_vector: list[float],
    top_k: int = 5,
) -> list[dict]:
    """
    Search lance_files by vector similarity.

    Args:
        query_vector: Embedded query vector (dim=1024).
        top_k: Maximum number of results.

    Returns:
        List of matching chunk dicts with '_distance' renamed to 'score'.
        Pinned items have pinned_priority=1.5 (caller applies boost during reranking).
    """
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        tbl = db.open_table("lance_files")

        results = tbl.search(query_vector).limit(top_k).to_list()
        for row in results:
            if "_distance" in row:
                row["score"] = row.pop("_distance")
        return results
    except FileNotFoundError:
        return []
    except Exception as exc:
        if "not found" in str(exc).lower():
            logger.debug("lance_store: table not found, returning empty list")
            return []
        logger.error(f"lance_store.search_files failed: {exc}", exc_info=True)
        raise


async def delete_by_id(table: str, record_id: str) -> bool:
    """
    Delete a record by id from the specified table.

    Args:
        table: "lance_events" or "lance_files"
        record_id: The id field value to delete.

    Returns:
        True after delete (LanceDB does not report row count).
    """
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        tbl = db.open_table(table)
        # Escape single quotes in record_id to prevent SQL injection
        safe_id = record_id.replace("'", "''")
        tbl.delete(f"id = '{safe_id}'")
        return True
    except Exception as exc:
        logger.error(f"lance_store.delete_by_id failed: {exc}", exc_info=True)
        raise
