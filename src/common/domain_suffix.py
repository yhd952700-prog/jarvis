"""Public-suffix domain split single exit, backed by tldextract.

tldextract (BSD-3-Clause) is the sole authority for public-suffix
splitting (subdomain / domain / suffix / registered domain) in
Jarvis; callers must not import tldextract elsewhere and must not
hand-roll suffix lists. URL authority validation stays with
url_parse (yarl) and hostname legality with idna_host; this exit
only splits an already-accepted host/URL by public suffix, no
dual authority. Offline only: suffix_list_urls=() pins the
bundled Public Suffix List snapshot, never fetches the network.
Fail-closed: non-string, empty, whitespace/control-bearing or
oversized input returns None, never raises. Daily entry
(workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

import tldextract

__all__ = ["domain_parts"]

_MAX_LEN = 2048
_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())


def domain_parts(value: object) -> dict[str, str] | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > _MAX_LEN:
        return None
    if any(ch.isspace() or ord(ch) < 0x20 for ch in text):
        return None
    try:
        result = _EXTRACT(text)
    except Exception:
        return None
    if not result.domain:
        return None
    return {
        "subdomain": result.subdomain,
        "domain": result.domain,
        "suffix": result.suffix,
        "registered_domain": result.top_domain_under_public_suffix,
    }
