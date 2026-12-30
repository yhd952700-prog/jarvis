"""iCalendar engine status single exit (wiring78).

icalendar (BSD-2-Clause) is the declared .ics parse/serialise
authority; this module only answers whether it is installed.
find_spec/metadata only -- icalendar itself is not imported, so
no calendar or event data is read. Absent reads available=False
with version None, never a fabricated success.
"""
from __future__ import annotations

import importlib.metadata
import importlib.util
from typing import Any


def icalendar_status() -> dict[str, Any]:
    """Engine status only; never parses any calendar."""
    if importlib.util.find_spec("icalendar") is None:
        return {"engine": "icalendar", "available": False,
                "version": None}
    try:
        version = importlib.metadata.version("icalendar")
    except importlib.metadata.PackageNotFoundError:
        version = None
    return {"engine": "icalendar", "available": True,
            "version": version}
