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
    "seq_or_none",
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


def _has_control(text: str) -> bool:
    # ZWJ/ZWNJ stay legal (emoji sequences); other format/control
    # characters (incl. bidi overrides) do not ride into ids/text.
    return any(
        ch not in ("‍", "‌")
        and unicodedata.category(ch) in ("Cc", "Cf", "Cs")
        for ch in text)


def mascot_id_or_none(value: Any, *, cap: int = MAX_ID_CHARS) -> str | None:
    """Agent/task/session/run/event-type id: bounded single line."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > cap or _has_control(text):
        return None
    return text


def epoch_or_none(value: Any) -> float | None:
    """Finite epoch seconds inside the datetime range; bool is not
    an epoch and numeric strings are not coerced."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        number = float(value)
    except (OverflowError, ValueError):
        return None
    if not math.isfinite(number) or number < 0 or number > _MAX_EPOCH:
        return None
    return number


def seq_or_none(value: Any) -> int | None:
    """True-int sequence inside SQLite INTEGER range."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value < 0 or value > _MAX_SEQ:
        return None
    return value


def detail_text(value: Any, *, cap: int = MAX_DETAIL_CHARS) -> str:
    """Waiting prompt / blocked reason / step text: string-only,
    capped; anything else reads empty (never a repr)."""
    if not isinstance(value, str):
        return ""
    text = "".join(
        ch for ch in value
        if unicodedata.category(ch) not in ("Cs",)
        and (ch in ("\n", "\t") or unicodedata.category(ch) != "Cc"))
    return text[:cap]


def collaborators_or_empty(value: Any) -> list[str]:
    """Collaborator ids: a bare string is one id; only valid ids
    survive, deduped in order and capped."""
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, (list, tuple)):
        return []
    result: list[str] = []
    for item in value:
        judged = mascot_id_or_none(item)
        if judged is not None and judged not in result:
            result.append(judged)
            if len(result) >= MAX_COLLABORATORS:
                break
    return result


def _json_value_or_none(value: Any, depth: int) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if abs(value) <= _MAX_SEQ else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        if len(value) > _MAX_PAYLOAD_STR or _has_control(
                value.replace("\n", "").replace("\t", "")):
            return None
        return value
    if depth >= _MAX_PAYLOAD_DEPTH:
        return None
    if isinstance(value, (list, tuple)):
        if len(value) > _MAX_PAYLOAD_ITEMS:
            return None
        items = [_json_value_or_none(item, depth + 1) for item in value]
        # A rejected nested value rejects the payload rather than
        # silently rewriting the producer's event.
        if any(item is None and original is not None
               for item, original in zip(items, value)):
            return None
        return items
    if _plain_mapping(value):
        return _payload_mapping_or_none(value, depth + 1)
    return None


def _plain_mapping(value: Any) -> bool:
    # Evil dict subclasses run hooks on items()/get() and throw
    # secret-bearing text; only plain dict / mappingproxy judge.
    from types import MappingProxyType
    return type(value) is dict or type(value) is MappingProxyType


def _secret_key(key: str, value: Any) -> bool:
    from src.common.log_value import _secret_key as judge
    return judge(key, value)


def _payload_mapping_or_none(value: Any, depth: int) -> dict | None:
    if not _plain_mapping(value) or len(value) > _MAX_PAYLOAD_KEYS:
        return None
    result: dict[str, Any] = {}
    for key, item in value.items():
        judged_key = mascot_id_or_none(key, cap=100)
        if judged_key is None:
            return None
        if _secret_key(judged_key, item):
            continue  # secret material never rides journal/snapshot
        judged = _json_value_or_none(item, depth)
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
    for key, item in value.items():
        judged_key = mascot_id_or_none(key, cap=100)
        if judged_key is None or _secret_key(judged_key, item):
            continue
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
            judged = _json_value_or_none(item, 0)
            if judged is not None or item is None:
                result[judged_key] = judged
    return result


def activity_or_none(value: Any) -> dict | None:
    """Stored collaborating activity: judged shape or None."""
    if not _plain_mapping(value):
        return None
    if value.get("type") != "collaborating":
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
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except (TypeError, ValueError):
            return None
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > 4096 or _has_control(text):
        return None
    return text


def applied_flag(value: Any) -> bool:
    """Stored applied flag: only true 1/True replays; the text
    'false' (or any other garbage) is a rejected event."""
    return value is True or (
        isinstance(value, int) and not isinstance(value, bool)
        and value == 1)


def seen_ids_or_empty(value: Any) -> list[str]:
    """Exported seen_event_ids: list/tuple of judged ids only; a
    bare string is not iterated character by character."""
    if not isinstance(value, (list, tuple)):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in value[:1000000]:
        judged = mascot_id_or_none(item)
        if judged is not None and judged not in seen:
            seen.add(judged)
            result.append(judged)
    return result


def meta_seq_or_none(value: Any) -> int | None:
    """Stored meta next_seq text: short digit string in seq range;
    huge-digit garbage never reaches int() conversion limits."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text.isdigit() or len(text) > 19:
        return None
    return seq_or_none(int(text))


_PRESENTATION_DETAIL_KEYS = frozenset(
    {"waiting_prompt", "blocked_reason", "blocked_waiting_on"})
_ACTIVITY_BADGE_KEYS = (
    "activity", "label_zh", "icon", "tone", "animation_class",
    "reduced_motion_class", "static_badge")


def presentation_verdict_or_none(value: Any, state: str) -> dict | None:
    """TS presentation verdict backfill: only the shape the core
    really emits; tampered badge/class/detail_keys read None so
    the caller fails closed instead of riding containers or
    crashing on unknown detail keys."""
    if type(value) is not dict or value.get("state", state) != state:
        return None
    badge = value.get("badge")
    if type(badge) is not dict:
        return None
    icon = mascot_id_or_none(badge.get("icon"), cap=64)
    tone = mascot_id_or_none(badge.get("tone"), cap=64)
    animation = mascot_id_or_none(value.get("animation_class"), cap=128)
    reduced = mascot_id_or_none(value.get("reduced_motion_class"), cap=128)
    static = value.get("static_badge")
    if (icon is None or tone is None or animation is None
            or reduced is None or not isinstance(static, str)
            or not static.strip() or len(static) > 64
            or _has_control(static)):
        return None
    detail_keys = value.get("detail_keys")
    if (type(detail_keys) is not list
            or len(detail_keys) != len(set(detail_keys))
            or any(k not in _PRESENTATION_DETAIL_KEYS
                   for k in detail_keys)):
        return None
    activity = value.get("activity_badge")
    if activity is not None:
        if type(activity) is not dict or set(activity) != set(
                _ACTIVITY_BADGE_KEYS):
            return None
        cleaned = {}
        for key in _ACTIVITY_BADGE_KEYS:
            text = activity.get(key)
            if (not isinstance(text, str) or not text.strip()
                    or len(text) > 128 or _has_control(text)):
                return None
            cleaned[key] = text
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
        parts["message"] = f"{label} core refused"
    return parts
