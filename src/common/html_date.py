"""Webpage publication-date extraction single exit, backed by htmldate.

htmldate (Apache-2.0, Adrien Barbaresi) is the sole authority for
extracting a publication date from caller-supplied HTML in Jarvis
(meta tags, JSON-LD, visible text); callers must not hand-roll
date regexes over HTML or import htmldate elsewhere. Full-article
extraction stays with web_extract (Trafilatura), natural-language
dates with date_natural, structured dates with date_parse -- no
dual authority.

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
htmldate 1.11.0): non-str input leaks TypeError, and a bare URL
string is treated as a page to process (fetch surface) instead of
HTML. So: str only, must look like markup, size cap before the
parser, output validated as a real ISO calendar date. Any failure
returns None, never a guessed date. No fetching ever happens here;
callers pass HTML they already obtained. Daily entry landed patrol-entry-wiring1 (text-tools html-date);
real backend cutover still owed.
"""
from __future__ import annotations

import datetime
import re
from typing import Optional

__all__ = ["extract_html_date"]

_MAX_HTML = 2_000_000
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def extract_html_date(html: object) -> Optional[str]:
    """Extract ISO publication date (YYYY-MM-DD) from HTML; None if absent."""
    if type(html) is not str or not html.strip():
        return None
    if len(html) > _MAX_HTML or "<" not in html:
        return None
    try:
        from htmldate import find_date

        out = find_date(html)
    except Exception:
        return None
    if type(out) is not str or not _ISO_RE.match(out):
        return None
    try:
        datetime.date.fromisoformat(out)
    except ValueError:
        return None
    return out
