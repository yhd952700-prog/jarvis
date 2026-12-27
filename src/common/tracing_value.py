"""Tracing shape sole authority (tracing-check 20261226).

Covers span name/scope/service/operation labels, span attributes,
OTLP endpoint, URL scrubbing, trace/correlation ids, logger/phase/
outcome labels, log level, recent-trace limit and repr redaction for
``src.observability.tracing`` + ``src.ai.observability`` (reliability
tracing shapes were judged by reliability-check; audit-trail shapes by
trail-check). Garbage is never str()-ified into a span/log (a dict
name must not become ``"{'token': ...}"`` in an exporter or a log
line), sensitive attribute/query values never ride, a credentialed or
non-http OTLP endpoint never egresses, and observability garbage
never crashes the business path. Judgement only.
"""
from __future__ import annotations

import math
import re
from typing import Any, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .metrics_value import label as _label

MAX_NAME = 128
MAX_ATTR_VALUE = 512
MAX_ATTRS = 64
MAX_ENDPOINT = 512
MAX_DURATION_MS = 7 * 24 * 3600 * 1000.0
REDACTED = "REDACTED"

_SENSITIVE_PARTS = {
    "token", "key", "secret", "password", "passwd", "pwd", "auth",
    "authorization", "credential", "credentials", "session", "otp",
    "pin", "code", "dsn", "cookie", "private", "signature", "bearer",
}
# Established substring markers for query keys (monkey-style over-redaction
# is the pre-existing safe direction); short markers match by part only.
_QUERY_SUBSTRINGS = ("token", "secret", "password", "passwd", "auth",
                     "signature", "credential", "session", "key")
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
_LOGGER_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$")


def name(value: Any, default: str = "unknown") -> str:
    """Real single-line bounded text only; garbage folds to default."""
    return _label(value, default, MAX_NAME)


def _parts(key: str) -> set:
    return {p for p in re.split(r"[^a-z0-9]+", key.lower()) if p}


def sensitive_key(key: Any) -> bool:
    return isinstance(key, str) and bool(_parts(key) & _SENSITIVE_PARTS)


def _attr_scalar(value: Any) -> Any:
    if isinstance(value, bool) or isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        if any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            return None
        text = "".join(c if ord(c) >= 0x20 and ord(c) != 0x7F else " "
                       for c in value)
        return text[:MAX_ATTR_VALUE]
    return None


def attributes(value: Any) -> dict:
    """Judged span attributes: dict only, bounded, sensitive values
    redacted, container/NaN/surrogate values dropped, never repr."""
    if not isinstance(value, dict):
        return {}
    out: dict = {}
    for key, item in list(value.items())[:MAX_ATTRS]:
        judged_key = _label(key, "", MAX_NAME)
        if not judged_key:
            continue
        if sensitive_key(judged_key):
            out[judged_key] = REDACTED
            continue
        if isinstance(item, (list, tuple)):
            seq = [_attr_scalar(v) for v in list(item)[:16]]
            seq = [v for v in seq if v is not None]
            if seq:
                out[judged_key] = seq
            continue
        scalar = _attr_scalar(item)
        if scalar is not None:
            out[judged_key] = scalar
    return out


def duration_ms_or_none(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return None
    return min(number, MAX_DURATION_MS)


def endpoint_or_none(value: Any) -> Optional[str]:
    """OTLP endpoint: http/https or bare host[:port][/path] only.

    Userinfo (credentials), query/fragment, control/space, invalid
    port and other schemes (file:/javascript:) read as no endpoint,
    so garbage config never egresses and never rides an exporter.
    """
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > MAX_ENDPOINT:
        return None
    if any(ord(c) <= 0x20 or ord(c) == 0x7F
           or 0xD800 <= ord(c) <= 0xDFFF for c in text):
        return None
    candidate = text if "://" in text else f"//{text}"
    try:
        parts = urlsplit(candidate)
        port = parts.port
    except ValueError:
        return None
    if "://" in text and parts.scheme.lower() not in ("http", "https"):
        return None
    if parts.username or parts.password or parts.query or parts.fragment:
        return None
    if not parts.hostname:
        return None
    if port is not None and not (1 <= port <= 65535):
        return None
    return text


def _query_sensitive(key: str) -> bool:
    lowered = key.lower()
    return (any(m in lowered for m in _QUERY_SUBSTRINGS)
            or bool(_parts(key) & _SENSITIVE_PARTS))


def scrub_url(value: Any) -> str:
    """Redact sensitive query values + userinfo from a URL/query.

    Parse failure on a value carrying ``?``/``@`` reads REDACTED,
    never the original (bad-port URLs previously rode credentials).
    IPv6 brackets are preserved.
    """
    if not isinstance(value, str):
        return REDACTED
    try:
        if "://" in value or value.startswith("/"):
            parts = urlsplit(value)
            host = parts.hostname or ""
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"
            netloc = host
            try:
                port = parts.port
            except ValueError:
                port = None
                # Authority was malformed; drop it whole rather than
                # echo userinfo/port garbage back into the span.
                netloc = ""
            if port:
                netloc = f"{netloc}:{port}"
            query = urlencode([
                (k, REDACTED if _query_sensitive(k) else v)
                for k, v in parse_qsl(parts.query, keep_blank_values=True)
            ])
            return urlunsplit((parts.scheme, netloc, parts.path, query, ""))
        return urlencode([
            (k, REDACTED if _query_sensitive(k) else v)
            for k, v in parse_qsl(value, keep_blank_values=True)
        ])
    except Exception:  # noqa: BLE001 - observability must not throw
        return REDACTED if ("?" in value or "@" in value) else value[:512]


def trace_id_or_none(value: Any) -> Optional[str]:
    """Trace/correlation id: bounded token charset only; container/
    CRLF/overlong garbage reads None, never log-forges."""
    if isinstance(value, str) and _ID_RE.match(value.strip()):
        return value.strip()
    return None


def logger_name(value: Any) -> str:
    if isinstance(value, str) and _LOGGER_RE.match(value.strip()):
        return value.strip()
    return "app"


def level_or_default(value: Any, default: int = 20) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return value if 0 <= value <= 100 else default


def limit_clamp(value: Any, default: int = 50, maximum: int = 200) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return default
    return max(0, min(maximum, value))


def error_text(error: Any) -> str:
    """Single-line bounded error message; garbage reads empty."""
    if not isinstance(error, BaseException):
        return ""
    text = str(error)
    text = "".join(c if ord(c) >= 0x20 and ord(c) != 0x7F else " "
                   for c in text
                   if not 0xD800 <= ord(c) <= 0xDFFF)
    return text[:MAX_ATTR_VALUE]


def redact_for_repr(value: Any, depth: int = 0) -> Any:
    """Sensitive-key values masked whole (any type/nesting); depth
    overflow reads a placeholder, never the raw secret."""
    if depth > 6:
        return "<...>"
    if isinstance(value, dict):
        out = {}
        for key, item in list(value.items())[:64]:
            safe_key = key if isinstance(key, (str, int)) else "<key>"
            if sensitive_key(key):
                # SecretStr-style self-masking values keep their repr.
                out[safe_key] = (item if "secret" in type(item).__name__.lower()
                                 else "••••••••")
            else:
                out[safe_key] = redact_for_repr(item, depth + 1)
        return out
    if isinstance(value, (list, tuple)):
        return type(value)(redact_for_repr(v, depth + 1)
                           for v in list(value)[:64])
    return value
