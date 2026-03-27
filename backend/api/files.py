"""
File listing endpoints.
"""
from fastapi import APIRouter

from storage import sqlite_store

router = APIRouter()


@router.get("/files/recent")
async def get_recent_files(limit: int = 20):
    result = await sqlite_store.get_recent_files(limit)
    return {"files": result}
