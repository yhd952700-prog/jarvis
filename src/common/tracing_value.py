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

from src.common.policy_value import HTTP_SCHEMES

import math
import re
import unicodedata
from typing import Any, Optional
from urllib.parse import parse_qsl, unquote, urlencode, urlsplit, urlunsplit

from .metrics_value import label as _label
from .policy_value import finite_number_or_none
from src.common.policy_value import NONSPACING_ENCLOSING_MARK_CATEGORIES
from src.common.policy_value import UNASSIGNED_PRIVATE_CATEGORIES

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


def _secret_text(text: str) -> bool:
    # Exact and separator-split secrets (trace-check-c): judgement
    # delegates to session/grant authorities, no second table.
    # Encoded spellings (entity/percent/escape/quoted-printable,
    # Unicode hyphen) are the same secret (trace-check-d);
    # decoding delegates to protocol/threat authorities.
    from .grant_value import _split_secret
    from .protocol_value import decoded_identity_text
    from .session_value import secret_shaped_text
    from .threat_value import _decode_encoded
    folded = _decode_encoded(decoded_identity_text(text))
    folded = "".join("-" if ch in "\u2010\u2011\u2212\uff0d"
                     else ch for ch in folded)
    return secret_shaped_text(folded) or _split_secret(folded)


def _shadow_text(text: str) -> bool:
    # PUA/unassigned/surrogate/line-separator/bidi glyphs and a
    # leading combining mark are a shadow spelling, never a label.
    if text and unicodedata.category(text[0]) in NONSPACING_ENCLOSING_MARK_CATEGORIES:
        return True
    # Filler glyphs (Hangul/Braille blank, object replacement)
    # are an all-invisible shadow spelling (trace-check-d);
    # judgement delegates to the path authority.
    from .path_value import filler_or_noncharacter
    if filler_or_noncharacter(text):
        return True
    return any(unicodedata.category(ch) in ("Co", "Cn", "Cs", "Zl", "Zp")
               or ch in "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
               for ch in text)


def _fold_fullwidth_ascii(text: str) -> str:
    return "".join(
        chr(ord(ch) - 0xFEE0) if "\uff01" <= ch <= "\uff5e" else
        " " if ch == "\u3000" else ch for ch in text)


def name(value: Any, default: str = "unknown") -> str:
    """Real single-line bounded text only; garbage folds to default.

    Shadow-glyph / secret / split-secret names fold too, and a
    fullwidth-ASCII spelling is the same name, not a second one
    (trace-check-c)."""
    if type(value) is str:
        folded = _fold_fullwidth_ascii(value)
        if _shadow_text(folded) or _secret_text(folded):
            return _label(None, default, MAX_NAME)
        value = folded
    return _label(value, default, MAX_NAME)


def _parts(key: str) -> set:
    return {p for p in re.split(r"[^a-z0-9]+", key.lower()) if p}


_GLUED_SENSITIVE = (
    "apikey", "accesstoken", "authtoken", "clientsecret",
    "privatekey", "sessionid", "csrf", "jwt", "passwd",
    "password", "secret", "token", "credential", "authorization")


def _normalized_key(key: str) -> str:
    from .protocol_value import decoded_identity_text
    folded = unicodedata.normalize(
        "NFKC", decoded_identity_text(key)).casefold()
    return re.sub(r"[^a-z0-9]+", "", folded)


def sensitive_key(key: Any) -> bool:
    if type(key) is not str:
        return False
    from .event_value import _sensitive_key as _event_sensitive
    from .protocol_value import decoded_identity_text
    decoded = decoded_identity_text(key)
    if _normalized_key(key) in ("tokencount", "countrycode"):
        return False
    # Synonym/numbered spellings (database_url/connection_string)
    # are the same secret field (trace-check-d); judgement
    # delegates to the event authority, no second table.
    if _event_sensitive(decoded):
        return True
    folded = unicodedata.normalize("NFKC", decoded).casefold()
    if _parts(folded) & _SENSITIVE_PARTS:
        return True
    glued = _normalized_key(key)
    return any(marker in glued for marker in _GLUED_SENSITIVE)


def _attr_scalar(value: Any) -> Any:
    # Exact types only: evil subclass hooks never run, giant ints
    # and -0.0 never ride an exporter (trace-check-c).
    if type(value) is bool:
        return value
    if type(value) is int:
        return value if abs(value) <= 10 ** 12 else None
    if type(value) is float:
        if not math.isfinite(value):
            return None
        return value + 0.0  # -0.0 reads positive zero
    if type(value) is str:
        if _shadow_text(value) or _secret_text(value):
            return None
        text = "".join(c if ord(c) >= 0x20 and ord(c) != 0x7F else " "
                       for c in value)
        return text[:MAX_ATTR_VALUE]
    return None


def attributes(value: Any) -> dict:
    """Judged span attributes: exact dict only, bounded, sensitive
    values redacted, container/NaN/surrogate/shadow/secret values
    dropped, shadow-duplicate keys keep the first, never repr."""
    if type(value) is not dict:
        return {}
    out: dict = {}
    seen: set = set()
    # Garbage/duplicate prefix rows never eat the cap and hide
    # true attributes behind them (trace-check-d): bounded wide
    # scan collecting judged entries to the cap.
    for key, item in list(value.items())[:10000]:
        if len(out) >= MAX_ATTRS:
            break
        judged_key = name(key, "")
        if not judged_key:
            continue
        fold = _normalized_key(judged_key)
        if fold in seen:
            continue
        if sensitive_key(judged_key):
            seen.add(fold)
            out[judged_key] = REDACTED
            continue
        if type(item) in (list, tuple):
            seq = [_attr_scalar(v) for v in list(item)[:16]]
            seq = [v for v in seq if v is not None]
            if seq:
                seen.add(fold)
                out[judged_key] = seq
            continue
        scalar = _attr_scalar(item)
        if scalar is not None:
            seen.add(fold)
            out[judged_key] = scalar
    return out


_exact_number = finite_number_or_none


def duration_ms_or_none(value: Any) -> Optional[float]:
    number = _exact_number(value)
    if number is None or number < 0:
        return None
    return min(number, MAX_DURATION_MS) + 0.0


def endpoint_or_none(value: Any) -> Optional[str]:
    """OTLP endpoint: http/https or bare host[:port][/path] only.

    Userinfo (credentials), query/fragment, control/space, invalid
    port and other schemes (file:/javascript:) read as no endpoint,
    so garbage config never egresses and never rides an exporter.
    """
    if type(value) is not str:
        return None
    text = value.strip()
    if not text or len(text) > MAX_ENDPOINT:
        return None
    if any(ord(c) <= 0x20 or ord(c) == 0x7F
           or 0xD800 <= ord(c) <= 0xDFFF for c in text):
        return None
    # Percent-encoded / fullwidth-shadow spellings are a second
    # endpoint beside the plain one; an OTLP endpoint is plain
    # host[:port][/path] text (trace-check-c).
    if "%" in text or _fold_fullwidth_ascii(text) != text \
            or _shadow_text(text):
        return None
    # Unicode-dot / entity / hex-IP host spellings resolve as a
    # second endpoint beside the plain one (trace-check-d), and
    # a secret-shaped path segment never rides exporter config.
    if any(ch in text for ch in "\u3002\uff0e\uff61") \
            or re.search(r"&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z]+);?", text) \
            or re.search(r"(?i)(?:^|//)0x[0-9a-f]+(?:\.|/|$|:)", text):
        return None
    candidate = text if "://" in text else f"//{text}"
    try:
        parts = urlsplit(candidate)
        port = parts.port
    except ValueError:
        return None
    if "://" in text and parts.scheme.lower() not in HTTP_SCHEMES:
        return None
    if parts.username or parts.password or parts.query or parts.fragment:
        return None
    if not parts.hostname:
        return None
    if any(_secret_text(unquote(seg)) for seg in parts.path.split("/")):
        return None
    if port is not None and not (1 <= port <= 65535):
        return None
    # Leading-zero port and non-canonical IPv4 (127.1 / 999.1.1.1 /
    # 010.0.0.1) spellings resolve differently per resolver.
    authority = parts.netloc.rsplit("@", 1)[-1]
    if ":" in authority and not authority.startswith("["):
        port_text = authority.rsplit(":", 1)[-1]
        if len(port_text) > 1 and port_text.startswith("0"):
            return None
    host = parts.hostname
    if re.fullmatch(r"[0-9.]+", host):
        octets = host.split(".")
        if len(octets) != 4 or any(
                not o.isdigit() or int(o) > 255
                or (len(o) > 1 and o.startswith("0")) for o in octets):
            return None
    return text


def _query_sensitive(key: str) -> bool:
    # Fullwidth/percent-encoded key spellings are the same key.
    folded = unicodedata.normalize("NFKC", unquote(key)).casefold()
    return (any(m in folded for m in _QUERY_SUBSTRINGS)
            or bool(_parts(folded) & _SENSITIVE_PARTS)
            or sensitive_key(key))


def _scrub_query(query: str) -> str:
    return urlencode([
        (k, REDACTED if _query_sensitive(k) or _secret_text(v) else v)
        for k, v in parse_qsl(query, keep_blank_values=True)
    ])


def _scrub_path(path: str) -> str:
    return "/".join(
        REDACTED if _secret_text(unquote(segment))
        or _shadow_text(unquote(segment)) else segment
        for segment in path.split("/"))


def scrub_url(value: Any) -> str:
    """Redact sensitive query values + userinfo from a URL/query.

    Parse failure on a value carrying ``?``/``@`` reads REDACTED,
    never the original (bad-port URLs previously rode credentials).
    IPv6 brackets are preserved.
    """
    if type(value) is not str:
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
            return urlunsplit((parts.scheme, netloc,
                               _scrub_path(parts.path),
                               _scrub_query(parts.query), ""))
        return _scrub_query(value)
    except Exception:  # noqa: BLE001 - observability must not throw
        return REDACTED if ("?" in value or "@" in value) else value[:512]


def trace_id_or_none(value: Any) -> Optional[str]:
    """Trace/correlation id: bounded token charset only; container/
    CRLF/overlong garbage reads None, never log-forges.

    Reserved placeholders, Windows-alias stems, namespace-dot
    spellings, trailing/double dots and secret-shaped tokens are
    a second identity beside the bare id (trace-check-c);
    judgement delegates to principal/path authorities."""
    if type(value) is not str or len(value) > 128:
        return None
    text = value.strip()
    if not _ID_RE.match(text) or text.endswith(".") or ".." in text:
        return None
    from .path_value import _RESERVED_STEMS
    from .principal_names import reserved_principal_identity
    stem = re.split(r"[.]", text, maxsplit=1)[0].upper()
    if stem in _RESERVED_STEMS or reserved_principal_identity(text) \
            or _secret_text(text):
        return None
    return text


def logger_name(value: Any) -> str:
    if type(value) is str and len(value) <= 192:
        text = value.strip()
        if _LOGGER_RE.match(text) and not _secret_text(text):
            return text
    return "app"


def level_or_default(value: Any, default: int = 20) -> int:
    if type(value) is not int:
        return default
    return value if 0 <= value <= 100 else default


def limit_clamp(value: Any, default: int = 50, maximum: int = 200) -> int:
    if type(value) is not int or type(maximum) is not int:
        return default
    return max(0, min(maximum, value))


def error_text(error: Any) -> str:
    """Single-line bounded error message; garbage reads empty.

    An evil ``__str__`` never crashes the business path and a
    secret/split-secret message reads REDACTED whole, never
    rides a span (trace-check-c)."""
    if not isinstance(error, BaseException):
        return ""
    try:
        text = str(error)
    except Exception:  # noqa: BLE001 - observability must not throw
        return ""
    if type(text) is not str:
        return ""
    from .principal_names import _INVISIBLE_FILLERS as _FILLER_GLYPHS
    text = "".join(c if ord(c) >= 0x20 and ord(c) != 0x7F else " "
                   for c in text
                   if not 0xD800 <= ord(c) <= 0xDFFF
                   and unicodedata.category(c) not in UNASSIGNED_PRIVATE_CATEGORIES
                   and c not in _FILLER_GLYPHS)
    if not text.strip():
        return ""
    text = text[:MAX_ATTR_VALUE]
    return REDACTED if _secret_text(text) else text


def redact_for_repr(value: Any, depth: int = 0) -> Any:
    """Sensitive-key values masked whole (any type/nesting); depth
    overflow reads a placeholder, never the raw secret."""
    if type(depth) is not int or depth > 6:
        return "<...>"
    if isinstance(value, dict) and type(value) is not dict:
        return {}
    if type(value) in (list, tuple) \
            and type(value) not in (list, tuple):
        return []
    if type(value) is dict:
        out = {}
        seen: set = set()
        for key, item in list(value.items())[:64]:
            safe_key = key if type(key) in (str, int) else "<key>"
            if type(safe_key) is str:
                fold = _normalized_key(safe_key)
                if fold in seen:
                    continue
                seen.add(fold)
            if sensitive_key(key):
                # SecretStr-style self-masking values keep their repr.
                out[safe_key] = (item if "secret" in type(item).__name__.lower()
                                 else "••••••••")
            else:
                out[safe_key] = redact_for_repr(item, depth + 1)
        return out
    if type(value) in (list, tuple):
        return type(value)(redact_for_repr(v, depth + 1)
                           for v in list(value)[:64])
    if type(value) is str and _secret_text(value):
        return "••••••••"
    if type(value) not in (str, int, float, bool, type(None)):
        return "<...>"
    return value
