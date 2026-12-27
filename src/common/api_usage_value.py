"""Shape judgement for the API-usage observation ledger (api-check).

Sole authority for method/template/status/ops/row shapes recorded by
``src.observability.api_usage``. The ledger is deletion-gate evidence:
garbage shapes must never be stored (a container repr or a query string
would leak ids/tokens into evidence), and unreadable stored rows must
fail closed rather than read as zero calls.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, List, Optional, Tuple

_METHOD_RE = re.compile(r"^[A-Z][A-Z0-9_-]{0,31}$")
_MAX_TEMPLATE = 512
STATUS_CLASSES = ("2xx", "3xx", "4xx", "5xx", "other")
CALLER_CLASSES = ("browser", "desktop", "automation", "sidecar", "unknown")
DEFAULT_QUEUE_MAXSIZE = 1024
MAX_QUEUE_MAXSIZE = 100000


def _clean_text(value: Any) -> Optional[str]:
    if not isinstance(value, str) or not value:
        return None
    if any(ord(ch) < 0x20 or ord(ch) == 0x7F or 0xD800 <= ord(ch) <= 0xDFFF
           for ch in value):
        return None
    return value


def method_or_none(value: Any) -> Optional[str]:
    text = _clean_text(value.strip() if isinstance(value, str) else value)
    if text is None:
        return None
    upper = text.upper()
    return upper if _METHOD_RE.match(upper) else None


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
    return text


def status_class(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        return "other"
    cls = f"{value // 100}xx"
    return cls if cls in STATUS_CLASSES else "other"


def db_path_or_raise(value: Any) -> str:
    if isinstance(value, Path):
        value = str(value)
    text = _clean_text(value.strip() if isinstance(value, str) else value)
    if text is None or "\x00" in text:
        raise ValueError("api usage db_path invalid")
    return text


def queue_maxsize_or_default(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_QUEUE_MAXSIZE
    return max(1, min(value, MAX_QUEUE_MAXSIZE))


def timeout_or_zero(value: Any) -> float:
    if value is None:
        return -1.0  # sentinel: wait indefinitely (existing contract)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    if not math.isfinite(number) or number < 0:
        return 0.0
    return min(number, 3600.0)


def ops_or_empty(value: Any) -> List[Tuple[str, str]]:
    """Registered (method, template) pairs; garbage entries skipped."""
    if value is None or isinstance(value, (str, bytes, dict)):
        return []
    try:
        entries = list(value)
    except Exception:  # noqa: BLE001 - garbage iterable reads empty
        return []
    ops: List[Tuple[str, str]] = []
    seen = set()
    for entry in entries[:100000]:
        if not isinstance(entry, (tuple, list)) or len(entry) != 2:
            continue
        method = method_or_none(entry[0])
        template = template_or_none(entry[1])
        if method is None or template is None:
            continue
        key = (method, template)
        if key not in seen:
            seen.add(key)
            ops.append(key)
    return sorted(ops)


def finite_epoch(value: Any) -> Optional[float]:
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(number) or number <= 0:
        return None
    return number


def count_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if value >= 0 else None


def methods_or_empty(value: Any) -> List[str]:
    """Route methods; a bare string is one method, never split per letter."""
    if value is None:
        return []
    if isinstance(value, str):
        method = method_or_none(value)
        return [method] if method else []
    if isinstance(value, (bytes, dict)):
        return []
    try:
        entries = list(value)
    except Exception:  # noqa: BLE001
        return []
    methods: List[str] = []
    for entry in entries[:256]:
        method = method_or_none(entry)
        if method and method not in methods:
            methods.append(method)
    return sorted(methods)


def routes_or_empty(value: Any) -> List[Any]:
    if value is None or isinstance(value, (str, bytes, dict)):
        return []
    try:
        return list(value)[:100000]
    except Exception:  # noqa: BLE001
        return []
