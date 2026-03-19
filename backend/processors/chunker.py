"""
Text chunking for embedding.

Splits long documents into overlapping chunks sized for BGE-M3.
"""


def chunk_text(
    text: str,
    chunk_size: int = 512,
    overlap: int = 64,
) -> list[str]:
    """
    Split text into overlapping chunks for embedding.

    Args:
        text: Input text to chunk.
        chunk_size: Max characters per chunk (not tokens — rough approximation).
        overlap: Characters of overlap between consecutive chunks.

    Returns:
        List of text chunks. Empty list if text is empty.

    TODO Phase 2:
        Implement sliding window over sentences rather than raw character splits.
        Current stub splits on characters only.
    """
    if not text:
        return []

    chunks = []
    start = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunks.append(text[start:end])
        start += chunk_size - overlap

    return chunks
