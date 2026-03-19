# API Reference

Base URL: `http://localhost:8765`

## POST /chat
Request: `{ "query": "string", "stream": true }`
Response (stream=true): SSE stream of `data: {"chunk": "..."}` then `data: [DONE]`
Response (stream=false): `{ "answer": "string", "sources": [] }`

## GET /status
Response: real health check
```json
{
  "mode": "local",
  "llm": { "ok": true, "llm_model_ready": true, "embed_model_ready": true },
  "lancedb": { "ok": true, "path": "./data/lancedb" },
  "sqlite": { "ok": false, "path": "./data/desktop_pet.db" }
}
```

## POST /pin_file
Request: `{ "file_path": "C:/path/to/file.pdf" }`
Response (stub): `{ "id": "mock", "display_name": "mock" }`

## POST /pin_text
Request: `{ "text": "string", "label": "string" }`
Response (stub): `{ "id": "mock" }`

## GET /memory/pinned
Response (stub): `{ "items": [] }`

## DELETE /memory/{id}
Response (stub): `{ "success": true }`

## GET /files/recent?limit=20
Response (stub): `{ "files": [] }`

## GET /events/today
Response (stub): `{ "events": [] }`
