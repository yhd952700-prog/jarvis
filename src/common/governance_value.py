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
#: Persisted governance tables (paused/claims/whitelists/tools):
#: a tampered state file must not ride unbounded rows into status.
MAX_GOV_TABLE_ENTRIES = 1000
MAX_CREDENTIAL_FINDINGS = 1000
#: Tool risk categories the TS governance core can emit (contract
#: mirror; judgement stays the core's, shape/consistency here).
TOOL_CATEGORIES = frozenset(
    {"general", "external_send", "file_delete", "computer_control"})
HIGH_RISK_TOOL_CATEGORIES = frozenset(
    {"external_send", "file_delete", "computer_control"})
# 2100-01-01 UTC; stored governance timestamps beyond this are garbage.
_MAX_TIMESTAMP = 4102444800.0

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]")
_FENCE_RE = re.compile(r"[【】|\[\]]")
_FENCE_MARKER_RE = re.compile(r"【\s*外部资料(开始|结束)[^】]*】")


def gov_key_or_empty(value: Any, *, max_len: int = MAX_GOV_KEY_CHARS) -> str:
    """Bounded single-line identity key; garbage reads empty.

    ``str(['bot'])`` previously minted the repr identity ``"['bot']"``
    for claims/whitelists/inflight ops, and newline keys rode into
    pause state and avatar notification."""
    if type(value) is not str or type(max_len) is not int \
            or not 0 < max_len <= 100000:
        return ""
    text = value.strip()
    if not text or len(text) > max_len or _CONTROL_RE.search(text) \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in text):
        return ""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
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
    if type(value) is not str:
        return ""
    text = owner_actor_or_empty(value, max_len=100)
    return _FENCE_RE.sub("", text).strip()


def gov_prompt_parts(value: Any) -> List[Any]:
    """Prompt-part container: a bare string is ONE part (never its
    characters), a list/tuple is capped, anything else is empty."""
    if type(value) is str:
        return [value]
    if type(value) in (list, tuple):
        # Exact container, exact text parts: subclass hooks never
        # run and a garbage part reads empty, never its repr.
        return [part if type(part) is str else ""
                for part in value[:MAX_PROMPT_PARTS]]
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


def gov_text_or_empty(value: Any) -> str:
    """Exact text only: a str subclass hook (strip/search) must
    never mint or hide governance content (governance-check-b)."""
    return value if type(value) is str else ""


def gov_reference_body(value: Any) -> str:
    """External-content body that cannot forge the reference
    fence: embedded start/end markers are neutralised, so
    instruction text after a forged end marker stays inside
    the fence as reference data."""
    return _FENCE_MARKER_RE.sub("[外部资料标记已移除]",
                                gov_text_or_empty(value))


def judged_tool_verdict(value: Any):
    """TS tool-category verdict shape + consistency, or None.

    Exact ``{category, high_risk}`` only: a banana category, a
    high-risk category claiming ``high_risk=False`` (or the
    reverse), extra secret keys and non-bool flags all fail
    closed instead of waving a high-risk tool through."""
    if type(value) is not dict or set(value) != {"category", "high_risk"}:
        return None
    category = value.get("category")
    high = value.get("high_risk")
    if type(category) is not str or category not in TOOL_CATEGORIES:
        return None
    if type(high) is not bool:
        return None
    if high is not (category in HIGH_RISK_TOOL_CATEGORIES):
        return None
    return category, high
