"""Content-ledger shape judgement sole authority (content-check
2026-12-27).

The content-patrol ledger data plane took tampered shapes straight
through: container item/title/status stringified (secret fields
included) into entries, reports and chat, a container status
containing "done" faked completion, inf/NaN counts crashed
``int()``, container counts had digits scraped out of their repr,
dict/None/int rows crashed snapshot building while a bare-string
``notes`` char-split, garbage declared totals and source rode
through, JSON ``entries`` of the wrong shape read as a fake empty
ledger (all-clear), garbage file paths crashed with TypeError, an
XLSX shared-string index of -1 wrapped to the last string, a huge
column reference allocated an unbounded row list, a huge stall-day
env value was accepted, container unreadable reasons echoed repr
into the report, run records echoed raw exception text, and a
container notify result read as delivered. Garbage now fails
closed: only bounded real text, bounded non-negative counts, real
dates and real mapping rows cross; nothing echoes. Text judgement
delegates to ``failure_value``. The content-patrol dual-engine
contract (patrol-check) is not redone.
"""
from __future__ import annotations
from src.common.policy_value import CONCRETE_PATH_TYPE_NAMES

import math
import os
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, List, Optional

from src.common.failure_value import failure_text_or_empty

__all__ = [
    "CONTENT_MAX_COLUMN",
    "content_count_or_none",
    "content_date_or_none",
    "content_notes",
    "content_path_or_none",
    "content_reason_text",
    "content_rows",
    "content_text_or_empty",
    "content_threshold",
]

CONTENT_MAX_COLUMN = 256
_MAX_COUNT = 10_000_000
_MAX_THRESHOLD_DAYS = 3650
_SECRET_MARKERS = ("api_key", "apikey", "secret", "token", "password",
                   "bearer", "{", "}")


def content_text_or_empty(value: Any, limit: int = 500) -> str:
    """Bounded single-line real text only; garbage reads empty.

    Plain numbers are legitimate ledger labels (item 001 / 42) and
    read as their decimal text; containers never stringify.
    """
    if type(limit) is not int:
        return ""
    if type(value) is int:
        return str(value) if abs(value) <= _MAX_COUNT else ""
    if type(value) is float:
        if not math.isfinite(value) or abs(value) > _MAX_COUNT:
            return ""
        return str(int(value)) if value == int(value) else ""
    return failure_text_or_empty(value, limit)


def content_count_or_none(value: Any) -> Optional[int]:
    """Bounded non-negative count; garbage/inf/NaN reads None.

    Real text keeps the ledger convention of scraping the first
    integer ("完成 3/10" -> 3); containers are never scraped.
    """
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        count = int(value)
        return count if 0 <= count <= _MAX_COUNT else None
    if not isinstance(value, str) or len(value) > 200:
        return None
    match = re.search(r"-?\d+", value.replace(",", ""))
    if not match:
        return None
    count = int(match.group(0))
    return count if 0 <= count <= _MAX_COUNT else None


def content_date_or_none(value: Any) -> Optional[date]:
    """Real date / Excel serial / bounded date text; else None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        if 20000 < value < 80000:
            return date(1899, 12, 30) + timedelta(days=int(value))
        return None
    if not isinstance(value, str) or len(value) > 64:
        return None
    text = value.strip()
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y/%m/%d",
                "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S"):
        try:
            return datetime.strptime(text[:19], fmt).date()
        except ValueError:
            continue
    match = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", text)
    if match:
        try:
            return date(int(match.group(1)), int(match.group(2)),
                        int(match.group(3)))
        except ValueError:
            return None
    return None


def content_rows(value: Any) -> Optional[List[Mapping]]:
    """Real row list only; wrong shape reads None (never fake-empty).

    Non-mapping rows inside a real list are dropped by the caller;
    a bare string/dict/container is a shape error, not zero rows.
    """
    if type(value) not in (list, tuple):
        return None
    return [row for row in value if isinstance(row, Mapping)]


def content_notes(value: Any) -> List[str]:
    """Bounded note texts from a real list; bare string reads []."""
    if type(value) not in (list, tuple):
        return []
    notes = []
    for item in value[:100]:
        text = failure_text_or_empty(item, 500)
        if text:
            notes.append(text)
    return notes


def content_path_or_none(value: Any) -> Optional[Path]:
    """Real bounded path text / PathLike only; garbage reads None."""
    if (type(value).__module__ == "pathlib" and type(value).__name__ in CONCRETE_PATH_TYPE_NAMES):
        value = os.fspath(value)
    text = failure_text_or_empty(value, 2000)
    if not text:
        return None
    return Path(text).expanduser()


def content_reason_text(value: Any) -> str:
    """Bounded plain reason; repr/secret-shaped text reads neutral."""
    text = failure_text_or_empty(value, 500)
    if not text or any(marker in text.lower()
                       for marker in _SECRET_MARKERS):
        return "台账版式无法解析"
    return text


def content_threshold(value: Any, default: int) -> int:
    """Bounded stall threshold days; garbage reads the default."""
    if type(value) is not int:
        return default
    return value if 0 <= value <= _MAX_THRESHOLD_DAYS else default
