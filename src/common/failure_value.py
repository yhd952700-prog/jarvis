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

import unicodedata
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
_MAX_RAW_CHARS = 8192
_MAX_ROWS_SCAN = 100000
_MAX_ROWS_OUT = 10000
# IPC params carry whole documents (skill text up to 100k,
# contract review text up to 2M); the log-scale caps below
# silently dropped/truncated them (ci33-skill).
_MAX_PARAMS_CHARS = 2_000_000
_DROP = object()


def _judged_text(value: Any, limit: int, *, body: bool = False,
                 max_raw: int = _MAX_RAW_CHARS) -> str:
    """NFKC canonical text; invisible/split-secret garbage empty.

    Fullwidth/NFD spellings are the one canonical spelling, never
    a second identity; filler/bidi/noncharacter shapes and
    separator-split secrets never ride (failure-check-c).
    """
    if type(value) is not str or len(value) > max_raw:
        return ""
    from src.common.audit_value import _split_secret, _unsafe
    if any(_unsafe(c, body=body) for c in value):
        return ""
    text = unicodedata.normalize("NFKC", value)
    if body:
        text = "\n".join(
            " ".join(line.split()) for line in text.splitlines())
        text = text.strip()
    else:
        text = " ".join(text.split())
    if not text or len(text) > limit or _split_secret(text):
        return ""
    return text


def failure_text_or_empty(value: Any,
                          limit: int = _MAX_TEXT_CHARS) -> str:
    """Bounded single-line real text only; garbage reads empty."""
    return _judged_text(value, limit)


def failure_space_or_none(value: Any) -> Optional[str]:
    """Canonical single-token Space id; shadow shapes read None."""
    from src.common.audit_value import token_or_none
    return token_or_none(value, _MAX_SPACE_CHARS)


def failure_method_or_none(value: Any, methods: Any) -> Optional[str]:
    from src.common.audit_value import token_or_none
    text = token_or_none(value, _MAX_SPACE_CHARS)
    if text is None:
        return None
    try:
        return text if text in methods else None
    except Exception:
        return None


def _scrub_params(value: Any) -> Any:
    """Drop split-secret/invisible strings anywhere in params."""
    drop = _DROP
    if type(value) is str:
        if not value.strip():
            return value
        # Params are documents, not labels: judge as body so
        # newlines/tabs do not drop the whole string (the
        # single-line judgement read every multiline skill /
        # html / ticket text as unsafe and deleted the param,
        # ci33-skill). Secret/invisible shapes still drop.
        return value if _judged_text(
            value, _MAX_PARAMS_CHARS, body=True,
            max_raw=_MAX_PARAMS_CHARS) else drop
    if isinstance(value, dict):
        out = {}
        for key, item in value.items():
            cleaned = _scrub_params(item)
            if cleaned is not drop:
                out[key] = cleaned
        return out
    if isinstance(value, list):
        return [c for c in (_scrub_params(i) for i in value)
                if c is not drop]
    return value


def failure_params_or_none(
        value: Any, *, max_depth: int = 6,
        max_items: int = 1000) -> Optional[Dict[str, Any]]:
    """Real mapping params, secret-named keys dropped; else None.

    ``None`` params read as the empty mapping (existing contract);
    a bare string or container is garbage, never char-split.
    Only an exact dict crosses: evil mapping hooks never run.
    """
    if value is None:
        return {}
    if type(value) is not dict:
        return None
    cleaned = judged_jsonable(
        dict(value), max_depth=max_depth, max_items=max_items,
        max_string_chars=_MAX_PARAMS_CHARS)
    if not isinstance(cleaned, dict):
        return None
    return _scrub_params(cleaned)


def failure_error_parts(error: Any) -> Dict[str, Any]:
    """Judged error envelope parts; garbage reads neutral defaults.

    Shadow-spelled fields are those fields; exact+shadow
    conflict or an evil mapping reads neutral (failure-check-c).
    """
    neutral = {"name": "Error",
               "message": "model failure core refused",
               "reason": None, "params": {}}
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(
        error, ("name", "message", "reason", "params"))
    if fields is None:
        return neutral
    return {
        "name": failure_text_or_empty(fields.get("name"), 128)
        or "Error",
        "message": failure_text_or_empty(fields.get("message"))
        or "model failure core refused",
        "reason": failure_text_or_empty(fields.get("reason"), 128)
        or None,
        "params": failure_params_or_none(fields.get("params")) or {},
    }


def failure_verdict_text(verdict: Any, key: str) -> str:
    """Bounded label/advice text from a judged verdict; else empty."""
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(verdict, (key,))
    if fields is None:
        return ""
    return failure_text_or_empty(fields.get(key))


def failure_multiline_text_or_empty(value: Any,
                                    limit: int = 10000) -> str:
    """Bounded real prose (newlines kept); garbage reads empty."""
    return _judged_text(value, limit, body=True)


def failure_record_rows(records: Any) -> list:
    """Only exact-dict rows survive, bounded scan/output.

    A bare string/dict/container is garbage and reads as no
    rows; evil mapping subclasses never run hooks and one bad
    row never poisons (failure-check-c).
    """
    if type(records) not in (list, tuple):
        return []
    out = []
    for row in records[:_MAX_ROWS_SCAN]:
        if type(row) is dict:
            out.append(dict(row))
            if len(out) >= _MAX_ROWS_OUT:
                break
    return out


def failure_record_text(record: Any, key: str, default: str = "",
                        limit: int = 200) -> str:
    """Judged bounded text field of a record; garbage reads default."""
    from src.common.audit_value import _shadow_fields
    fields = _shadow_fields(record, (key,))
    if fields is None:
        return default
    return failure_text_or_empty(fields.get(key), limit) or default
