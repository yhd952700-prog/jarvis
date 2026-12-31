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
delegates to experiment_value, generic cleaning to export_value.
"""
from __future__ import annotations

import json
import math
import pathlib
from typing import Any, Optional

from src.common import experiment_value as ev

__all__ = [
    "command_argv", "decision_or_raise", "golden_decision",
    "metric_body", "record_details", "store_rows", "status_or_none", "status_text",
    "store_path_or_none", "timeout_body",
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
    if value is None or (type(value) is str and value == ""):
        return None
    if type(value) in (pathlib.Path, pathlib.PosixPath,
                       pathlib.WindowsPath):
        value = str(value)
    # Exact text only: an evil PathLike __fspath__ never runs, and a
    # secret-shaped/bidi path never rides logs or the store face.
    if type(value) is not str or ev.text(value) != value or not value or len(value) > 4096:
        raise ValueError("store_path must be real path text")
    return value


def metric_body(value: Any, name: str = "metric") -> float:
    """HTTP metric: real finite int/float only, never bool/string
    coercion (pydantic would turn True/"1.5"/inf into a metric)."""
    if type(value) not in (int, float):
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
    if type(value) is not list or not value or len(value) > MAX_ARGV:
        raise ValueError("command must be a non-empty argv list")
    out = []
    for item in value:
        text = ev.text(item)
        if not text or text != item:
            raise ValueError("command entries must be real text")
        out.append(text)
    return out


def golden_decision(decision: Any) -> tuple:
    """(allowed, judged_dict): only real True with a known state
    allows; garbage/evil hooks read blocked/unknown, never crash
    or echo, never truthy-allowed."""
    try:
        allowed = getattr(decision, "allowed", None) is True
        state = getattr(decision, "state", None)
    except Exception:
        return False, {"allowed": False, "state": "unknown"}
    if type(state) is not str or state not in _GOLDEN_STATES:
        allowed, state = False, "unknown"
    else:
        state = next(s for s in _GOLDEN_STATES if s == state)
    raw = {}
    try:
        to_dict = getattr(decision, "to_dict", None)
        candidate = to_dict() if callable(to_dict) else None
    except Exception:
        candidate = None
    if type(candidate) is dict:
        raw = candidate
    cleaned = ev.bounded_clean(dict(raw))
    if type(cleaned) is not dict:
        cleaned = {}
    cleaned["allowed"] = allowed
    cleaned["state"] = state
    return allowed, cleaned


def store_rows(text: Any) -> list:
    """Stored rows: duplicate keys reject the whole file (a later
    fake APPLIED row must not last-wins), while NaN/Infinity legacy
    values parse and are judged per row downstream."""
    if type(text) is not str:
        return []

    def no_duplicates(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate key")
            out[key] = value
        return out

    try:
        rows = json.loads(text, object_pairs_hook=no_duplicates)
    except (ValueError, RecursionError):
        return []
    return rows if type(rows) is list else []


def decision_or_raise(value: Any) -> str:
    """Gate decision: exact approved/rejected text only (an evil
    strip()/lower() must never turn rejected into approved)."""
    cleaned = ev.text(value, "")
    if type(value) is not str or cleaned != value:
        raise ValueError("unknown decision")
    decision = cleaned.strip().lower()
    if decision not in ("approved", "rejected"):
        raise ValueError("unknown decision")
    return decision


def record_details(details: dict) -> dict:
    """Ledger details cleaned/bounded/sensitive-masked before the
    chain hash, so replay verifies the record as stored."""
    if type(details) is not dict:
        return {}
    cleaned = ev.bounded_clean(dict(details))
    return cleaned if type(cleaned) is dict else {}
