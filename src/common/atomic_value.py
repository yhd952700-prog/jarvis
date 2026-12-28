"""Atomic-write shape judgement sole authority (atomic-check 2026-12-27).

Residual atomic surfaces took tampered shapes straight through:
JSON writers emitted NaN/Infinity (invalid JSON), a
``trailing_newline="false"`` flag added the newline, evil
str/dict/PathLike/exception hooks crashed echoing their text,
duplicate JSON keys silently overwrote rows on load, state reads
were unbounded, garbage principal/factory/lock shapes crashed
raw, orphan cleanup deleted a user's ``store.json.backup.tmp``,
and a symlinked lock path wrote a placeholder byte into its
target. Garbage now fails closed: only exact plain shapes cross,
JSON is strict both ways, nothing echoes. Path text judgement
delegates to path_value; lock path/timeout stay with lock_value.
"""
from __future__ import annotations

import json
import math
import re
import threading
from pathlib import Path
from typing import Any, Optional, Tuple

from .path_value import exact_bool, path_text_or_none

__all__ = [
    "atomic_bytes_or_none",
    "atomic_path_or_none",
    "atomic_text_or_none",
    "encoding_or_none",
    "error_type_or_default",
    "exc_errno_or_none",
    "exc_text_or_empty",
    "is_orphan_temp_name",
    "json_payload_text_or_none",
    "label_or_default",
    "lock_or_none",
    "principal_or_none",
    "strict_json_loads",
]

_MAX_COMPONENT_BYTES = 242  # mkstemp prefix name + "." + 8 + ".tmp" <= 255
_MAX_JSON_DEPTH = 100
_MAX_JSON_NODES = 1_000_000
_MAX_INT_BITS = 8192
_ENCODINGS = frozenset({"utf-8", "utf8", "ascii", "utf-8-sig"})
_ORPHAN_TAIL = re.compile(r"\.[A-Za-z0-9_]{8}\.tmp\Z")


def atomic_path_or_none(value: Any) -> Optional[Path]:
    """Exact bounded file path; garbage/empty/dot/trailing-slash None."""
    text = path_text_or_none(value)
    if text is None or text.endswith(("/", "\\")):
        return None
    path = Path(text)
    if path.name in ("", ".", ".."):
        return None
    try:
        if len(path.name.encode("utf-8")) > _MAX_COMPONENT_BYTES:
            return None
    except UnicodeEncodeError:
        return None
    return path


def atomic_bytes_or_none(value: Any) -> Optional[bytes]:
    """Exact bytes (bytearray/memoryview copied); garbage None."""
    if type(value) is bytes:
        return value
    if type(value) is bytearray:
        return bytes(value)
    if type(value) is memoryview:
        try:
            return value.tobytes()
        except (TypeError, ValueError):
            return None
    return None


def atomic_text_or_none(value: Any) -> Optional[str]:
    """Exact surrogate-free text; garbage None."""
    if type(value) is not str:
        return None
    try:
        value.encode("utf-8")
    except UnicodeEncodeError:
        return None
    return value


def encoding_or_none(value: Any) -> Optional[str]:
    """Exact allowlisted text encoding; garbage None."""
    if type(value) is str and value.lower() in _ENCODINGS:
        return value.lower()
    return None


def _plain_json(value: Any, depth: int, budget: list) -> bool:
    budget[0] -= 1
    if budget[0] < 0 or depth > _MAX_JSON_DEPTH:
        return False
    kind = type(value)
    if value is None or kind is bool:
        return True
    if kind is int:
        return value.bit_length() <= _MAX_INT_BITS
    if kind is float:
        return math.isfinite(value)
    if kind is str:
        return atomic_text_or_none(value) is not None
    if kind is list or kind is tuple:
        return all(_plain_json(item, depth + 1, budget) for item in value)
    if kind is dict:
        return all(
            type(key) is str and atomic_text_or_none(key) is not None
            and _plain_json(item, depth + 1, budget)
            for key, item in value.items()
        )
    return False


def json_payload_text_or_none(
    payload: Any,
    *,
    indent: Any = 2,
    sort_keys: bool = False,
    trailing_newline: Any = False,
) -> Optional[str]:
    """Strict JSON text for an exact plain payload; garbage None.

    NaN/Infinity, evil containers, non-string keys, surrogates,
    circular/deep/huge shapes never reach the file. The trailing
    flag is exact-bool only (``"false"`` adds nothing).
    """
    if indent is not None and not (type(indent) is int
                                   and 0 <= indent <= 8):
        return None
    if not _plain_json(payload, 0, [_MAX_JSON_NODES]):
        return None
    try:
        text = json.dumps(
            payload, ensure_ascii=False, indent=indent,
            sort_keys=sort_keys is True, allow_nan=False,
        )
    except (TypeError, ValueError, RecursionError):
        return None
    if exact_bool(trailing_newline):
        text += "\n"
    return text


def _no_duplicates(pairs: list) -> dict:
    out: dict = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate key")
        out[key] = value
    return out


def _no_constant(_name: str) -> Any:
    raise ValueError("non-strict constant")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):  # 1e999 overflows to inf
        raise ValueError("non-finite number")
    return value


def strict_json_loads(text: Any) -> Tuple[bool, Any]:
    """Strict JSON parse: duplicate keys / NaN constants rejected."""
    if type(text) is not str:
        return (False, None)
    try:
        return (True, json.loads(
            text, object_pairs_hook=_no_duplicates,
            parse_constant=_no_constant,
            parse_float=_finite_float,
        ))
    except (ValueError, RecursionError):
        return (False, None)


def principal_or_none(value: Any) -> Optional[str]:
    """Exact bounded single-line principal name; garbage None."""
    if type(value) is not str or not value.strip() or len(value) > 256:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return None
    return value if atomic_text_or_none(value) is not None else None


def label_or_default(value: Any, default: str = "") -> str:
    """Exact bounded single-line label; garbage reads the default."""
    if type(value) is str and len(value) <= 128 \
            and atomic_text_or_none(value) is not None \
            and not any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value):
        return value
    return default


def error_type_or_default(value: Any) -> type:
    """Caller-bound exception class; garbage reads RuntimeError."""
    if type(value) is type and issubclass(value, Exception):
        return value
    return RuntimeError


def lock_or_none(value: Any) -> Any:
    """Real threading lock/RLock only; garbage None."""
    if type(value) is type(threading.Lock()):
        return value
    if type(value) is type(threading.RLock()):
        return value
    return None


def exc_text_or_empty(exc: Any) -> str:
    """Exception message from exact str args only; hooks never run.

    ``getattr(exc, "args")`` runs a subclass property hook, so read
    through the ``BaseException.args`` descriptor directly.
    """
    if not isinstance(exc, BaseException):
        return ""
    try:
        args = vars(BaseException)["args"].__get__(exc)
    except Exception:  # noqa: BLE001 - garbage reads empty
        return ""
    if type(args) is tuple:
        parts = [arg for arg in args if type(arg) is str]
        if parts:
            return " ".join(parts)[:500]
    return ""


def exc_errno_or_none(exc: Any, name: str) -> Optional[int]:
    """Exact int errno/winerror attribute; garbage None, hooks never run."""
    if name not in ("errno", "winerror") \
            or not isinstance(exc, OSError):
        return None
    descriptor = vars(OSError).get(name)
    try:
        value = descriptor.__get__(exc) if descriptor is not None \
            else vars(exc).get(name)
    except Exception:  # noqa: BLE001 - garbage reads None
        return None
    return value if type(value) is int else None


def is_orphan_temp_name(target_name: Any, candidate_name: Any) -> bool:
    """Only mkstemp-shaped ``<name>.<8 random>.tmp`` orphans match.

    A user's own ``store.json.backup.tmp`` is never cleanup fodder.
    """
    if type(target_name) is not str or type(candidate_name) is not str:
        return False
    if not candidate_name.startswith(target_name):
        return False
    return bool(_ORPHAN_TAIL.match(candidate_name[len(target_name):]))
