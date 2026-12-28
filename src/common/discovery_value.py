"""Discovery shape judgement sole authority (discovery-check b).

Discovery-check c: exact types only -- an evil str/list subclass
strip()/lower()/__contains__ hook must never impersonate a
protocol/local provider or ride a secret into an error echo.
Model discovery reads caller config and upstream payloads at the
exact point where a wrong reading sends a credential to a
userinfo/query base URL, smuggles CRLF into an Authorization
header, rides a container ``id`` into the model catalog as a repr,
or lets a bare ``families`` string substring-match vision on.
This module only judges shapes, fail-closed; base URL / API key /
model id / timeout judgement delegates to ``provider_value``,
context length to ``catalog_value``, provider-id canonicalization
stays in ``provider_normalization``, and SSRF judgement stays in
``net_guard`` -- none redone here.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

MAX_MODELS = 1000
MAX_DISPLAY_NAME = 256
MAX_METHODS = 64
MAX_UPSTREAM_TEXT = 4096


def protocol_or_empty(value: Any) -> str:
    """Real single-line protocol label, lowercased; garbage reads
    empty (unsupported), never a repr in the error message."""
    if type(value) is not str:
        return ""
    text = value.strip().lower()
    if not text or len(text) > 64:
        return ""
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return ""
    return text


def display_name_or_none(value: Any) -> Optional[str]:
    """Upstream display name: real bounded single-line text only;
    containers/control read None (caller falls back to model id)."""
    if type(value) is not str:
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > MAX_DISPLAY_NAME:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return None
    return text


def string_set_or_empty(value: Any) -> set:
    """Method/family set: only a real list/tuple of strings counts.
    A bare string is NOT a set (``"clip" in "eclipse"`` must never
    turn vision on); garbage entries are dropped, capped."""
    if type(value) not in (list, tuple):
        return set()
    out = set()
    for item in value[:MAX_METHODS]:
        if type(item) is str and item:
            out.add(item)
    return out


def status_or_none(value: Any) -> Optional[int]:
    """HTTP status: real int in range only (True/"200" are not)."""
    if type(value) is not int or not 100 <= value <= 599:
        return None
    return value


def upstream_text_or_empty(value: Any) -> str:
    """Upstream error text: real string only, never container repr
    (which can carry a token field back into the UI)."""
    return value[:MAX_UPSTREAM_TEXT] if type(value) is str else ""
