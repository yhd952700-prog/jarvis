"""RIS summary single exit, backed by rispy (wiring82).

rispy (MIT) is the sole RIS citation parsing authority (see
``src/documents/ris_job.py``); this module only exposes that parse
as a daily entry: paste RIS, learn its records. Only type, title,
year and field names return -- author/DOI/URL values never echo,
so a pasted reference list cannot leak them back. Records without
a reference type fail closed. Non-str/oversized/unparseable -> None.
"""
from __future__ import annotations

from typing import Any, Optional

import rispy

__all__ = ["summarize_ris"]

MAX_CHARS = 100_000
MAX_RECORDS = 500


def summarize_ris(value: object) -> Optional[dict[str, Any]]:
    """Type/title/year/field-names of pasted RIS, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        parsed = rispy.loads(value)
    except Exception:
        return None
    if not parsed or len(parsed) > MAX_RECORDS:
        return None
    records: list[dict[str, Any]] = []
    for record in parsed:
        ref_type = str(record.get("type_of_reference", "")).strip()
        if not ref_type:
            return None
        year = record.get("year") or record.get("publication_year")
        records.append({
            "type_of_reference": ref_type.upper(),
            "title": str(record.get("title", "")).strip(),
            "year": str(year).strip() if year is not None else "",
            "fields": sorted(str(k) for k in record),
        })
    return {"records": records, "record_count": len(records)}
