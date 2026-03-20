from pydantic_settings import BaseSettings, SettingsConfigDict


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
    EMBED_BATCH_INTERVAL: int = 300
    EMBED_BATCH_SIZE: int = 50

    # RAG
    TOP_K: int = 5
    PINNED_WEIGHT: float = 1.5

    # Backend server
    BACKEND_PORT: int = 8765

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
