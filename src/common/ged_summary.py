"""GEDCOM summary single exit, backed by gedcom7.

gedcom7 (MIT) is the sole GEDCOM parsing authority (see
``src/documents/ged_job.py``); this module only exposes that
parse as a daily entry (wiring84): paste .ged, learn its record
counts. Only counts and birth/marriage presence return --
names, dates, places and source values never echo, so a pasted
family tree cannot leak them back. Datasets without a HEAD
first record fail closed. Non-str/oversized/unparseable -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from gedcom7 import loads

__all__ = ["summarize_ged"]

MAX_CHARS = 1_000_000
MAX_RECORDS = 100_000


def summarize_ged(value: object) -> Optional[dict[str, Any]]:
    """Record counts of pasted .ged, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        records = loads(value)
    except Exception:
        return None
    if not records or len(records) > MAX_RECORDS:
        return None
    if records[0].tag != "HEAD":
        return None
    tags = [record.tag for record in records]
    child_tags = {child.tag for record in records
                  for child in record.children}
    return {
        "record_count": len(records),
        "individual_count": tags.count("INDI"),
        "family_count": tags.count("FAM"),
        "source_count": tags.count("SOUR"),
        "has_birth": "BIRT" in child_tags,
        "has_marriage": "MARR" in child_tags,
    }
