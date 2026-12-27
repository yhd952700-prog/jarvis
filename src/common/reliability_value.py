"""Reliability shape judgement sole authority (reliability-check
2026-12-26, docs/RELIABILITY-CHECK-20261226.md).

Shape judgement for the self-heal watchdog and reliability tracing
faces only: component state/detail/pid/counts, auto-restart state
sets, estop/clock readings, span/tracer names and OTel attribute
values. Circuit/failover/resilience/uptime/metrics/checkpoint/
chaos/deletion/journal judgement stays with its own authority.

Before this, a bare-string ``auto_restart_states="down"`` matched
state ``"d"`` by substring and restarted; a raising estop probe
crashed the whole watchdog and ``"false"`` blocked restarts; a NaN
clock filtered the restart history empty every round so the
bounded-restart budget never exhausted; container state/detail/
pid/counts rode verbatim (repr, token fields) into the report and
ops ledger; unhashable component ids and garbage components
crashed ``check_once``; span attributes as a bare string crashed,
container span/tracer names and non-string attribute keys crashed
span enter/exit, and NaN/inf/unbounded-list attribute values were
fed to the OTel SDK.
"""
from __future__ import annotations

import math
from typing import Any, Dict, Optional, Tuple

STATES = ("ok", "degraded", "down", "unknown")
MAX_DETAIL_CHARS = 500
MAX_IDENTITY_CHARS = 128
MAX_COMPONENTS = 64
MAX_COUNT_ENTRIES = 64
MAX_ATTR_ENTRIES = 64
MAX_ATTR_SEQ = 32
MAX_ATTR_TEXT = 512


def _clean_text(value: Any, cap: int) -> Optional[str]:
    if not isinstance(value, str) or not value.strip() or len(value) > cap:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value


def identity_or(value: Any, fallback: str) -> str:
    """Component/span/tracer identity text, else the fallback."""
    return _clean_text(value, MAX_IDENTITY_CHARS) or fallback


def state_or_unknown(value: Any) -> str:
    if isinstance(value, str) and value.strip().lower() in STATES:
        return value.strip().lower()
    return "unknown"


def detail_text(value: Any) -> str:
    """Probe detail: real text only, single line, bounded."""
    if not isinstance(value, str):
        return ""
    text = "".join(ch if ord(ch) >= 0x20 and ord(ch) != 0x7F else " "
                   for ch in value)
    return text[:MAX_DETAIL_CHARS]


def auto_states(value: Any) -> Tuple[str, ...]:
    """Auto-restart state set; a bare string is ONE state."""
    if isinstance(value, str):
        state = state_or_unknown(value)
        return (state,) if state != "unknown" else ()
    if isinstance(value, (list, tuple, set, frozenset)):
        out = []
        for item in value:
            state = state_or_unknown(item)
            if state != "unknown" and state not in out:
                out.append(state)
        return tuple(out)
    return ()


def estop_active(value: Any) -> bool:
    """Only a real True is an active emergency stop."""
    return value is True


def clock_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) else None


def pid_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 < value <= 2 ** 31 - 1 else None


def counts_or_none(value: Any) -> Optional[Dict[str, int]]:
    if not isinstance(value, dict):
        return None
    out: Dict[str, int] = {}
    for key, item in list(value.items())[:MAX_COUNT_ENTRIES]:
        clean = _clean_text(key, 64)
        if clean is None or isinstance(item, bool) \
                or not isinstance(item, int) or not 0 <= item <= 10 ** 9:
            continue
        out[clean] = item
    return out


def _attr_scalar(value: Any) -> Any:
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if abs(value) <= 10 ** 18 else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return value[:MAX_ATTR_TEXT] if _clean_text(
            value[:MAX_ATTR_TEXT], MAX_ATTR_TEXT) else None
    return None


def otel_attributes(value: Any) -> Dict[str, Any]:
    """OTel-safe attributes: judged keys, finite bounded values."""
    if not isinstance(value, dict):
        return {}
    out: Dict[str, Any] = {}
    for key, item in list(value.items())[:MAX_ATTR_ENTRIES]:
        clean = _clean_text(key, MAX_IDENTITY_CHARS)
        if clean is None:
            continue
        scalar = _attr_scalar(item)
        if scalar is not None:
            out[clean] = scalar
        elif isinstance(item, (list, tuple)) and len(item) <= MAX_ATTR_SEQ:
            seq = [_attr_scalar(x) for x in item]
            if all(x is not None for x in seq):
                out[clean] = seq
    return out
