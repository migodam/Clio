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
import lancedb
from fastapi import APIRouter
from pydantic import BaseModel
from config import settings
from collectors.file_watcher import _WATCHDOG_AVAILABLE
from collectors.screen_pipe import _REQUESTS_AVAILABLE
from collectors.window_tracker import _WIN32_AVAILABLE

router = APIRouter()


def _watch_dirs_configured() -> bool:
    return any(d.strip() for d in settings.WATCH_DIRS.split(","))


def _collector_status(name: str, collector, capabilities: dict) -> str:
    if name == "file_watcher":
        if not _WATCHDOG_AVAILABLE:
            return "unavailable"
        if not capabilities["watch_dirs_configured"]:
            return "disabled"
    elif name == "window_tracker":
        if not _WIN32_AVAILABLE:
            return "unavailable"
    elif name == "screenpipe":
        if not settings.SCREENPIPE_URL:
            return "disabled"
        if not _REQUESTS_AVAILABLE or not capabilities["screenpipe_available"]:
            return "unavailable"

    if collector is None:
        return "stopped"
    return "running" if getattr(collector, "_running", False) else "stopped"


def _events_total() -> int:
    try:
        conn = sqlite3.connect(settings.SQLITE_PATH)
        count = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        conn.close()
        return count
    except Exception:
        return -1


def _sqlite_counts() -> dict:
    try:
        conn = sqlite3.connect(settings.SQLITE_PATH)
        events = conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        files = conn.execute("SELECT COUNT(*) FROM files").fetchone()[0]
        pinned = conn.execute("SELECT COUNT(*) FROM pinned_memory").fetchone()[0]
        linked_events = conn.execute("SELECT COUNT(*) FROM events WHERE lance_id IS NOT NULL AND lance_id != ''").fetchone()[0]
        conn.close()
        return {
            "events": events,
            "files": files,
            "pinned_memory": pinned,
            "events_with_lance_id": linked_events,
        }
    except Exception:
        return {
            "events": -1,
            "files": -1,
            "pinned_memory": -1,
            "events_with_lance_id": -1,
        }


def _lancedb_counts() -> dict:
    try:
        db = lancedb.connect(settings.LANCEDB_PATH)
        events = db.open_table("lance_events").count_rows()
        files = db.open_table("lance_files").count_rows()
        return {
            "lance_events": events,
            "lance_files": files,
        }
    except Exception:
        return {
            "lance_events": -1,
            "lance_files": -1,
        }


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
        "RUNTIME_DIR": settings.RUNTIME_DIR,
        "ENV_PATH": settings.ENV_PATH,
        "LLM_MODE": settings.LLM_MODE,
        "OLLAMA_BASE_URL": settings.OLLAMA_BASE_URL,
        "LLM_MODEL": settings.LLM_MODEL,
        "LLM_TIMEOUT": settings.LLM_TIMEOUT,
        "EMBED_MODEL": settings.EMBED_MODEL,
        "API_BASE_URL": settings.API_BASE_URL,
        "API_KEY_SET": bool(settings.API_KEY),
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
        info = await _check_ollama()
        return {"models": info.get("available_models", [])}
    except Exception as exc:
        return {"models": [], "error": str(exc)}


class OllamaPullRequest(BaseModel):
    model: str


@router.post("/ollama/pull")
async def pull_ollama_model(req: OllamaPullRequest):
    model = req.model.strip()
    if not model:
        return {"success": False, "error": "model is required"}

    try:
        timeout = httpx.Timeout(connect=10.0, read=300.0, write=30.0, pool=5.0)
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/pull",
                json={"name": model, "stream": False},
            )
            resp.raise_for_status()
        return {"success": True, "model": model}
    except Exception as exc:
        return {"success": False, "error": str(exc), "model": model}


@router.get("/status")
async def get_status():
    import state
    from collectors.event_buffer import event_buffer
    from collectors.game_detector import is_fullscreen_game_running

    ollama_info = await _check_ollama()
    api_info = _check_api_mode()
    screenpipe_available = await _check_screenpipe()
    capabilities = {
        "ollama_available": ollama_info["ok"],
        "selected_llm_ready": (
            ollama_info["llm_model_ready"]
            if settings.LLM_MODE == "local"
            else api_info["ok"]
        ),
        "embed_model_ready": ollama_info["embed_model_ready"],
        "api_config_valid": api_info["ok"],
        "screenpipe_available": screenpipe_available,
        "watch_dirs_configured": _watch_dirs_configured(),
    }
    llm_info = ollama_info if settings.LLM_MODE == "local" else api_info
    sqlite_counts = _sqlite_counts()
    lancedb_counts = _lancedb_counts()

    return {
        "mode": settings.LLM_MODE,
        "backend_port": settings.BACKEND_PORT,
        "runtime": {
            "dir": settings.RUNTIME_DIR,
            "env_path": settings.ENV_PATH,
        },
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
            "file_watcher": _collector_status("file_watcher", state.file_watcher, capabilities),
            "window_tracker": _collector_status("window_tracker", state.window_tracker, capabilities),
            "screenpipe": _collector_status("screenpipe", state.screen_pipe, capabilities),
        },
        "queue": event_buffer.queue_stats,
        "events_total": _events_total(),
        "persistence": {
            "sqlite": sqlite_counts,
            "lancedb": lancedb_counts,
            "embeddings_store": "lancedb",
            "event_link_field": "events.lance_id",
        },
        "game_mode": is_fullscreen_game_running(),
        "capabilities": capabilities,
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
        return {
            "ok": False,
            "error": str(exc),
            "llm_model": settings.LLM_MODEL,
            "llm_model_ready": False,
            "embed_model": settings.EMBED_MODEL,
            "embed_model_ready": False,
            "available_models": [],
        }


def _check_api_mode() -> dict:
    return {
        "ok": bool(settings.API_KEY and settings.API_BASE_URL),
        "api_key_set": bool(settings.API_KEY),
        "base_url": settings.API_BASE_URL or "(not set)",
        "model": settings.LLM_MODEL or "(not set)",
    }


async def _check_screenpipe() -> bool:
    if not settings.SCREENPIPE_URL:
        return False
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            resp = await client.get(
                f"{settings.SCREENPIPE_URL}/search",
                params={"limit": 1, "content_type": "ocr"},
            )
            resp.raise_for_status()
        return True
    except Exception:
        return False


@router.post("/settings")
async def update_settings(update: SettingsUpdate):
    """
    Write non-null fields to .env file and return whether restart is required.
    restart_required=True if LLM_MODE changed.
    """
    env_path = Path(settings.ENV_PATH)
    env_path.parent.mkdir(parents=True, exist_ok=True)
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
        if key == "API_KEY" and not value:
            continue

        pattern = re.compile(rf"^{key}=.*$", re.MULTILINE)
        line = f"{key}={value}"
        if pattern.search(content):
            content = pattern.sub(line, content)
        else:
            content = content.rstrip("\n") + f"\n{line}\n"
        setattr(settings, key, value)

    env_path.write_text(content, encoding="utf-8")
    return {"success": True, "restart_required": restart_required}
