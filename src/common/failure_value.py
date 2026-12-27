"""Failure shape judgement sole authority (failure-check 2026-12-27).

Residual model-failure surfaces took tampered shapes straight
through: a container space id stringified (secret fields
included) into the IPC envelope, an unhashable method crashed
``build_request``, bare-string params crashed, secret-named
params rode into the request, non-mapping responses/errors
crashed ``unwrap_response`` while container error name/message
rode repr into the raised error, transport/sidecar exceptions
echoed their raw text (secrets included), a non-mapping
sidecar outcome crashed, and the llm_support adapters returned
container label/advice reprs to the user, crashed on a
non-mapping verdict or missing label, echoed the whole drifted
verdict, and char-split a bare-string ``failed`` list (one bad
row also poisoned the transient fact). Garbage now fails
closed: only bounded real text, real mappings and judged
params cross; nothing echoes. Params cleaning delegates to
``log_value.judged_jsonable`` (secret-named keys drop).
Gateway-failure classification (exit-check), error shapes
(error-check) and failover (failover-check) are not redone.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Dict, Optional

from src.common.log_value import judged_jsonable

__all__ = [
    "failure_error_parts",
    "failure_multiline_text_or_empty",
    "failure_record_rows",
    "failure_record_text",
    "failure_method_or_none",
    "failure_params_or_none",
    "failure_space_or_none",
    "failure_text_or_empty",
    "failure_verdict_text",
]

_MAX_SPACE_CHARS = 128
_MAX_TEXT_CHARS = 2000


def failure_text_or_empty(value: Any,
                          limit: int = _MAX_TEXT_CHARS) -> str:
    """Bounded single-line real text only; garbage reads empty."""
    if type(value) is not str or not value.strip() \
            or len(value) > limit \
            or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value):
        return ""
    return value.strip()


def failure_space_or_none(value: Any) -> Optional[str]:
    """Bounded single-token Space id only; garbage reads None."""
    text = failure_text_or_empty(value, _MAX_SPACE_CHARS)
    if not text or any(c.isspace() for c in text):
        return None
    return text


def failure_method_or_none(value: Any, methods: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    try:
        return value if value in methods else None
    except TypeError:
        return None


def failure_params_or_none(
        value: Any, *, max_depth: int = 6,
        max_items: int = 1000) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None.

    ``None`` params read as the empty mapping (existing contract);
    a bare string or container is garbage, never char-split.
    """
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        return None
    try:
        plain = dict(dict.items(value)) if isinstance(value, dict) \
            else dict(value)
    except Exception:
        return None
    cleaned = judged_jsonable(
        plain, max_depth=max_depth, max_items=max_items)
    return cleaned if isinstance(cleaned, dict) else None


def failure_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error envelope parts; garbage reads neutral defaults."""
    neutral = {"name": "Error",
               "message": "model failure core refused",
               "reason": None, "params": {}}
    if not isinstance(error, Mapping):
        return neutral
    try:
        if isinstance(error, dict):
            fields = {key: dict.get(error, key) for key in
                      ("name", "message", "reason", "params")}
        else:
            fields = {key: error.get(key) for key in
                      ("name", "message", "reason", "params")}
        return {
            "name": failure_text_or_empty(fields["name"], 128)
            or "Error",
            "message": failure_text_or_empty(fields["message"])
            or "model failure core refused",
            "reason": failure_text_or_empty(fields["reason"], 128)
            or None,
            "params": failure_params_or_none(fields["params"]) or {},
        }
    except Exception:
        return neutral


def failure_verdict_text(verdict: Any, key: str) -> str:
    """Bounded label/advice text from a judged verdict; else empty."""
    if not isinstance(verdict, Mapping):
        return ""
    return failure_text_or_empty(verdict.get(key))


def failure_multiline_text_or_empty(value: Any,
                                    limit: int = 10000) -> str:
    """Bounded real prose (newlines kept); garbage reads empty."""
    if type(value) is not str or not value.strip() \
            or len(value) > limit \
            or any((ord(c) < 0x20 and c not in "\n\t")
                   or ord(c) == 0x7F for c in value):
        return ""
    return value.strip()


def failure_record_rows(records: Any) -> list:
    """Only real mapping rows survive; a bare string/dict/container
    is garbage and reads as no rows, one bad row never poisons."""
    if not isinstance(records, (list, tuple)):
        return []
    return [dict(r) for r in records if isinstance(r, Mapping)]


def failure_record_text(record: Any, key: str, default: str = "",
                        limit: int = 200) -> str:
    """Judged bounded text field of a record; garbage reads default."""
    if not isinstance(record, Mapping):
        return default
    return failure_text_or_empty(record.get(key), limit) or default
