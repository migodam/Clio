# backend/tests/test_llm.py
import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
import os


@pytest.fixture
def local_settings(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "local")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://localhost:11434")
    monkeypatch.setenv("LLM_MODEL", "qwen3:8b")


@pytest.fixture
def api_settings(monkeypatch):
    monkeypatch.setenv("LLM_MODE", "api")
    monkeypatch.setenv("API_KEY", "sk-test")
    monkeypatch.setenv("API_BASE_URL", "https://api.openai.com/v1")
    monkeypatch.setenv("LLM_MODEL", "gpt-4o-mini")


@pytest.mark.asyncio
async def test_local_chat_not_streaming(local_settings):
    """Local mode non-streaming returns a string."""
    from models.llm import LLMClient
    from config import Settings
    s = Settings()
    client = LLMClient(s)

    mock_response = MagicMock()
    mock_response.json.return_value = {"message": {"content": "Hello!"}, "done": True}
    mock_response.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_response)
        result = await client.chat([{"role": "user", "content": "Hi"}], stream=False)

    assert result == "Hello!"
    assert isinstance(result, str)


@pytest.mark.asyncio
async def test_local_chat_streaming(local_settings):
    """Local mode streaming yields text chunks."""
    from models.llm import LLMClient
    from config import Settings
    s = Settings()
    client = LLMClient(s)

    lines = [
        json.dumps({"message": {"content": "He"}, "done": False}),
        json.dumps({"message": {"content": "llo"}, "done": False}),
        json.dumps({"message": {"content": ""}, "done": True}),
    ]

    async def fake_aiter_lines():
        for line in lines:
            yield line

    mock_stream_response = MagicMock()
    mock_stream_response.aiter_lines = fake_aiter_lines

    mock_stream_cm = MagicMock()
    mock_stream_cm.__aenter__ = AsyncMock(return_value=mock_stream_response)
    mock_stream_cm.__aexit__ = AsyncMock(return_value=False)

    mock_inner_client = MagicMock()
    mock_inner_client.stream = MagicMock(return_value=mock_stream_cm)

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__ = AsyncMock(return_value=mock_inner_client)
        mock_http.return_value.__aexit__ = AsyncMock(return_value=False)

        gen = await client.chat([{"role": "user", "content": "Hi"}], stream=True)
        chunks = [c async for c in gen]

    assert chunks == ["He", "llo"]


@pytest.mark.asyncio
async def test_local_is_ready_true(local_settings):
    """is_ready returns True when model is listed."""
    from models.llm import LLMClient
    from config import Settings
    s = Settings()
    client = LLMClient(s)

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"models": [{"name": "qwen3:8b"}]}
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_resp)
        result = await client.is_ready()

    assert result is True


@pytest.mark.asyncio
async def test_api_is_ready_with_key(api_settings):
    """API mode is_ready is True when key and base_url set."""
    from models.llm import LLMClient
    from config import Settings
    s = Settings()
    client = LLMClient(s)
    result = await client.is_ready()
    assert result is True


@pytest.mark.asyncio
async def test_api_is_ready_without_key(monkeypatch):
    """API mode is_ready is False when key missing."""
    monkeypatch.setenv("LLM_MODE", "api")
    monkeypatch.setenv("API_KEY", "")
    monkeypatch.setenv("API_BASE_URL", "")
    from models.llm import LLMClient
    from config import Settings
    s = Settings()
    client = LLMClient(s)
    result = await client.is_ready()
    assert result is False
