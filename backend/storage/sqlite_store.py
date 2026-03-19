"""
SQLite read/write operations.

All methods are stubs — implemented in Phase 1.
Never use sqlite3 directly outside this module.
"""


async def upsert_file(file_data: dict) -> str:
    """
    Insert or update a file record in the files table.

    Args:
        file_data: Dict matching files schema:
            id, file_path (unique), file_name, file_type, file_size,
            created_at, modified_at, last_accessed, is_pinned, summary

    Returns:
        The id of the upserted record.

    TODO Phase 1: INSERT OR REPLACE INTO files.
    """
    raise NotImplementedError


async def log_event(event_data: dict) -> str:
    """
    Insert a behavior event record into the events table.

    Args:
        event_data: Dict matching events schema:
            id, event_type, app_name, window_title, timestamp, date_str,
            raw_content, lance_id

    Returns:
        The id of the inserted record.

    TODO Phase 1: INSERT INTO events.
    """
    raise NotImplementedError


async def add_pinned(pinned_data: dict) -> str:
    """
    Insert a pinned memory record into pinned_memory table.

    Args:
        pinned_data: Dict matching pinned_memory schema:
            id, source_type, source_path, display_name, created_at, lance_ids (JSON str)

    Returns:
        The id of the inserted record.

    TODO Phase 1: INSERT INTO pinned_memory.
    """
    raise NotImplementedError


async def remove_pinned(record_id: str) -> bool:
    """
    Delete a pinned memory record by id.

    Args:
        record_id: The id to delete.

    Returns:
        True if deleted, False if not found.

    TODO Phase 1: DELETE FROM pinned_memory WHERE id = ?
    """
    raise NotImplementedError


async def get_pinned_all() -> list[dict]:
    """
    Return all pinned memory records.

    Returns:
        List of pinned_memory row dicts. Empty list if none.

    TODO Phase 1: SELECT * FROM pinned_memory ORDER BY created_at DESC.
    """
    return []
