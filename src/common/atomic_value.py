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

from src.common.policy_value import JOINER_CHARS, UNSAFE_TEXT_CATEGORIES
from src.common.policy_value import PATH_SEPARATOR_PREFIXES
from src.common.policy_value import EMPTY_DOT_SEGMENTS

import json
import math
import re
import sys
import threading
import unicodedata
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, Optional, Tuple

from .path_value import alias_component_or_none, exact_bool, path_text_or_none
from .session_value import secret_shaped_text
from src.common.json_codec import strict_object_pairs as _no_duplicates

__all__ = [
    "atomic_bytes_or_none",
    "host_path",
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
_MAX_JSON_CHARS = 32 * 1024 * 1024
_SURROGATE = re.compile(r"[\ud800-\udfff]")


def _invisible(text: str) -> bool:
    """Invisible format chars split one visual name into shadows.

    Cc/Cf/Cs/Zl/Zp plus CGJ/variation-selector/tag suffixes;
    ZWNJ/ZWJ keep their legit name/emoji use (knowledge-h).
    """
    for ch in text:
        if ch in JOINER_CHARS:
            continue
        code = ord(ch)
        if code == 0x034F or 0xFE00 <= code <= 0xFE0F \
                or 0xE0100 <= code <= 0xE01EF \
                or 0xE0000 <= code <= 0xE007F:
            return True
        if unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES:
            return True
    return False


def host_path(text: str) -> Path:
    """Concrete host Path, immune to a patched ``os.name``.

    ``pathlib.Path`` picks PosixPath/WindowsPath from ``os.name``
    at construction; code that fakes ``os.name == "nt"`` on a
    POSIX host (DPAPI migration tests) then crashes every later
    ``Path(...)`` with "cannot instantiate WindowsPath". The real
    host class comes from ``sys.platform`` (other-cluster-b38).
    """
    return WindowsPath(text) if sys.platform == "win32" \
        else PosixPath(text)


def atomic_path_or_none(value: Any) -> Optional[Path]:
    """Exact bounded file path; garbage/empty/dot/trailing-slash None."""
    text = path_text_or_none(value)
    if text is None or text.endswith(PATH_SEPARATOR_PREFIXES):
        return None
    path = host_path(text)
    if path.name in EMPTY_DOT_SEGMENTS:
        return None
    # Windows alias/reserved component judgement delegates to
    # path_value (sole authority, path-check-b).
    if alias_component_or_none(path.name) is None:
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
    # Regex scan only: encode() copied the whole (unbounded) text.
    return None if _SURROGATE.search(value) else value


def encoding_or_none(value: Any) -> Optional[str]:
    """Exact allowlisted text encoding; garbage None."""
    if type(value) is str and len(value) <= 16 \
            and value.lower() in _ENCODINGS:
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
        budget[1] -= len(value)
        return budget[1] >= 0 and atomic_text_or_none(value) is not None
    if kind is list or kind is tuple:
        return all(_plain_json(item, depth + 1, budget) for item in value)
    if kind is dict:
        for key, item in value.items():
            if type(key) is not str:
                return False
            budget[1] -= len(key)
            if budget[1] < 0 or atomic_text_or_none(key) is None:
                return False
            if not _plain_json(item, depth + 1, budget):
                return False
        return True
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
    if not _plain_json(payload, 0, [_MAX_JSON_NODES, _MAX_JSON_CHARS]):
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


def _no_constant(_name: str) -> Any:
    raise ValueError("non-strict constant")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):  # 1e999 overflows to inf
        raise ValueError("non-finite number")
    return value


def strict_json_loads(text: Any) -> Tuple[bool, Any]:
    """Strict JSON parse: duplicate keys / NaN constants rejected."""
    if type(text) is not str or len(text) > _MAX_JSON_CHARS:
        return (False, None)
    try:
        parsed = json.loads(
            text, object_pairs_hook=_no_duplicates,
            parse_constant=_no_constant,
            parse_float=_finite_float,
        )
    except (ValueError, RecursionError):
        return (False, None)
    # Load/resave consistency: a shape the writer would refuse
    # (huge int, deep/huge node count) must not load then brick
    # the next save (the 1e999 lesson, generalised).
    if not _plain_json(parsed, 0, [_MAX_JSON_NODES, _MAX_JSON_CHARS]):
        return (False, None)
    return (True, parsed)


def principal_or_none(value: Any) -> Optional[str]:
    """Exact bounded single-line principal name; garbage None.

    Padding folds to the canonical spelling (``" alice"`` split
    one identity into two store rows); secret-shaped and
    invisible-format names never name a principal.
    """
    if type(value) is not str or len(value) > 256:
        return None
    name = value.strip()
    if not name or _invisible(name) or secret_shaped_text(name):
        return None
    return name if atomic_text_or_none(name) is not None else None


def _label_or_none(value: Any) -> Optional[str]:
    if type(value) is str and len(value) <= 128 \
            and atomic_text_or_none(value) is not None \
            and not _invisible(value) \
            and not secret_shaped_text(value):
        return value
    return None


def label_or_default(value: Any, default: str = "") -> str:
    """Exact bounded single-line label; garbage reads the default.

    The default is judged too: a secret/garbage default rode
    straight into error messages and broke the str contract.
    """
    judged = _label_or_none(value)
    if judged is not None:
        return judged
    return _label_or_none(default) or ""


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
        # Slice before joining (unbounded args joined whole, then
        # sliced); secret-shaped parts and invisible format
        # characters never ride into error messages.
        parts = []
        for arg in args[:8]:
            if type(arg) is not str:
                continue
            part = arg[:500]
            if secret_shaped_text(part):
                continue
            parts.append("".join(
                " " if _invisible(ch) else ch for ch in part))
        text = " ".join(parts)[:500].strip()
        if text and not secret_shaped_text(text):
            return text
    return ""


def exc_errno_or_none(exc: Any, name: str) -> Optional[int]:
    """Exact int errno/winerror attribute; garbage None, hooks never run."""
    if type(name) is not str or name not in ("errno", "winerror") \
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
    # An empty/path-shaped target matched any generic temp name.
    if not target_name or "/" in target_name or "\\" in target_name:
        return False
    if len(candidate_name) != len(target_name) + 13:
        return False
    if not candidate_name.startswith(target_name):
        return False
    return bool(_ORPHAN_TAIL.match(candidate_name[len(target_name):]))
