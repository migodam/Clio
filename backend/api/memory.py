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

from fastapi import APIRouter, HTTPException, Request, UploadFile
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


class PinFilePathRequest(BaseModel):
    file_path: str


@router.get("/memory/pinned")
async def get_pinned():
    items = await get_pinned_all()
    return {"items": items}


@router.post("/pin_file")
async def pin_file(request: Request):
    content_type = request.headers.get("content-type", "")

    if "multipart/form-data" in content_type:
        form = await request.form()
        upload = form.get("file")
        if upload is None or not hasattr(upload, "filename"):
            raise HTTPException(status_code=400, detail="Multipart upload must include a file field")
        return await _pin_uploaded_file(upload)

    try:
        payload = PinFilePathRequest.model_validate(await request.json())
    except Exception as exc:
        raise HTTPException(status_code=400, detail="JSON body must include file_path") from exc
    file_path = payload.file_path.strip()
    if file_path:
        return await _pin_existing_file(file_path)

    raise HTTPException(
        status_code=400,
        detail="Provide either multipart file upload or JSON body with file_path",
    )


async def _pin_uploaded_file(file: UploadFile) -> dict:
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

        return await _store_pinned_file(
            resolved_path=tmp_path,
            source_path=file_name,
            display_name=file_name,
            content_bytes=content_bytes,
        )

    finally:
        # Clean up temp file
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


async def _pin_existing_file(file_path: str) -> dict:
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    return await _store_pinned_file(
        resolved_path=str(path),
        source_path=str(path),
        display_name=path.name,
        content_bytes=path.read_bytes(),
    )


async def _store_pinned_file(
    resolved_path: str,
    source_path: str,
    display_name: str,
    content_bytes: bytes,
) -> dict:
    path = Path(resolved_path)

    try:
        content = await parse_file(resolved_path)
    except NotImplementedError:
        content = path.read_text(encoding="utf-8", errors="replace")

    chunks = [chunk for chunk in chunk_text(content, chunk_size=512, overlap=50) if chunk.strip()]
    if not chunks:
        raise HTTPException(status_code=400, detail="The selected file does not contain readable text")

    vectors = await embedding_client.embed(chunks)
    file_stat = path.stat()
    file_type = Path(display_name).suffix.lstrip(".") or "txt"
    modified_at = file_stat.st_mtime
    now = time.time()

    chunk_ids = []
    for i, (chunk, vector) in enumerate(zip(chunks, vectors)):
        chunk_id = str(uuid4())
        await insert_file_chunk({
            "id": chunk_id,
            "vector": vector,
            "content": chunk,
            "file_path": source_path,
            "file_name": display_name,
            "file_type": file_type,
            "chunk_index": i,
            "is_pinned": True,
            "pinned_priority": 1.5,
            "modified_at": modified_at,
        })
        chunk_ids.append(chunk_id)

    await upsert_file({
        "id": str(uuid4()),
        "file_path": source_path,
        "file_name": display_name,
        "file_type": file_type,
        "file_size": len(content_bytes),
        "created_at": now,
        "modified_at": modified_at,
        "last_accessed": now,
        "is_pinned": 1,
        "summary": content[:200].replace("\n", " ").strip(),
    })

    pinned_id = str(uuid4())
    await add_pinned({
        "id": pinned_id,
        "source_type": "file",
        "source_path": source_path,
        "display_name": display_name,
        "created_at": now,
        "lance_ids": json.dumps(chunk_ids),
    })

    return {"id": pinned_id, "display_name": display_name}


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
