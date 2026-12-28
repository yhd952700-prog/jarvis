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

import codecs as _codecs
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
    # credential-check-f synonyms: the memory stripping table
    # learned these, this table did not, so pwd/passphrase/totp
    # keys rode decision extra_inputs into run inputs
    # (redteam-check-o).
    "pwd", "passphrase", "passcode", "totp", "cvv", "mnemonic",
})
_SECRET_PAIRS = frozenset({
    ("api", "key"), ("private", "key"), ("secret", "key"),
    ("access", "token"), ("refresh", "token"), ("auth", "token"),
    ("bearer", "token"), ("session", "token"), ("id", "token"),
    ("client", "secret"), ("auth", "header"), ("auth", "key"),
    ("seed", "phrase"), ("recovery", "code"), ("mfa", "code"),
    ("encryption", "key"), ("signing", "key"),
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
    *,
    max_depth: int = MAX_JSON_DEPTH,
    max_items: int = MAX_JSON_ITEMS,
    max_string_chars: int = MAX_LOG_MESSAGE_CHARS,
) -> Any:
    """JSON-safe bounded copy: cycles/deep/NaN/garbage read None,
    secret-named keys drop, non-token keys drop, strings redacted.
    Log surfaces pass stringify=True: a non-JSON object field is
    rendered as its redacted str() (the log contract), never
    silently nulled; metadata surfaces keep the None default.
    Deep typed-fact params (summary-check-c project facts nest
    past the log depth) pass wider bounds explicitly; defaults
    are unchanged. IPC params pass a wider ``max_string_chars``
    (ci33-skill: the 20k log cap silently truncated skill
    documents the TS core must judge whole). Subclass hooks never run: unbound base-class
    access reads the stored value, so an evil dict/list/str
    subclass cannot crash the cleaner or throw its secret."""
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, int):
        number = int.__int__(value)
        return number if abs(number) <= 10**18 else None
    if isinstance(value, float):
        number = float.__float__(value)
        return number if math.isfinite(number) else None
    if isinstance(value, str):
        return redact(str.__getitem__(
            value, slice(max_string_chars)))
    if _depth > max_depth:
        return None
    seen = _seen if _seen is not None else set()
    if id(value) in seen:
        return None
    if isinstance(value, (list, tuple)):
        base = list if isinstance(value, list) else tuple
        seen.add(id(value))
        try:
            return [
                judged_jsonable(
                    base.__getitem__(value, index), redact,
                    _depth + 1, seen, stringify,
                    max_depth=max_depth, max_items=max_items,
                    max_string_chars=max_string_chars)
                for index in range(
                    min(base.__len__(value), max_items))
            ]
        finally:
            seen.discard(id(value))
    if isinstance(value, dict):
        seen.add(id(value))
        try:
            out = {}
            for key, item in list(dict.items(value))[:max_items]:
                judged = log_field_key_or_none(key)
                if judged is None:
                    continue
                judged = str.__getitem__(judged, slice(None))
                if _secret_key(judged, item):
                    continue
                out[judged] = judged_jsonable(
                    item, redact, _depth + 1, seen, stringify,
                    max_depth=max_depth, max_items=max_items,
                    max_string_chars=max_string_chars)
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
    # debug-check: bounded materialisation (an unbounded
    # iterable/list was fully copied before the TS take cap);
    # overlong lines truncate to the parse cap.
    items = []
    try:
        for item in value:
            if len(items) > 5000:
                break
            items.append(item[:20000]
                         if type(item) is str else None)
    except TypeError:
        return None
    return items


def judged_ts_or_none(value: Any) -> Any:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value if math.isfinite(float(value)) else None
    if isinstance(value, str) and len(value) <= 128 and not any(ord(c) < 0x20 for c in value):
        return value
    return None


# --- log-check-b: rotation / formatter / scrub residual shapes ---

MAX_ROTATION_BYTES = 1 << 30
MAX_BACKUP_COUNT = 100
MAX_LOG_LINE_CHARS = 4000
MAX_WRITER_CHARS = 1_000_000


def judged_rotation_int_or_none(value: Any, maximum: int) -> Optional[int]:
    if type(value) is not int or not 0 <= value <= maximum:
        return None
    return value


def judged_max_bytes_or_none(value: Any) -> Optional[int]:
    return judged_rotation_int_or_none(value, MAX_ROTATION_BYTES)


def judged_backup_count_or_none(value: Any) -> Optional[int]:
    return judged_rotation_int_or_none(value, MAX_BACKUP_COUNT)


def judged_encoding_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or not value.strip() or len(value) > 64:
        return None
    try:
        return _codecs.lookup(value.strip()).name
    except (LookupError, ValueError):
        return None


def judged_bool_or_none(value: Any) -> Optional[bool]:
    return value if type(value) is bool else None


def judged_writer_text_or_none(value: Any) -> Optional[str]:
    if type(value) is not str or len(value) > MAX_WRITER_CHARS:
        return None
    return value


def capped_redact(text: Any, redact: Callable[[str], str],
                  cap: int = MAX_LOG_LINE_CHARS) -> str:
    """Redact at most ``cap`` chars; a 100k single-token message
    otherwise stalls the redaction regexes for over a minute."""
    if type(text) is not str:
        return "<unformattable log record>"
    if len(text) > cap:
        return redact(text[:cap]) + "…<truncated>"
    return redact(text)


def judged_formatter_text_or_none(value: Any, maximum: int = 1000):
    if value is None:
        return None
    if type(value) is not str or len(value) > maximum:
        return False
    return value


def log_tail_parts_or_none(parts) -> Optional[list]:
    """Relative log path tail; any ``..`` (either separator, so a
    Windows traversal cannot hide in a POSIX-parsed config) refuses."""
    cleaned = []
    for part in parts:
        for piece in str(part).replace("\\", "/").split("/"):
            if piece in ("", "."):
                continue
            if piece == "..":
                return None
            cleaned.append(piece)
    return cleaned or None
