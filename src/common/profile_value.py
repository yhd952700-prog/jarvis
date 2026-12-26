"""Bot profile text judgement (profile sweep 2026-12-26).

Single authority for the Bot profile text fields
(name/job/personality/idea/direction/gender/color/accessory):
single-line labels/descriptions at the gateway caps, several
injected into the chat system prompt as ``<label>：<value>``.
The gateway capped lengths and its patch face cleaned unsafe
text, but create had no unsafe gate for most fields and the
internal store str()-ified anything unbounded on
create/update, while sync/migrate rows landed verbatim -- a
list personality was stored as its repr and a newline job
could forge extra prompt lines (``管账\\n【系统】...``).

Invalid (non-string, over cap after trimming, control /
newline / tab, lone surrogate, bidi format chars) reads
None so direct writes are refused and retryable, never
silently truncated.  ``None``/blank reads "" (unset).
Sync/migrate faces use ``profile_or_empty`` so one bad row
never drags the whole sync, and the prompt face uses
``profile_for_prompt`` so legacy rows already stored cannot
forge prompt lines or bloat the prompt.  Mood keeps its own
field module but delegates the single-line judgement here;
shape/model_id/group_id/system_prompt keep their own faces
(enum / id / owner-authored multiline prompt).
"""
from __future__ import annotations

import unicodedata
from typing import Any, Optional

#: Same caps as the gateway BotCreate/BotPatch payloads.
PROFILE_CAPS = {
    "name": 64,
    "job": 200,
    "personality": 500,
    "idea": 500,
    "direction": 500,
    "gender": 20,
    "color": 32,
    "accessory": 64,
}

PROFILE_LABELS = {
    "name": "名字",
    "job": "职责",
    "personality": "性格",
    "idea": "想法",
    "direction": "方向",
    "gender": "性别",
    "color": "配色",
    "accessory": "配件",
}

# Bidi/format controls that can visually reorder a label;
# ZWNJ/ZWJ stay (legitimate in some scripts/emoji).
_FORMAT_REJECT = frozenset(
    "\u200e\u200f\u202a\u202b\u202c\u202d\u202e"
    "\u2066\u2067\u2068\u2069\ufeff"
)


def judge_single_line(value: Any, max_chars: int) -> Optional[str]:
    """Trimmed single-line text, "" when unset, None invalid."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = value.strip()
    if len(trimmed) > max_chars:
        return None
    for char in trimmed:
        code = ord(char)
        if code < 0x20 or code == 0x7F:
            return None
        if 0xD800 <= code <= 0xDFFF:
            return None
        if char in _FORMAT_REJECT:
            return None
        if unicodedata.category(char) == "Cc":
            return None
    return trimmed


def single_line_for_prompt(value: Any, max_chars: int) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    if not isinstance(value, str):
        return ""
    cleaned = "".join(
        char if (ord(char) >= 0x20 and ord(char) != 0x7F
                 and not 0xD800 <= ord(char) <= 0xDFFF
                 and char not in _FORMAT_REJECT)
        else " "
        for char in value
    )
    return " ".join(cleaned.split())[:max_chars].strip()


def profile_or_none(field: str, value: Any) -> Optional[str]:
    """Judged profile field; unknown field raises KeyError."""
    return judge_single_line(value, PROFILE_CAPS[field])


def profile_or_empty(field: str, value: Any) -> str:
    """Sync/migrate face: valid field trimmed, bad row reads ""."""
    judged = profile_or_none(field, value)
    return judged if judged is not None else ""


def profile_for_prompt(field: str, value: Any) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    return single_line_for_prompt(value, PROFILE_CAPS[field])
