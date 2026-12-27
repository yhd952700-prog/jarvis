"""Codec shape judgement sole authority (codec-check 20261227).

Residual codec surfaces trusted tampered shapes: the base64
authority stringified garbage (``None`` decoded as the text
"None", containers/ints likewise) and silently stripped unicode
whitespace contrary to its ASCII contract, and the dual-engine
text-decode adapter stringified a container Space (secret
included) into the IPC envelope, crashed on an unhashable
method, rode bare/secret params into the request, crashed
unwrap on non-mapping response/error while container error
reprs rode into the raised error, echoed transport/sidecar
exception text, crashed on a missing sidecar outcome, and the
caller backfilled verdicts unjudged -- ``return_empty`` for
nonempty input, ``return_text`` after a failed decode (returning
None), garbage actions falling through, extra secret keys
riding.  Garbage now fails closed: only exact base64 text/bytes
and exact TS verdicts consistent with the staged facts cross,
envelope/params/error judgement delegates to ``failure_value``.
JSON codec (json-check), llm-json parsing (parse-check), atomic
JSON and the TS judgement core itself are not redone.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from .failure_value import (
    failure_error_parts,
    failure_method_or_none,
    failure_params_or_none,
    failure_space_or_none,
)

__all__ = [
    "codec_b64_compact_or_none",
    "codec_b64_raw_or_none",
    "codec_envelope_space",
    "codec_error_parts",
    "codec_method_or_none",
    "codec_params_or_none",
    "codec_space_or_none",
    "codec_verdict_or_none",
]

GLOBAL_SPACE = "global_legacy"
_ASCII_WS = " \t\n\r\v\f"

_REASON_MESSAGES = {
    "space_mismatch":
        "payload space does not match the signed envelope space",
    "space_missing": "space_id is required",
    "unknown_method": "unknown text decode method",
    "unknown_phase": "unknown text decode phase",
    "bad_facts": "text decode facts are invalid",
}


def codec_b64_compact_or_none(value: Any) -> Optional[str]:
    """Exact base64 text/bytes, ASCII whitespace only stripped.

    Garbage (None/int/container/bool, non-ASCII bytes, unicode
    whitespace) reads None; subclass hooks never run.
    """
    if type(value) is str:
        text = str.__getitem__(value, slice(None))
    elif type(value) in (bytes, bytearray):
        raw = bytes.__getitem__(bytes(value), slice(None)) \
            if type(value) is bytes else bytes(value)
        try:
            text = raw.decode("ascii")
        except UnicodeDecodeError:
            return None
    else:
        return None
    compact = "".join(c for c in text if c not in _ASCII_WS)
    return compact if compact.isascii() else None


def codec_b64_raw_or_none(value: Any) -> Optional[bytes]:
    """Exact bytes/bytearray copy for encoding; garbage reads None."""
    if type(value) is bytes:
        return bytes.__getitem__(value, slice(None))
    if type(value) is bytearray:
        return bytes(value)
    return None


def codec_envelope_space(value: Any) -> str:
    """Bounded single-token Space; garbage reads global bucket."""
    return failure_space_or_none(value) or GLOBAL_SPACE


def codec_space_or_none(value: Any) -> Optional[str]:
    return failure_space_or_none(value)


def codec_method_or_none(value: Any, methods: Any) -> Optional[str]:
    return failure_method_or_none(value, methods)


def codec_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    return failure_params_or_none(value)


def codec_error_parts(error: Any) -> Dict[str, Any]:
    """Judged refusal parts; message fixed per known reason.

    TS unknown_method/unknown_phase messages echo the supplied
    name, so a supplied message never rides.
    """
    parts = failure_error_parts(error)
    reason = parts["reason"]
    if reason not in _REASON_MESSAGES:
        return {"name": "Error",
                "message": "text decode core refused",
                "reason": None, "params": {}}
    return {"name": parts["name"],
            "message": _REASON_MESSAGES[reason],
            "reason": reason, "params": parts["params"]}


def _bool_fact(params: Dict[str, Any], key: str) -> Optional[bool]:
    value = dict.get(params, key)
    return value if type(value) is bool else None


def _source_fact(params: Dict[str, Any]) -> Optional[str]:
    value = dict.get(params, "error_source")
    if value is None:
        return None
    if type(value) is str and value:
        return value
    return ""  # garbage marker, never a real source


def _expected(params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Exact TS verdict for the staged facts, or None if the
    facts themselves are garbage (TS would refuse bad_facts)."""
    phase = dict.get(params, "phase")
    if type(phase) is not str:
        return None
    source = _source_fact(params)
    if source == "":
        return None
    if phase == "empty":
        if source:
            return {"action": "raise", "source": source}
        empty = _bool_fact(params, "empty")
        if empty is None:
            return None
        return {"action": "return_empty" if empty else "next_bom"}
    if phase == "bom":
        if source:
            return {"action": "raise", "source": source}
        le = _bool_fact(params, "bom_le")
        if le is None:
            return None
        if le:
            return {"action": "bom_decode"}
        be = _bool_fact(params, "bom_be")
        if be is None:
            return None
        return {"action": "bom_decode" if be else "next_utf8"}
    if phase in ("bom_decode", "utf8", "detect_decode", "gb18030"):
        ok = _bool_fact(params, "ok")
        if ok is None:
            return None
        if ok:
            return {"action": "return_text"}
        kind = dict.get(params, "error_kind")
        if kind not in ("unicode", "lookup", "other") or not source:
            return None
        if phase == "bom_decode":
            return {"action": "refuse_utf16", "source": source} \
                if kind == "unicode" \
                else {"action": "raise", "source": source}
        if phase == "utf8":
            return {"action": "next_detect_gate"} \
                if kind == "unicode" \
                else {"action": "raise", "source": source}
        if phase == "detect_decode":
            return {"action": "next_gb18030"} \
                if kind in ("unicode", "lookup") \
                else {"action": "raise", "source": source}
        return {"action": "refuse_unrecognized", "source": source} \
            if kind == "unicode" \
            else {"action": "raise", "source": source}
    if phase == "detect_gate":
        if source:
            return {"action": "raise", "source": source}
        length = dict.get(params, "length")
        if type(length) is not int or length < 0:
            return None
        return {"action": "detect" if length >= 32
                else "next_gb18030"}
    if phase == "detect":
        if source:
            return {"action": "raise", "source": source}
        present = _bool_fact(params, "present")
        if present is None:
            return None
        if not present:
            return {"action": "next_gb18030"}
        chaos_le = _bool_fact(params, "chaos_le")
        if chaos_le is None:
            return None
        return {"action": "detect_decode" if chaos_le
                else "next_gb18030"}
    return None


def codec_verdict_or_none(
        params: Any, verdict: Any) -> Optional[Dict[str, Any]]:
    """Only the exact TS verdict consistent with staged facts."""
    if type(params) is not dict or type(verdict) is not dict:
        return None
    expected = _expected(params)
    if expected is None:
        return None
    if set(dict.keys(verdict)) != set(expected):
        return None
    for key, want in expected.items():
        got = dict.get(verdict, key)
        if type(got) is not str or got != want:
            return None
    return dict(expected)
