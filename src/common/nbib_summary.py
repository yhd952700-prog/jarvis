"""MEDLINE/.nbib summary single exit, backed by biopython.

biopython (Biopython License Agreement) is the sole MEDLINE
parsing authority (see ``src/documents/nbib_job.py``); this
module only exposes that parse as a daily entry (wiring85):
paste .nbib, learn its entry counts. Only counts and DOI
presence return -- authors, titles, journals and PMID/DOI
values never echo, so a pasted bibliography cannot leak them
back. Records without a PMID fail closed.
Non-str/oversized/unparseable -> None.
"""
from __future__ import annotations

import io
from typing import Any, Optional

from Bio import Medline

__all__ = ["summarize_nbib"]

MAX_CHARS = 1_000_000
MAX_RECORDS = 100_000


def summarize_nbib(value: object) -> Optional[dict[str, Any]]:
    """Entry counts of pasted .nbib, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    try:
        records = [r for r in Medline.parse(io.StringIO(value))
                   if r.get("PMID")]
    except Exception:
        return None
    if not records or len(records) > MAX_RECORDS:
        return None
    types = [t.strip().lower() for r in records
             for t in (r.get("PT") or [])]
    return {
        "entry_count": len(records),
        "journal_count": types.count("journal article"),
        "review_count": types.count("review"),
        "has_doi": any(
            str(a).strip().lower().endswith("[doi]")
            for r in records for a in (r.get("AID") or [])),
    }
