"""Browser shape judgement sole authority (browser-check).

Session/approval/submit decisions stay with
``src.ai.tools.browser_tools``; this module only judges shapes at
its boundaries. Before this, garbage meta crashed sensitive
classification (and a list ``type`` read not-sensitive), container
URLs/selectors/values crashed raw or echoed repr into errors,
bool tab/element indexes acted as index 1, a container fill value
was held as a list secret and crashed redaction after filling,
host dispatch ``str()``-ified identity (space ``0`` silently
dropped Space isolation, agent ``123`` became session ``"123"``),
approval consume received repr ``def_id``, and secret-hold
redaction missed dict keys, sets and bytes. Identity judgement
delegates to ``session_value``; bounded text to ``action_value``.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Optional

from .action_value import text_or_none
from .session_value import session_id_or_none

MAX_URL_CHARS = 8192
MAX_SELECTOR_CHARS = 4096
MAX_VALUE_CHARS = 100_000
MAX_LABEL_CHARS = 512
MAX_PATH_CHARS = 4096


def _has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def browser_text_or_none(value: Any,
                         max_chars: int = MAX_VALUE_CHARS) -> Optional[str]:
    """Bounded real text or None; surrogates/NUL never ride."""
    text = text_or_none(value, max_chars)
    if text is None or _has_surrogate(text):
        return None
    return text


def label_or_none(value: Any,
                  max_chars: int = MAX_LABEL_CHARS) -> Optional[str]:
    """Single-line bounded label (selector/state/action/approval)."""
    text = browser_text_or_none(value, max_chars)
    if text is None:
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def selector_or_none(value: Any) -> Optional[str]:
    """Selector text; empty reads None (absent), garbage None too.

    Callers distinguish absent (``""``/None input) from garbage by
    checking the raw input first when both are refused anyway.
    """
    text = browser_text_or_none(value, MAX_SELECTOR_CHARS)
    if text is None or not text.strip():
        return None
    return text


def url_or_none(value: Any) -> Optional[str]:
    text = browser_text_or_none(value, MAX_URL_CHARS)
    if text is None:
        return None
    text = text.strip()
    if not text or any(ord(ch) <= 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def index_or_none(value: Any) -> Optional[int]:
    """True non-negative int index; bool/float/str never act."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 100_000 else None


def wrapper_index_or_none(value: Any) -> Optional[int]:
    """Tool-face index: -1/None means absent, garbage reads -2.

    Returning -2 (impossible index) lets callers refuse garbage
    instead of silently treating it as absent.
    """
    if value is None or (type(value) is int and value == -1):
        return None
    index = index_or_none(value)
    return index if index is not None else -2


def timeout_ms_or_none(value: Any, default: int = 5000) -> Optional[int]:
    """Finite numeric timeout clamped 100..30000, or None garbage."""
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return max(100, min(int(value), 30_000))


def path_or_none(value: Any) -> Optional[Path]:
    """Real filesystem path (str/PathLike-of-str) or None."""
    if isinstance(value, (str, os.PathLike)):
        try:
            raw = os.fspath(value)
        except (TypeError, ValueError):
            return None
        text = browser_text_or_none(raw, MAX_PATH_CHARS)
        if text is None or not text.strip():
            return None
        return Path(text)
    return None


def identity_or_none(value: Any) -> Optional[str]:
    """Space/agent/bot identity; delegates to session_value."""
    return session_id_or_none(value)


def record_text_or_empty(value: Any,
                         max_chars: int = MAX_LABEL_CHARS) -> str:
    """Stored-record text field: garbage reads empty, never repr."""
    text = label_or_none(value, max_chars)
    return text.strip() if text else ""


def meta_text_or_none(value: Any) -> Optional[str]:
    """Field-metadata text; garbage reads None (fail-closed)."""
    if value is None:
        return ""
    return browser_text_or_none(value, MAX_LABEL_CHARS)
