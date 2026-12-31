"""Natural sort via natsort (MIT).

Single exit point: human-natural ordering of names (file2 before
file10) delegates to the mature ``natsort`` library (MIT, Seth
Michael Larson / natsort contributors) instead of hand-rolled
digit-splitting. Verified by real install/run 2026-12-29 (8.4.0,
isolated venv: file1/file2/file10 and Chinese names ordered).
Fail-closed: missing library or garbage input -> None, never a
fabricated order.
"""
from __future__ import annotations

from typing import List, Optional, Sequence


def natural_sorted(names: Sequence[str]) -> Optional[List[str]]:
    """Return names in natural order. Garbage -> None."""
    if isinstance(names, (str, bytes)) or not isinstance(names, (list, tuple)):
        return None
    if not all(isinstance(n, str) for n in names):
        return None
    try:
        import natsort
    except Exception:
        return None
    return natsort.natsorted(list(names))
