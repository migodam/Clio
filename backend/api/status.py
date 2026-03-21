"""
GET /status — real health check, not mock.

Checks: Ollama reachability + model presence (local mode),
        API key + base_url set (api mode),
        LanceDB path exists, SQLite path exists.

POST /settings — write non-null fields to .env, return restart_required flag.
"""
import sqlite3
from pathlib import Path
import re
import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from config import settings

router = APIRouter()


def _collector_status(collector) -> str:
    if collector is None:
        return "not_started"
    return "running" if getattr(collector, "_running", False) else "stopped"


def _events_total() -> int:
    try:
        conn = sqlite3.connect(settings.SQLITE_PATH)
        count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        conn.close()
        return count
    except Exception:
        return -1


class SettingsUpdate(BaseModel):
    LLM_MODE: str | None = None
    OLLAMA_BASE_URL: str | None = None
    LLM_MODEL: str | None = None
    LLM_TIMEOUT: int | None = None
    EMBED_MODEL: str | None = None
    API_BASE_URL: str | None = None
    API_KEY: str | None = None
    API_EMBED_MODEL: str | None = None
    WATCH_DIRS: str | None = None
    SCREENPIPE_URL: str | None = None
    EMBED_BATCH_INTERVAL: int | None = None
    EMBED_BATCH_SIZE: int | None = None
    TOP_K: int | None = None
    PINNED_WEIGHT: float | None = None
    BACKEND_PORT: int | None = None


@router.get("/settings")
async def get_settings():
    """Return current effective settings (all configurable fields)."""
    return {
        "LLM_MODE": settings.LLM_MODE,
        "OLLAMA_BASE_URL": settings.OLLAMA_BASE_URL,
        "LLM_MODEL": settings.LLM_MODEL,
        "LLM_TIMEOUT": settings.LLM_TIMEOUT,
        "EMBED_MODEL": settings.EMBED_MODEL,
        "API_BASE_URL": settings.API_BASE_URL,
        "WATCH_DIRS": settings.WATCH_DIRS,
        "SCREENPIPE_URL": settings.SCREENPIPE_URL,
        "EMBED_BATCH_INTERVAL": settings.EMBED_BATCH_INTERVAL,
        "EMBED_BATCH_SIZE": settings.EMBED_BATCH_SIZE,
        "TOP_K": settings.TOP_K,
        "PINNED_WEIGHT": settings.PINNED_WEIGHT,
        "BACKEND_PORT": settings.BACKEND_PORT,
    }


@router.get("/ollama/models")
async def get_ollama_models():
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            resp.raise_for_status()
            models = [m["name"] for m in resp.json().get("models", [])]
            return {"models": models}
    except Exception as exc:
        return {"models": [], "error": str(exc)}


@router.get("/status")
async def get_status():
    import state
    from collectors.event_buffer import event_buffer
    from collectors.game_detector import is_fullscreen_game_running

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
        "collectors": {
            "file_watcher": _collector_status(state.file_watcher),
            "window_tracker": _collector_status(state.window_tracker),
            "screenpipe": _collector_status(state.screen_pipe),
        },
        "queue": event_buffer.queue_stats,
        "events_total": _events_total(),
        "game_mode": is_fullscreen_game_running(),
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


@router.post("/settings")
async def update_settings(update: SettingsUpdate):
    """
    Write non-null fields to .env file and return whether restart is required.
    restart_required=True if LLM_MODE changed.
    """
    env_path = Path(".env")
    # Read existing .env or start fresh
    if env_path.exists():
        content = env_path.read_text(encoding="utf-8")
    else:
        content = ""

    restart_required = False
    changes = update.model_dump(exclude_none=True)

    if not changes:
        return {"success": True, "restart_required": False}

    RESTART_FIELDS = {"LLM_MODE", "OLLAMA_BASE_URL", "EMBED_MODEL", "API_BASE_URL", "API_KEY", "BACKEND_PORT"}
    if changes.keys() & RESTART_FIELDS:
        restart_required = True

    # Update or append each key
    for key, value in changes.items():
        pattern = re.compile(rf"^{key}=.*$", re.MULTILINE)
        line = f"{key}={value}"
        if pattern.search(content):
            content = pattern.sub(line, content)
        else:
            content = content.rstrip("\n") + f"\n{line}\n"

    env_path.write_text(content, encoding="utf-8")
    return {"success": True, "restart_required": restart_required}
