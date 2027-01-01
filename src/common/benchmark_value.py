"""Benchmark residual shape judgement sole authority (benchmark-check).

Judges Python-side shapes around the TS benchmark judgement core:
CLI adapter number facts/verdict decode, run-id lists, baseline/
report identities, tampered run facts, and the dual-engine wrapper
envelope/method/params/response faces. Before this, bool/string
scores read as numbers, a bare-string run_ids widened compare to
single characters, unhashable ids crashed raw, a container envelope
space repr-rode (sensitive fields riding), and container error
name/message repr-rode contract errors. Sizing counts are
eval_value; TS keeps all benchmark judgement. Identity/space/
method/params judgement delegates to quality_value.
"""
from __future__ import annotations
from .enum_value import canonical_enum_or_none

import math
from typing import Any, Optional

from src.common.quality_value import (
    identity_text, method_or_none, params_or_none, space_or_none)
from src.common.failure_value import failure_space_or_none as _failure_space_or_none
from src.common.failure_value import failure_method_or_none as _failure_method_or_none
from src.common.failure_value import failure_params_judged as _failure_params_judged
judged_l10k_space = _failure_space_or_none
judged_l10k_method = _failure_method_or_none
judged_l10k_params = _failure_params_judged

MAX_RUN_IDS = 1000
_SPECIALS = {"nan": float("nan"), "inf": float("inf"),
             "-inf": float("-inf"), "int-zero": 0}


def num_fact(value: Any) -> Any:
    """Typed IPC fact for a real number; bool/string/container refuse."""
    if type(value) not in (int, float):
        raise TypeError("benchmark number must be a real number")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError("invalid benchmark number") from None
    if math.isnan(number):
        return {"special": "nan"}
    if math.isinf(number):
        return {"special": "inf" if number > 0 else "-inf"}
    return number


def num_out(value: Any) -> Any:
    """Decode a verdict number; tampered specials refuse, never KeyError."""
    if type(value) is dict:
        special = value.get("special")
        if isinstance(special, str) and special in _SPECIALS:
            return _SPECIALS[special]
        raise ValueError("invalid benchmark verdict number")
    if type(value) not in (int, float):
        raise TypeError("benchmark verdict number must be a real number")
    try:
        return float(value)
    except OverflowError:
        raise ValueError("invalid benchmark verdict number") from None


def run_ids(value: Any) -> list:
    """Real run-id list; a bare string never widens to characters."""
    if type(value) not in (list, tuple):
        raise ValueError("run_ids must be a list of run identifiers")
    ids = []
    for item in value[:MAX_RUN_IDS]:
        text = identity_text(item)
        if not text:
            raise ValueError("run identifier must be real text")
        ids.append(text)
    return ids


def identity_or_none(value: Any) -> Optional[str]:
    return identity_text(value) or None


def enum_value(value: Any, allowed: Any, name: str) -> str:
    """Enum .value only from a real enum member of the allowed set."""
    raw = canonical_enum_or_none(value, allowed)
    if raw is None:
        raise TypeError(f"benchmark {name} must be a valid enum")
    return raw


def envelope_space(value: Any, global_space: str) -> Optional[str]:
    return space_or_none(value, global_space)


def method(value: Any, methods: Any) -> Optional[str]:
    return method_or_none(value, methods)


def params(value: Any) -> Optional[dict]:
    return params_or_none(value)


def error_parts(response: Any) -> Optional[tuple]:
    """(name, message, reason) judged, or None if not an error face."""
    if type(response) is not dict:
        return ("Error", "benchmark judgement core refused", None)
    if response.get("ok") is True:
        return None
    error = response.get("error")
    if type(error) is not dict:
        return ("Error", "benchmark judgement core refused", None)
    name = identity_text(error.get("name")) or "Error"
    message = identity_text(error.get("message")) \
        or "benchmark judgement core refused"
    reason = identity_text(error.get("reason")) or None
    return name, message, reason


def l10k_error_parts(error: Any) -> dict:
    from src.common.failure_value import fallback_error_parts
    return fallback_error_parts(error, 'l10k benchmark core refused')
