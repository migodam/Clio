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
    with patch("api.status._check_ollama", new_callable=AsyncMock) as mock_ollama:
        mock_ollama.return_value = {"ok": False, "error": "connection refused"}
        resp = client.get("/status")
    assert resp.status_code == 200
    data = resp.json()
    assert "mode" in data
    assert "llm" in data
    assert "lancedb" in data
    assert "sqlite" in data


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
