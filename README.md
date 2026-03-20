# Clio — Desktop Pet RAG System

A locally-running Windows desktop pet that uses dual-track RAG (Retrieval-Augmented Generation) to remember your behavior and answer questions about it. Fully offline — no cloud dependencies.

> 📖 **中文使用手册：** [USAGE_CN.md](USAGE_CN.md) — 详细安装、配置、使用说明（含宠物贴图教程）

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Stack](#stack)
4. [Setup](#setup)
5. [Running the App](#running-the-app)
6. [Pet Sprite Art (宠物动画贴图)](#pet-sprite-art-宠物动画贴图)
7. [API Reference](#api-reference)
8. [Configuration](#configuration)
9. [Data Collection](#data-collection)
10. [Privacy](#privacy)
11. [Project Structure](#project-structure)
12. [Development](#development)
13. [Build & Package](#build--package)

---

## Overview

Clio watches your machine in the background — which apps you use, what files you open, what appears on your screen — and builds a private, local memory database. You can then ask Clio questions in natural language:

> *"What was I reading yesterday afternoon?"*
> *"Which files did I open this week?"*
> *"Summarize what I worked on this morning."*

Everything stays on your machine. No data leaves. The LLM and embeddings run entirely through Ollama.

---

## Architecture

### Dual-Track RAG

```
User Query
    │
    ▼
_parse_time_range()           ← detects time keywords in query
    │
    ▼
embed(query) via BGE-M3
    │
    ├──► Track A: lance_events  (timeline events — OCR, app switches, file opens)
    │         time-range pre-filter → vector search → top-k
    │
    └──► Track B: lance_files   (file content chunks)
              filename keyword + semantic dual-path → Pinned Memory 1.5× boost
    │
    ▼
Merge + deduplicate + rerank
    │
    ▼
Qwen3-8B prompt assembly → SSE stream → Chat UI
```

### Data Flow

```
Collectors
  ├── FileWatcher    (watchdog — file create/modify/delete)
  ├── WindowTracker  (win32gui — active app every 5s)
  └── ScreenPipe     (REST poll — OCR from screenpipe every 30s)
         │
         ▼  privacy_filter.py (blocks passwords, CC, SSN, incognito)
         │
         ▼
  EventBuffer  (in-memory queue, dedup 60s window)
         │   flush every 300s or 50 events
         ▼
  BGE-M3 embed  →  LanceDB (lance_events / lance_files)
                →  SQLite  (events / files / pinned_memory)
```

### Pinned Memory

Files and text explicitly pinned by the user (`POST /pin_file`, `POST /pin_text`) get stored with `is_pinned=True` and `pinned_priority=1.5`. The retriever multiplies their score by this factor so they surface first.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11 + FastAPI + uvicorn |
| LLM | Qwen3-8B Q4_K_M via Ollama |
| Embedding | BGE-M3 via Ollama (1024-dim, fixed) |
| Vector DB | LanceDB (`./data/lancedb/`) |
| Relational DB | SQLite (`./data/desktop_pet.db`) |
| Frontend | Tauri 2.x + React 18 (transparent, borderless, always-on-top) |
| File monitoring | Python `watchdog` |
| Screen capture | `screenpipe` REST API |
| Window tracking | `pywin32` + `psutil` |

**Performance on OMEN 16 / RTX 4060 8GB:**
- Qwen3-8B Q4_K_M: ~5.6 GB VRAM, ~41 tok/s
- BGE-M3: ~0.5 GB VRAM
- If a fullscreen game is detected, Ollama switches to CPU inference to avoid VRAM contention

---

## Setup

### Prerequisites

- Windows 10/11
- [Ollama](https://ollama.com) installed and running
- Node.js 18+ and Rust (for Tauri frontend)
- Python 3.11

### 1. Pull Models

```bash
ollama pull qwen3:8b
ollama pull bge-m3
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install fastapi uvicorn lancedb watchdog markitdown pywin32 psutil \
            python-dotenv pyarrow requests freezegun
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env — set WATCH_DIRS to your Desktop, Documents, etc.
```

Key variables to set:

```env
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen3:8b
EMBED_MODEL=bge-m3
LANCEDB_PATH=./data/lancedb
SQLITE_PATH=./data/desktop_pet.db
WATCH_DIRS=C:/Users/YourName/Desktop,C:/Users/YourName/Documents
SCREENPIPE_URL=http://localhost:3030
EMBED_BATCH_INTERVAL=300
TOP_K=5
PINNED_WEIGHT=1.5
BACKEND_PORT=8765
```

### 4. Initialize Databases (once)

```bash
cd backend
python storage/init_db.py
```

### 5. Frontend

```bash
cd frontend
npm install
```

---

## Running the App

### Backend

```bash
cd backend
venv\Scripts\activate
uvicorn main:app --host 0.0.0.0 --port 8765 --reload
```

On startup the backend:
1. Initializes LanceDB + SQLite schemas
2. Starts `EventBuffer` background flush task
3. Starts `FileWatcher`, `WindowTracker`, `ScreenPipeCollector`

### Frontend (dev)

```bash
cd frontend
npm run tauri dev
```

### Frontend (production build)

```bash
cd frontend
npm run tauri build
```

---

## Pet Sprite Art (宠物动画贴图)

> 以下说明用中文，方便自制贴图时参考。

### 放置位置

将所有 PNG 图片放到以下目录（如果目录不存在请手动创建）：

```
frontend/
└── public/
    └── assets/
        └── sprites/
            ├── idle/
            │   ├── idle_000.png
            │   ├── idle_001.png
            │   ├── ...
            │   └── idle_007.png        ← 共 8 帧（000~007）
            ├── thinking/
            │   ├── thinking_000.png
            │   ├── ...
            │   └── thinking_005.png    ← 共 6 帧（000~005）
            ├── talking/
            ├── happy/
            ├── receive_file/
            ├── drag/
            ├── sleep/
            └── confused/
```

### 各状态规格

| 状态 | 帧数 | FPS | 循环 | 说明 |
|------|------|-----|------|------|
| `idle` | 8 | 8 | ✅ 循环 | 默认待机 |
| `thinking` | 6 | 6 | ✅ 循环 | 正在处理问题 |
| `talking` | 6 | 8 | ✅ 循环 | 正在回答 |
| `happy` | 6 | 10 | ❌ 播完回待机 | 收到文件成功 |
| `receive_file` | 8 | 10 | ❌ 播完回待机 | 拖入文件时 |
| `drag` | 4 | 8 | ✅ 循环 | 被拖动时 |
| `sleep` | 6 | 4 | ✅ 循环 | 30分钟无操作后 |
| `confused` | 6 | 6 | ❌ 播完回待机 | 操作失败时 |

### 图片命名规则

文件名格式：`{状态}_{三位数帧号}.png`，例如：

```
idle_000.png   ← 第 1 帧（从 000 开始）
idle_001.png
idle_007.png   ← 第 8 帧（最后一帧）
```

### 图片尺寸

- 推荐：**120 × 120 px**（与窗口尺寸匹配）
- 格式：PNG，支持透明背景（RGBA）

### 如果没有图片会怎样？

不放图片也可以正常运行。程序会显示**纯色占位方块**，方块上标注当前状态名称和帧号，方便调试。只要放入图片，程序启动时会自动检测并切换到真实贴图模式。

---

## API Reference

### Chat

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/chat` | Main chat. Body: `{"query": "...", "stream": true}`. Streams SSE chunks `{"chunk": "..."}` |

### Memory

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/pin_file` | Force-remember a file. Body: `{"file_path": "C:/..."}` |
| `POST` | `/pin_text` | Force-remember text. Body: `{"text": "...", "label": "..."}` |
| `GET` | `/memory/pinned` | List all pinned memories |
| `DELETE` | `/memory/{id}` | Remove a pinned memory by ID |

### Files

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/files/recent` | Recent files seen by the watcher. Query: `?limit=20` |

### Events

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/events/today` | Today's event summary — total, by type, top apps |
| `GET` | `/events/range` | Events over a date range. Query: `?start=YYYY-MM-DD&end=YYYY-MM-DD` |

**Example `/events/today` response:**
```json
{
  "date": "2026-03-20",
  "total_events": 47,
  "by_type": {"app_switch": 30, "file": 12, "ocr": 5},
  "top_apps": ["chrome.exe", "Code.exe", "explorer.exe"],
  "events": [...]
}
```

### Status & Settings

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/status` | Health check — Ollama, LanceDB, SQLite, collector states, buffer stats |
| `POST` | `/settings` | Update `.env` fields live. `restart_required=true` if LLM_MODE changed |

**Example `/status` response:**
```json
{
  "mode": "local",
  "llm": {"ok": true, "llm_model": "qwen3:8b", "llm_model_ready": true, ...},
  "lancedb": {"ok": true, "path": "./data/lancedb"},
  "sqlite": {"ok": true, "path": "./data/desktop_pet.db"},
  "collectors": {
    "file_watcher": "running",
    "window_tracker": "running",
    "screenpipe": "running"
  },
  "queue": {
    "buffered": 3,
    "last_flush": "2026-03-20T14:30:00+00:00",
    "avg_flush_time_ms": 142
  },
  "game_mode": false,
  "events_total": 1247
}
```

---

## Configuration

All config is read from `.env` at startup via `config.py` (Pydantic `BaseSettings`). Never hardcode paths, model names, or ports.

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_MODE` | `local` | `local` (Ollama) or `api` (OpenAI-compatible) |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama server URL |
| `LLM_MODEL` | `qwen3:8b` | LLM model name |
| `EMBED_MODEL` | `bge-m3` | Embedding model (fixed — changing requires full index rebuild) |
| `LANCEDB_PATH` | `./data/lancedb` | Vector DB directory |
| `SQLITE_PATH` | `./data/desktop_pet.db` | SQLite database path |
| `WATCH_DIRS` | _(empty)_ | Comma-separated directories to monitor |
| `SCREENPIPE_URL` | `http://localhost:3030` | screenpipe REST API base URL |
| `EMBED_BATCH_INTERVAL` | `300` | Seconds between EventBuffer flushes |
| `EMBED_BATCH_SIZE` | `50` | Events that trigger an early flush |
| `TOP_K` | `5` | Chunks returned per RAG query |
| `PINNED_WEIGHT` | `1.5` | Score multiplier for pinned memories |
| `BACKEND_PORT` | `8765` | FastAPI listen port |
| `LLM_TIMEOUT` | `30` | LLM request timeout in seconds (read timeout; connect timeout is fixed at 10s) |

---

## Data Collection

### FileWatcher

Monitors all directories in `WATCH_DIRS` recursively using `watchdog`.

- **Supported formats:** `.txt`, `.md`, `.py`, `.js`, `.ts`, `.json`, `.yaml`, `.csv`, `.ini`, `.toml`, `.bat`, `.ps1`, `.pdf`, `.docx`, `.xlsx`, `.pptx`, `.html`
- **Ignored:** `.tmp`, `.lock`, `.log`, `.db`, `.pyc`, files > 50 MB, `__pycache__`, `.git`, `node_modules`
- **Debounce:** Same file is not re-parsed within 30 seconds (prevents duplicate events from rapid saves)
- **Events:** `created`, `modified` → extract text → chunk (512 chars, 50 overlap) → buffer. `deleted` / `moved` → single descriptive event

### WindowTracker

Polls `win32gui.GetForegroundWindow()` every 5 seconds.

- Logs an `app_switch` event when the focused app or window title changes
- Logs an "Extended session" summary if you stay in the same app for 2+ minutes
- Skips empty titles, task switcher, desktop

### ScreenPipeCollector

Polls `{SCREENPIPE_URL}/search?content_type=ocr&limit=10` every 30 seconds.

- Tracks the last-seen timestamp to skip already-processed items
- Skips content shorter than 20 characters
- Skips junk (strings of only digits/spaces/punctuation)
- Deduplicates by token overlap: if a new item shares >90% tokens with any content seen in the last 60 seconds, it is dropped

### Time Keyword Auto-Detection

When you ask a question, `_parse_time_range()` scans for time keywords and pre-filters the vector search:

| Keyword | Time Range |
|---------|-----------|
| `today` / `今天` | Midnight → now |
| `yesterday` / `昨天` | Yesterday midnight → today midnight |
| `this week` / `本周` / `这周` | Monday → now |
| `last week` / `上周` / `上个星期` | Last Monday → this Monday |
| `last 3 days` / `past 3 days` / `最近3天` | 72 hours ago → now |
| `this month` / `这个月` | 1st of month → now |
| `this morning` / `上午` | 00:00 → 12:00 today |
| `this afternoon` / `下午` | 12:00 → 18:00 today |
| `tonight` / `this evening` / `今晚` | 18:00 → now |

---

## Privacy

`collectors/privacy_filter.py` is applied by **all** collectors before any content reaches the EventBuffer.

**Blocked content:**
- Passwords: matches `password=...`, `passwd=...` patterns
- Credit card numbers: `XXXX XXXX XXXX XXXX` / `XXXX-XXXX-XXXX-XXXX`
- Social Security Numbers: `XXX-XX-XXXX`
- Any app whose name contains: `keepass`, `1password`, `bitwarden`, `lastpass`, `credential`, `vault`
- Any window title containing: `private browsing`, `incognito`, `inprivate`

Blocked content is silently dropped — never reaches the EventBuffer, LanceDB, or SQLite.

---

## Project Structure

```
Clio/
├── backend/
│   ├── main.py                    # FastAPI entry point, lifespan
│   ├── state.py                   # Module-level collector references
│   ├── config.py                  # Pydantic settings from .env
│   ├── api/
│   │   ├── chat.py                # POST /chat (SSE streaming)
│   │   ├── events.py              # GET /events/today, /events/range
│   │   ├── files.py               # GET /files/recent
│   │   ├── memory.py              # pin_file, pin_text, delete
│   │   └── status.py              # GET /status, POST /settings
│   ├── collectors/
│   │   ├── event_buffer.py        # In-memory queue + batch flush + queue_stats
│   │   ├── file_watcher.py        # watchdog-based file monitoring
│   │   ├── game_detector.py       # Fullscreen game detection (CPU fallback)
│   │   ├── window_tracker.py      # win32gui active-window polling
│   │   ├── screen_pipe.py         # screenpipe OCR polling
│   │   └── privacy_filter.py      # Content privacy gating
│   ├── processors/
│   │   ├── file_parser.py         # markitdown + plain text extraction
│   │   └── chunker.py             # Overlapping text chunker
│   ├── models/
│   │   ├── embedding.py           # BGE-M3 via Ollama
│   │   └── llm.py                 # Qwen3 local / OpenAI-compat API + game-aware CPU
│   ├── rag/
│   │   ├── retriever.py           # Dual-track retrieval + time parsing
│   │   └── answer.py              # Prompt assembly + streaming LLM call
│   ├── storage/
│   │   ├── init_db.py             # Schema initialization (run once)
│   │   ├── lance_store.py         # LanceDB read/write
│   │   └── sqlite_store.py        # SQLite read/write
│   └── tests/                     # 127+ tests (pytest)
├── frontend/
│   ├── public/
│   │   └── assets/sprites/        # PNG sprite frames (see Sprite Art section)
│   └── src/
│       ├── App.jsx                # Root — PetStateProvider, DropZone, loading screen
│       ├── constants.js           # API_BASE (driven by VITE_BACKEND_URL env var)
│       ├── sprites.js             # SPRITE_CONFIG + STATE_PRIORITY
│       ├── context/
│       │   └── PetStateContext.jsx  # Priority-gated state machine + sleep timer
│       ├── components/
│       │   ├── Pet.jsx            # Sprite animation engine + Tauri drag
│       │   ├── ChatBubble.jsx     # SSE chat + pet state + streaming cursor
│       │   ├── DropZone.jsx       # Full-window drag-drop → POST /pin_file
│       │   ├── MemoryPanel.jsx    # Right-click panel (pinned/today/stats)
│       │   └── Settings.jsx       # Settings panel
│       └── hooks/
│           └── useBackendReady.js # Startup polling hook
│   └── src-tauri/
│       ├── src/main.rs            # System tray + hide-on-close
│       ├── Cargo.toml
│       ├── build.rs
│       ├── icons/tray.png         # 32×32 tray icon
│       └── tauri.conf.json
├── scripts/
│   └── build.py                   # PyInstaller + Tauri build pipeline
├── data/                          # Gitignored — LanceDB + SQLite live here
└── .env                           # Gitignored — copy from .env.example
```

---

## Development

### Run Tests

```bash
cd backend
python -m pytest -v
```

127 tests covering: config, embedding, LLM, LanceDB, SQLite, chunker, retriever, answer, all API endpoints, EventBuffer, FileWatcher, WindowTracker, ScreenPipeCollector, privacy filter, file parser.

### Critical Constraints

1. **All config from `.env`** — never hardcode paths, model names, or ports
2. **Schema is frozen** — LanceDB and SQLite schemas defined in `storage/init_db.py`; only add new fields, never rename or remove
3. **Embedding model is fixed** — changing it requires rebuilding the entire index
4. **No external network calls** — all inference through Ollama; no cloud APIs
5. **`data/` is gitignored** — contains LanceDB files and SQLite DB; never commit

### Collector Thread Safety

- `EventBuffer.add()` is **synchronous** and thread-safe — safe to call from any thread
- Collectors run in background threads (not asyncio tasks) — `win32gui` and `requests` are blocking
- Async calls from collector threads use `asyncio.run_coroutine_threadsafe(coro, loop)`

---

## Build & Package

Build a distributable Windows `.exe` installer (requires the backend venv to be set up first):

```bash
python scripts/build.py
```

The script runs four steps:
1. Installs `pyinstaller` into the backend venv
2. Packages `backend/main.py` into a single `clio-backend.exe` via PyInstaller
3. Copies the binary to `frontend/src-tauri/binaries/clio-backend-x86_64-pc-windows-msvc.exe` (Tauri sidecar convention)
4. Runs `npm run tauri build` to produce an NSIS installer

Output: `frontend/src-tauri/target/release/bundle/nsis/DesktopPet_*.exe`

### System Tray

The built app minimizes to the system tray instead of exiting when you close the window:

- **Right-click tray icon** → Show Pet / Hide Pet / Open Memory Panel / Settings / Quit
- Window close button → hides to tray (use "Quit" from tray to fully exit)
- Tray icon: `frontend/src-tauri/icons/tray.png` (replace with your own 32×32 PNG)

### Pet States & Interactions

| Interaction | Pet State |
|-------------|-----------|
| Idle (no input for 30 min) | `sleep` |
| Typing a question | `thinking` |
| Receiving answer stream | `talking` |
| Dragging a file over window | `receive_file` |
| File pinned successfully | `happy` (returns to idle) |
| Drop failed / backend error | `confused` (returns to idle) |
| Dragging the window | `drag` |
| Right-click pet | Opens Memory Panel |
