"""Residual log shape judgement sole authority (log-check 2026-12-27).

Journal/bootstrap/retention shapes stay with journal_value; this
module judges the remaining log faces only: tampered LogRecord
fields, structured-event arguments, log file/config paths,
nested structured fields, and log-analysis inputs. Before this,
a tampered ``record.created`` (inf/NaN/container) crashed the JSON
formatter, container event/component/levelname rode repr (secrets
included) into the log line, cyclic extras RecursionError'd,
NaN extras emitted invalid JSON, ``log_event`` accepted container
events/messages and bool levels, garbage log paths crashed
``Path()`` (empty filename resolved to the data directory), and
log analysis split a bare string into per-character lines while
container lines/messages/timestamps rode repr to the frontend.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Any, Callable, Optional

from .journal_value import event_type_or_none, log_field_key_or_none

MAX_LOG_PATH_CHARS = 4096
MAX_LOG_MESSAGE_CHARS = 20000
MAX_JSON_DEPTH = 6
MAX_JSON_ITEMS = 1000
_LEVEL_NAMES = frozenset(
    {"DEBUG", "INFO", "WARNING", "WARN", "ERROR", "CRITICAL", "FATAL", "NOTSET"}
)
_SECRET_SEGMENTS = frozenset({
    "secret", "secrets", "password", "passwd", "credential",
    "credentials", "apikey", "privatekey", "secretkey",
})
_SECRET_PAIRS = frozenset({
    ("api", "key"), ("private", "key"), ("secret", "key"),
    ("access", "token"), ("refresh", "token"), ("auth", "token"),
    ("bearer", "token"), ("session", "token"), ("id", "token"),
    ("client", "secret"), ("auth", "header"), ("auth", "key"),
})


def judged_level_no(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 100 else None


def judged_level_name(value: Any) -> str:
    if isinstance(value, str) and value.upper() in _LEVEL_NAMES:
        return value.upper()
    return "INFO"


def judged_event_or_none(value: Any) -> Optional[str]:
    return event_type_or_none(value)


def judged_component_or_none(value: Any) -> Optional[str]:
    return event_type_or_none(value)


def judged_message_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or len(value) > MAX_LOG_MESSAGE_CHARS:
        return None
    return value


def judged_log_path(value: Any) -> Path:
    """Log filename/config path; garbage raises neutral ValueError."""
    if isinstance(value, os.PathLike):
        try:
            value = os.fspath(value)
        except Exception:
            raise ValueError("invalid log path") from None
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > MAX_LOG_PATH_CHARS
        or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value)
    ):
        raise ValueError("invalid log path")
    return Path(value)


def _key_segments(key: str) -> list:
    segments = []
    current = ""
    for char in key:
        if char.isalnum():
            if char.isupper() and current and current[-1].islower():
                segments.append(current.lower())
                current = char
            else:
                current += char
        elif current:
            segments.append(current.lower())
            current = ""
    if current:
        segments.append(current.lower())
    return segments


def _secret_key(key: str, value: Any = None) -> bool:
    """Secret-material key name, judged by whole segments.

    Substring matching dropped legitimate typed-fact keys
    (``tokens_in`` counts, ``repo_token`` identity indices,
    ``author``) when this log cleaner was reused for IPC
    params, breaking the aggregate/intel/usage verdicts.
    Real secret names still drop: api_key, password,
    access_token, client_secret, a bare ``token``/``auth``,
    and any ``*_token`` carrying string material (an int
    ``*_token`` is an identity index, not a credential).
    """
    if isinstance(value, bool):
        # A bool is a typed fact (requires_credential /
        # credential_member), never secret material; dropping
        # it broke MCP preset credential judgement over IPC.
        return False
    segments = _key_segments(key)
    if not segments:
        return True
    if any(segment in _SECRET_SEGMENTS for segment in segments):
        return True
    if any(pair in _SECRET_PAIRS
           for pair in zip(segments, segments[1:])):
        return True
    if segments in (["token"], ["auth"]):
        return True
    if segments[-1] == "token" and isinstance(value, str):
        return True
    return False


def judged_jsonable(
    value: Any,
    redact: Callable[[str], str] = lambda s: s,
    _depth: int = 0,
    _seen: Optional[set] = None,
    stringify: bool = False,
) -> Any:
    """JSON-safe bounded copy: cycles/deep/NaN/garbage read None,
    secret-named keys drop, non-token keys drop, strings redacted.
    Log surfaces pass stringify=True: a non-JSON object field is
    rendered as its redacted str() (the log contract), never
    silently nulled; metadata surfaces keep the None default."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if abs(value) <= 10**18 else None
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, str):
        return redact(value[:MAX_LOG_MESSAGE_CHARS])
    if _depth > MAX_JSON_DEPTH:
        return None
    seen = _seen if _seen is not None else set()
    if id(value) in seen:
        return None
    if isinstance(value, (list, tuple)):
        seen.add(id(value))
        try:
            return [
                judged_jsonable(item, redact, _depth + 1, seen, stringify)
                for item in list(value)[:MAX_JSON_ITEMS]
            ]
        finally:
            seen.discard(id(value))
    if isinstance(value, dict):
        seen.add(id(value))
        try:
            out = {}
            for key, item in list(value.items())[:MAX_JSON_ITEMS]:
                judged = log_field_key_or_none(key)
                if judged is None or _secret_key(judged, item):
                    continue
                out[judged] = judged_jsonable(
                    item, redact, _depth + 1, seen, stringify)
            return out
        finally:
            seen.discard(id(value))
    if stringify:
        try:
            text = str(value)
        except Exception:
            return None
        return redact(text[:MAX_LOG_MESSAGE_CHARS]) if text else None
    return None


def judged_space_id_or_none(value: Any) -> Optional[str]:
    if (
        not isinstance(value, str)
        or not value.strip()
        or len(value) > 256
        or any(ord(c) < 0x20 or ord(c) == 0x7F for c in value)
    ):
        return None
    return value


def judged_log_lines(value: Any) -> Optional[list]:
    """Iterable of lines; bare str/bytes/dict/non-iterable read None.
    Non-string items stay as None placeholders (count preserved)."""
    if value is None:
        return []
    if isinstance(value, (str, bytes, dict)):
        return None
    try:
        items = list(value)
    except TypeError:
        return None
    return [item if isinstance(item, str) else None for item in items]


def judged_ts_or_none(value: Any) -> Any:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value if math.isfinite(float(value)) else None
    if isinstance(value, str) and len(value) <= 128 and not any(ord(c) < 0x20 for c in value):
        return value
    return None
