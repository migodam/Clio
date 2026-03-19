"""
Memory management endpoints.

Phase 0: stub implementations returning mock data.
Phase 1 TODO: replace with real sqlite_store + lance_store calls.
"""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter()


class PinFileRequest(BaseModel):
    file_path: str


class PinTextRequest(BaseModel):
    text: str
    label: str = ""


@router.get("/memory/pinned")
async def get_pinned():
    # TODO Phase 1: return await get_pinned_all()
    return {"items": []}


@router.post("/pin_file")
async def pin_file(req: PinFileRequest):
    # TODO Phase 2: parse file, chunk, embed, insert_file_chunk, add_pinned
    return {"id": "mock", "display_name": req.file_path.split("/")[-1]}


@router.post("/pin_text")
async def pin_text(req: PinTextRequest):
    # TODO Phase 1: embed text, insert_file_chunk with is_pinned=True, add_pinned
    return {"id": "mock"}


@router.delete("/memory/{memory_id}")
async def delete_memory(memory_id: str):
    # TODO Phase 1: remove_pinned(memory_id) + delete_by_id from LanceDB
    return {"success": True}
