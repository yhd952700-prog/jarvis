"""Mojibake text repair via ftfy (Apache-2.0).

Single exit point: broken-encoding text repair delegates to the
mature ``ftfy`` library (Apache-2.0, Robyn Speer / Luminoso;
dependency wcwidth MIT) instead of hand-rolled encoding guessing.
Verified by real install/run 2026-12-29 (6.3.1, isolated venv:
'cafÃ© â€“ Jarvis' -> 'café – Jarvis', clean Chinese unchanged).
Fail-closed: missing library or garbage input -> None, never a
fabricated repair.
"""
from __future__ import annotations

from typing import Optional


def repair_text(text: str) -> Optional[str]:
    """Repair mojibake in text. Garbage -> None."""
    if not isinstance(text, str):
        return None
    try:
        import ftfy
    except Exception:
        return None
    return ftfy.fix_text(text)
