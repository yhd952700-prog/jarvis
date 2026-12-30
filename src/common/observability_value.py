"""Observability shape sole authority (observability-check 20261226).

Covers the residual observability surfaces not judged by
metrics-check (prometheus labels), tracing-check (OTel spans/logs)
or api-check (api-usage ledger): ``src.observability.models``
(span/metric/event/link/resource shapes), ``store`` (persistence
rows and query shapes) and ``http_latency`` (endpoint label /
status / duration window). Labels and attributes delegate to
``metrics_value`` / ``tracing_value``; this module adds only the
model/store/latency judgements. Garbage is never str()-ified into
a span, metric or store file, sensitive attribute values never
ride, one bad stored row never wipes the store, and latency
garbage never crashes the request path or poisons the snapshot.
Judgement only: storage/aggregation stay with their callers.
"""
from __future__ import annotations

import math
import uuid
from typing import Any, Optional

from .metrics_value import label as _label
from .metrics_value import status_code_or_none
from .tracing_value import attributes as _attributes
from .tracing_value import name as _name
from .tracing_value import trace_id_or_none

MAX_NAME = 128
MAX_ENDPOINT = 256
MAX_POINTS = 10000
MAX_DROPPED = 10 ** 9
# Nanosecond epoch sanity cap (~year 33658); beyond reads garbage.
MAX_TIMESTAMP_NS = 10 ** 21
MAX_DURATION_SECONDS = 7 * 24 * 3600.0

SPAN_KINDS = frozenset({
    "unknown", "internal", "server", "client", "producer", "consumer",
})
SPAN_STATUSES = frozenset({"unspecified", "ok", "error", "cancelled"})
METRIC_KINDS = frozenset({"gauge", "counter", "histogram", "summary"})
TEMPORALITIES = frozenset({"delta", "cumulative"})
METRIC_TYPES = frozenset({"double", "int"})
ATTRIBUTE_TYPES = frozenset({
    "string", "int", "bool", "dbl",
    "string_array", "int_array", "dbl_array", "bool_array",
})


def span_id(value: Any) -> str:
    """Real bounded id only; garbage/missing mints a fresh uuid
    (the pre-existing missing-id behaviour), never rides repr."""
    judged = trace_id_or_none(value)
    return judged if judged else str(uuid.uuid4())


def optional_id(value: Any) -> Optional[str]:
    return trace_id_or_none(value)


def model_name(value: Any, default: str = "") -> str:
    return _name(value, default)


def kind(value: Any) -> str:
    return value if isinstance(value, str) and value in SPAN_KINDS \
        else "internal"


def status(value: Any) -> str:
    return value if isinstance(value, str) and value in SPAN_STATUSES \
        else "unspecified"


def timestamp_ns_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= MAX_TIMESTAMP_NS else None


def dropped_count(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return min(max(value, 0), MAX_DROPPED)


def attributes(value: Any) -> dict:
    return _attributes(value)


def trace_state_or_none(value: Any) -> Optional[str]:
    judged = _label(value, "", MAX_NAME)
    return judged or None


def trace_flags(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0x01
    return value & 0xFF


def metric_name(value: Any) -> str:
    return _name(value, "unknown")


def metric_text(value: Any) -> str:
    return _label(value, "", MAX_NAME)


def metric_kind(value: Any) -> str:
    return value if isinstance(value, str) and value in METRIC_KINDS \
        else "gauge"


def temporality(value: Any) -> str:
    return value if isinstance(value, str) and value in TEMPORALITIES \
        else "delta"


def metric_type(value: Any) -> str:
    return value if isinstance(value, str) and value in METRIC_TYPES \
        else "double"


def attribute_type(value: Any) -> str:
    return value if isinstance(value, str) and value in ATTRIBUTE_TYPES \
        else "string"


def point_value_or_none(value: Any) -> Optional[float]:
    """Finite real observation only; NaN/inf/string/bool/container
    read as no observation, never a poisoned data point."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    return number if math.isfinite(number) else None


_PLACEHOLDER = None  # compiled lazily in endpoint_label


def endpoint_label(value: Any, unmatched: str) -> str:
    """Route-template label: real single-line bounded path text
    only; container/CRLF/surrogate/overlong folds to unmatched so
    a forged template cannot inject into exposition or logs.

    ci-cluster shard32: the generic label judge refuses text
    ending in ``}`` (wrapped-identity spelling), so every route
    template ending in a placeholder (``/v1/goals/{id}``) folded
    to unmatched -- the exact templates this label exists for,
    and CI test_http_latency_garbage_never_crashes_or_poisons
    red.  Validate the template grammar here instead: literal
    segments still pass the generic judge (secret-shaped literal
    folds), placeholders are ``{name}`` / ``{name:converter}``
    only, and malformed braces/query/fragment/backslash fold.
    """
    global _PLACEHOLDER
    if type(value) is not str or not value \
            or len(value) > MAX_ENDPOINT \
            or value != value.strip() \
            or not value.startswith("/") \
            or "//" in value \
            or any(ch in value for ch in "\\?# \t\r\n"):
        return unmatched
    if value == "/":
        return value
    if _PLACEHOLDER is None:
        import re
        _PLACEHOLDER = re.compile(
            r"\{[A-Za-z_][A-Za-z0-9_]*(?::[a-z]+)?\}")
    literal_parts = []
    body = value[1:-1] if value.endswith("/") else value[1:]
    for segment in body.split("/"):
        if not segment:
            return unmatched
        rest = _PLACEHOLDER.sub("", segment)
        if "{" in rest or "}" in rest:
            return unmatched
        if rest and not all(
                ch.isascii() and (ch.isalnum() or ch in "._~!$&'()*+,;=:@%-")
                for ch in rest):
            return unmatched
        literal_parts.append(rest)
    # Literal text (placeholders removed) must still pass the
    # generic judge: a secret-shaped literal segment folds even
    # beside a well-formed placeholder.  Pure-placeholder
    # templates have no literal text to judge.
    literal = "/".join(part for part in literal_parts if part)
    if literal and not _label("/" + literal, "", MAX_ENDPOINT):
        return unmatched
    return value


def status_class(value: Any) -> str:
    code = status_code_or_none(value)
    return f"{code // 100}xx" if code is not None else "other"


def duration_seconds_or_none(value: Any) -> Optional[float]:
    number = point_value_or_none(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_DURATION_SECONDS)


def hook_or_none(value: Any) -> Any:
    """Registered metrics hook: callable or None only; garbage
    reads unwired instead of crashing the middleware call.
    Judgement delegates to callback_value (sole hook authority)."""
    from .callback_value import hook_or_none as _judged

    return _judged(value)
