"""
File content extraction using markitdown.

Converts PDF, docx, xlsx, and other formats to Markdown text
for chunking and embedding.
"""


async def parse_file(file_path: str) -> str:
    """
    Extract text content from a file using markitdown.

    Args:
        file_path: Absolute path to the file.

    Returns:
        Extracted text as a Markdown string.

    Raises:
        FileNotFoundError: If file_path does not exist.
        ValueError: If file type is not supported.

    TODO Phase 2:
        from markitdown import MarkItDown
        md = MarkItDown()
        result = md.convert(file_path)
        return result.text_content
    """
    raise NotImplementedError


def supported_extensions() -> list[str]:
    """Return list of file extensions this parser supports."""
    return [".pdf", ".docx", ".xlsx", ".pptx", ".txt", ".md", ".html"]
