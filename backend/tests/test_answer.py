"""
Tests for rag/answer.py — context injection and LLM call delegation.
"""
import pytest
import httpx
from types import AsyncGeneratorType
from unittest.mock import patch

from rag.answer import answer


# ── helpers ──────────────────────────────────────────────────────────────────

def _make_chunk(source: str, content: str) -> dict:
    return {"source": source, "content": content, "score": 1.0, "metadata": {}}


# ── tests ─────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_answer_nonstream_with_chunks():
    """User message must contain numbered chunk sources and content."""
    chunks = [
        _make_chunk("ocr", "Worked on Python code in VS Code."),
        _make_chunk("file", "README contents: This project is a desktop pet."),
    ]

    captured = {}

    async def fake_chat(messages, stream=True):
        captured["messages"] = messages
        return "test response"

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("What was I working on?", chunks, stream=False)

    assert result == "test response"

    user_msg = next(m["content"] for m in captured["messages"] if m["role"] == "user")
    assert "1. [ocr]" in user_msg
    assert "Worked on Python code in VS Code." in user_msg
    assert "2. [file]" in user_msg
    assert "README contents: This project is a desktop pet." in user_msg
    assert "Question: What was I working on?" in user_msg


@pytest.mark.asyncio
async def test_answer_nonstream_empty_chunks():
    """User message must indicate no relevant records when chunks list is empty."""
    captured = {}

    async def fake_chat(messages, stream=True):
        captured["messages"] = messages
        return "no context response"

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("Any question?", [], stream=False)

    assert result == "no context response"

    user_msg = next(m["content"] for m in captured["messages"] if m["role"] == "user")
    assert "No relevant records found." in user_msg


@pytest.mark.asyncio
async def test_answer_stream_returns_generator():
    """stream=True must return an AsyncGenerator."""

    async def fake_stream_chat(messages, stream=True):
        async def gen():
            yield "hello"
        return gen()

    with patch("rag.answer.llm_client.chat", side_effect=fake_stream_chat):
        result = await answer("What did I do today?", [], stream=True)

    assert isinstance(result, AsyncGeneratorType)


@pytest.mark.asyncio
async def test_answer_content_truncation():
    """Chunk content longer than 200 chars must be truncated to 200 chars in the prompt."""
    long_content = "x" * 300
    chunks = [_make_chunk("ocr", long_content)]

    captured = {}

    async def fake_chat(messages, stream=True):
        captured["messages"] = messages
        return "truncated response"

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        await answer("Does it truncate?", chunks, stream=False)

    user_msg = next(m["content"] for m in captured["messages"] if m["role"] == "user")
    # The full 300-char string must NOT appear; at most 200 x's should be present
    assert "x" * 201 not in user_msg
    assert "x" * 200 in user_msg


@pytest.mark.asyncio
async def test_answer_nonstream_timeout_returns_fallback():
    """stream=False, LLM raises httpx.TimeoutException → fallback string returned."""
    async def fake_chat(messages, stream=True):
        raise httpx.TimeoutException("timed out")

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("What did I do?", [], stream=False)

    assert result == "That took too long, try a shorter question"


@pytest.mark.asyncio
async def test_answer_nonstream_generic_exception_returns_fallback():
    """stream=False, LLM raises a generic Exception → fallback string returned."""
    async def fake_chat(messages, stream=True):
        raise RuntimeError("connection refused")

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("What did I do?", [], stream=False)

    assert result == "I can't reach my brain right now"


@pytest.mark.asyncio
async def test_answer_stream_timeout_yields_fallback():
    """stream=True, LLM raises httpx.TimeoutException → generator yields fallback."""
    async def fake_chat(messages, stream=True):
        raise httpx.TimeoutException("timed out")

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("What did I do?", [], stream=True)

    assert isinstance(result, AsyncGeneratorType)
    chunks = [chunk async for chunk in result]
    assert chunks == ["That took too long, try a shorter question"]


@pytest.mark.asyncio
async def test_answer_stream_generic_exception_yields_fallback():
    """stream=True, LLM raises a generic Exception → generator yields fallback."""
    async def fake_chat(messages, stream=True):
        raise RuntimeError("connection refused")

    with patch("rag.answer.llm_client.chat", side_effect=fake_chat):
        result = await answer("What did I do?", [], stream=True)

    assert isinstance(result, AsyncGeneratorType)
    chunks = [chunk async for chunk in result]
    assert chunks == ["I can't reach my brain right now"]
