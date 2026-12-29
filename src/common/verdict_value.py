"""Verdict shape judgement sole authority (verdict-check 2026-12-27).

First batch: container/huge space, unhashable/unknown method,
bare/secret params, non-mapping response/error, raw exception
echo, garbage envelope touching sidecar, non-mapping outcome.
Continuation c: evil method containers ran hooks, non-bool
ok rode the envelope, bidi/invisible refusal text rode, and
reserved placeholder spaces (null/none/undefined/n/a) rode.
Continuation b (shadow/invisible/consistency): a fullwidth
space/method was a second identity beside the canonical one,
homoglyph/filler/noncharacter/pure-punctuation/reserved spaces
rode, separator-split secrets rode params (nested/list too)
and error text, -0.0 rode params, shadow ok/error/name/reason/
message/outcome fields hid the true value, ok beside error
read success, and a shadow-spelled typed refusal was lost.
Garbage fails closed; judgement delegates to failure_value,
audit_value (token/shadow-fields/split-secret) and
principal_names (shadow fold) -- no second copy. The TS
verdict core and result/criteria handling are not redone.
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = [
    "judged_verdict_envelope",
    "judged_verdict_method",
    "judged_verdict_outcome",
    "judged_verdict_params",
    "judged_verdict_refusal",
    "judged_verdict_space",
    "verdict_error_parts",
]

_RESERVED = ("__unassigned__", "null", "none", "undefined", "n/a")
_RESERVED_PREFIXES = ("role:", "principal:", "human:")


def judged_verdict_space(value: Any) -> Optional[str]:
    """Canonical bounded Space token; shadow/reserved garbage None.

    Fullwidth/NFD spellings are the canonical Space (one
    identity); homoglyph/filler/noncharacter/pure-punctuation/
    reserved spellings refuse. ``global_legacy`` itself is the
    legitimate envelope bucket and stays."""
    from src.common.audit_value import token_or_none
    from src.common.principal_names import shadow_fold_text

    text = token_or_none(value, 128)
    if text is None:
        return None
    squashed = "".join(shadow_fold_text(text).split()).casefold()
    if squashed in _RESERVED or squashed.startswith(_RESERVED_PREFIXES):
        return None
    return text


def judged_verdict_method(value: Any, methods: Any) -> Optional[str]:
    """Exact or shadow spelling reads the true method."""
    if type(value) is not str or len(value) > 128:
        return None
    if type(methods) not in (list, tuple, set, frozenset):
        return None
    known = [m for m in methods if type(m) is str]
    if value in known:
        return value
    from src.common.principal_names import shadow_fold_text

    folded = shadow_fold_text(value)
    hits = [m for m in known if shadow_fold_text(m) == folded]
    return hits[0] if len(hits) == 1 else None


def _clean(value: Any) -> Any:
    """Drop split-secret/invisible strings; -0.0 normalizes."""
    from src.common.audit_value import _split_secret, _unsafe

    if type(value) is str:
        if _split_secret(value) or any(_unsafe(c) for c in value):
            return None
        return value
    if type(value) is float:
        return 0.0 if value == 0.0 else value
    if type(value) is dict:
        out = {}
        for key, item in value.items():
            cleaned = _clean(item)
            if cleaned is not None or item is None:
                out[key] = cleaned
        return out
    if type(value) is list:
        return [c for c in (_clean(v) for v in value) if c is not None]
    return value


def judged_verdict_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None.

    Split-secret/invisible string values (nested/list too)
    drop, -0.0 normalizes (continuation b)."""
    from src.common.failure_value import failure_params_or_none

    params = failure_params_or_none(value)
    if params is None:
        return None
    cleaned = _clean(params)
    return cleaned if type(cleaned) is dict else None


def verdict_error_parts(error: Any) -> dict:
    """Judged error parts; shadow fields read true, secrets drop."""
    from src.common.audit_value import _shadow_fields, _split_secret
    from src.common.failure_value import failure_error_parts

    fields = _shadow_fields(
        error, ("name", "message", "reason", "params"))
    parts = failure_error_parts(fields if fields is not None else error)
    for key in ("name", "message", "reason"):
        text = parts.get(key)
        if type(text) is str and _split_secret(text):
            parts[key] = None if key == "reason" else (
                "Error" if key == "name"
                else "verification verdict core refused")
    if parts["message"] == "model failure core refused":
        parts["message"] = "verification verdict core refused"
    return parts


def judged_verdict_envelope(response: Any) -> Optional[dict]:
    """Envelope fields by exact/shadow spelling; conflict garbage.

    ok beside a present error is malformed, never success."""
    from src.common.audit_value import judged_envelope_fields

    fields = judged_envelope_fields(
        response, ("ok", "result", "error"))
    if fields is None or type(fields.get("ok")) is not bool:
        return None
    if fields["ok"] is True:
        if "result" not in fields \
                or fields.get("error") is not None:
            return None
    elif "error" not in fields:
        return None
    return fields


def judged_verdict_outcome(outcome: Any) -> tuple:
    """(ok, result) from sidecar outcome; shadow field reads true."""
    from src.common.audit_value import _shadow_fields

    fields = _shadow_fields(outcome, ("outcome",))
    if fields is None or "outcome" not in fields:
        return False, None
    return True, fields["outcome"]


def judged_verdict_refusal(message: Any) -> Optional[tuple]:
    """(reason, message) from a typed refusal spelling, else None.

    A shadow-spelled core name is that refusal; split-secret
    reason/message never ride."""
    import re

    from src.common.audit_value import _split_secret, _unsafe
    from src.common.principal_names import shadow_fold_text

    if type(message) is not str or len(message) > 4096:
        return None
    if any(_unsafe(c) for c in message if c != "\n"):
        return None
    match = re.match(r"^(\S+?)(?:\[([^\]]+)\])?: (.*)$", message, re.S)
    if not match:
        return None
    if shadow_fold_text(match.group(1)) != shadow_fold_text(
            "VerificationVerdictCoreError"):
        return None
    reason, text = match.group(2), match.group(3)
    if reason is not None and _split_secret(reason):
        return None
    if _split_secret(text):
        text = "verification verdict core refused"
    return reason, text
