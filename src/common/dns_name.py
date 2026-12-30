"""DNS name / record-type single exit, backed by dnspython.

dnspython (ISC) is the sole authority for DNS name parsing and
record-type mapping in Jarvis; callers must not hand-roll label
checks or import dns elsewhere. Offline only: this exit never
resolves or queries the network. IDN hostnames stay with
src/common/idna_host.py (non-ASCII is rejected here, punycode
labels pass), public-suffix splitting stays with
src/common/domain_suffix.py -- no dual authority.
Fail-closed: empty/wildcard/whitespace/non-ASCII names, empty or
over-long labels, unknown record types return None, never raise.
Daily entry (workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

import dns.name
import dns.rdatatype

__all__ = ["dns_name_normalize", "dns_record_type_code", "dns_record_type_name"]


def dns_name_normalize(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or text == "." or "*" in text:
        return None
    if any(ord(ch) > 127 or ch.isspace() for ch in text):
        return None
    try:
        name = dns.name.from_text(text)
        if not name.is_absolute() or len(name.to_wire()) > 255:
            return None
        return name.to_text().lower()
    except Exception:
        return None


def dns_record_type_code(value: object) -> int | None:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        return int(dns.rdatatype.from_text(value.strip()))
    except Exception:
        return None


def dns_record_type_name(value: object) -> str | None:
    if not isinstance(value, int) or isinstance(value, bool):
        return None
    try:
        text = dns.rdatatype.to_text(value)
    except Exception:
        return None
    if text.startswith("TYPE"):
        return None
    return text
