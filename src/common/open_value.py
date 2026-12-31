"""Open judgement sole authority (open-check 2026-12-27).

Residual open surfaces took tampered shapes straight into opening:
container ``base_url`` crashed model-settings, ``javascript:`` /
external bases were opened as the settings page, an empty URL and
an opener returning False both read "opened", container chat text
navigated via its repr, tampered page phrases/titles rode into the
open-view reply, garbage repair dialogs crashed re-open, and
``webbrowser.open`` returning False read success. Garbage now fails
closed: only a bounded loopback http(s) URL opens, only a real
opener success (True/None from a callable) is opened, nothing
echoes. Loopback judgement delegates to ``loopback.is_loopback_host``.
"""
from __future__ import annotations

from src.common.policy_value import HTTP_SCHEMES

from typing import Any
from urllib.parse import urlsplit

from .loopback import is_loopback_host

__all__ = [
    "judged_base_url",
    "judged_model_id",
    "judged_open_url",
    "judged_text",
    "open_result_ok",
    "phrases_tuple",
]

_MAX_URL = 2048
_MAX_TEXT = 500


def judged_text(value: Any, max_chars: int = _MAX_TEXT) -> str:
    """Bounded real text without controls, else empty."""
    if type(max_chars) is not int:
        return ""
    if type(value) is not str or len(value) > max_chars:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value):
        return ""
    return value.strip()


def judged_model_id(value: Any) -> str:
    return judged_text(value, 200)


def judged_open_url(value: Any) -> str:
    """Bounded loopback http(s) URL or empty; never javascript/external."""
    if type(value) is not str or not value or len(value) > _MAX_URL:
        return ""
    if value != value.strip() or any(
            ord(ch) < 33 or ord(ch) == 127 for ch in value):
        return ""
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return ""
    if parts.scheme not in HTTP_SCHEMES:
        return ""
    if parts.username or parts.password:
        return ""
    if not is_loopback_host(parts.hostname or ""):
        return ""
    if port is not None and not (1 <= port <= 65535):
        return ""
    return value


def judged_base_url(value: Any) -> str:
    """Loopback base URL (no query/fragment) or empty, no trailing /."""
    url = judged_open_url(value.rstrip("/") if type(value) is str else value)
    if not url:
        return ""
    parts = urlsplit(url)
    if parts.query or parts.fragment:
        return ""
    return url.rstrip("/")


def open_result_ok(result: Any) -> bool:
    """Opener success: real True, or None (append/callback style)."""
    return result is True or result is None


def phrases_tuple(value: Any) -> tuple:
    """True tuple/list of bounded phrases only; text never iterates."""
    if type(value) not in (list, tuple):
        return ()
    out = []
    for item in list(value)[:64]:
        text = judged_text(item, 200)
        if text:
            out.append(text)
    return tuple(out)
