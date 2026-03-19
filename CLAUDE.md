# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Clio (Desktop Pet RAG System) is a locally-running Windows desktop pet that uses dual-track RAG (Retrieval-Augmented Generation) to remember user behavior and answer questions about it. Fully offline — no cloud dependencies.

**Stack:**
- **Backend:** Python 3.11 + FastAPI + uvicorn
- **LLM:** Qwen3-8B Q4_K_M via Ollama (`http://localhost:11434`)
- **Embedding:** BGE-M3 via Ollama (dim=1024, dense+sparse hybrid retrieval)
- **Vector DB:** LanceDB (`./data/lancedb/`)
- **Relational DB:** SQLite (`./data/desktop_pet.db`)
- **Frontend:** Tauri 2.x + React 18 (transparent borderless window, always-on-top)
- **File monitoring:** Python `watchdog`
- **Screen capture:** `screenpipe` REST API (`http://localhost:3030`)
- **Window tracking:** `win32api` / `pywinauto`

## Development Setup & Commands

### Initial Setup
```bash
# Pull models (Ollama must be running)
ollama pull qwen3:8b
ollama pull bge-m3

# Backend setup
cd backend
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn lancedb watchdog markitdown pywin32 psutil python-dotenv pyarrow

# Initialize databases (run once)
python storage/init_db.py

# Start backend
uvicorn main:app --host 0.0.0.0 --port 8765 --reload

# Frontend setup (separate terminal)
cd frontend
npm install
npm run tauri dev
```

### Daily Development
```bash
# Backend
cd backend && venv\Scripts\activate
uvicorn main:app --port 8765 --reload

# Frontend
cd frontend && npm run tauri dev

# Build frontend for production
cd frontend && npm run tauri build
```

## Architecture

### Dual-Track RAG

**Track A — Timeline RAG** (`lance_events` table): Stores user behavior events (OCR content, app switches, file opens) with `timestamp` for time-range pre-filtering. Query pattern: filter by time window → vector semantic search → top-k.

**Track B — File RAG** (`lance_files` table): Stores file system content as chunked embeddings. Query pattern: filename keyword + content semantic dual-path retrieval. Pinned Memory gets `1.5×` priority weight.

### Data Flow
```
Collectors (file_watcher, screen_pipe, window_tracker)
    → EventBuffer (dedup + 5-min batch)
    → embedding.py (BGE-M3 via Ollama)
    → LanceDB + SQLite

User query via Tauri UI → FastAPI /chat
    → retriever.py (time filter + vector search + rerank)
    → answer.py (prompt assembly → Qwen3-8B streaming)
    → SSE stream back to frontend
```

### Backend Module Responsibilities
- `config.py` — all constants loaded from `.env`, never hardcoded elsewhere
- `storage/init_db.py` — schema initialization (run once; schema is frozen)
- `rag/retriever.py` — time pre-filter + vector retrieval + Pinned Memory reranking
- `rag/answer.py` — prompt template + streaming LLM call
- `collectors/event_buffer.py` — dedup queue, flushes every 5 min or 50 events
- `processors/file_parser.py` — `markitdown` extracts content from PDF/docx/xlsx

### Frontend Components
- `Pet.jsx` — PNG sprite sheet player, 7 states: `idle`, `thinking`, `talking`, `happy`, `receive_file`, `drag`, `sleep`
- `ChatBubble.jsx` — consumes `/chat` SSE stream
- `DropZone.jsx` — drag-and-drop files → `POST /pin_file`
- `MemoryPanel.jsx` — view/delete pinned memories

## API Endpoints (defined in `backend/api/`)

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/chat` | Main chat, supports `stream=true` (SSE) |
| POST | `/pin_file` | Force-remember a file (Pinned Memory) |
| POST | `/pin_text` | Force-remember text with label |
| GET | `/memory/pinned` | List all pinned memories |
| DELETE | `/memory/{id}` | Remove a memory |
| GET | `/files/recent` | Recent file list |
| GET | `/status` | Health check (Ollama, DB, collectors) |
| GET | `/events/today` | Today's behavior event summary |

## Critical Constraints

1. **All config from `.env`** — never hardcode paths, model names, or port numbers.
2. **Schema is frozen** — LanceDB and SQLite schemas (`lance_events`, `lance_files`, `files`, `events`, `pinned_memory` tables) are defined in `storage/init_db.py`. Only add new fields/tables, never rename or remove.
3. **Embedding model is fixed** — changing it requires rebuilding the entire index. Do not switch models mid-project.
4. **No external network calls** — all inference through Ollama; no cloud APIs.
5. **`data/` is gitignored** — contains LanceDB files and SQLite DB; never commit.

## Environment Configuration

Copy `.env.example` to `.env` before running. Key variables:
```
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen3:8b
EMBED_MODEL=bge-m3
LANCEDB_PATH=./data/lancedb
SQLITE_PATH=./data/desktop_pet.db
WATCH_DIRS=C:/Users/{username}/Desktop,...
EMBED_BATCH_INTERVAL=300
TOP_K=5
PINNED_WEIGHT=1.5
BACKEND_PORT=8765
SCREENPIPE_URL=http://localhost:3030
```

## Performance Notes (OMEN 16, RTX 4060 8GB)

- Qwen3-8B Q4_K_M: ~5.6 GB VRAM, ~41 tok/s
- BGE-M3: ~0.5 GB VRAM
- If fullscreen game detected → switch to CPU inference to avoid VRAM contention
- Ollama auto-unloads model after 5 min idle
