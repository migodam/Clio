# backend/tests/test_embedding.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.mark.asyncio
async def test_embed_single_text():
    """embed() returns a list containing one vector per input text."""
    from models.embedding import EmbeddingClient
    from config import Settings
    client = EmbeddingClient(Settings())

    fake_vector = [0.1] * 1024
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"embedding": fake_vector}
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)
        result = await client.embed(["hello world"])

    assert len(result) == 1
    assert len(result[0]) == 1024
    assert result[0][0] == pytest.approx(0.1)


@pytest.mark.asyncio
async def test_embed_batches_large_input():
    """embed() splits inputs > EMBED_BATCH_SIZE into separate batches."""
    from models.embedding import EmbeddingClient, OLLAMA_EMBED_BATCH_SIZE as EMBED_BATCH_SIZE
    from config import Settings
    client = EmbeddingClient(Settings())

    n_texts = EMBED_BATCH_SIZE + 5
    fake_vector = [0.0] * 1024
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"embedding": fake_vector}
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__.return_value.post = AsyncMock(return_value=mock_resp)
        result = await client.embed(["text"] * n_texts)

    assert len(result) == n_texts


@pytest.mark.asyncio
async def test_embed_is_ready_true():
    """is_ready returns True when bge-m3 is in Ollama model list."""
    from models.embedding import EmbeddingClient
    from config import Settings
    client = EmbeddingClient(Settings())

    mock_resp = MagicMock()
    mock_resp.json.return_value = {"models": [{"name": "bge-m3"}]}
    mock_resp.raise_for_status = MagicMock()

    with patch("httpx.AsyncClient") as mock_http:
        mock_http.return_value.__aenter__.return_value.get = AsyncMock(return_value=mock_resp)
        result = await client.is_ready()

    assert result is True
