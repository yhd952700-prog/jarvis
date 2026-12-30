"""BibTeX summary single exit, backed by bibtexparser (wiring81).

bibtexparser (MIT) is the sole BibTeX parsing authority (see
``src/documents/bib_job.py``); this module only exposes that parse
as a daily entry: paste BibTeX, learn its entries. Only key, type,
title, year and field names return -- author/DOI/URL values never
echo, so a pasted reference list cannot leak them back. Failed
parse blocks fail closed. Non-str/oversized/unparseable -> None.
"""
from __future__ import annotations

from typing import Any, Optional

import bibtexparser

__all__ = ["summarize_bib"]

MAX_CHARS = 100_000
MAX_ENTRIES = 500
_NON_ENTRY = {"string", "preamble", "comment"}


def _field(entry: Any, name: str) -> str:
    field = entry.fields_dict.get(name)
    value = getattr(field, "value", "")
    return str(value).strip() if value is not None else ""


def summarize_bib(value: object) -> Optional[dict[str, Any]]:
    """Key/type/title/year/field-names of pasted BibTeX, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        library = bibtexparser.parse_string(value)
    except Exception:
        return None
    if library.failed_blocks:
        return None
    parsed = [e for e in library.entries
              if e.entry_type.lower() not in _NON_ENTRY]
    if not parsed or len(parsed) > MAX_ENTRIES:
        return None
    entries: list[dict[str, Any]] = []
    for entry in parsed:
        if not entry.key:
            return None
        entries.append({
            "key": str(entry.key),
            "entry_type": entry.entry_type.lower(),
            "title": _field(entry, "title"),
            "year": _field(entry, "year"),
            "fields": sorted(k.lower() for k in entry.fields_dict),
        })
    return {"entries": entries, "entry_count": len(entries)}
