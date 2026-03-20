"""
Privacy filter for collector events.

Applied by all collectors before calling event_buffer.add().
Blocks sensitive content from being stored.
"""
import re

_SENSITIVE_APPS = ["keepass", "1password", "bitwarden", "lastpass", "credential", "vault"]
_PRIVATE_TITLES = ["private browsing", "incognito", "inprivate"]

_PATTERNS = [
    re.compile(r'password[\s:=]+\S+', re.IGNORECASE),
    re.compile(r'passwd[\s:=]+\S+', re.IGNORECASE),
    re.compile(r'\b\d{4}[\s-]\d{4}[\s-]\d{4}[\s-]\d{4}\b'),  # credit card
    re.compile(r'\b\d{3}-\d{2}-\d{4}\b'),                      # SSN
]


def should_skip_content(content: str, app_name: str = "", window_title: str = "") -> bool:
    """Return True if content should NOT be stored (privacy-sensitive)."""
    app_lower = app_name.lower()
    if any(s in app_lower for s in _SENSITIVE_APPS):
        return True
    title_lower = window_title.lower()
    if any(t in title_lower for t in _PRIVATE_TITLES):
        return True
    for pattern in _PATTERNS:
        if pattern.search(content):
            return True
    return False
