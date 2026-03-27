"""
POST /chat — main conversational endpoint.

Supports streaming (SSE) and non-streaming modes.
Phase 0: retriever returns [] (no context yet), LLM answers from system prompt only.
"""
import json
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from rag.retriever import retrieve
from rag.answer import answer

router = APIRouter()


class ChatRequest(BaseModel):
    query: str
    stream: bool = True


@router.post("/chat")
async def chat(req: ChatRequest):
    sources = await retrieve(req.query)

    if req.stream:
        async def event_stream():
            try:
                async for chunk in await answer(req.query, sources, stream=True):
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
            except Exception as exc:
                yield f"data: {json.dumps({'error': str(exc)})}\n\n"
            yield f"data: {json.dumps({'done': True, 'sources': sources})}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    result = await answer(req.query, sources, stream=False)
    return {"answer": result, "sources": sources}
