# Clio Architecture

## Overview
Clio is a local desktop pet with dual-track RAG. It passively captures user activity
(files, windows, OCR) and answers questions about it. Everything runs offline.

## Data Flow
```
Collectors → EventBuffer (dedup + 5-min batch)
           → EmbeddingClient (BGE-M3 via Ollama)
           → LanceDB + SQLite

UI (Tauri) → POST /chat
           → retriever.py (time-filter + vector search + pinned rerank)
           → answer.py (prompt + Qwen3-8B streaming)
           → SSE back to UI
```

## Dual LLM Modes
Set `LLM_MODE` in `.env`:
- `local`: Ollama REST API directly (no SDK)
- `api`: openai SDK with custom `base_url`

Both expose identical `LLMClient` interface. Embedding always uses local Ollama.

## Storage Design
- **LanceDB** (`lance_events`, `lance_files`): vector data, fixed schema
- **SQLite** (`files`, `events`, `pinned_memory`): relational metadata

**Schema is frozen** — never rename/remove fields; only add new ones.
**Embedding model is fixed** — changing it requires full index rebuild.

## Pinned Memory
Files or text manually pinned by user. Stored with `pinned_priority=1.5` (vs 1.0 normal).
Retriever boosts pinned results by `PINNED_WEIGHT` during reranking.
