"""Governance shape judgement sole authority (governance-check
2026-12-26, docs/GOVERNANCE-CHECK-20261226.md).

Owner-flag judgement stays in ``owner_value``; this module judges the
remaining governance shapes that each surface previously str()-ified
on its own: identity keys (bot/task/item/tool/op), stored timestamps,
external-content source labels, prompt-part containers and threat
scope levels. Garbage reads empty/None -- never a repr identity,
never a fence-forging label, never an infinite timestamp riding
into status JSON.
"""
from __future__ import annotations

import math
import re
from typing import Any, List, Optional

from .owner_value import owner_actor_or_empty

MAX_GOV_KEY_CHARS = 256
MAX_PROMPT_PARTS = 1000
# 2100-01-01 UTC; stored governance timestamps beyond this are garbage.
_MAX_TIMESTAMP = 4102444800.0

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
_FENCE_RE = re.compile(r"[【】|\[\]]")


def gov_key_or_empty(value: Any, *, max_len: int = MAX_GOV_KEY_CHARS) -> str:
    """Bounded single-line identity key; garbage reads empty.

    ``str(['bot'])`` previously minted the repr identity ``"['bot']"``
    for claims/whitelists/inflight ops, and newline keys rode into
    pause state and avatar notification."""
    if type(value) is not str or type(max_len) is not int \
            or max_len <= 0:
        return ""
    text = value.strip()
    if not text or len(text) > max_len or _CONTROL_RE.search(text) \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return ""
    return text


def gov_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds or None; inf/nan/text/bool read None so
    status JSON never carries non-JSON numbers."""
    if type(value) not in (int, float):
        return None
    stamp = float(value)
    if not math.isfinite(stamp) or stamp < 0 or stamp > _MAX_TIMESTAMP:
        return None
    return stamp


def gov_source_label(value: Any) -> str:
    """External-content source label that cannot forge the reference
    fence: single line, fence brackets stripped, bounded."""
    text = owner_actor_or_empty(value, max_len=100)
    return _FENCE_RE.sub("", text).strip()


def gov_prompt_parts(value: Any) -> List[Any]:
    """Prompt-part container: a bare string is ONE part (never its
    characters), a list/tuple is capped, anything else is empty."""
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple):
        return list(value[:MAX_PROMPT_PARTS])
    return []


def scope_level_or_none(value: Any) -> Optional[int]:
    """MemoryScope tier L0-L7, case/space tolerant; garbage None.
    ``"l7"`` previously missed the privilege-escalation check."""
    if type(value) is not str:
        return None
    text = value.strip().upper()
    if len(text) == 2 and text[0] == "L" and text[1] in "01234567":
        return int(text[1])
    return None
