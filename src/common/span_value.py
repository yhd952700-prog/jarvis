"""Span shape sole authority (span-check 20261227).

Residual reliability-span shapes: stored attributes, set_attribute,
add_event, record_exception, set_status, enter/exit lifecycle and
tampered start/duration. Attribute judgement delegates to
tracing_value (sensitive values redacted, containers/NaN dropped);
garbage never rides a span/log/exporter and observability garbage
never crashes the business path. Judgement only.
"""
from __future__ import annotations

import math
from typing import Any, Optional

from . import tracing_value as _tv

MAX_DURATION_S = 7 * 24 * 3600.0


def name(value: Any, default: str) -> str:
    """Span/tracer name: dotted instrumentation names are legitimate
    (jarvis.custom); judgement delegates to tracing_value per
    segment, never the strict component/principal identity used for
    watchdog restart budgets (jarvis.* is a namespace there, a plain
    instrumentation scope here)."""
    if type(value) is str and "." in value and len(value) <= 128:
        segments = value.split(".")
        if 1 < len(segments) <= 8 and all(
                seg and _tv.name(seg, "") == seg
                and not any(ch.isspace() or ch in "/\\:" for ch in seg)
                for seg in segments):
            return value
        return _tv.name(None, default)
    return _tv.name(value, default)


def attributes(value: Any) -> dict:
    return _tv.attributes(value)


def attribute_pair(key: Any, value: Any) -> dict:
    return _tv.attributes({key: value}) if isinstance(key, str) else {}


def event_name(value: Any) -> Optional[str]:
    judged = _tv.name(value, "")
    return judged or None


def is_exception(value: Any) -> bool:
    return isinstance(value, BaseException)


def status_ok(value: Any) -> bool:
    # Real OTel Status objects pass by type name; plain text codes
    # pass; containers/garbage never reach the SDK.
    if isinstance(value, str):
        return value.strip().lower() in ("ok", "error", "unset")
    return type(value).__name__ == "Status"


def duration_s(start: Any, end: Any) -> float:
    for v in (start, end):
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            return 0.0
        if not math.isfinite(float(v)):
            return 0.0
    delta = float(end) - float(start)
    if delta < 0:
        return 0.0
    return min(delta, MAX_DURATION_S)
