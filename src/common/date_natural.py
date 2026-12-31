"""Natural-language date parsing single exit, backed by dateparser.

dateparser (BSD-3-Clause, Copyright (c) 2014 Scrapinghub) is the sole
authority for human date expressions ("tomorrow", "3 days ago", "明天",
"2026年12月31日") in Jarvis; callers must not hand-roll relative-date
regexes or import dateparser elsewhere. Structured date strings stay
with src/common/date_parse.py (python-dateutil) and web-page date
extraction stays with htmldate via web_extract -- different jobs, no
dual authority.

Fail-closed shell around upstream pitfalls (probed 2026-12-30,
dateparser 1.5.1): non-str input raises TypeError upstream, relative
expressions silently use "now" when no base is given, and an aware
base loses its tzinfo on relative results. So: base is a required
explicit datetime, non-str/empty/over-long text returns None, garbage
returns None, and a naive result inherits the base tzinfo. Daily
entry (workbench) is still owed -- this exit alone is not a
user-facing completion.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

__all__ = ["parse_natural_date"]

_MAX_LEN = 200


def parse_natural_date(text: object, *, base: object) -> Optional[datetime]:
    """'tomorrow'/'明天' relative to explicit base -> datetime; garbage -> None."""
    if not isinstance(text, str) or not isinstance(base, datetime):
        return None
    stripped = text.strip()
    if not stripped or len(stripped) > _MAX_LEN:
        return None
    try:
        import dateparser
    except Exception:
        return None
    try:
        out = dateparser.parse(stripped, settings={"RELATIVE_BASE": base})
    except Exception:
        return None
    if not isinstance(out, datetime):
        return None
    if out.tzinfo is None and base.tzinfo is not None:
        out = out.replace(tzinfo=base.tzinfo)
    return out
