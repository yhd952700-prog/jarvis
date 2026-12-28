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
from collections.abc import Mapping
from typing import Any, Optional

from src.common.quality_value import (
    identity_text, method_or_none, params_or_none, space_or_none)

MAX_RUN_IDS = 1000
_SPECIALS = {"nan": float("nan"), "inf": float("inf"),
             "-inf": float("-inf"), "int-zero": 0}


def num_fact(value: Any) -> Any:
    """Typed IPC fact for a real number; bool/string/container refuse."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("benchmark number must be a real number")
    number = float(value)
    if math.isnan(number):
        return {"special": "nan"}
    if math.isinf(number):
        return {"special": "inf" if number > 0 else "-inf"}
    return number


def num_out(value: Any) -> Any:
    """Decode a verdict number; tampered specials refuse, never KeyError."""
    if isinstance(value, Mapping):
        special = value.get("special")
        if isinstance(special, str) and special in _SPECIALS:
            return _SPECIALS[special]
        raise ValueError("invalid benchmark verdict number")
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError("benchmark verdict number must be a real number")
    return float(value)


def run_ids(value: Any) -> list:
    """Real run-id list; a bare string never widens to characters."""
    if not isinstance(value, (list, tuple)):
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
    if not isinstance(response, Mapping):
        return ("Error", "benchmark judgement core refused", None)
    if response.get("ok") is True:
        return None
    error = response.get("error")
    if not isinstance(error, Mapping):
        return ("Error", "benchmark judgement core refused", None)
    name = identity_text(error.get("name")) or "Error"
    message = identity_text(error.get("message")) \
        or "benchmark judgement core refused"
    reason = identity_text(error.get("reason")) or None
    return name, message, reason


def judged_l10k_space(value: Any) -> Optional[str]:
    """Bounded single-token l10k envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_l10k_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_l10k_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def l10k_error_parts(error: Any) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "l10k benchmark core refused"
    return parts
