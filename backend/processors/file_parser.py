"""
File content extraction using markitdown.

Converts PDF, docx, xlsx, and other formats to plain text
for chunking and embedding.
"""
from pathlib import Path

try:
    from markitdown import MarkItDown
    _md = MarkItDown()
    _MARKITDOWN_AVAILABLE = True
except ImportError:
    _md = None
    _MARKITDOWN_AVAILABLE = False

_MARKITDOWN_EXTS = {".pdf", ".docx", ".xlsx", ".pptx", ".html", ".htm"}
_PLAIN_EXTS = {
    ".txt", ".md", ".py", ".js", ".ts", ".jsx", ".tsx",
    ".json", ".yaml", ".yml", ".csv", ".ini", ".toml", ".bat", ".ps1",
}
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".webp"}


def extract_text(file_path: str) -> str:
    """Extract text from file. Returns "" for images or unsupported types."""
    path = Path(file_path)
    ext = path.suffix.lower()

    if ext in _IMAGE_EXTS:
        return ""

    if ext in _PLAIN_EXTS:
        return path.read_text(encoding="utf-8", errors="ignore").strip()

    if _MARKITDOWN_AVAILABLE:
        try:
            result = _md.convert(str(path))
            return (result.text_content or "").strip()
        except Exception:
            return ""

    return ""


async def parse_file(file_path: str) -> str:
    """Async wrapper for extract_text (called by api/memory.py)."""
    return extract_text(file_path)


def get_file_summary(text: str, max_chars: int = 200) -> str:
    """First max_chars of text as single-line preview."""
    if not text or not text.strip():
        return ""
    return text[:max_chars].replace("\n", " ").strip()


def supported_extensions() -> list[str]:
    """Return list of file extensions this parser supports."""
    return sorted(_PLAIN_EXTS | _MARKITDOWN_EXTS)
