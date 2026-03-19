# Known Pitfalls & Lessons

## Schema constraints
- **Never rename or remove LanceDB/SQLite fields** — existing data will break.
  Only add new optional fields.
- **Never change EMBED_MODEL mid-project** — all existing vectors become incompatible.
  If you must switch, delete `data/lancedb/` and rebuild the full index.

## Config
- All values must come from `settings` (imported from `config.py`).
  Never hardcode ports, paths, or model names anywhere else.
- `.env` is gitignored. Always update `.env.example` when adding new settings.

## LLM Client
- Ollama streaming returns JSON lines — each line is `{"message": {"content": "..."}, "done": false}`.
  The final line has `"done": true`. Skip that line when yielding chunks.
- The openai SDK streaming returns `chunk.choices[0].delta.content` which can be `None` — always guard.

## EventBuffer
- `add()` is synchronous but called from async contexts — do NOT await it.
- The dedup cache grows unboundedly if not pruned. Prune entries older than 2× the window.

## FastAPI + Tauri CORS
- Tauri dev server origin is `http://localhost:1420` (default Tauri port).
- Tauri production origin is `tauri://localhost` on Windows.
- Both must be in CORSMiddleware allow_origins.

## Windows-specific
- `pywin32` is Windows-only. Guard any import with `sys.platform == "win32"`.
- Path separators: use `pathlib.Path` everywhere, never string concatenation.
