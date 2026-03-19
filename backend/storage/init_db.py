"""
Database initialization — run once to create all tables.

Schema is FROZEN. Do not rename or remove fields after first run.
Only ADD new optional fields. See dev_docs/mistakes.md for details.

Safe to run multiple times (idempotent).
"""
import sqlite3
import logging
from pathlib import Path

import lancedb
import pyarrow as pa

from config import Settings, settings as _default_settings

logger = logging.getLogger(__name__)


def init_db(cfg: Settings = None) -> None:
    """Initialize LanceDB and SQLite. Creates data/ directory if needed."""
    cfg = cfg or _default_settings
    data_dir = Path(cfg.LANCEDB_PATH).parent
    data_dir.mkdir(parents=True, exist_ok=True)

    _init_lancedb(cfg)
    _init_sqlite(cfg)
    logger.info("✅ Database initialized")


def _init_lancedb(cfg: Settings) -> None:
    """Create lance_events and lance_files tables if they don't exist."""
    db = lancedb.connect(cfg.LANCEDB_PATH)
    existing = set(db.list_tables().tables)

    # Schema for timeline event records
    events_schema = pa.schema([
        pa.field("id", pa.string()),
        pa.field("vector", pa.list_(pa.float32(), 1024)),
        pa.field("content", pa.string()),
        pa.field("source", pa.string()),       # ocr|file|app_switch|manual
        pa.field("app_name", pa.string()),
        pa.field("timestamp", pa.float64()),   # Unix timestamp
        pa.field("date_str", pa.string()),     # "YYYY-MM-DD"
    ])

    # Schema for file content chunks
    files_schema = pa.schema([
        pa.field("id", pa.string()),
        pa.field("vector", pa.list_(pa.float32(), 1024)),
        pa.field("content", pa.string()),
        pa.field("file_path", pa.string()),
        pa.field("file_name", pa.string()),
        pa.field("file_type", pa.string()),
        pa.field("chunk_index", pa.int32()),
        pa.field("is_pinned", pa.bool_()),
        pa.field("pinned_priority", pa.float64()),  # 1.0 normal, 1.5 pinned
        pa.field("modified_at", pa.float64()),
    ])

    if "lance_events" not in existing:
        db.create_table("lance_events", schema=events_schema)
        logger.info("Created table: lance_events")

    if "lance_files" not in existing:
        db.create_table("lance_files", schema=files_schema)
        logger.info("Created table: lance_files")


def _init_sqlite(cfg: Settings) -> None:
    """Create files, events, pinned_memory tables if they don't exist."""
    conn = sqlite3.connect(cfg.SQLITE_PATH)
    try:
        conn.execute("PRAGMA journal_mode=WAL")   # better concurrent write performance
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS files (
                id           TEXT PRIMARY KEY,
                file_path    TEXT UNIQUE NOT NULL,
                file_name    TEXT,
                file_type    TEXT,
                file_size    INTEGER,
                created_at   REAL,
                modified_at  REAL,
                last_accessed REAL,
                is_pinned    INTEGER DEFAULT 0,
                summary      TEXT
            );

            CREATE TABLE IF NOT EXISTS events (
                id           TEXT PRIMARY KEY,
                event_type   TEXT,
                app_name     TEXT,
                window_title TEXT,
                timestamp    REAL,
                date_str     TEXT,
                raw_content  TEXT,
                lance_id     TEXT
            );

            CREATE TABLE IF NOT EXISTS pinned_memory (
                id           TEXT PRIMARY KEY,
                source_type  TEXT,
                source_path  TEXT,
                display_name TEXT,
                created_at   REAL,
                lance_ids    TEXT     -- JSON array of LanceDB record IDs
            );
        """)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    init_db()
    print("Database initialized successfully.")
