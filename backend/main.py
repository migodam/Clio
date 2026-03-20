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
from api import chat, memory, files, status, events
import state
from collectors.file_watcher import FileWatcher
from collectors.window_tracker import WindowTracker
from collectors.screen_pipe import ScreenPipeCollector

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

    state.file_watcher = FileWatcher(event_buffer)
    state.window_tracker = WindowTracker(event_buffer)
    state.screen_pipe = ScreenPipeCollector(event_buffer)
    state.file_watcher.start()
    state.window_tracker.start()
    state.screen_pipe.start()

    logger.info("╚══ Ready ══╝")

    yield

    state.screen_pipe.stop()
    state.window_tracker.stop()
    state.file_watcher.stop()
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
app.include_router(events.router)
