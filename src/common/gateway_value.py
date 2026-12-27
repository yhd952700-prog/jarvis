"""Shape judgement for gateway middleware boundaries (gateway-check b).

Sole authority for the ASGI scope/message, log-label, threshold,
prefix, load-shed signal and shed-reason shapes judged by
``src.gateway.request_timing`` / ``http_limits`` / ``load_shed``
and the residual gateway middleware in ``main`` / ``view_as`` /
``licensing.middleware`` (gateway-check c).
Middleware sits in front of every request: a garbage shape must
never crash the request, forge a log line, widen a body limit, or
disable slow-request / load-shed signalling. Garbage reads as the
safe default, an unknown label, or passthrough -- never a repr.
"""
from __future__ import annotations

import math
import re
from typing import Any, Iterable, Optional, Tuple

_METHOD_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")
_MAX_PATH = 2048
_MAX_PREFIXES = 64
SHED_REASONS = ("in_flight", "queue_depth", "rss")
DEFAULT_SLOW_THRESHOLD_S = 2.0


def _clean_text(value: Any, *, limit: int) -> Optional[str]:
    if not isinstance(value, str) or not value or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    return value


def scope_or_none(value: Any) -> Optional[dict]:
    """ASGI scope only when it is a real dict; garbage passes through."""
    return value if isinstance(value, dict) else None


def method_label(value: Any, default: str = "") -> str:
    text = _clean_text(value.strip() if isinstance(value, str) else value,
                       limit=32)
    if text is None:
        return default
    upper = text.upper()
    return upper if _METHOD_RE.match(upper) else default


def path_label(value: Any, default: str = "") -> str:
    """Log/classify-safe path: single line, no query/fragment tail."""
    text = _clean_text(value, limit=_MAX_PATH)
    if text is None:
        return default
    # A raw query can carry ids/tokens; ASGI path never includes it.
    text = text.split("?", 1)[0].split("#", 1)[0]
    if any(ch.isspace() for ch in text):
        return default
    return text or default


def threshold_or_default(value: Any,
                         default: float = DEFAULT_SLOW_THRESHOLD_S) -> float:
    """Slow-request threshold: finite, non-negative, else the default.

    NaN/inf would silently disable slow logging forever; a negative
    threshold logs every request. Numeric strings keep the old
    ``float()`` contract; bool is never a threshold.
    """
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number) or number < 0:
        return default
    return min(number, 3600.0)


def status_or_zero(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value if 100 <= value <= 999 else 0


def message_type(value: Any) -> str:
    if not isinstance(value, dict):
        return ""
    text = _clean_text(value.get("type"), limit=64)
    return text or ""


def body_count(value: Any) -> Optional[int]:
    """Byte count of an ASGI request body; None when uncountable.

    A str body is counted (never waved past the cap); a container
    body is uncountable and the caller fails closed.
    """
    if isinstance(value, (bytes, bytearray, memoryview)):
        return len(value)
    if isinstance(value, str):
        return len(value.encode("utf-8", errors="ignore"))
    if value is None:
        return 0
    return None


def prefixes_or_default(value: Any,
                        default: Tuple[str, ...]) -> Tuple[str, ...]:
    """Path prefixes: a bare string is ONE prefix, never split per letter.

    Garbage entries are skipped; nothing usable reads as the shipped
    default (the old ``value or default`` contract), never as an
    empty set that would silently change which cap applies.
    """
    if isinstance(value, str):
        entries: Iterable[Any] = [value]
    elif value is None or isinstance(value, (bytes, dict)):
        entries = []
    else:
        try:
            entries = list(value)
        except Exception:  # noqa: BLE001 - garbage iterable reads default
            entries = []
    prefixes = []
    for entry in list(entries)[:_MAX_PREFIXES]:
        text = path_label(entry)
        if text.startswith("/") and text not in prefixes:
            prefixes.append(text)
    return tuple(prefixes) if prefixes else tuple(default)


def int_or_default(value: Any, default: int, *, low: int,
                   high: int = 2**63 - 1) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(low, min(value, high))


def factor_or_default(value: Any, default: float = 0.8) -> float:
    if isinstance(value, bool):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number):
        return default
    return min(1.0, max(0.0, number))


def signal_count(value: Any) -> Optional[int]:
    """Load signal reading; garbage/NaN/inf reads as no signal."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return max(0, int(value))


def shed_reason(value: Any) -> str:
    return value if value in SHED_REASONS else "unknown"


def retry_after_seconds(value: Any, default: int = 1) -> int:
    """Retry-After header value: bounded true int, garbage reads default.

    A container/non-ASCII retry value used to crash the shed response
    on ``str(...).encode("ascii")`` -- the 503 itself became a 500.
    """
    return int_or_default(value, default, low=1, high=3600)


def shed_verdict(value: Any) -> Tuple[bool, str]:
    """Load-shed verdict: only a true True sheds, reason whitelisted."""
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return (False, "unknown")
    shed, reason = value
    return (shed is True, shed_reason(reason))


def license_verdict_parts(value: Any) -> Tuple[bool, str, str]:
    """License verdict: only a true True allows (gateway-check c).

    ``allowed="false"`` / ``1`` used to read as allowed; a non-dict
    verdict/status crashed the gate; container status/reason rode
    into the 403 body as repr. Garbage fails closed with neutral
    labels, never a repr.
    """
    if not isinstance(value, dict):
        return (False, "invalid", "许可证无效")
    status = value.get("status")
    if not isinstance(status, dict):
        status = {}
    label = _clean_text(status.get("status"), limit=64) or "invalid"
    reason = _clean_text(status.get("reason"), limit=200) or "许可证无效"
    return (value.get("allowed") is True, label, reason)


GUARD_METHODS = frozenset({"POST", "PUT", "PATCH"})


def guard_method(value: Any) -> str:
    """Body-guard method: judged label in the guard set, else "".

    An unhashable method (list/dict) used to crash the JSON /
    preflight guards on ``method not in frozenset`` -- every such
    request became a 500 in front of the whole gateway.
    """
    label = method_label(value)
    return label if label in GUARD_METHODS else ""


def route_cache_key(scope: Any) -> Optional[Tuple[str, str]]:
    """Preflight route cache key from judged labels only.

    The old ``(str(method), str(path))`` key stored a container
    repr (secret included) in an unbounded cache; garbage reads
    as no key and is never cached.
    """
    clean = scope_or_none(scope)
    if clean is None:
        return None
    method = method_label(clean.get("method"))
    path = path_label(clean.get("path"))
    if not method or not path:
        return None
    return (method, path)


def field_name_label(value: Any) -> str:
    """Required-field name/alias: bounded single-line text or ""."""
    return _clean_text(value, limit=128) or ""


def rate_verdict(value: Any) -> Tuple[bool, dict]:
    """Rate-limit verdict: only a true True allows (middleware-check).

    ``allowed="false"`` / ``1`` used to pass the middleware (fake
    allow); a non-dict info crashed the 429 log path on
    ``int(info.get(...))``. Garbage fails closed as limited with
    empty info, never a repr.
    """
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return (False, {})
    allowed, info = value
    return (allowed is True, info if isinstance(info, dict) else {})


def info_count(info: Any, key: str) -> int:
    """Bounded count from limiter info for logs; garbage reads 0."""
    if not isinstance(info, dict):
        return 0
    return int_or_default(info.get(key), 0, low=0, high=10**9)


def transport_configured(value: Any) -> bool:
    """Real-transport opt-in: dict with true True + bounded endpoint."""
    if not isinstance(value, dict):
        return False
    endpoint = _clean_text(value.get("endpoint"), limit=2048)
    return value.get("enabled") is True and bool(endpoint)


def trust_unit(value: Any) -> Optional[float]:
    """Trust score only as a finite unit-interval number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    out = float(value)
    return out if math.isfinite(out) and 0.0 <= out <= 1.0 else None
