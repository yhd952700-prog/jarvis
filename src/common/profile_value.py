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

import re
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
    # Exact copy first: an evil str subclass strip() hook must
    # never run (identity-check-d).
    trimmed = str.__str__(value).strip()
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


#: Avatar shapes (gateway selector vocabulary, 13 shapes; "" = unset).
#: Sole authority here; the gateway imports this set instead of
#: keeping a second copy (profile-check 2026-12-26).
AVATAR_SHAPES = frozenset({
    "blob", "cloud", "square", "sparkle", "clover", "heart",
    "flower", "teardrop", "tablet", "wedge", "house", "star", "hex",
})

#: Registry profile fields beside the text profile, gateway caps.
REGISTRY_CAPS = {
    "shape": 32,
    "model_id": 128,
    "group_id": 64,
    "department": 100,
    "fallback_model_id": 128,
    "provider_id": 128,
    "company_id": 128,
    "space_id": 128,
    "parent_agent_id": 128,
}

REGISTRY_LABELS = {
    "shape": "头像形状",
    "model_id": "模型",
    "group_id": "分组",
    "department": "部门",
    "fallback_model_id": "备用模型",
    "provider_id": "模型供应商",
    "company_id": "公司",
    "space_id": "空间",
    "parent_agent_id": "上级",
}

#: Owner-authored multiline system prompt, gateway cap.
SYSTEM_PROMPT_CAP = 8000


def registry_or_none(field: str, value: Any) -> Optional[str]:
    """Judged registry field; shape must be a known shape or unset."""
    judged = judge_single_line(value, REGISTRY_CAPS[field])
    if judged is None:
        return None
    if field == "shape" and judged and judged not in AVATAR_SHAPES:
        return None
    return judged


def registry_or_empty(field: str, value: Any) -> str:
    """Sync/migrate/read face: valid trimmed, bad row reads ""."""
    judged = registry_or_none(field, value)
    return judged if judged is not None else ""


def system_prompt_or_none(value: Any) -> Optional[str]:
    """Multiline owner prompt: string, capped, no NUL/control
    (newline/tab allowed), no lone surrogate or bidi format."""
    if value is None:
        return ""
    if not isinstance(value, str):
        return None
    trimmed = str.__str__(value).strip()
    if len(trimmed) > SYSTEM_PROMPT_CAP:
        return None
    for char in trimmed:
        code = ord(char)
        if code < 0x20 and char not in "\n\t":
            return None
        if code == 0x7F or 0xD800 <= code <= 0xDFFF:
            return None
        if char in _FORMAT_REJECT:
            return None
    return trimmed


def system_prompt_or_empty(value: Any) -> str:
    judged = system_prompt_or_none(value)
    return judged if judged is not None else ""


def profile_flag_or_none(value: Any) -> Optional[bool]:
    """pinned/hidden: real bool or int 0/1 only; "false" is invalid,
    never bool()-read as True.  None reads False (unset)."""
    if value is None:
        return False
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value in (0, 1):
        return bool(value)
    return None


def profile_flag(value: Any) -> bool:
    """Sync/migrate/read face: only canonical True/1 is on."""
    judged = profile_flag_or_none(value)
    return bool(judged)


def order_index_or_none(value: Any) -> Optional[int]:
    """True int order (bool is not an order); None reads 0."""
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if not -1_000_000 <= value <= 1_000_000:
        return None
    return value


def order_index_or_zero(value: Any) -> int:
    judged = order_index_or_none(value)
    return judged if judged is not None else 0


_AVATAR_URL_RE = re.compile(r"^/v1/workbench/bots/[^/\s]+/avatar$")


def avatar_url_or_empty(value: Any, bot_id: Any = None) -> str:
    """Custom avatar URL: only the server-written stable interface
    path for this Bot (avatar-check 2026-12-26).

    ``avatar_url`` is written only by the upload face as
    ``/v1/workbench/bots/{bot_id}/avatar``; create/patch never accept
    it.  Legacy/migrated/restored rows could still carry an external
    or ``javascript:``/``data:`` URL (or a non-string str()-ified
    repr) straight to the frontend <img>.  Anything that is not
    exactly this Bot's stable path reads "" (no custom avatar).
    """
    if not isinstance(value, str) or not value:
        return ""
    if isinstance(bot_id, str) and bot_id:
        return value if value == f"/v1/workbench/bots/{bot_id}/avatar" else ""
    return value if _AVATAR_URL_RE.match(value) else ""
