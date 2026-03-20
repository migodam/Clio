"""
Answer generation — assembles context and calls LLM.
"""
from typing import AsyncGenerator, Union

import httpx

from models.llm import llm_client

_SYSTEM_PROMPT = (
    "You are a desktop pet assistant. You have access to the user's personal activity history and files.\n"
    "Answer naturally and concisely, like a helpful companion who knows the user well.\n"
    "If the retrieved context contains the answer, use it directly.\n"
    "If context is empty or irrelevant, say so honestly — do not hallucinate.\n"
    "Always respond in the same language the user used."
)


async def answer(
    query: str,
    retrieved_chunks: list[dict],
    stream: bool = True,
) -> Union[str, AsyncGenerator[str, None]]:
    """
    Generate an answer given a query and retrieved context chunks.

    Args:
        query: The user's original natural language question.
        retrieved_chunks: Output from retriever.retrieve(). Each dict has:
            content (str), source (str), score (float), metadata (dict).
        stream: If True, return AsyncGenerator yielding text deltas.
                If False, return the complete answer string.

    Returns:
        str if stream=False, AsyncGenerator[str, None] if stream=True.
    """
    if retrieved_chunks:
        context_lines = "\n".join(
            f"{n}. [{chunk['source']}] {chunk['content'][:200]}"
            for n, chunk in enumerate(retrieved_chunks, start=1)
        )
    else:
        context_lines = "No relevant records found."

    user_message = f"Context:\n{context_lines}\n\nQuestion: {query}"

    messages = [
        {"role": "system", "content": _SYSTEM_PROMPT},
        {"role": "user", "content": user_message},
    ]

    try:
        return await llm_client.chat(messages, stream=stream)
    except httpx.TimeoutException:
        if stream:
            async def _timeout_gen():
                yield "That took too long, try a shorter question"
            return _timeout_gen()
        return "That took too long, try a shorter question"
    except Exception:
        if stream:
            async def _err_gen():
                yield "I can't reach my brain right now"
            return _err_gen()
        return "I can't reach my brain right now"
