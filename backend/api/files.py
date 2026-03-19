"""
File listing endpoints.

Phase 0: stub implementations.
Phase 1 TODO: query SQLite files table.
"""
from fastapi import APIRouter

router = APIRouter()


@router.get("/files/recent")
async def get_recent_files(limit: int = 20):
    # TODO Phase 1: SELECT * FROM files ORDER BY last_accessed DESC LIMIT ?
    return {"files": []}


@router.get("/events/today")
async def get_events_today():
    # TODO Phase 2: SELECT * FROM events WHERE date_str = today
    return {"events": []}
