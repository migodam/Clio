"""
File listing endpoints.

Phase 0: stub implementations.
Phase 1 TODO: query SQLite files table.
"""
from fastapi import APIRouter

from storage import sqlite_store

router = APIRouter()


@router.get("/files/recent")
async def get_recent_files(limit: int = 20):
    result = await sqlite_store.get_recent_files(limit)
    return {"files": result}


@router.get("/events/today")
async def get_events_today():
    # TODO Phase 2: SELECT * FROM events WHERE date_str = today
    return {"events": []}
