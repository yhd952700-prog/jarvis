"""Preview residual shape judgement sole authority (preview-check).

``web_value`` already judges the static preview server itself; this
module judges the preview faces around it: the local preview tool
wrappers (``tools_local``), the transmission preview notice
(``e11_capabilities``) and the model discovery preview echo
(``model_hub_api``). Before this, container root/entry/idle/handle
values were ``str()``-ified and their repr (sensitive fields riding)
echoed in tool errors, an explicit empty/garbage preview handle
silently widened to stop-ALL, control characters in a transmission
host rode into the notice, a tampered payload repr-rode provider /
host, and the discovery preview echoed the caller's base_url verbatim
(userinfo password and ``?api_key=`` query included) while a tampered
body or non-dict discovery result crashed raw. Text/idle/id judgement
delegates to ``web_value``; this module only adds host, count, flag
and safe-echo shapes.
"""
from __future__ import annotations

import math
import re
import urllib.parse
from typing import Any, Optional

from .web_value import (
    idle_seconds_or_none,
    preview_id_or_none,
    web_text_or_none,
)

MAX_LABEL_CHARS = 200
MAX_HOST_CHARS = 500
MAX_URL_CHARS = 2048
MAX_MESSAGE_CHARS = 10_000_000

_HOST_RE = re.compile(
    r"^(?=.{1,253}$)[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)*$"
)


def label_or_empty(value: Any, max_chars: int = MAX_LABEL_CHARS) -> str:
    """Bounded single-line label or ""; containers never repr-ride."""
    text = web_text_or_none(value, max_chars)
    if text is None:
        return ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return ""
    return text.strip()


def host_or_none(value: Any) -> Optional[str]:
    """Judged hostname from a bare host or URL, else None.

    Control/space/surrogate text, containers and non-host shapes read
    None (unregistered), never a repr or a notice-riding string.
    Userinfo/query in a URL are dropped, only the hostname survives.
    """
    text = web_text_or_none(value, MAX_HOST_CHARS)
    if text is None:
        return None
    raw = text.strip().lower()
    if not raw or any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw):
        return None
    if "://" in raw:
        try:
            host = urllib.parse.urlparse(raw).hostname or ""
        except ValueError:
            return None
    else:
        host = raw.split("/")[0].split(":")[0].split("@")[-1]
    host = host.strip().rstrip(".")
    if not host or not _HOST_RE.match(host):
        return None
    return host


def message_chars_or_zero(value: Any) -> int:
    """Bounded non-negative char count; garbage reads 0."""
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    if value <= 0:
        return 0
    return min(value, MAX_MESSAGE_CHARS)


def flag_is_true(value: Any) -> bool:
    """Only a real True counts; "false"/1/None never widen a notice."""
    return value is True


def idle_input_or_none(value: Any) -> Optional[float]:
    """Tool idle input: finite number or numeric text, capped.

    Bool/container/NaN/inf/huge read None (garbage); the caller
    distinguishes unset (absent/None/"") before calling.
    """
    if isinstance(value, str):
        text = web_text_or_none(value, 64)
        if text is None or not text.strip():
            return None
        try:
            value = float(text.strip())
        except ValueError:
            return None
    judged = idle_seconds_or_none(value)
    if judged is None or not math.isfinite(judged):
        return None
    return judged


def handle_or_none(value: Any) -> Optional[str]:
    """Judged preview handle id or None (delegates to web_value)."""
    judged = preview_id_or_none(value)
    return judged.strip() if judged else None


def entry_or_none(value: Any) -> Optional[str]:
    """Judged preview entry path text or None."""
    text = web_text_or_none(value, 4096)
    if text is None or not text.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text.strip()


def safe_base_url_echo(value: Any) -> Optional[str]:
    """Credential-free base_url echo or None.

    Only http/https URLs with a judged host survive; userinfo, query
    and fragment (where passwords and api keys ride) are stripped,
    the clean path is kept so a normal base_url echoes verbatim.
    """
    text = web_text_or_none(value, MAX_URL_CHARS)
    if text is None:
        return None
    raw = text.strip()
    if not raw or any(ord(ch) <= 32 or ord(ch) == 127 for ch in raw):
        return None
    try:
        parts = urllib.parse.urlparse(raw)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    host = host_or_none(raw)
    if host is None:
        return None
    netloc = host
    if port is not None:
        if not 1 <= port <= 65535:
            return None
        netloc = f"{host}:{port}"
    path = parts.path or ""
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in path):
        return None
    return urllib.parse.urlunparse((parts.scheme, netloc, path, "", "", ""))
