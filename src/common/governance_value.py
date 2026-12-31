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

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES

import math
import re
import unicodedata
from typing import Any, List, Optional

from .owner_value import owner_actor_or_empty
from .session_value import secret_shaped_text
from .threat_value import normalize_threat_blob
from src.common.policy_value import exact_str_or_empty as _exact_str_or_empty
gov_text_or_empty = _exact_str_or_empty  # sole authority: policy_value.exact_str_or_empty (ci-other-cluster-a21)

MAX_GOV_KEY_CHARS = 256
MAX_PROMPT_PARTS = 1000
#: Total prompt-part characters judged/scanned: an unbounded part
#: previously rode whole into credential scrubbing and assembly.
MAX_PROMPT_TOTAL_CHARS = 200000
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
# Fence markers in any spelling a model could read as the fence:
# half/full-width brackets, whitespace/newlines between characters,
# or a missing closing bracket (governance-check-c). Zero-width /
# bidi format characters are stripped before matching.
_FENCE_MARKER_RE = re.compile(
    r"[【\[]\s*外\s*部\s*资\s*料\s*(?:开\s*始|结\s*束)"
    r"[^】\]\n]{0,64}[】\]]?")
_CJK_SPACE_RE = re.compile(r"(?<=[\u3400-\u9fff])\s+(?=[\u3400-\u9fff])")


def _unsafe_text(text: str) -> bool:
    """Control/format/surrogate/line-separator characters: zero-width
    and bidi spellings previously minted lookalike identities and
    hid fence markers (governance-check-c)."""
    return any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
               for ch in text)


def gov_key_or_empty(value: Any, *, max_len: int = MAX_GOV_KEY_CHARS) -> str:
    """Bounded single-line identity key; garbage reads empty.

    ``str(['bot'])`` previously minted the repr identity ``"['bot']"``
    for claims/whitelists/inflight ops, and newline keys rode into
    pause state and avatar notification. Secret-shaped and
    zero-width/bidi keys likewise never name a bot/tool/item: they
    rode claim/status/audit verbatim (governance-check-c)."""
    if type(value) is not str or type(max_len) is not int \
            or not 0 < max_len <= 100000:
        return ""
    if len(value) > max_len + 64:
        # Raw length first: giant padding was strip-scanned whole.
        return ""
    text = value.strip()
    if not text or len(text) > max_len or _CONTROL_RE.search(text) \
            or _unsafe_text(text) or secret_shaped_text(text):
        return ""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return ""
    return text


def gov_actor_or_empty(value: Any, *, max_len: int = 200) -> str:
    """Bounded single-line actor/reason text for governance faces.

    Delegates the single-line judgement to ``owner_actor_or_empty``;
    a secret-shaped or format-character reason/actor reads empty
    instead of riding state/status/audit verbatim, and the raw
    scan is windowed (governance-check-c). The safety action
    itself (pause/estop) never fails because its reason was
    garbage."""
    if not isinstance(value, str):
        return ""
    if type(max_len) is not int or not 0 < max_len <= 100000:
        max_len = 200
    text = owner_actor_or_empty(str.__str__(value)[:8192],
                                max_len=max_len)
    if not text or _unsafe_text(text) or secret_shaped_text(text):
        return ""
    return text


def gov_timestamp_or_none(value: Any) -> Optional[float]:
    """Finite epoch seconds or None; inf/nan/text/bool read None so
    status JSON never carries non-JSON numbers. A giant int
    previously crashed float() conversion (governance-check-c)."""
    if type(value) is int:
        if not 0 <= value <= _MAX_TIMESTAMP:
            return None
        return float(value)
    if type(value) is not float:
        return None
    if not math.isfinite(value) or value < 0 or value > _MAX_TIMESTAMP:
        return None
    return value


def gov_source_label(value: Any) -> str:
    """External-content source label that cannot forge the reference
    fence: single line, fence brackets stripped, bounded. A
    secret-shaped label reads empty (governance-check-c)."""
    if type(value) is not str:
        return ""
    text = gov_actor_or_empty(value, max_len=100)
    return _FENCE_RE.sub("", text).strip()


def gov_prompt_parts(value: Any) -> List[Any]:
    """Prompt-part container: a bare string is ONE part (never its
    characters), a list/tuple is capped, anything else is empty.
    Total characters are capped too: one unbounded part previously
    rode whole into credential scrubbing (governance-check-c)."""
    if type(value) is str:
        return [value[:MAX_PROMPT_TOTAL_CHARS]]
    if type(value) in (list, tuple):
        # Exact container, exact text parts: subclass hooks never
        # run and a garbage part reads empty, never its repr.
        parts: List[Any] = []
        total = 0
        for part in value[:MAX_PROMPT_PARTS]:
            if type(part) is not str or total >= MAX_PROMPT_TOTAL_CHARS:
                parts.append("")
                continue
            kept = part[:MAX_PROMPT_TOTAL_CHARS - total]
            parts.append(kept)
            total += len(kept)
        return parts
    return []


def scope_level_or_none(value: Any) -> Optional[int]:
    """MemoryScope tier L0-L7, case/space tolerant; garbage None.
    ``"l7"`` previously missed the privilege-escalation check."""
    if type(value) is not str or len(value) > 66:
        return None
    text = value.strip().upper()
    if len(text) == 2 and text[0] == "L" and text[1] in "01234567":
        return int(text[1])
    return None




def gov_reference_body(value: Any) -> str:
    """External-content body that cannot forge the reference
    fence: embedded start/end markers are neutralised in every
    spelling (half-width brackets, split characters, missing
    closing bracket), and format characters that hid a marker
    are stripped, so instruction text after a forged end marker
    stays inside the fence as reference data
    (governance-check-b/c)."""
    body = gov_text_or_empty(value)
    body = "".join(ch for ch in body
                   if unicodedata.category(ch) != "Cf")
    return _FENCE_MARKER_RE.sub("[外部资料标记已移除]", body)


def gov_inspection_text(value: Any) -> str:
    """Matching form for instruction-pattern classification:
    threat-blob normalisation (NFKC full-width fold, invisible
    strip, whitespace collapse, lowercase) plus CJK inter-
    character space removal, so spelling variants match the
    same rule instead of reading clean (governance-check-c)."""
    # Format characters become spaces, not deletions: deleting a
    # zero-width joiner glued "ignore" and "previous" into one
    # unmatched word.
    spaced = "".join(
        " " if unicodedata.category(ch) == "Cf" else ch
        for ch in gov_text_or_empty(value))
    return _CJK_SPACE_RE.sub("", normalize_threat_blob(spaced))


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
