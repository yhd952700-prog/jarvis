"""Safe filename generation via pathvalidate (MIT).

Single exit point: turning an arbitrary title into a filename that is
valid on Windows/macOS/Linux (reserved names like CON, illegal
characters, trailing dots/spaces, length cap) delegates to the mature
``pathvalidate`` library (MIT, Copyright (c) 2016-2025 Tsuyoshi
Hombashi) instead of hand-rolled character rules. Verified by real
install/run 2026-12-29 (3.3.1, isolated venv: CON.txt -> CON_.txt,
Chinese names preserved). Fail-closed: missing library, garbage, or
empty result -> None, never a fabricated name.
"""
from __future__ import annotations

from typing import Optional


def safe_filename(name: object) -> Optional[str]:
    """Return a universally valid filename, or None for garbage."""
    if type(name) is not str or not name.strip():
        return None
    if any(0xD800 <= ord(ch) <= 0xDFFF for ch in name):
        return None  # unencodable lone surrogate: garbage (b19)
    try:
        from pathvalidate import sanitize_filename
    except Exception:
        return None
    cleaned = sanitize_filename(name, platform="universal")
    return cleaned or None
