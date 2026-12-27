"""Multimodal response shape sole authority (multimodal-check).

vision/perception-check judged perception inputs and the gateway
multimodal HTTP surface; the residual surface is provider
content-parts responses (OpenAI-compatible / Anthropic / Gemini):
image, thinking and tool parts carrying a ``text`` field were
concatenated into the reply, container content was ``str()``-ified
into a repr (credentials riding along), exploding SDK attributes
crashed extraction, and a non-string Gemini ``response.text``
passed the non-empty gate as a "reply".  Only real text parts
count; garbage reads empty, never a repr.
"""
from __future__ import annotations

from typing import Any, Optional

MAX_PARTS = 4096
_TEXT_TYPES = frozenset({"text", "output_text", "input_text"})


def _safe_get(obj: Any, key: str) -> Any:
    try:
        if isinstance(obj, dict):
            return obj.get(key)
        return getattr(obj, key, None)
    except Exception:  # noqa: BLE001 - exploding SDK attr reads absent
        return None


def _plain_str(value: Any) -> Optional[str]:
    if isinstance(value, str):
        return str.__str__(value)
    return None


def _part_text(part: Any) -> str:
    plain = _plain_str(part)
    if plain is not None:
        return plain
    if not isinstance(part, dict) and not hasattr(part, "__dict__") \
            and _safe_get(part, "text") is None \
            and _safe_get(part, "type") is None:
        return ""
    raw_type = _safe_get(part, "type")
    if raw_type is not None:
        kind = _plain_str(raw_type)
        if kind is None or kind.strip().lower() not in _TEXT_TYPES:
            return ""
    return _plain_str(_safe_get(part, "text")) or ""


def content_text(content: Any) -> str:
    """str | None | part | list[part] -> reply text, text parts only."""
    plain = _plain_str(content)
    if plain is not None:
        return plain
    if isinstance(content, (list, tuple)):
        return "".join(_part_text(part)
                       for part in list(content)[:MAX_PARTS])
    if isinstance(content, dict):
        return _part_text(content)
    return ""


def message_text(message: Any) -> str:
    if message is None:
        return ""
    return content_text(_safe_get(message, "content"))


def payload_text(payload: Any) -> str:
    choices = _safe_get(payload, "choices")
    if not isinstance(choices, (list, tuple)) or not choices:
        return ""
    return message_text(_safe_get(choices[0], "message"))


def nonempty_text(value: Any) -> Optional[str]:
    """Only a real non-blank string is a reply; else None."""
    plain = _plain_str(value)
    if plain is None or not plain.strip():
        return None
    return plain
