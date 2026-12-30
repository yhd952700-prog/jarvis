"""vCard summary single exit, backed by vobject.

vobject (Apache-2.0, locked 0.9.13) is the sole vCard parsing
authority (see ``src/office/business_card.py``); this module only
exposes that parse as a daily entry (patrol-entry-wiring19): paste
.vcf content, learn its shape. Field names and counts only --
names, emails, phones and org values never echo, so a pasted
contact card cannot leak personal data back. Non-str/empty/
oversized/invalid/no-card/no-name -> None fail-closed. Missing
library raises ImportError upstream (honest 503).
"""
from __future__ import annotations

from typing import Any, Optional

__all__ = ["summarize_vcard"]

MAX_CHARS = 100_000
MAX_CARDS = 500


def summarize_vcard(value: object) -> Optional[dict[str, Any]]:
    """Field-name/count summary of pasted vCards, or None."""
    if not isinstance(value, str) or not value.strip():
        return None
    if len(value) > MAX_CHARS:
        return None
    import vobject

    try:
        cards = list(vobject.readComponents(value))
    except Exception:
        return None
    if not cards or len(cards) > MAX_CARDS:
        return None
    versions: set[str] = set()
    all_names: set[str] = set()
    field_count = 0
    email_count = 0
    tel_count = 0
    summaries = []
    for card in cards:
        if getattr(card, "name", None) != "VCARD":
            return None
        contents = getattr(card, "contents", None) or {}
        names = sorted(str(k).upper() for k in contents)
        if "FN" not in names and "N" not in names:
            return None
        count = sum(len(v) for v in contents.values())
        field_count += count
        email_count += len(contents.get("email", []))
        tel_count += len(contents.get("tel", []))
        all_names.update(names)
        for item in contents.get("version", []):
            versions.add(str(item.value))
        summaries.append({"field_names": names, "field_count": count})
    return {
        "card_count": len(cards),
        "versions": sorted(versions),
        "field_names": sorted(all_names),
        "field_count": field_count,
        "email_count": email_count,
        "tel_count": tel_count,
        "cards": summaries,
    }
