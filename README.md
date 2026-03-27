# Clio

Clio is a Windows desktop pet with local-first memory and retrieval. It watches activity on your machine, stores relevant events locally, and lets you query that history from a Tauri desktop UI.

Clio is now positioned as:
- local-first
- API optional
- GUI-first for onboarding and daily use
- Windows-focused

Chinese usage notes are available in [USAGE_CN.md](USAGE_CN.md).

## Product modes

### Local mode
- LLM runs through Ollama
- embeddings remain local
- user can choose any installed Ollama model
- the UI can also trigger `ollama pull` for a model name

### API mode
- LLM runs through any OpenAI-compatible API
- user provides `API_BASE_URL`, `API_KEY`, and `LLM_MODEL`
- embeddings remain local by default

## Architecture

### Retrieval
- Track A: timeline events in `lance_events`
- Track B: file chunks in `lance_files`
- pinned memories are boosted during reranking

### Collectors
- `FileWatcher`: monitors configured directories
- `WindowTracker`: records active app and window switches
- `ScreenPipeCollector`: optional OCR source through ScreenPipe
- `EventBuffer`: deduplicates and flushes batches to LanceDB + SQLite

### App structure
- `backend/`: FastAPI backend, collectors, RAG, storage
- `frontend/`: React + Tauri control panel and pet UI
- `setup.bat`: developer bootstrap
- `build.bat`: Windows packaging flow

## User workflow

The packaged app should be the normal path for end users:
1. Install the NSIS package
2. Launch Clio
3. Complete the onboarding flow in the GUI
4. Choose Local or API mode
5. Optionally add watch folders
6. Use the control panel and pet window without manual CLI steps

ScreenPipe is optional. If it is unavailable, Clio still works with file and window activity.

Installed builds store runtime state in the user's writable app data directory, not inside the installation folder. That includes:
- `.env`
- SQLite database
- LanceDB data

## Developer setup

Use `setup.bat` from the repo root. It will:
- create a root `venv`
- install backend requirements
- install frontend dependencies
- create `.env` from `.env.example` if missing
- initialize the local database

Manual equivalent:

```bash
python -m venv venv
venv\Scripts\activate
pip install -r backend\requirements.txt
cd frontend
npm install
cd ..
copy .env.example .env
cd backend
..\venv\Scripts\python storage\init_db.py
```

### Development run

```bash
start.bat
```

This launches the Tauri app in development mode. The Tauri layer starts the backend process automatically.
`start.bat` also loads the Visual Studio build environment when needed for Tauri.

## Packaging

Use the Windows packaging script from the repo root:

```bash
build.bat
```

Or:

```bash
python scripts/build.py
```

Build flow:
1. Build the backend sidecar with PyInstaller
2. Copy it into `frontend/src-tauri/binaries/`
3. Run `npm run tauri build`
4. Produce an NSIS installer

`build.bat` loads the Visual Studio C++ environment automatically before invoking the build.

## Configuration

Main settings live in `.env`.

Important keys:

```env
LLM_MODE=local
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen3:8b
EMBED_MODEL=bge-m3
LLM_TIMEOUT=30
API_BASE_URL=https://api.openai.com/v1
API_KEY=sk-...
LANCEDB_PATH=./data/lancedb
SQLITE_PATH=./data/desktop_pet.db
WATCH_DIRS=C:/Users/{username}/Desktop,C:/Users/{username}/Documents
SCREENPIPE_URL=http://localhost:3030
EMBED_BATCH_INTERVAL=300
EMBED_BATCH_SIZE=50
TOP_K=5
PINNED_WEIGHT=1.5
BACKEND_PORT=8765
```

Notes:
- `LLM_MODEL` is the active model key for both Local and API modes
- embeddings remain local by default
- changing the embedding model after indexing requires rebuilding the vector store

## API summary

### Chat
- `POST /chat`

### Memory
- `POST /pin_file`
  - accepts multipart upload
  - also accepts JSON `{ "file_path": "C:/..." }`
- `POST /pin_text`
- `GET /memory/pinned`
- `DELETE /memory/{id}`

### Activity and files
- `GET /events/today`
- `GET /events/range`
- `GET /files/recent`

### Health and configuration
- `GET /status`
- `GET /settings`
- `POST /settings`
- `GET /ollama/models`
- `POST /ollama/pull`

## Status model

`GET /status` reports:
- backend mode
- storage health
- collector states
- queue stats
- total events
- capabilities

Capabilities include:
- `ollama_available`
- `selected_llm_ready`
- `embed_model_ready`
- `api_config_valid`
- `screenpipe_available`
- `watch_dirs_configured`

Collector states use:
- `running`
- `disabled`
- `unavailable`
- `stopped`

## Constraints

- Windows is the target platform
- `data/` is local-only and should not be committed
- embeddings are fixed to a local model unless that strategy is explicitly redesigned
- ScreenPipe is optional, not a boot blocker
- packaged builds should rely on the sidecar backend, not a manually started Python server

## Verification

Current baseline checks:

```bash
cd backend
..\venv\Scripts\python -m pytest tests -q

cd ..\frontend
npm run build
```

If you are changing packaging or Tauri runtime behavior, also validate the production build path.
