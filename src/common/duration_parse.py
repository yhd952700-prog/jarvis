"""Human duration text parsing via pytimeparse2 (MIT).

Single exit point: turning human text like "1h30m", "2 days" or
"1:30:00" into seconds delegates to the mature ``pytimeparse2``
library (MIT, Copyright (c) 2021 Sergey Klyuykov) instead of a
hand-written unit parser. Verified by real install/run 2026-12-29
(1.7.1, isolated venv: 1h30m -> 5400, 2 days -> 172800).
Numeric boundary judgement stays with ``duration_value``; this
module only parses text. Fail-closed: missing library, garbage,
non-text, or negative durations -> None, never a fabricated value.
"""
from __future__ import annotations

from typing import Optional


def parse_duration_seconds(text: object) -> Optional[int]:
    """Return seconds for human duration text, or None if garbage."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        from pytimeparse2 import parse
    except Exception:
        return None
    try:
        seconds = parse(text.strip())
    except Exception:
        return None
    if seconds is None or isinstance(seconds, bool):
        return None
    if seconds < 0:
        return None
    return int(seconds)
