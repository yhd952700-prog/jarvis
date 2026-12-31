"""EndNote tagged summary single exit, backed by bibliography-io.

bibliography-io (MIT) is the sole EndNote tagged parsing
authority (see ``src/documents/enw_job.py``); this module only
exposes that parse as a daily entry (wiring83): paste .enw, learn
its records. Only type, title, year and field tags return --
author/DOI/URL values never echo, so a pasted reference list
cannot leak them back. Records without a %0 type fail closed.
Non-str/oversized/unparseable -> None.
"""
from __future__ import annotations

from typing import Any, Optional

from bibliography_io.loaders.enl import load_enl

__all__ = ["summarize_enw"]

MAX_CHARS = 100_000
MAX_RECORDS = 500


def _first(value: Any) -> str:
    if isinstance(value, list):
        value = value[0] if value else ""
    return str(value or "").strip()


def summarize_enw(value: object) -> Optional[dict[str, Any]]:
    """Type/title/year/field-tags of pasted .enw, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        parsed = load_enl(value, normalize=False)
    except Exception:
        return None
    if not parsed or len(parsed) > MAX_RECORDS:
        return None
    records: list[dict[str, Any]] = []
    for record in parsed:
        ref_type = _first(record.get("0"))
        if not ref_type:
            return None
        records.append({
            "type": ref_type,
            "title": _first(record.get("T")),
            "year": _first(record.get("D")),
            "fields": sorted(
                str(k) for k in record if k != "ENTRYTYPE"),
        })
    return {"records": records, "record_count": len(records)}
