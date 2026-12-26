"""Plugin shape judgement sole authority (plugin-check 20261226).

Plugin registries (kernel index, ``src.plugins`` registry/manager)
read stored/caller shapes at the exact point where a wrong reading
crashes startup, splits a bare capability string into single
characters, or lets a stored ``"false"`` auto-start a plugin. This
module only judges shapes, fail-closed: text is never str()-ified
from containers, a bare string is never a capability list, safety
flags are on only for the real ``True``, and bad stored rows are
skipped/cleaned instead of poisoning the whole registry. Whether a
plugin may activate stays with the kernel/gateway gates.
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

MAX_LABEL = 128
MAX_ID = 200
MAX_TEXT = 2000
MAX_CAPABILITIES = 128

_SCOPES = {f"L{i}" for i in range(8)}


def _clean(value: Any, high: int) -> Optional[str]:
    if not isinstance(value, str):
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > high:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return None
    return text


def label_or_none(value: Any, high: int = MAX_LABEL) -> Optional[str]:
    """Single-line bounded label (name/version/kernel type)."""
    return _clean(value, high)


def plugin_id_or_none(value: Any) -> Optional[str]:
    """Plugin id: bounded, no whitespace/control, no path traversal."""
    text = _clean(value, MAX_ID)
    if text is None or any(ch.isspace() for ch in text):
        return None
    if text.startswith((".", "/", "\\")) or ".." in text \
            or "/" in text or "\\" in text:
        return None
    return text


def module_path_or_none(value: Any) -> Optional[str]:
    """Dotted import path; garbage never reaches importlib."""
    text = _clean(value, MAX_ID)
    if text is None or text.startswith(".") or ".." in text:
        return None
    parts = text.split(".")
    if any(not part or not all(
            ch.isalnum() or ch in "_-" for ch in part) for part in parts):
        return None
    return text


def scope_or_none(value: Any) -> Optional[str]:
    """L0-L7 scope, case/whitespace-normalised; garbage reads None."""
    if not isinstance(value, str):
        return None
    scope = value.strip().upper()
    return scope if scope in _SCOPES else None


def capabilities_or_none(value: Any) -> Optional[list]:
    """Write surface: a real list/tuple/set of labels, deduped.

    A bare string is rejected whole -- ``"readwrite"`` must never
    become single-character capabilities.
    """
    if not isinstance(value, (list, tuple, set, frozenset)):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: list = []
    for item in value:
        label = label_or_none(item, 64)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def capabilities_or_empty(value: Any) -> list:
    """Read surface: valid entries only; bare string reads empty."""
    if not isinstance(value, (list, tuple, set, frozenset)):
        return []
    out: list = []
    for item in list(value)[:MAX_CAPABILITIES]:
        label = label_or_none(item, 64)
        if label is not None and label not in out:
            out.append(label)
    return out


def dict_or_none(value: Any) -> Optional[dict]:
    """None means unset ({}); a non-dict container is garbage."""
    if value is None:
        return {}
    return dict(value) if isinstance(value, dict) else None


def dict_or_empty(value: Any) -> dict:
    return dict(value) if isinstance(value, dict) else {}


def text_or_empty(value: Any, high: int = MAX_TEXT) -> str:
    """Stored text: strings only, bounded; containers read empty."""
    if not isinstance(value, str):
        return ""
    return unicodedata.normalize("NFC", value)[:high]


def true_flag(value: Any) -> bool:
    """Auto-start/internet/singleton on only for the real True."""
    return value is True
