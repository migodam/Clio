"""
Text chunking for embedding.

Splits long documents into overlapping chunks sized for BGE-M3.
"""


def chunk_text(
    text: str,
    chunk_size: int = 512,
    overlap: int = 50,
) -> list[str]:
    """
    Split text into overlapping chunks with word-boundary awareness.

    Splits text by character count with overlap. At chunk boundaries,
    backtracks to the last space character to avoid splitting mid-word.
    If no space is found within the chunk, uses the hard character boundary.

    Args:
        text: Input text to chunk.
        chunk_size: Max characters per chunk (default 512).
        overlap: Characters of overlap between consecutive chunks (default 50).

    Returns:
        List of text chunks. Always returns at least 1 item:
        - Empty string "" returns [""]
        - Non-empty text returns at least [text] (possibly as 1 element)
    """
    # Always return at least one element
    if not text:
        return [""]

    chunks = []
    start = 0

    # Guard against infinite loop if chunk_size <= overlap
    if chunk_size <= overlap:
        # Fall back to non-overlapping chunks
        while start < len(text):
            end = min(start + chunk_size, len(text))
            chunks.append(text[start:end])
            start = end
        return chunks

    while start < len(text):
        # Calculate candidate end position
        end = min(start + chunk_size, len(text))

        # If we're at the end of text, take everything
        if end == len(text):
            chunks.append(text[start:end])
            break

        # Try to backtrack to last space within the chunk
        last_space = text.rfind(" ", start, end)

        if last_space != -1 and last_space > start:
            # Found a space; break after it (include the space)
            # This ensures the space isn't lost between chunks
            end = last_space + 1
        # else: no space found, keep hard boundary at `end`

        chunks.append(text[start:end])

        # Move start forward: next chunk starts overlap chars before current end
        # This guarantees overlap between consecutive chunks
        next_start = end - overlap

        # Guard against infinite loop: ensure we always advance
        if next_start <= start:
            next_start = start + 1
        start = next_start

    return chunks
