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
from types import MappingProxyType
from typing import Any, Optional

from .session_value import secret_shaped_text

#: Same caps as the gateway BotCreate/BotPatch payloads.
_PROFILE_CAPS = {
    "name": 64,
    "job": 200,
    "personality": 500,
    "idea": 500,
    "direction": 500,
    "gender": 20,
    "color": 32,
    "accessory": 64,
}
#: Exported read-only: tampering the table must not widen
#: judgement (profile-check-c); internals use the private copy.
PROFILE_CAPS = MappingProxyType(_PROFILE_CAPS)

_PROFILE_LABELS = {
    "name": "名字",
    "job": "职责",
    "personality": "性格",
    "idea": "想法",
    "direction": "方向",
    "gender": "性别",
    "color": "配色",
    "accessory": "配件",
}
PROFILE_LABELS = MappingProxyType(_PROFILE_LABELS)

# Format controls that can visually reorder or invisibly split
# a label; ZWNJ/ZWJ stay (legitimate in some scripts/emoji).
# Category Cf covers bidi/ZWSP/soft-hyphen/ALM/tag/word-joiner;
# CGJ and Zl/Zp ride beside it (profile-check-c).
_FORMAT_KEEP = frozenset("\u200c\u200d")


def _judged_cap(max_chars: Any) -> Optional[int]:
    # Exact bounded cap: garbage crashed comparisons and an
    # astronomical cap silently widened the bound (c).
    if type(max_chars) is not int or not 1 <= max_chars <= 100_000:
        return None
    return max_chars


def _unsafe_char(text: str, index: int) -> bool:
    char = text[index]
    code = ord(char)
    if code < 0x20 or code == 0x7F or 0xD800 <= code <= 0xDFFF:
        return True
    if char == "\u034f":
        return True
    if unicodedata.category(char) in ("Cc", "Cf", "Zl", "Zp") \
            and char not in _FORMAT_KEEP:
        return True
    if 0xFE00 <= code <= 0xFE0F or 0xE0100 <= code <= 0xE01EF:
        # Variation selector between ASCII is invisible splitting;
        # after emoji/CJK it is legitimate presentation.
        neighbours = text[max(0, index - 1):index] \
            + text[index + 1:index + 2]
        if any(c.isascii() and c.isalnum() for c in neighbours):
            return True
    return False


def judge_single_line(value: Any, max_chars: int) -> Optional[str]:
    """Trimmed single-line text, "" when unset, None invalid."""
    if value is None:
        return ""
    cap = _judged_cap(max_chars)
    # Exact str: subclass strip/iter/eq hooks must never run.
    if cap is None or type(value) is not str \
            or len(value) > cap + 1024:
        # Raw length first: huge padding was strip-scanned
        # unbounded before the cap ever applied (c).
        return None
    trimmed = value.strip()
    if len(trimmed) > cap:
        return None
    for index in range(len(trimmed)):
        if _unsafe_char(trimmed, index):
            return None
    return trimmed


def single_line_for_prompt(value: Any, max_chars: int) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    cap = _judged_cap(max_chars)
    if cap is None or type(value) is not str:
        return ""
    # Window first: cleaning a multi-MB stock row whole before
    # capping was unbounded work (c).
    window = value[:cap * 8 + 4096]
    if secret_shaped_text(window):
        return ""
    cleaned = "".join(
        " " if _unsafe_char(window, index) else char
        for index, char in enumerate(window)
    )
    result = " ".join(cleaned.split())[:cap].strip()
    return "" if secret_shaped_text(result) else result


def _field_cap(caps: dict, field: Any) -> int:
    if type(field) is not str or field not in caps:
        # Neutral: a secret/evil field name never echoes (c).
        raise KeyError("unknown profile field")
    return caps[field]


def profile_or_none(field: str, value: Any) -> Optional[str]:
    """Judged profile field; unknown field raises KeyError."""
    judged = judge_single_line(value, _field_cap(_PROFILE_CAPS, field))
    if judged and secret_shaped_text(judged):
        return None
    return judged


def profile_or_empty(field: str, value: Any) -> str:
    """Sync/migrate face: valid field trimmed, bad row reads ""."""
    try:
        judged = profile_or_none(field, value)
    except KeyError:
        return ""
    return judged if judged is not None else ""


def profile_for_prompt(field: str, value: Any) -> str:
    """Legacy stored row -> one safe prompt line, capped."""
    try:
        cap = _field_cap(_PROFILE_CAPS, field)
    except KeyError:
        return ""
    return single_line_for_prompt(value, cap)


#: Avatar shapes (gateway selector vocabulary, 13 shapes; "" = unset).
#: Sole authority here; the gateway imports this set instead of
#: keeping a second copy (profile-check 2026-12-26).
AVATAR_SHAPES = frozenset({
    "blob", "cloud", "square", "sparkle", "clover", "heart",
    "flower", "teardrop", "tablet", "wedge", "house", "star", "hex",
})

#: Registry profile fields beside the text profile, gateway caps.
_REGISTRY_CAPS = {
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
REGISTRY_CAPS = MappingProxyType(_REGISTRY_CAPS)

_REGISTRY_LABELS = {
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
REGISTRY_LABELS = MappingProxyType(_REGISTRY_LABELS)

#: Owner-authored multiline system prompt, gateway cap.
SYSTEM_PROMPT_CAP = 8000


def registry_or_none(field: str, value: Any) -> Optional[str]:
    """Judged registry field; shape must be a known shape or unset."""
    judged = judge_single_line(value, _field_cap(_REGISTRY_CAPS, field))
    if judged is None or (judged and secret_shaped_text(judged)):
        return None
    if field == "shape" and judged and judged not in AVATAR_SHAPES:
        return None
    return judged


def registry_or_empty(field: str, value: Any) -> str:
    """Sync/migrate/read face: valid trimmed, bad row reads ""."""
    try:
        judged = registry_or_none(field, value)
    except KeyError:
        return ""
    return judged if judged is not None else ""


def system_prompt_or_none(value: Any) -> Optional[str]:
    """Multiline owner prompt: string, capped, no NUL/control
    (newline/tab allowed), no lone surrogate or bidi format."""
    if value is None:
        return ""
    if type(value) is not str \
            or len(value) > SYSTEM_PROMPT_CAP + 1024:
        return None
    trimmed = value.strip()
    if len(trimmed) > SYSTEM_PROMPT_CAP:
        return None
    for index, char in enumerate(trimmed):
        if char in "\n\t":
            continue
        if _unsafe_char(trimmed, index):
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
    if type(value) is bool:
        return value
    # Exact int: subclass eq/bool hooks forged True (c).
    if type(value) is int and value in (0, 1):
        return value == 1
    return None


def profile_flag(value: Any) -> bool:
    """Sync/migrate/read face: only canonical True/1 is on."""
    judged = profile_flag_or_none(value)
    return bool(judged)


def order_index_or_none(value: Any) -> Optional[int]:
    """True int order (bool is not an order); None reads 0."""
    if value is None:
        return 0
    if type(value) is not int:
        return None
    if not -1_000_000 <= value <= 1_000_000:
        return None
    return value


def order_index_or_zero(value: Any) -> int:
    judged = order_index_or_none(value)
    return judged if judged is not None else 0


_AVATAR_URL_RE = re.compile(
    r"^/v1/workbench/bots/([^/\s%?#\\]+)/avatar$")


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
    if type(value) is not str or not value or len(value) > 512:
        return ""
    match = _AVATAR_URL_RE.match(value)
    if not match:
        return ""
    segment = match.group(1)
    if len(segment) > 128 or segment in (".", "..") \
            or secret_shaped_text(segment) \
            or any(_unsafe_char(segment, i)
                   for i in range(len(segment))):
        return ""
    if bot_id is not None:
        # Exact bot id only: subclass eq forged a match, and a
        # slash/secret id is never this Bot's stable path (c).
        if type(bot_id) is not str or segment != bot_id:
            return ""
    return value
