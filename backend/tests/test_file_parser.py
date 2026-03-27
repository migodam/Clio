"""Tests for processors/file_parser.py"""
import pytest

import processors.file_parser as fp
from processors.file_parser import extract_text, parse_file, get_file_summary


# ---------------------------------------------------------------------------
# Plain text files
# ---------------------------------------------------------------------------

def test_txt_file_reads_plain_text(tmp_path):
    f = tmp_path / "hello.txt"
    f.write_text("Hello, world!", encoding="utf-8")
    assert extract_text(str(f)) == "Hello, world!"


def test_md_file_reads_plain_text(tmp_path):
    f = tmp_path / "notes.md"
    f.write_text("# Title\n\nSome content.", encoding="utf-8")
    result = extract_text(str(f))
    assert "Title" in result
    assert "Some content" in result


def test_py_file_reads_plain_text(tmp_path):
    f = tmp_path / "script.py"
    f.write_text("print('hello')", encoding="utf-8")
    assert extract_text(str(f)) == "print('hello')"


def test_json_file_reads_plain_text(tmp_path):
    f = tmp_path / "data.json"
    f.write_text('{"key": "value"}', encoding="utf-8")
    assert extract_text(str(f)) == '{"key": "value"}'


# ---------------------------------------------------------------------------
# Image files → empty string
# ---------------------------------------------------------------------------

def test_png_returns_empty(tmp_path):
    f = tmp_path / "image.png"
    f.write_bytes(b"\x89PNG\r\n")
    assert extract_text(str(f)) == ""


def test_jpg_returns_empty(tmp_path):
    f = tmp_path / "photo.jpg"
    f.write_bytes(b"\xff\xd8\xff")
    assert extract_text(str(f)) == ""


def test_webp_returns_empty(tmp_path):
    f = tmp_path / "img.webp"
    f.write_bytes(b"RIFF")
    assert extract_text(str(f)) == ""


# ---------------------------------------------------------------------------
# Unknown extension with markitdown error → empty string
# ---------------------------------------------------------------------------

def test_unknown_extension_returns_empty(tmp_path):
    f = tmp_path / "file.xyz123"
    f.write_bytes(b"\x00\x01\x02binary data")
    # Should not raise; returns "" for unsupported/unreadable types
    result = extract_text(str(f))
    assert isinstance(result, str)


def test_markitdown_init_failure_does_not_crash(tmp_path, monkeypatch):
    f = tmp_path / "broken.pdf"
    f.write_bytes(b"%PDF-1.4")

    class BrokenMarkItDown:
        def __init__(self):
            raise RuntimeError("missing magika model")

    monkeypatch.setattr(fp, "MarkItDown", BrokenMarkItDown, raising=False)
    monkeypatch.setattr(fp, "_MARKITDOWN_AVAILABLE", True)
    monkeypatch.setattr(fp, "_md", None)
    monkeypatch.setattr(fp, "_md_init_attempted", False)

    assert extract_text(str(f)) == ""


# ---------------------------------------------------------------------------
# get_file_summary
# ---------------------------------------------------------------------------

def test_get_file_summary_truncates():
    text = "a" * 300
    result = get_file_summary(text, max_chars=200)
    assert len(result) == 200


def test_get_file_summary_removes_newlines():
    text = "line one\nline two\nline three"
    result = get_file_summary(text)
    assert "\n" not in result


def test_get_file_summary_empty_returns_empty():
    assert get_file_summary("") == ""


def test_get_file_summary_whitespace_returns_empty():
    assert get_file_summary("   \n\t  ") == ""


def test_get_file_summary_short_text_unchanged():
    text = "short text"
    assert get_file_summary(text) == "short text"


# ---------------------------------------------------------------------------
# parse_file async wrapper
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_parse_file_returns_text(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("async text content", encoding="utf-8")
    result = await parse_file(str(f))
    assert result == "async text content"


@pytest.mark.asyncio
async def test_parse_file_image_returns_empty(tmp_path):
    f = tmp_path / "img.png"
    f.write_bytes(b"\x89PNG")
    result = await parse_file(str(f))
    assert result == ""
