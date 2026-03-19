"""
Clio Backend — FastAPI application entry point.

Startup sequence:
  1. Initialize LanceDB + SQLite schemas
  2. Start EventBuffer background flush task
  3. Log active LLM mode

CORS allows Tauri dev (localhost:1420) and production (tauri://localhost).
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from storage.init_db import init_db
from collectors.event_buffer import event_buffer
from api import chat, memory, files, status

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(name)-30s  %(levelname)s  %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"╔══ Clio backend starting — LLM_MODE={settings.LLM_MODE} ══╗")
    init_db()
    event_buffer.start()
    logger.info("╚══ Ready ══╝")

    yield

    event_buffer.stop()
    logger.info("Clio backend shut down.")


app = FastAPI(
    title="Clio Backend",
    description="Desktop pet RAG system API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:1420",   # Tauri dev server
        "tauri://localhost",       # Tauri production (Windows)
        "http://tauri.localhost",  # Tauri production (alternate)
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(memory.router)
app.include_router(files.router)
app.include_router(status.router)
