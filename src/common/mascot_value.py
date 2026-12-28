"""Mascot (avatar-state) value judgement: single authority.

Mascot-check 2026-12-26. The 13-state engine, its persistence
journal/snapshot, the presentation adapter and the snapshot API
all judge ids / epochs / seqs / detail text / collaborators /
payloads here; no surface keeps a second copy of these bounds.

Rules: ids are single-line bounded strings (never ``str()``-ified
reprs); epochs are finite non-bool numbers inside the datetime
range; seqs are true ints inside SQLite INTEGER range; detail
text is string-only and capped (non-strings read empty, never
repr); collaborators keep only valid ids, deduped and capped;
payloads must be JSON-native bounded mappings so the journal can
always persist them.
"""

from __future__ import annotations

import math
import unicodedata
from typing import Any

__all__ = [
    "MAX_ID_CHARS",
    "MAX_DETAIL_CHARS",
    "MAX_COLLABORATORS",
    "mascot_id_or_none",
    "epoch_or_none",
    "past_epoch_or_none",
    "seq_or_none",
    "next_seq_or_none",
    "detail_text",
    "collaborators_or_empty",
    "payload_or_none",
    "detail_or_empty",
    "activity_or_none",
    "persist_path_or_none",
    "applied_flag",
    "seen_ids_or_empty",
    "meta_seq_or_none",
    "presentation_verdict_or_none",
    "judged_avatar_space",
    "judged_avatar_method",
    "judged_avatar_params",
    "avatar_error_parts",
]

MAX_ID_CHARS = 200
MAX_DETAIL_CHARS = 2000
MAX_COLLABORATORS = 50
_MAX_EPOCH = 253402300799.0  # 9999-12-31T23:59:59Z
_MAX_SEQ = 2**63 - 1
_MAX_PAYLOAD_KEYS = 100
_MAX_PAYLOAD_ITEMS = 100
_MAX_PAYLOAD_DEPTH = 5
_MAX_PAYLOAD_STR = 10000


_INVISIBLE = frozenset(
    "\u00ad\u034f\u061c\u180e\ufe0e\ufe0f")


def _is_invisible(ch: str) -> bool:
    # Variation selectors (FE00-FE0F, E0100-E01EF) and tag
    # characters split one visual identity into shadow ids
    # (mascot-check-b); FE0E/FE0F alone were judged before.
    # Noncharacters are not for interchange and rode ids/text
    # verbatim (avatar-check-d, profile-check-d parity).
    code = ord(ch)
    return (ch in _INVISIBLE or 0xFE00 <= code <= 0xFE0F
            or 0xE0100 <= code <= 0xE01EF
            or 0xE0000 <= code <= 0xE007F
            or 0xFDD0 <= code <= 0xFDEF
            or code & 0xFFFE == 0xFFFE)


def _canonical(text: str) -> str:
    """NFC + ASCII-space fold: NFD/NFC and NBSP/ideographic
    spellings of one visual id were shadow identities that
    deduped/compared as different collaborators/keys (d)."""
    folded = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text)
    return unicodedata.normalize("NFC", folded)


def _has_visible(text: str) -> bool:
    """Only combining marks / joiners is an invisible identity."""
    return any(
        unicodedata.category(ch) not in ("Mn", "Me")
        and ch not in ("\u200c", "\u200d")
        and not _is_invisible(ch)
        for ch in text)


def _has_control(text: str) -> bool:
    # ZWJ/ZWNJ stay legal (emoji sequences); other format/control
    # characters (incl. bidi overrides, soft hyphen, CGJ, ALM,
    # variation selectors) do not ride into ids/text.
    return any(
        ch not in ("\u200d", "\u200c")
        and (_is_invisible(ch)
             or unicodedata.category(ch)
             in ("Cc", "Cf", "Cs", "Zl", "Zp"))
        for ch in text)


def _secret_shaped(text: str) -> bool:
    from src.common.session_value import secret_shaped_text
    return secret_shaped_text(text)


def _judged_cap(cap: Any) -> int | None:
    if type(cap) is not int or not 1 <= cap <= 100000:
        return None
    return cap


def mascot_id_or_none(value: Any, *, cap: int = MAX_ID_CHARS) -> str | None:
    """Agent/task/session/run/event-type id: bounded single line."""
    judged_cap = _judged_cap(cap)
    if type(value) is not str or judged_cap is None:
        return None
    if len(value) > judged_cap + 1024:
        return None
    text = _canonical(value.strip())
    if (not text or len(text) > judged_cap or _has_control(text)
            or not _has_visible(text) or _secret_shaped(text)):
        return None
    return text


def epoch_or_none(value: Any) -> float | None:
    """Finite epoch seconds inside the datetime range; bool is not
    an epoch and numeric strings are not coerced."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or number < 0 or number > _MAX_EPOCH:
        return None
    return number


def past_epoch_or_none(value: Any, now: Any,
                       skew: float = 300.0) -> float | None:
    """Epoch that is not in the future (clock-skew tolerance).

    A far-future event/updated_at/deadline pinned the mascot in
    completed forever and defeated prune (mascot-check-c)."""
    epoch = epoch_or_none(value)
    moment = epoch_or_none(now)
    if epoch is None or moment is None or epoch > moment + skew:
        return None
    return epoch


def seq_or_none(value: Any) -> int | None:
    """True-int sequence inside SQLite INTEGER range, with one
    headroom value: _MAX_SEQ itself is the exhausted sentinel
    for next_seq, never an assignable event seq (assigning it
    overflowed next_seq past SQLite range and crashed emit)."""
    if type(value) is not int:
        return None
    if value < 0 or value > _MAX_SEQ - 1:
        return None
    return value


def next_seq_or_none(value: Any) -> int | None:
    """Next assignable seq: 1.._MAX_SEQ, where _MAX_SEQ reads
    exhausted (no seq left to assign) and must round-trip
    export/import/meta instead of reading back as 1 (reuse)."""
    if type(value) is not int:
        return None
    if value < 1 or value > _MAX_SEQ:
        return None
    return value


def detail_text(value: Any, *, cap: int = MAX_DETAIL_CHARS) -> str:
    """Waiting prompt / blocked reason / step text: string-only,
    capped; anything else reads empty (never a repr)."""
    judged_cap = _judged_cap(cap)
    if type(value) is not str or judged_cap is None:
        return ""
    window = value[:judged_cap + 1024]
    if _secret_shaped(window) or _has_control(
            window.replace("\n", "").replace("\t", "")):
        return ""
    text = _canonical("".join(
        ch for ch in window
        if ch in ("\n", "\t")
        or (not _is_invisible(ch)
            and unicodedata.category(ch)
            not in ("Cc", "Cf", "Cs", "Zl", "Zp"))))
    if text.strip() and not _has_visible(text):
        return ""
    return text[:judged_cap]


def collaborators_or_empty(value: Any) -> list[str]:
    """Collaborator ids: a bare string is one id; only valid ids
    survive, deduped in order and capped."""
    if type(value) is str:
        value = [value]
    if type(value) not in (list, tuple):
        return []
    result: list[str] = []
    for item in value[:1000]:
        judged = mascot_id_or_none(item)
        if judged is not None and judged not in result:
            result.append(judged)
            if len(result) >= MAX_COLLABORATORS:
                break
    return result


def _json_value_or_none(value: Any, depth: int,
                        budget: list[int] | None = None) -> Any:
    if budget is None:
        budget = [10000, 1000000]
    budget[0] -= 1
    if budget[0] < 0:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= _MAX_SEQ else None
    if type(value) is float:
        return value if math.isfinite(value) else None
    if type(value) is str:
        budget[1] -= len(value)
        if (budget[1] < 0 or len(value) > _MAX_PAYLOAD_STR
                or _has_control(
                    value.replace("\n", "").replace("\t", ""))
                or _secret_shaped(value)):
            return None
        return value
    if depth >= _MAX_PAYLOAD_DEPTH:
        return None
    if type(value) in (list, tuple):
        if len(value) > _MAX_PAYLOAD_ITEMS:
            return None
        items = [_json_value_or_none(item, depth + 1, budget)
                 for item in value]
        # A rejected nested value rejects the payload rather than
        # silently rewriting the producer's event.
        if any(item is None and original is not None
               for item, original in zip(items, value)):
            return None
        return items
    if _plain_mapping(value):
        return _payload_mapping_or_none(value, depth + 1, budget)
    return None


def _plain_mapping(value: Any) -> bool:
    # Evil dict subclasses run hooks on items()/get() and throw
    # secret-bearing text; only plain dict / mappingproxy judge.
    from types import MappingProxyType
    return type(value) is dict or type(value) is MappingProxyType


def _secret_key(key: str, value: Any) -> bool:
    from src.common.log_value import _secret_key as judge
    return judge(key, value)


def _payload_mapping_or_none(value: Any, depth: int,
                             budget: list[int] | None = None,
                             ) -> dict | None:
    if budget is None:
        budget = [10000, 1000000]
    budget[0] -= 1
    if (budget[0] < 0 or not _plain_mapping(value)
            or len(value) > _MAX_PAYLOAD_KEYS):
        return None
    result: dict[str, Any] = {}
    seen_keys: set[str] = set()
    for key, item in value.items():
        judged_key = mascot_id_or_none(key, cap=100)
        if judged_key is None or judged_key in seen_keys:
            # Duplicate normalized keys ("a " / "a") never
            # silently overwrite the producer's first value.
            return None
        seen_keys.add(judged_key)
        if _secret_key(judged_key, item):
            continue  # secret material never rides journal/snapshot
        judged = _json_value_or_none(item, depth, budget)
        if judged is None and item is not None:
            return None
        result[judged_key] = judged
    return result


def payload_or_none(value: Any) -> dict | None:
    """Event payload: bounded JSON-native mapping or None.

    ``None`` payload reads as the empty mapping (producers may
    omit it); anything else non-mapping or non-JSON is rejected
    so the journal never fails to persist an applied event.
    """
    if value is None:
        return {}
    return _payload_mapping_or_none(value, 0)


def detail_or_empty(value: Any) -> dict:
    """Stored scope/task detail: known display keys judged, other
    JSON-native bounded entries kept; bad shapes read empty."""
    if not _plain_mapping(value):
        return {}
    result: dict[str, Any] = {}
    budget = [10000, 1000000]
    seen_keys: set[str] = set()
    from itertools import islice
    # islice: list(...) materialized a 500k-key stored detail
    # whole before the 1000 cap ever applied (d).
    for key, item in islice(value.items(), 1000):
        judged_key = mascot_id_or_none(key, cap=100)
        if (judged_key is None or judged_key in seen_keys
                or _secret_key(judged_key, item)):
            continue
        seen_keys.add(judged_key)
        if judged_key in ("prompt", "waiting_for", "reason", "waiting_on"):
            result[judged_key] = detail_text(item)
        elif judged_key in ("employee_id", "task_id", "run_id",
                            "session_id"):
            judged = mascot_id_or_none(item)
            if judged is not None:
                result[judged_key] = judged
        elif judged_key == "seq":
            judged_seq = seq_or_none(item)
            if judged_seq is not None:
                result[judged_key] = judged_seq
        else:
            judged = _json_value_or_none(item, 0, budget)
            if judged is not None or item is None:
                result[judged_key] = judged
    return result


def activity_or_none(value: Any) -> dict | None:
    """Stored collaborating activity: judged shape or None."""
    if not _plain_mapping(value):
        return None
    if type(value.get("type")) is not str \
            or value.get("type") != "collaborating":
        return None
    return {
        "type": "collaborating",
        "collaborators": collaborators_or_empty(value.get("collaborators")),
        "task_id": mascot_id_or_none(value.get("task_id")),
        "step": detail_text(value.get("step"), cap=500),
    }


def persist_path_or_none(value: Any) -> str | None:
    """Persistence db path: bounded single-line str/PathLike only.

    Containers/None/numbers are never str()-ified into a repr
    filename (secret riding the path and status()).
    """
    import os
    from pathlib import (Path, PosixPath, PurePosixPath,
                         PureWindowsPath, WindowsPath)
    if type(value) in (Path, PosixPath, WindowsPath,
                       PurePosixPath, PureWindowsPath):
        value = os.fspath(value)
    if type(value) is not str or len(value) > 5120:
        return None
    text = value.strip()
    if (not text or len(text) > 4096 or _has_control(text)
            or _secret_shaped(text)):
        return None
    # Windows alias/reserved segments (CON.json, ADS colon,
    # trailing dot) name one file under several spellings;
    # delegate the alias half to path_value (d).  Drive/root
    # and "." / ".." navigation segments stay legal paths.
    from src.common.path_value import alias_component_or_none
    for segment in text.replace("\\", "/").split("/"):
        if segment in ("", ".", "..") or (
                len(segment) == 2 and segment[1] == ":"):
            continue
        # NBSP/ideographic-space segments are visual shadows of
        # the ASCII-space file (one db, two spellings).
        if any(ch != " " and unicodedata.category(ch) == "Zs"
               for ch in segment):
            return None
        if alias_component_or_none(segment) is None:
            return None
    return text


def applied_flag(value: Any) -> bool:
    """Stored applied flag: only true 1/True replays; the text
    'false' (or any other garbage) is a rejected event."""
    return value is True or (type(value) is int and value == 1)


def seen_ids_or_empty(value: Any) -> list[str]:
    """Exported seen_event_ids: list/tuple of judged ids only; a
    bare string is not iterated character by character."""
    if type(value) not in (list, tuple):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in value[:100000]:
        judged = mascot_id_or_none(item)
        if judged is not None and judged not in seen:
            seen.add(judged)
            result.append(judged)
            if len(result) >= 10000:
                break
    return result


def meta_seq_or_none(value: Any) -> int | None:
    """Stored meta next_seq text: short digit string in seq range;
    huge-digit garbage never reaches int() conversion limits."""
    if type(value) is not str or len(value) > 64:
        return None
    text = value.strip()
    if (not text or len(text) > 19
            or any(ch not in "0123456789" for ch in text)):
        return None
    return next_seq_or_none(int(text))


_PRESENTATION_DETAIL_KEYS = frozenset(
    {"waiting_prompt", "blocked_reason", "blocked_waiting_on"})
_ACTIVITY_BADGE_KEYS = (
    "activity", "label_zh", "icon", "tone", "animation_class",
    "reduced_motion_class", "static_badge")


_DETAIL_KEYS_BY_STATE = {
    "waiting_for_input": ["waiting_prompt"],
    "blocked": ["blocked_reason", "blocked_waiting_on"],
}
_VERDICT_KEYS = frozenset({
    "state", "badge", "animation_class", "reduced_motion_class",
    "static_badge", "activity_badge", "detail_keys"})


def presentation_verdict_or_none(
        value: Any, state: str,
        collaborating: bool = False) -> dict | None:
    """TS presentation verdict backfill: only the shape the core
    really emits; tampered badge/class/detail_keys read None so
    the caller fails closed instead of riding containers or
    crashing on unknown detail keys."""
    if (type(value) is not dict
            or mascot_id_or_none(state, cap=64) is None
            or type(collaborating) is not bool
            or not set(value) <= _VERDICT_KEYS
            or type(value.get("state", state)) is not str
            or value.get("state", state) != state):
        return None
    badge = value.get("badge")
    if type(badge) is not dict or set(badge) != {"icon", "tone"}:
        return None
    icon = mascot_id_or_none(badge.get("icon"), cap=64)
    tone = mascot_id_or_none(badge.get("tone"), cap=64)
    animation = mascot_id_or_none(value.get("animation_class"), cap=128)
    reduced = mascot_id_or_none(value.get("reduced_motion_class"), cap=128)
    static = value.get("static_badge")
    if (icon is None or tone is None or animation is None
            or reduced is None or type(static) is not str
            or not static.strip() or static != static.strip()
            or len(static) > 64
            or not animation.startswith("mascot-anim-")
            or reduced != "mascot-static"
            or _has_control(static) or not _has_visible(static)
            or static != _canonical(static)
            or _secret_shaped(static)):
        return None
    detail_keys = value.get("detail_keys")
    # Detail fields surface only in their own state (TS core
    # contract): a tampered verdict never surfaces a waiting
    # prompt / blocked reason on an idle mascot.
    if (type(detail_keys) is not list
            or detail_keys != _DETAIL_KEYS_BY_STATE.get(state, [])):
        return None
    activity = value.get("activity_badge")
    if collaborating != (activity is not None):
        return None
    if activity is not None:
        if type(activity) is not dict or set(activity) != set(
                _ACTIVITY_BADGE_KEYS):
            return None
        cleaned = {}
        for key in _ACTIVITY_BADGE_KEYS:
            text = activity.get(key)
            if (type(text) is not str or not text.strip()
                    or len(text) > 128 or _has_control(text)
                    or _secret_shaped(text)):
                return None
            cleaned[key] = text
        if (cleaned["activity"] != "collaborating"
                or not cleaned["animation_class"].startswith(
                    "mascot-anim-")
                or cleaned["reduced_motion_class"] != "mascot-static"
                or cleaned["label_zh"] != cleaned["label_zh"].strip()
                or cleaned["label_zh"] != _canonical(cleaned["label_zh"])
                or cleaned["static_badge"]
                != cleaned["static_badge"].strip()
                or cleaned["static_badge"]
                != _canonical(cleaned["static_badge"])):
            return None
        activity = cleaned
    return {
        "badge": {"icon": icon, "tone": tone},
        "animation_class": animation,
        "reduced_motion_class": reduced,
        "static_badge": static,
        "activity_badge": activity,
        "detail_keys": list(detail_keys),
    }


# avatar-check 2026-12-27: dual-engine avatar adapter envelope
# judgement delegates failure_value, no second copy.
def judged_avatar_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_avatar_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_avatar_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def avatar_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        safe = mascot_id_or_none(label, cap=64) or "avatar"
        parts["message"] = f"{safe} core refused"
    return parts
