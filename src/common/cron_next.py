"""Cron next-fire single exit, backed by croniter (wiring79).

croniter (MIT) is the sole authority for cron validity, matching
and next-fire computation (see ``src/tasks/routines.py``); this
module only exposes that computation as a daily entry. Every
expression first passes the existing cron shape authority
(``cron_expr_or_none``), so out-of-range fields read None here
too. Fail-closed: non-str/oversized/invalid input, a bad base
moment or an out-of-range count returns None, never raises.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from croniter import croniter

from src.common.cron_value import cron_expr_or_none

__all__ = ["cron_next_fires"]

MAX_COUNT = 10


def cron_next_fires(value: object, base: object = None,
                    count: object = 5) -> Optional[dict[str, Any]]:
    """Next ``count`` fire times after ``base`` (default: now UTC)."""
    expr = cron_expr_or_none(value)
    if expr is None:
        return None
    if type(count) is not int or not 1 <= count <= MAX_COUNT:
        return None
    if base is None:
        moment = datetime.now(timezone.utc)
    elif isinstance(base, str) and len(base) <= 64:
        try:
            moment = datetime.fromisoformat(base.replace("Z", "+00:00"))
        except ValueError:
            return None
        if moment.tzinfo is None:
            moment = moment.replace(tzinfo=timezone.utc)
    else:
        return None
    if not croniter.is_valid(expr):
        return None
    try:
        iterator = croniter(expr, moment)
        fires = [iterator.get_next(datetime).isoformat()
                 for _ in range(count)]
    except Exception:
        return None
    return {"expression": expr, "base": moment.isoformat(),
            "next": fires}
