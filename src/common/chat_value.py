"""Chat message judgement (chat check 2026-12-26).

Single authority for what may enter conversation history.
History rows are fed back to the model as prior turns, so the
role judgement is a security boundary, not cosmetics: before
this, the internal store accepted any role verbatim -- an
imported or synced payload (gateway a2b import, sync
merge_append_only) could plant a ``system`` row that later
rode into the model context as a system instruction.  The
same faces accepted bool/negative turns, unbounded and
NUL-bearing content, arbitrary status strings, and str()-ified
shared-thread titles/participants/messages into reprs.

Write faces refuse (None): only ``user``/``assistant`` roles,
only known turn statuses, strict positive int turns, bounded
multiline content (newline/tab kept, other controls, lone
surrogates and bidi/format characters refused, reusing the
draft body judgement).  Read faces clean stored bad rows
without crashing and without promoting them: unknown roles
never feed the model, blob/garbage fields read empty/zero.
"""
from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Optional

from .draft_value import draft_body_or_none, draft_label_or_none

CHAT_ROLES = frozenset({"user", "assistant"})
CHAT_STATUSES = frozenset(
    {"completed", "truncated", "interrupted", "error", "pending"})
#: Assistant replies may far exceed the 8000-char user gate;
#: this is only an anti-unbounded store bound.
CHAT_CONTENT_MAX_CHARS = 100_000
CHAT_TURN_MAX = 1_000_000_000
CHAT_PRINCIPAL_MAX_CHARS = 512


def chat_role_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    role = value.strip().lower()
    return role if role in CHAT_ROLES else None


def chat_status_or_none(value: Any) -> Optional[str]:
    """Known status; None/blank reads the completed default."""
    if value is None:
        return "completed"
    if not isinstance(value, str):
        return None
    status = value.strip().lower()
    if not status:
        return "completed"
    return status if status in CHAT_STATUSES else None


def chat_turn_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= CHAT_TURN_MAX else None


def chat_content_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str):
        return None
    if len(value) > CHAT_CONTENT_MAX_CHARS:
        return None
    # Empty assistant partials are legitimate; draft body keeps
    # newline/tab and refuses controls/surrogates/format chars.
    # Judgement only -- stored text keeps its own spacing.
    if draft_body_or_none(value) is None:
        return None
    return value.replace("\r\n", "\n").replace("\r", "\n")


def chat_principal_or_none(value: Any) -> Optional[str]:
    label = draft_label_or_none(value)
    if not label or len(label) > CHAT_PRINCIPAL_MAX_CHARS:
        return None
    return label


def chat_label_or_none(value: Any, max_chars: int) -> Optional[str]:
    label = draft_label_or_none(value)
    if label is None or len(label) > max_chars:
        return None
    return label


# -- stored-row read cleaning (never crash, never promote) --

def stored_role(value: Any) -> str:
    """Export face: honest label, unknown reads as stored text."""
    return value if isinstance(value, str) else ""


def stored_content(value: Any) -> str:
    return value if isinstance(value, str) else ""


def stored_turn(value: Any) -> int:
    turn = chat_turn_or_none(value)
    return turn if turn is not None else 0


def stored_status(value: Any) -> str:
    status = chat_status_or_none(value)
    return status if status is not None else "completed"


def stored_epoch(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number >= 0 else 0.0


def chat_limit_or_none(value: Any) -> Optional[int]:
    """Strict non-negative limit; garbage/negative reads None.

    Callers treat None as "no rows" for an explicit limit --
    sqlite ``LIMIT -1`` silently meant "all rows" before.
    """
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value >= 0 else None


# -- attachments (chat check 2026-12-27 residual b) --
# Canonical stored shape is the gateway-validated triple
# path/name/size (ChatAttachment + disk-measured backfill).
# Before this the store json-dumped whatever it was handed:
# a bare string split into characters, a dict stored its keys,
# secret-named extra keys rode verbatim into the DB and back
# out to the frontend, counts/sizes were unbounded, NaN wrote
# invalid JSON and a non-serializable value crashed the write.
CHAT_ATTACHMENTS_MAX = 10
CHAT_ATTACHMENT_PATH_MAX_CHARS = 1024
CHAT_ATTACHMENT_NAME_MAX_CHARS = 255
CHAT_ATTACHMENT_SIZE_MAX = 2 ** 63 - 1


def _judged_attachment(item: Any) -> Optional[Dict[str, Any]]:
    if not isinstance(item, dict):
        return None
    path = chat_label_or_none(item.get("path"),
                              CHAT_ATTACHMENT_PATH_MAX_CHARS)
    if not path:
        return None
    judged: Dict[str, Any] = {"path": path}
    if item.get("name") is not None:
        name = chat_label_or_none(item.get("name"),
                                  CHAT_ATTACHMENT_NAME_MAX_CHARS)
        if not name:
            return None
        judged["name"] = name
    if item.get("size") is not None:
        size = item.get("size")
        if isinstance(size, bool) or not isinstance(size, int):
            return None
        if not 0 <= size <= CHAT_ATTACHMENT_SIZE_MAX:
            return None
        judged["size"] = size
    return judged


def chat_attachments_or_none(
        value: Any) -> Optional[List[Dict[str, Any]]]:
    """Write face: judged attachment list, None refuses.

    Extra keys (secret-named or otherwise) never survive --
    only path/name/size are stored.
    """
    if value is None:
        return []
    if not isinstance(value, (list, tuple)):
        return None
    if len(value) > CHAT_ATTACHMENTS_MAX:
        return None
    judged: List[Dict[str, Any]] = []
    for item in value:
        clean = _judged_attachment(item)
        if clean is None:
            return None
        judged.append(clean)
    return judged


def stored_attachments(raw: Any) -> List[Dict[str, Any]]:
    """Read face: stored JSON cleaned, bad rows never crash/ride."""
    if not isinstance(raw, str) or not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (ValueError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    cleaned: List[Dict[str, Any]] = []
    for item in parsed[:CHAT_ATTACHMENTS_MAX]:
        clean = _judged_attachment(item)
        if clean is not None:
            cleaned.append(clean)
    return cleaned


def stored_label(value: Any, max_chars: int) -> str:
    label = chat_label_or_none(value, max_chars)
    return label if label else ""


def stored_flag(value: Any) -> bool:
    """Only true True / DB 1 reads set; "false" never does."""
    return value is True or (type(value) is int and value == 1)


def chat_snippet_width(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 60
    return max(0, min(value, 500))



# -- chat navigation dual adapter (chat check c 2026-12-27) --
# Residual dual-engine chat-nav adapter + gateway verdict
# backfill were unjudged: a container space stringified
# (secret included) into the IPC envelope, an unhashable
# method crashed build, secret params rode into the request,
# non-mapping responses/errors crashed unwrap while container
# error fields rode repr, transport/sidecar exceptions echoed
# raw text, a garbage sidecar outcome crashed, and a tampered
# verdict navigated with no open intent or to a page that
# never hit. Envelope/params/error judgement delegates to
# failure_value (secret-named keys drop); the TS core remains
# the navigation authority -- this only refuses shapes it
# never emits and verdicts inconsistent with staged facts.
from .failure_value import (  # noqa: E402
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

CHAT_NAV_GLOBAL_SPACE = "global_legacy"
_CHAT_NAV_REASON_MESSAGES = {
    "space_mismatch":
        "payload space does not match the signed envelope space",
    "space_missing": "space_id is required",
    "unknown_method": "unknown chat nav method",
}


def chat_nav_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket."""
    return failure_space_or_none(value) or CHAT_NAV_GLOBAL_SPACE


def chat_nav_method_or_none(value: Any,
                            methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def chat_nav_params_or_none(
        value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(value)


def chat_nav_error_parts(error: Any) -> Dict[str, Any]:
    """Judged refusal parts; message is fixed per known reason.

    The TS core's unknown_method message echoes the method, so
    a supplied message never rides -- only the fixed text for
    a known reason does.
    """
    parts = failure_error_parts(error)
    reason = parts["reason"]
    if reason not in _CHAT_NAV_REASON_MESSAGES:
        return {"name": "Error",
                "message": "chat nav core refused",
                "reason": None, "params": {}}
    return {"name": parts["name"],
            "message": _CHAT_NAV_REASON_MESSAGES[reason],
            "reason": reason, "params": parts["params"]}


def chat_nav_verdict_or_none(
        verdict: Any, params: Any,
        page_order: Any) -> Optional[Dict[str, Any]]:
    """Exact TS verdict consistent with the staged facts.

    TS emits only {matched, page_id, page_index}: no text, no
    open hint or no phrase hit is {False, None, -1}; otherwise
    the first hit in catalogue order wins. Anything else --
    extra keys, a page that never hit, an index wrapping or
    mismatching page_id, bool-as-index -- is garbage.
    """
    if type(verdict) is not dict or type(params) is not dict:
        return None
    if set(dict.keys(verdict)) != {
            "matched", "page_id", "page_index"}:
        return None
    if not isinstance(page_order, (list, tuple)) \
            or not 0 < len(page_order) <= 256:
        return None
    order = list(page_order)
    if any(type(page) is not str or not page for page in order) \
            or len(set(order)) != len(order):
        return None
    has_text = dict.get(params, "has_text")
    open_hint = dict.get(params, "open_hint")
    hits = dict.get(params, "page_hits")
    if type(has_text) is not bool or type(open_hint) is not bool:
        return None
    if type(hits) is not list or len(hits) != len(order) \
            or any(type(hit) is not bool for hit in hits):
        return None
    expected: Dict[str, Any] = {
        "matched": False, "page_id": None, "page_index": -1}
    if has_text and open_hint:
        for index, hit in enumerate(hits):
            if hit:
                expected = {"matched": True,
                            "page_id": order[index],
                            "page_index": index}
                break
    matched = dict.get(verdict, "matched")
    page_id = dict.get(verdict, "page_id")
    page_index = dict.get(verdict, "page_index")
    if type(matched) is not bool or type(page_index) is not int \
            or not (page_id is None or type(page_id) is str):
        return None
    judged = {"matched": matched, "page_id": page_id,
              "page_index": page_index}
    return judged if judged == expected else None
