"""
Memory management endpoints.

Implements pin_file, pin_text, get_pinned, and delete_memory
using LanceDB + SQLite storage with BGE-M3 embeddings.
"""
import json
import os
import tempfile
import time
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from models.embedding import embedding_client
from processors.chunker import chunk_text
from processors.file_parser import parse_file
from storage.lance_store import delete_by_id, insert_file_chunk
from storage.sqlite_store import add_pinned, get_pinned_all, remove_pinned, upsert_file

router = APIRouter()


class PinTextRequest(BaseModel):
    content: str
    label: str = ""


@router.get("/memory/pinned")
async def get_pinned():
    items = await get_pinned_all()
    return {"items": items}


@router.post("/pin_file")
async def pin_file(file: UploadFile = File(...)):
    # Save uploaded file to a temp location, process it, then clean up
    file_name = file.filename or "uploaded_file"
    suffix = Path(file_name).suffix or ".bin"

    tmp_path = None
    try:
        # Write upload to temp file
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            content_bytes = await file.read()
            tmp.write(content_bytes)
            tmp_path = tmp.name

        p = Path(tmp_path)

        # Step 1: Read file content
        try:
            content = await parse_file(tmp_path)
        except NotImplementedError:
            content = p.read_text(encoding="utf-8", errors="replace")

        # Step 2: Chunk
        chunks = chunk_text(content, chunk_size=512, overlap=50)

        # Step 3: Embed all chunks at once
        vectors = await embedding_client.embed(chunks)

        # Step 4: Insert each chunk into LanceDB
        file_stat = p.stat()
        file_type = Path(file_name).suffix.lstrip(".") or "txt"
        modified_at = file_stat.st_mtime

        chunk_ids = []
        for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
            chunk_id = str(uuid4())
            await insert_file_chunk({
                "id": chunk_id,
                "vector": vector,
                "content": chunk,
                "file_path": file_name,
                "file_name": file_name,
                "file_type": file_type,
                "chunk_index": i,
                "is_pinned": True,
                "pinned_priority": 1.5,
                "modified_at": modified_at,
            })
            chunk_ids.append(chunk_id)

        # Step 5: Upsert file metadata to SQLite
        await upsert_file({
            "id": str(uuid4()),
            "file_path": file_name,
            "file_name": file_name,
            "file_type": file_type,
            "file_size": len(content_bytes),
            "created_at": time.time(),
            "modified_at": modified_at,
            "last_accessed": time.time(),
            "is_pinned": 1,
            "summary": "",
        })

        # Step 6: Create pinned_memory record
        pinned_id = str(uuid4())
        await add_pinned({
            "id": pinned_id,
            "source_type": "file",
            "source_path": file_name,
            "display_name": file_name,
            "created_at": time.time(),
            "lance_ids": json.dumps(chunk_ids),
        })

        return {"id": pinned_id, "display_name": file_name}

    finally:
        # Clean up temp file
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@router.post("/pin_text")
async def pin_text(req: PinTextRequest):
    text = req.content
    label = req.label

    # Step 1: Embed text
    vectors = await embedding_client.embed([text])

    # Step 2-3: Insert chunk into LanceDB
    chunk_id = str(uuid4())
    await insert_file_chunk({
        "id": chunk_id,
        "vector": vectors[0],
        "content": text,
        "file_path": "",
        "file_name": label or "pinned text",
        "file_type": "text",
        "chunk_index": 0,
        "is_pinned": True,
        "pinned_priority": 1.5,
        "modified_at": time.time(),
    })

    # Step 4-5: Create pinned_memory record
    pinned_id = str(uuid4())
    await add_pinned({
        "id": pinned_id,
        "source_type": "text",
        "source_path": "",
        "display_name": label or text[:50],
        "created_at": time.time(),
        "lance_ids": json.dumps([chunk_id]),
    })

    return {"id": pinned_id}


@router.delete("/memory/{memory_id}")
async def delete_memory(memory_id: str):
    # Get lance_ids before deleting
    all_pinned = await get_pinned_all()
    target = next((p for p in all_pinned if p["id"] == memory_id), None)
    if target:
        for lid in target.get("lance_ids", []):
            await delete_by_id("lance_files", lid)

    result = await remove_pinned(memory_id)
    return {"success": result}
