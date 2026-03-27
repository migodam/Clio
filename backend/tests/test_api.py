# backend/tests/test_api.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient


@pytest.fixture
def client(isolate_settings):
    """TestClient with mocked DB and Ollama."""
    with patch("storage.init_db.init_db"), \
         patch("collectors.event_buffer.event_buffer.start"):
        from main import app
        return TestClient(app)


def test_status_local_mode(client):
    """GET /status returns real structure (Ollama may be down in CI)."""
    with patch("api.status._check_ollama", new_callable=AsyncMock) as mock_ollama, \
         patch("api.status._check_screenpipe", new_callable=AsyncMock) as mock_screenpipe:
        mock_ollama.return_value = {
            "ok": False,
            "error": "connection refused",
            "llm_model": "qwen3:8b",
            "llm_model_ready": False,
            "embed_model": "bge-m3",
            "embed_model_ready": False,
            "available_models": [],
        }
        mock_screenpipe.return_value = False
        resp = client.get("/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "mode" in data
    assert "llm" in data
    assert "lancedb" in data
    assert "sqlite" in data
    assert "capabilities" in data
    assert "backend_port" in data
    assert "persistence" in data


def test_memory_pinned_returns_list(client):
    """GET /memory/pinned returns items list."""
    with patch("api.memory.get_pinned_all", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = []
        resp = client.get("/memory/pinned")
    assert resp.status_code == 200
    assert "items" in resp.json()


def test_files_recent_returns_list(client):
    """GET /files/recent returns files list."""
    with patch("api.files.sqlite_store.get_recent_files", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = []
        resp = client.get("/files/recent")
    assert resp.status_code == 200
    assert "files" in resp.json()


def test_pin_file_stub(client, tmp_path):
    """POST /pin_file returns id and display_name."""
    f = tmp_path / "test.txt"
    f.write_text("hello world test content")

    with patch("api.memory.embedding_client.embed", new_callable=AsyncMock) as mock_embed, \
         patch("api.memory.insert_file_chunk", new_callable=AsyncMock) as mock_insert, \
         patch("api.memory.upsert_file", new_callable=AsyncMock) as mock_upsert, \
         patch("api.memory.add_pinned", new_callable=AsyncMock) as mock_add:
        mock_embed.return_value = [[0.1] * 1024]
        mock_insert.return_value = "chunk-id"
        mock_upsert.return_value = "file-id"
        mock_add.return_value = "pinned-id"
        with open(str(f), "rb") as fh:
            resp = client.post("/pin_file", files={"file": ("test.txt", fh, "text/plain")})

    assert resp.status_code == 200
    data = resp.json()
    assert "id" in data


def test_pin_file_json_path(client, tmp_path):
    f = tmp_path / "path-input.txt"
    f.write_text("hello from json path")

    with patch("api.memory.embedding_client.embed", new_callable=AsyncMock) as mock_embed, \
         patch("api.memory.insert_file_chunk", new_callable=AsyncMock) as mock_insert, \
         patch("api.memory.upsert_file", new_callable=AsyncMock) as mock_upsert, \
         patch("api.memory.add_pinned", new_callable=AsyncMock) as mock_add:
        mock_embed.return_value = [[0.1] * 1024]
        mock_insert.return_value = "chunk-id"
        mock_upsert.return_value = "file-id"
        mock_add.return_value = "pinned-id"
        resp = client.post("/pin_file", json={"file_path": str(f)})

    assert resp.status_code == 200
    assert resp.json()["display_name"] == "path-input.txt"


def test_pin_text_stub(client):
    """POST /pin_text returns id."""
    with patch("api.memory.embedding_client.embed", new_callable=AsyncMock) as mock_embed, \
         patch("api.memory.insert_file_chunk", new_callable=AsyncMock) as mock_insert, \
         patch("api.memory.add_pinned", new_callable=AsyncMock) as mock_add:
        mock_embed.return_value = [[0.1] * 1024]
        mock_insert.return_value = "chunk-id"
        mock_add.return_value = "pinned-id"
        resp = client.post("/pin_text", json={"content": "remember this", "label": "note"})

    assert resp.status_code == 200
    assert "id" in resp.json()


def test_delete_memory_stub(client):
    """DELETE /memory/{id} returns success."""
    with patch("api.memory.get_pinned_all", new_callable=AsyncMock) as mock_get, \
         patch("api.memory.remove_pinned", new_callable=AsyncMock) as mock_remove:
        mock_get.return_value = []
        mock_remove.return_value = True
        resp = client.delete("/memory/some-id")

    assert resp.status_code == 200
    assert resp.json()["success"] is True


def test_chat_no_stream(client):
    """POST /chat with stream=false calls LLM and returns answer string."""
    async def fake_answer(query, chunks, stream):
        return "Hello from Clio!"

    with patch("api.chat.answer", side_effect=fake_answer):
        resp = client.post("/chat", json={"query": "Hi", "stream": False})

    assert resp.status_code == 200
    data = resp.json()
    assert data["answer"] == "Hello from Clio!"
    assert "sources" in data


def test_chat_stream_includes_done_and_sources(client):
    async def fake_answer(query, chunks, stream):
        async def _gen():
            yield "Hi"
        return _gen()

    with patch("api.chat.answer", side_effect=fake_answer), \
         patch("api.chat.retrieve", new_callable=AsyncMock) as mock_retrieve:
        mock_retrieve.return_value = [{"content": "ctx", "source": "file"}]
        resp = client.post("/chat", json={"query": "Hi", "stream": True})

    assert resp.status_code == 200
    body = resp.text
    assert '"chunk": "Hi"' in body
    assert '"done": true' in body
    assert '"sources": [{' in body


def test_events_today_route_registered_once(client):
    matching = [
        route
        for route in client.app.routes
        if getattr(route, "path", None) == "/events/today"
    ]
    assert len(matching) == 1


def test_status_capabilities_api_mode(client):
    with patch("api.status._check_ollama", new_callable=AsyncMock) as mock_ollama, \
         patch("api.status._check_screenpipe", new_callable=AsyncMock) as mock_screenpipe:
        mock_ollama.return_value = {
            "ok": True,
            "llm_model": "gpt-4o-mini",
            "llm_model_ready": False,
            "embed_model": "bge-m3",
            "embed_model_ready": True,
            "available_models": ["bge-m3"],
        }
        mock_screenpipe.return_value = False
        with patch("api.status.settings.LLM_MODE", "api"), \
             patch("api.status.settings.API_BASE_URL", "https://example.com/v1"), \
             patch("api.status.settings.API_KEY", "sk-test"), \
             patch("api.status.settings.LLM_MODEL", "gpt-4o-mini"):
            resp = client.get("/status")

    assert resp.status_code == 200
    data = resp.json()
    assert data["mode"] == "api"
    assert data["capabilities"]["api_config_valid"] is True
    assert data["capabilities"]["selected_llm_ready"] is True
    assert data["capabilities"]["embed_model_ready"] is True
    assert data["persistence"]["embeddings_store"] == "lancedb"


def test_ollama_pull_success(client):
    mock_response = MagicMock()
    mock_response.raise_for_status.return_value = None
    mock_client = AsyncMock()
    mock_client.__aenter__.return_value = mock_client
    mock_client.post.return_value = mock_response

    with patch("api.status.httpx.AsyncClient", return_value=mock_client):
        resp = client.post("/ollama/pull", json={"model": "llama3.2"})

    assert resp.status_code == 200
    assert resp.json() == {"success": True, "model": "llama3.2"}


def test_settings_persist_to_env_file(client, tmp_path, monkeypatch):
    monkeypatch.setenv("CLIO_RUNTIME_DIR", str(tmp_path))
    with patch("api.status.settings.ENV_PATH", str(tmp_path / ".env")), \
         patch("api.status.settings.RUNTIME_DIR", str(tmp_path)):
        resp = client.post(
            "/settings",
            json={"LLM_MODE": "api", "API_BASE_URL": "https://example.com/v1", "API_KEY": "sk-test", "LLM_MODEL": "gpt-4o-mini"},
        )

    assert resp.status_code == 200
    data = resp.json()
    assert data["restart_required"] is True

    env_text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "LLM_MODE=api" in env_text
    assert "API_BASE_URL=https://example.com/v1" in env_text
    assert "API_KEY=sk-test" in env_text
    assert "LLM_MODEL=gpt-4o-mini" in env_text
