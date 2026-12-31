"""Shape judgement for the API-usage observation ledger (api-check).

Sole authority for method/template/status/ops/row shapes recorded by
``src.observability.api_usage``. The ledger is deletion-gate evidence:
garbage shapes must never be stored (a container repr or a query string
would leak ids/tokens into evidence), and unreadable stored rows must
fail closed rather than read as zero calls.

api-check-c (2026-12-28): a data-carrying template segment (UUID /
email / long hex or digit id) rode into evidence; a secret-shaped
method rode beside it; a giant-int timeout crashed flush; an ancient
stored epoch plus a zero-count row read as a valid zero-call gate;
filler glyphs and ``:memory:`` rode db_path. Filler judgement
delegates to ``principal_names`` -- no second copy here.

api-check-b (2026-12-28): a secret/shadow/encoded template segment
rode into the evidence ledger under a registered prefix; a far-future
stored epoch read fresh; evil str/int subclasses crashed the pure
judgement; ops/routes materialised unbounded iterables before the
cap; case-shadow ops registered twice. Shadow/split-secret judgement
delegates to ``org_value``, the Windows stem to ``path_value`` -- no
second copy here.
"""
from __future__ import annotations

import itertools
import math
import re
import time
import unicodedata
from pathlib import Path, PosixPath, WindowsPath
from typing import Any, List, Optional, Tuple

from .org_value import _shadow_text, _split_secret
from .path_value import _windows_alias_stem
from .principal_names import _INVISIBLE_FILLERS
from .policy_value import int_in_range_or_default, DOT_SEGMENTS

_METHOD_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")
_EPOCH_TEXT_RE = re.compile(r"^(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,9})?$")
_ENCODED_RE = re.compile(r"%[0-9A-Fa-f]{2}")
_MAX_TEMPLATE = 512
_MAX_OPS_SCAN = 100000
_MAX_COUNT = 10**12
_EPOCH_SKEW_SECONDS = 7 * 86400
_EPOCH_MIN = 1577836800.0  # 2020-01-01: observation never predates it
_UUID_SEGMENT_RE = re.compile(
    r"^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}"
    r"-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$")
_LONG_HEX_RE = re.compile(r"^[0-9A-Fa-f]{32,}$")
_LONG_DIGITS_RE = re.compile(r"^[0-9]{12,}$")
STATUS_CLASSES = ("2xx", "3xx", "4xx", "5xx", "other")
CALLER_CLASSES = ("browser", "desktop", "automation", "sidecar", "unknown")
DEFAULT_QUEUE_MAXSIZE = 1024
MAX_QUEUE_MAXSIZE = 100000


def _shadow_glyphs(text: str) -> bool:
    return any(
        unicodedata.category(ch) in ("Co", "Cn", "Me", "Cf", "Zl", "Zp")
        or 0xFDD0 <= ord(ch) <= 0xFDEF
        or (ord(ch) & 0xFFFE) == 0xFFFE
        for ch in text)


def _clean_text(value: Any) -> Optional[str]:
    if type(value) is not str or not value:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F or 0xD800 <= ord(ch) <= 0xDFFF
           for ch in value):
        return None
    if _shadow_glyphs(value):
        return None
    if any(ch in _INVISIBLE_FILLERS for ch in value):
        return None
    return value


def method_or_none(value: Any) -> Optional[str]:
    if type(value) is not str:
        return None
    text = _clean_text(value.strip())
    if text is None:
        return None
    upper = text.upper()
    if not _METHOD_RE.match(upper) or _split_secret(upper):
        return None
    return upper


def template_or_none(value: Any) -> Optional[str]:
    text = _clean_text(value)
    if text is None or len(text) > _MAX_TEMPLATE:
        return None
    if not text.startswith("/") or text.startswith("//"):
        return None
    # Route templates never carry a query/fragment/whitespace; anything
    # that does is a raw path (ids/tokens) and must not enter evidence.
    if any(ch in text for ch in "?#\\") or any(ch.isspace() for ch in text):
        return None
    # Fullwidth/compat spellings are a second template beside the bare
    # one; percent-encoded segments hide traversal/separators.
    if unicodedata.normalize("NFKC", text) != text:
        return None
    if _ENCODED_RE.search(text):
        return None
    if _split_secret(text):
        return None
    segments = text.split("/")[1:]
    if segments and segments[-1] == "":
        segments = segments[:-1]  # one trailing slash is a real route
    for segment in segments:
        if not segment or segment in DOT_SEGMENTS:
            return None
        if ":" in segment or segment.endswith("."):
            return None  # ADS / Windows-trimmed alias segment
        if any(ch in segment for ch in "@;="):
            return None  # email / matrix-param data, never a template
        if (_UUID_SEGMENT_RE.match(segment)
                or _LONG_HEX_RE.match(segment)
                or _LONG_DIGITS_RE.match(segment)):
            return None  # raw id segment, never a route template
        if _windows_alias_stem(segment):
            return None
        if _shadow_text(segment) or _split_secret(segment):
            return None
    return text


def status_class(value: Any) -> str:
    if type(value) is not int:
        return "other"
    cls = f"{value // 100}xx"
    return cls if cls in STATUS_CLASSES else "other"


def db_path_or_raise(value: Any) -> str:
    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    if type(value) is not str:
        raise ValueError("api usage db_path invalid")
    text = _clean_text(value.strip())
    if text is None or "\x00" in text or _split_secret(text):
        raise ValueError("api usage db_path invalid")
    if text.lower() == ":memory:" or text.lower().startswith("file:"):
        # In-memory/URI stores defeat persisted zero-call evidence.
        raise ValueError("api usage db_path invalid")
    for segment in re.split(r"[/\\]", text):
        if segment and (_windows_alias_stem(segment)
                        or _split_secret(segment)):
            raise ValueError("api usage db_path invalid")
    return text


def queue_maxsize_or_default(value: Any) -> int:
    from src.common.policy_value import clamped_int
    return clamped_int(value, DEFAULT_QUEUE_MAXSIZE, 1, MAX_QUEUE_MAXSIZE)


def timeout_or_zero(value: Any) -> float:
    if value is None:
        return -1.0  # sentinel: wait indefinitely (existing contract)
    if type(value) not in (int, float):
        return 0.0
    if type(value) is int:  # clamp before float(): giant int crashes it
        return 0.0 if value < 0 else float(min(value, 3600))
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, 3600.0) + 0.0  # -0.0 reads canonical 0.0


def _bounded_entries(value: Any, cap: int) -> List[Any]:
    if value is None or type(value) in (str, bytes, dict):
        return []
    try:
        return list(itertools.islice(iter(value), cap))
    except Exception:  # noqa: BLE001 - garbage iterable reads empty
        return []


def ops_or_empty(value: Any) -> List[Tuple[str, str]]:
    """Registered (method, template) pairs; garbage entries skipped."""
    ops: List[Tuple[str, str]] = []
    seen = set()
    for entry in _bounded_entries(value, _MAX_OPS_SCAN):
        if type(entry) not in (tuple, list) or len(entry) != 2:
            continue
        method = method_or_none(entry[0])
        template = template_or_none(entry[1])
        if method is None or template is None:
            continue
        # Case/composed shadow spellings are one op, never two
        # zero-call rows beside each other.
        key = (method, unicodedata.normalize("NFC", template).casefold())
        if key not in seen:
            seen.add(key)
            ops.append((method, template))
    return sorted(ops)


def finite_epoch(value: Any) -> Optional[float]:
    """Stored epoch: exact number or canonical meta text, never future.

    The meta row stores ``repr(time.time())`` text, so canonical
    decimal text stays legal; shadow digits / scientific / far-future
    values are garbage evidence and read invalid (fail-closed).
    """
    if type(value) is str:
        if not _EPOCH_TEXT_RE.match(value):
            return None
        number = float(value)
    elif type(value) is int:
        if value > 2**63 or value < -(2**63):
            return None
        number = float(value)
    elif type(value) is float:
        number = value
    else:
        return None
    if not math.isfinite(number) or number < _EPOCH_MIN:
        return None
    if number > time.time() + _EPOCH_SKEW_SECONDS:
        return None
    return number


def count_or_none(value: Any) -> Optional[int]:
    return int_in_range_or_default(value, 1, _MAX_COUNT, None)


def methods_or_empty(value: Any) -> List[str]:
    """Route methods; a bare string is one method, never split per letter."""
    if value is None:
        return []
    if type(value) is str:
        method = method_or_none(value)
        return [method] if method else []
    methods: List[str] = []
    for entry in _bounded_entries(value, 256):
        method = method_or_none(entry)
        if method and method not in methods:
            methods.append(method)
    return sorted(methods)


def routes_or_empty(value: Any) -> List[Any]:
    return _bounded_entries(value, _MAX_OPS_SCAN)


def header_pairs_or_empty(value: Any, cap: int = 256) -> List[Any]:
    """Bounded header-pair snapshot; never materialise past the cap.

    A garbage/huge ``items()`` iterable must not hang or balloon the
    writer queue before the slice (api-check-c); unreadable headers
    read empty and classify unknown downstream.
    """
    if value is None or type(value) in (str, bytes):
        return []
    try:
        items = value.items() if hasattr(value, "items") else value
        return list(itertools.islice(iter(items), cap))
    except Exception:  # noqa: BLE001 - garbage headers read empty
        return []
