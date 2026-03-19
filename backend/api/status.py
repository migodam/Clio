"""
GET /status — real health check, not mock.

Checks: Ollama reachability + model presence (local mode),
        API key + base_url set (api mode),
        LanceDB path exists, SQLite path exists.
"""
from pathlib import Path
import httpx
from fastapi import APIRouter
from config import settings

router = APIRouter()


@router.get("/status")
async def get_status():
    llm_info = (
        await _check_ollama() if settings.LLM_MODE == "local" else _check_api_mode()
    )
    return {
        "mode": settings.LLM_MODE,
        "llm": llm_info,
        "lancedb": {
            "ok": Path(settings.LANCEDB_PATH).exists(),
            "path": settings.LANCEDB_PATH,
        },
        "sqlite": {
            "ok": Path(settings.SQLITE_PATH).exists(),
            "path": settings.SQLITE_PATH,
        },
    }


async def _check_ollama() -> dict:
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            resp.raise_for_status()
            model_names = [m["name"] for m in resp.json().get("models", [])]
            return {
                "ok": True,
                "llm_model": settings.LLM_MODEL,
                "llm_model_ready": any(settings.LLM_MODEL in n for n in model_names),
                "embed_model": settings.EMBED_MODEL,
                "embed_model_ready": any(settings.EMBED_MODEL in n for n in model_names),
                "available_models": model_names,
            }
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def _check_api_mode() -> dict:
    return {
        "ok": bool(settings.API_KEY and settings.API_BASE_URL),
        "api_key_set": bool(settings.API_KEY),
        "base_url": settings.API_BASE_URL or "(not set)",
        "model": settings.LLM_MODEL,
    }
