"""
Answer generation — assembles context and calls LLM.
"""
from typing import AsyncGenerator, Union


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

    TODO Phase 1 — replace stub implementation below:
        1. Build context string: join chunk['content'] with separators
        2. Format prompt with pet persona, context, and user query
        3. return await llm_client.chat(messages, stream=stream)
    """
    from models.llm import llm_client

    # Stub: no context injection yet, sends query directly to LLM
    messages = [
        {
            "role": "system",
            "content": (
                "You are Clio, a helpful desktop pet assistant with memory of the "
                "user's activities. Answer questions naturally and concisely."
            ),
        },
        {"role": "user", "content": query},
    ]
    return await llm_client.chat(messages, stream=stream)
