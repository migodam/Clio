"""
LanceDB read/write operations.

All methods are stubs — implemented in Phase 1.
Import and call these from rag/ and collectors/ — never use lancedb directly elsewhere.
"""
from typing import Optional


async def insert_event(event_data: dict) -> str:
    """
    Insert a timeline event into lance_events.

    Args:
        event_data: Dict matching lance_events schema:
            id, vector (list[float] dim=1024), content, source,
            app_name, timestamp, date_str

    Returns:
        The id of the inserted record.

    TODO Phase 1: open lancedb connection, insert row, return id.
    """
    raise NotImplementedError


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
        List of matching event dicts, sorted by score descending.

    TODO Phase 1: apply time_range as metadata pre-filter, then vector search.
    """
    raise NotImplementedError


async def insert_file_chunk(chunk_data: dict) -> str:
    """
    Insert a file content chunk into lance_files.

    Args:
        chunk_data: Dict matching lance_files schema:
            id, vector, content, file_path, file_name, file_type,
            chunk_index, is_pinned, pinned_priority, modified_at

    Returns:
        The id of the inserted record.

    TODO Phase 1: open lancedb connection, insert row, return id.
    """
    raise NotImplementedError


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
        List of matching chunk dicts. Pinned items have pinned_priority=1.5
        (caller applies the boost during reranking).

    TODO Phase 1: vector search, return results.
    """
    raise NotImplementedError


async def delete_by_id(table: str, record_id: str) -> bool:
    """
    Delete a record by id from the specified table.

    Args:
        table: "lance_events" or "lance_files"
        record_id: The id field value to delete.

    Returns:
        True if deleted, False if not found.

    TODO Phase 1: connect to lancedb, delete where id == record_id.
    """
    raise NotImplementedError
