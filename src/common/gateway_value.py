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
from src.common.policy_value import clamped_int as _clamped_int
from src.common.policy_value import finite_number_or_none as _finite_number_or_none
from src.common.policy_value import exact_dict_or_none as _exact_dict_or_none
from src.common.policy_value import int_in_range_or_default

_METHOD_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")
_MAX_PATH = 2048
_MAX_PREFIXES = 64
SHED_REASONS = ("in_flight", "queue_depth", "rss")
DEFAULT_SLOW_THRESHOLD_S = 2.0


def _invisible_or_secret(text: str) -> bool:
    # Filler/bidi glyphs (gateway-check g) rode path/label/console
    # faces as an invisible second identity; QP/split secret rode
    # logs, error bodies and the license 403 body. Filler set and
    # secret shape delegate to the payload authority, no copy here.
    from .payload_value import _BIDI, _INVISIBLE, secret_text

    if any(ord(ch) in _INVISIBLE or ord(ch) in _BIDI for ch in text):
        return True
    return secret_text(text)


def _clean_text(value: Any, *, limit: int) -> Optional[str]:
    # Exact str only: an evil subclass hook must never run here.
    if type(value) is not str or not value or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    if _invisible_or_secret(value):
        return None
    return value


def method_label(value: Any, default: str = "") -> str:
    text = _clean_text(value.strip() if type(value) is str else value,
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
    # Variant slash/full-stop (gateway-check g) is a second route
    # spelling beside the ASCII path the router actually matches.
    if any(ch in "\u2044\uff0f\u3002" for ch in text):
        return default
    return text or default


def threshold_or_default(value: Any,
                         default: float = DEFAULT_SLOW_THRESHOLD_S) -> float:
    """Slow-request threshold: finite, non-negative, else the default.

    NaN/inf would silently disable slow logging forever; a negative
    threshold logs every request. Numeric strings keep the old
    ``float()`` contract; bool is never a threshold.
    """
    if type(value) not in (int, float, str):
        return default
    # Shadow spellings (gateway-check g): float() accepted
    # fullwidth digits, 1_0 and +1.5 beside the canonical form.
    if type(value) is str and not re.fullmatch(
            r"[0-9]+(\.[0-9]+)?([eE][+-]?[0-9]+)?", value):
        return default
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return default
    if not math.isfinite(number) or number < 0:
        return default
    return min(number, 3600.0)


def status_or_zero(value: Any) -> int:
    return int_in_range_or_default(value, 100, 999, 0)


def message_type(value: Any) -> str:
    if type(value) is not dict:
        return ""
    text = _clean_text(value.get("type"), limit=64)
    return text or ""


def body_count(value: Any) -> Optional[int]:
    """Byte count of an ASGI request body; None when uncountable.

    A str body is counted (never waved past the cap); a container
    body is uncountable and the caller fails closed.
    """
    if type(value) in (bytes, bytearray, memoryview):
        return len(value)
    if type(value) is str:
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
    if type(value) is str:
        entries: Iterable[Any] = [value]
    elif value is None or type(value) in (bytes, dict):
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
    if prefixes:
        return tuple(prefixes)
    if type(default) not in (list, tuple):
        return ()
    return tuple(e for e in default if type(e) is str)


scope_or_none = _exact_dict_or_none  # sole authority: policy_value.exact_dict_or_none (ci-other-cluster-a21)


def int_or_default(value: Any, default: int, *, low: int,
                   high: int = 2**63 - 1) -> int:
    """Sole authority policy clamped_int (ci-other-cluster-b13);
    keyword bounds/default stay this face's."""
    return _clamped_int(value, default, low, high)


def factor_or_default(value: Any, default: float = 0.8) -> float:
    if type(value) not in (int, float):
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
    if type(value) not in (int, float):
        return None
    if type(value) is float and not math.isfinite(value):
        return None
    return max(0, min(int(value), 2**63 - 1))


def shed_reason(value: Any) -> str:
    return value if type(value) is str and value in SHED_REASONS else "unknown"


def limit_or_default(value: Any, default: int) -> int:
    """Body-size limit re-judged at use: exact non-negative int only.

    A tampered ``"false"``/container/negative limit used to crash
    the comparison in front of every request (or read unlimited).
    Garbage reads the shipped default; explicit 0 stays the
    documented unlimited opt-out.
    """
    if type(value) is not int or value < 0:
        return default
    return min(value, 2**63 - 1)


def retry_after_seconds(value: Any, default: int = 1) -> int:
    """Retry-After header value: bounded true int, garbage reads default.

    A container/non-ASCII retry value used to crash the shed response
    on ``str(...).encode("ascii")`` -- the 503 itself became a 500.
    """
    return int_or_default(value, default, low=1, high=3600)


def shed_verdict(value: Any) -> Tuple[bool, str]:
    """Load-shed verdict: only a true True sheds, reason whitelisted."""
    if type(value) not in (tuple, list) or len(value) != 2:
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
    if type(value) is not dict:
        return (False, "invalid", "许可证无效")
    status = value.get("status")
    if type(status) is not dict:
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
    if type(value) not in (tuple, list) or len(value) != 2:
        return (False, {})
    allowed, info = value
    return (allowed is True, info if type(info) is dict else {})


def info_count(info: Any, key: str) -> int:
    """Bounded count from limiter info for logs; garbage reads 0."""
    if type(info) is not dict or type(key) is not str:
        return 0
    return int_or_default(info.get(key), 0, low=0, high=10**9)


def transport_configured(value: Any) -> bool:
    """Real-transport opt-in: dict with true True + bounded endpoint."""
    if type(value) is not dict:
        return False
    endpoint = _clean_text(value.get("endpoint"), limit=2048)
    # Garbage endpoint (gateway-check g): javascript:/secret/filler
    # read as a configured real transport. Scheme + host required.
    if not endpoint or any(ch.isspace() for ch in endpoint):
        return False
    match = re.fullmatch(r"(?:https?|wss?)://[^/?#]+(?:[/?#].*)?",
                         endpoint)
    return value.get("enabled") is True and bool(match)


def trust_unit(value: Any) -> Optional[float]:
    """Trust score only as a finite unit-interval number."""
    out = _finite_number_or_none(value)
    if out is None or not 0.0 <= out <= 1.0:
        return None
    return out + 0.0  # -0.0 is not a second zero


def console_text(value: Any, *, limit: int = 8192) -> Optional[str]:
    """Exact bounded single-line text for console-static shapes.

    A container/evil-subclass path used to crash the 404 fallback
    (or ride into it as a repr); garbage reads as None and the
    caller fails closed -- never the SPA shell, never a repr.
    Empty text is a real shape (root path / absent header).
    """
    if type(limit) is not int:
        return None
    if type(value) is not str or len(value) > limit:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F
           or 0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        return None
    if value and _invisible_or_secret(value):
        return None
    return value


def path_echo(value: Any) -> str:
    """Bounded path for error bodies/logs; garbage reads empty."""
    text = console_text(value, limit=8192)
    if text is None:
        return ""
    return text[:200]


# --- gateway-check f: entry bind/display/log-dir/port-probe shapes ---
_WILDCARD_HOSTS = frozenset({"0.0.0.0", "::", "[::]", "::0"})
_SECRET_PREFIXES = ("sk-", "sk_", "ghp_", "gho_", "github_pat_", "xoxb-",
                    "xoxp-", "akia", "-----begin")
_NUMERIC_HOST_RE = re.compile(r"[0-9.]+|0[xX][0-9a-fA-F]+")


def _secret_shaped(text: str) -> bool:
    low = text.lower()
    return any(low.startswith(p) for p in _SECRET_PREFIXES)


def bind_host_or_none(value: Any) -> Optional[str]:
    """Listen host only as a judged hostname/IP literal.

    ``HOST`` garbage (CRLF, ``host:port``, namespace, fullwidth,
    wildcard ``*``, non-canonical numeric ``127.1``/``999.1.1.1``,
    secret-shaped) used to ride straight into uvicorn, the startup
    log and ``gateway.port``. Host shape delegates to
    ``remote_value.listen_host_or_none``; bind-only extras here.
    """
    if type(value) is not str:
        return None
    from .remote_value import listen_host_or_none

    host = listen_host_or_none(value)
    if host is None or "*" in host or _secret_shaped(host):
        return None
    inner = host[1:-1] if host.startswith("[") else host
    if ":" in inner:
        return host  # IPv6 literal already ipaddress-judged upstream
    if _NUMERIC_HOST_RE.fullmatch(inner):
        import ipaddress

        try:
            parsed = ipaddress.IPv4Address(inner)
        except ValueError:
            return None
        return host if str(parsed) == inner else None
    labels = inner.rstrip(".").split(".")
    if any(not label or label.startswith("-") or label.endswith("-")
           for label in labels):
        return None
    return host


def bind_port_or_none(value: Any) -> Optional[int]:
    """Listen port only as true int / canonical ASCII digit string.

    ``int()`` accepted fullwidth/Arabic digits, ``8_080``, ``+8080``
    and ``08080`` -- shadow spellings of the same port the remote
    judge rejects. One spelling only: 1..65535, no leading zero.
    """
    if type(value) is int:
        return value if 1 <= value <= 65535 else None
    if type(value) is not str or not value or len(value) > 5:
        return None
    if not value.isascii() or not value.isdigit():
        return None
    if len(value) > 1 and value.startswith("0"):
        return None
    port = int(value)
    return port if 1 <= port <= 65535 else None


def display_host_or_default(value: Any) -> str:
    """Console/URL host: wildcard/garbage read loopback, never echo.

    An evil-str/container host crashed startup printing; a
    secret/CRLF host rode into the printed URL and ``gateway.port``.
    Bare IPv6 is bracketed so the URL is actually openable.
    """
    host = bind_host_or_none(value)
    if host is None or host in _WILDCARD_HOSTS:
        return "127.0.0.1"
    inner = host[1:-1] if host.startswith("[") else host
    return f"[{inner}]" if ":" in inner else host


def log_filename_or_none(value: Any) -> Optional[str]:
    """Handler filename only as bounded single-line exact text.

    A container filename was ``str()``-ified into a nonsense log
    dir; CRLF/secret segments rode into the path that startup
    ``mkdir``s. Garbage reads None and the caller falls back.
    """
    text = _clean_text(value, limit=4096)
    if text is None or any(ch.isspace() for ch in text):
        return None
    segments = re.split(r"[/\\]", text)
    if any(_secret_shaped(seg) for seg in segments if seg):
        return None
    return text


def port_attempts(value: Any, default: int = 100) -> int:
    """Auto-switch probe budget: exact int clamped 1..1000."""
    judged_default = default if type(default) is int else 100
    if type(value) is not int:
        return max(1, min(judged_default, 1000))
    return max(1, min(value, 1000))
