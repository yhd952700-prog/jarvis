"""Config shape judgement sole authority (config-check-c 20261227).

Write faces (advanced config) and read faces (stored config rows,
config manager) share these judgements so a container can never
``str()``-repr its way into a saved config, a bare string can never
substring-match a stored list, and a ``"false"`` string can never
read as an enabled sharing flag. Delegates to policy_value for
text/mapping/bool primitives; no second copy.
"""
from __future__ import annotations

from typing import Any, List, Optional

from .policy_value import mapping_or_empty, single_line_text, true_bool

__all__ = [
    "mapping_or_empty",
    "true_bool",
    "text_or_none",
    "text_or_empty",
    "entries_or_none",
    "stored_entries",
    "key_or_none",
]


def text_or_none(value: Any, cap: int = 500) -> Optional[str]:
    """Real single-line text within cap, else None (never repr)."""
    if not isinstance(value, str):
        return None
    text = single_line_text(value, cap)
    return text if len(value.strip()) <= cap else None


def text_or_empty(value: Any, cap: int = 500) -> str:
    text = text_or_none(value, cap)
    return text if text is not None else ""


def entries_or_none(value: Any, *, limit: int = 200,
                    cap: int = 128) -> Optional[List[str]]:
    """Write-face list: real list of real short strings, deduped."""
    if value is None:
        return []
    if not isinstance(value, list) or len(value) > limit:
        return None
    out: List[str] = []
    for item in value:
        text = text_or_none(item, cap)
        if not text:
            return None
        if text not in out:
            out.append(text)
    return out


def stored_entries(value: Any) -> List[str]:
    """Read-face list: stored list of real strings; a bare stored
    string is ONE entry (never substring-matched); garbage reads
    empty so it grants/disables nothing."""
    if isinstance(value, str):
        text = text_or_none(value, 128)
        return [text] if text else []
    if not isinstance(value, list):
        return []
    out: List[str] = []
    for item in value[:1000]:
        text = text_or_none(item, 128)
        if text and text not in out:
            out.append(text)
    return out


def key_or_none(value: Any) -> Optional[str]:
    """Config key: real bounded string, else None."""
    if not isinstance(value, str) or not value or len(value) > 256:
        return None
    return value
