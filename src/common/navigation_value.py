"""Navigation shape judgement sole authority (navigation-check).

Desktop browser navigation accepted any scheme (``javascript:`` /
``file:`` read verified success on a fake backend), credential URLs,
controls and unbounded text; a legit trailing-slash redirect failed
verification and paused the controller; garbage page state echoed
container secrets into errors/audit/pause reasons; knowledge
breadcrumbs repeated cycles, crashed on garbage rows and rode
container names. Garbage now fails closed, nothing echoes, exact
types only (subclass hooks never run).
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

from typing import Any, Dict, List, Optional
from urllib.parse import urlsplit

__all__ = [
    "breadcrumb_names",
    "exact_text_or_empty",
    "navigate_url_or_none",
    "navigation_state_or_none",
    "page_state_text",
]

_MAX_URL = 8192
_MAX_TITLE = 512
_MAX_NAME = 200
_MAX_ID = 200
_MAX_DEPTH = 20


def _exact_text(value: Any, max_chars: int) -> Optional[str]:
    if type(value) is not str or len(value) > max_chars:
        return None
    if "\x00" in value or any(0xD800 <= ord(c) <= 0xDFFF
                              for c in value):
        return None
    return str.__str__(value)


def exact_text_or_empty(value: Any, max_chars: int = _MAX_URL) -> str:
    """Exact bounded text or empty; containers never repr-ride."""
    if type(max_chars) is not int:
        return ""
    return _exact_text(value, max_chars) or ""


def navigate_url_or_none(value: Any) -> Optional[str]:
    """Bounded http(s) URL with host, no credentials, or None."""
    text = _exact_text(value, _MAX_URL)
    if text is None:
        return None
    text = text.strip()
    if not text or any(ord(c) <= 32 or ord(c) == 127 for c in text):
        return None
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in HTTP_SCHEMES or not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    if port is not None and not (1 <= port <= 65535):
        return None
    return text


def _url_key(url: str) -> tuple:
    parts = urlsplit(url)
    port = parts.port
    if (parts.scheme == "http" and port == 80) or (
            parts.scheme == "https" and port == 443):
        port = None
    path = parts.path or "/"
    return (parts.scheme.lower(), (parts.hostname or "").lower(),
            port, path, parts.query)


def navigation_state_or_none(state: Any,
                             requested: str) -> Optional[Dict[str, str]]:
    """Judged {url,title} matching the request, else None."""
    if type(state) is not dict:
        return None
    url = navigate_url_or_none(dict.get(state, "url"))
    if url is None or _url_key(url) != _url_key(requested):
        return None
    title = _exact_text(dict.get(state, "title"), _MAX_TITLE)
    if title is None or any(ord(c) < 32 or ord(c) == 127
                            for c in title):
        title = ""
    return {"url": url, "title": title}


def page_state_text(state: Any) -> Optional[str]:
    """Captcha/login scan haystack; None for garbage state shape."""
    if type(state) is not dict:
        return None
    parts = []
    for key in ("url", "title", "text"):
        text = _exact_text(dict.get(state, key), 100_000)
        if text:
            parts.append(text)
    return " ".join(parts).lower()


def breadcrumb_names(categories: Any,
                     category_id: Any) -> List[str]:
    """Category breadcrumb names root-first; garbage reads empty."""
    if type(categories) is not dict:
        return []
    current_id = _exact_text(category_id, _MAX_ID)
    if not current_id:
        return []
    names: List[str] = []
    seen = set()
    while current_id and current_id not in seen \
            and len(names) < _MAX_DEPTH:
        seen.add(current_id)
        row = dict.get(categories, current_id)
        if row is None:
            break
        if type(row) is not dict:
            return []
        name = _exact_text(dict.get(row, "name"), _MAX_NAME)
        if not name or any(ord(c) < 32 or ord(c) == 127
                           for c in name):
            return []
        names.append(name.strip())
        current_id = _exact_text(dict.get(row, "parent_id"),
                                 _MAX_ID) or ""
    return list(reversed(names))
