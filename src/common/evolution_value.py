"""Evolution residual shape judgement sole authority
(evolution-check 20261226).

experiment-check judged the experiment lifecycle shapes, but the
gateway bodies still coerced garbage before the engine could judge
it (owner_approved=1/"true" became real owner approval for the
HIGH tier, inf/nan/bool/string metrics and inf/negative rehearse
timeouts passed), a container store_path crashed engine
construction, duplicate stored ids overwrote the original row, a
raising deploy-gate creator crashed deploy instead of failing
closed, a garbage golden decision (allowed="false") allowed
deploy, and one tampered status crashed the whole list read.
This module only judges shapes, fail-closed; lifecycle judgement
delegates to experiment_value, generic cleaning to mlops_value.
"""
from __future__ import annotations

import math
import os
from typing import Any, Optional

from src.common import experiment_value as ev
from src.common import mlops_value as mv

__all__ = [
    "command_argv", "golden_decision", "metric_body", "record_details",
    "status_or_none", "status_text", "store_path_or_none",
    "timeout_body",
]

MAX_ARGV = 128
MAX_TIMEOUT = 86_400.0
_GOLDEN_STATES = ("passed", "blocked", "no_baseline", "unknown")


def status_or_none(value: Any, enum_cls: Any) -> Optional[Any]:
    """Judged status member or None (tampered reads unknown)."""
    try:
        return ev.status_or_raise(value, enum_cls)
    except ValueError:
        return None


def status_text(value: Any, enum_cls: Any) -> str:
    member = status_or_none(value, enum_cls)
    return member.value if member is not None else "unknown"


def store_path_or_none(value: Any) -> Optional[str]:
    """Real store path text or None; garbage raises human ValueError
    (an int would be read by open() as a file descriptor)."""
    if value is None:
        return None
    if isinstance(value, os.PathLike):
        value = os.fspath(value)
    if not isinstance(value, str):
        raise ValueError("store_path must be real path text")
    return value or None


def metric_body(value: Any, name: str = "metric") -> float:
    """HTTP metric: real finite int/float only, never bool/string
    coercion (pydantic would turn True/"1.5"/inf into a metric)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a real finite number")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a real finite number")
    return number


def timeout_body(value: Any) -> float:
    number = metric_body(value, "timeout_seconds")
    if number <= 0 or number > MAX_TIMEOUT:
        raise ValueError(
            f"timeout_seconds must be within (0, {int(MAX_TIMEOUT)}]")
    return number


def command_argv(value: Any) -> list:
    """Rehearse argv: bounded list of real text, never containers."""
    if not isinstance(value, list) or not value \
            or len(value) > MAX_ARGV:
        raise ValueError("command must be a non-empty argv list")
    out = []
    for item in value:
        text = mv.text(item)
        if not text:
            raise ValueError("command entries must be real text")
        out.append(text)
    return out


def golden_decision(decision: Any) -> tuple:
    """(allowed, judged_dict): only real True with a known state
    allows; garbage reads blocked/unknown, never truthy-allowed."""
    allowed = getattr(decision, "allowed", None) is True
    state = getattr(decision, "state", None)
    if state not in _GOLDEN_STATES:
        allowed, state = False, "unknown"
    raw = {}
    to_dict = getattr(decision, "to_dict", None)
    if callable(to_dict):
        try:
            candidate = to_dict()
        except Exception:
            candidate = None
        if isinstance(candidate, dict):
            raw = candidate
    cleaned = mv.clean_value(dict(raw))
    if not isinstance(cleaned, dict):
        cleaned = {}
    cleaned["allowed"] = allowed
    cleaned["state"] = state
    return allowed, cleaned


def record_details(details: dict) -> dict:
    """Ledger details cleaned/bounded/sensitive-masked before the
    chain hash, so replay verifies the record as stored."""
    cleaned = mv.clean_value(dict(details))
    return cleaned if isinstance(cleaned, dict) else {}
