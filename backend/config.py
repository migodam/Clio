import os
import sys
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent


def _default_runtime_dir() -> Path:
    override = os.getenv("CLIO_RUNTIME_DIR")
    if override:
        return Path(override).expanduser().resolve()

    if getattr(sys, "frozen", False):
        appdata = os.getenv("APPDATA")
        if appdata:
            return (Path(appdata) / "Clio").resolve()
        return (Path.home() / "AppData" / "Roaming" / "Clio").resolve()

    return _project_root().resolve()


def _resolve_runtime_path(value: str, runtime_dir: Path) -> str:
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = runtime_dir / path
    return str(path.resolve())


class Settings(BaseSettings):
    # LLM mode
    LLM_MODE: str = "local"          # "local" | "api"

    # Ollama (used in local mode for LLM, always for embeddings)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    LLM_MODEL: str = "qwen3:8b"
    LLM_TIMEOUT: int = 30
    EMBED_MODEL: str = "bge-m3"

    # API mode (OpenAI-compatible)
    API_BASE_URL: str = ""
    API_KEY: str = ""
    API_EMBED_MODEL: str = ""  # blank = use local BGE-M3 (recommended)

    # Storage
    LANCEDB_PATH: str = "./data/lancedb"
    SQLITE_PATH: str = "./data/desktop_pet.db"
    DATA_DIR: str = "./data"

    # Collectors
    WATCH_DIRS: str = ""
    SCREENPIPE_URL: str = "http://localhost:3030"

    # EventBuffer
    EMBED_BATCH_INTERVAL: int = 15
    EMBED_BATCH_SIZE: int = 10

    # RAG
    TOP_K: int = 5
    PINNED_WEIGHT: float = 1.5

    # Backend server
    BACKEND_PORT: int = 8765
    RUNTIME_DIR: str = ""
    ENV_PATH: str = ""

    model_config = SettingsConfigDict(
        env_file=str(_default_runtime_dir() / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def model_post_init(self, __context) -> None:
        runtime_dir = _default_runtime_dir()
        runtime_dir.mkdir(parents=True, exist_ok=True)

        object.__setattr__(self, "RUNTIME_DIR", str(runtime_dir))
        object.__setattr__(self, "ENV_PATH", str((runtime_dir / ".env").resolve()))
        object.__setattr__(self, "DATA_DIR", _resolve_runtime_path(self.DATA_DIR, runtime_dir))
        object.__setattr__(self, "LANCEDB_PATH", _resolve_runtime_path(self.LANCEDB_PATH, runtime_dir))
        object.__setattr__(self, "SQLITE_PATH", _resolve_runtime_path(self.SQLITE_PATH, runtime_dir))


settings = Settings()
