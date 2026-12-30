"""Chart-spec single exit (altair, BSD-3-Clause).

Hughes 2026-12-30 global hot patrol4: altair (10,542 stars,
BSD-3-Clause, wheel LICENSE read) was a missed hot house --
Jarvis had no declarative chart-spec organ (plotly/matplotlib
deferred for size).  Used directly as a library; ``chart_spec``
turns JSON rows into a Vega-Lite spec Hughes can paste into a
report page.  Fail-closed: bad input returns None.
"""

from __future__ import annotations

import re

__all__ = ["chart_spec"]

_MAX_ROWS = 500
_MARKS = ("bar", "line", "point", "area")
_FIELD = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_ -]{0,63}$")


def chart_spec(rows: object, x: object, y: object,
               mark: object = "bar") -> dict | None:
    """Vega-Lite spec for ``rows`` or ``None`` on bad input."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= _MAX_ROWS:
        return None
    if not isinstance(x, str) or not _FIELD.match(x):
        return None
    if not isinstance(y, str) or not _FIELD.match(y):
        return None
    if mark not in _MARKS:
        return None
    for row in rows:
        if not isinstance(row, dict) or x not in row or y not in row:
            return None
        if isinstance(row[y], bool) or not isinstance(
                row[y], (int, float)):
            return None
    x_type = "Q" if all(
        isinstance(r[x], (int, float))
        and not isinstance(r[x], bool) for r in rows) else "N"
    import altair as alt

    chart = getattr(alt.Chart(alt.Data(values=rows)),
                    f"mark_{mark}")()
    spec = chart.encode(x=f"{x}:{x_type}",
                        y=f"{y}:Q").to_dict()
    return {"provider": "altair", "mark": mark,
            "rows": len(rows), "spec": spec}
