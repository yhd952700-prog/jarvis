"""QR code generation single exit (segno, BSD-3-Clause).

segno was declared/locked for the TOTP setup QR only; this is the
general daily-entry exit (wiring151): text/URL -> version,
designator, module count and inline SVG. Bounded input, error
level restricted to l/m/q/h, anything else returns None so the
caller fails closed. Generation only -- decoding stays with
src.common.barcode_decode, no second QR authority.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

MAX_TEXT_CHARS = 2000
_ERROR_LEVELS = ("l", "m", "q", "h")


def make_qr(text: Any, error: Any = "m") -> Optional[Dict[str, Any]]:
    """Return QR facts + inline SVG, or None for invalid input."""
    if type(text) is not str or not text.strip():
        return None
    if len(text) > MAX_TEXT_CHARS:
        return None
    if type(error) is not str or error.lower() not in _ERROR_LEVELS:
        return None
    import segno

    try:
        qr = segno.make(text, error=error.lower(), micro=False)
    except Exception:  # noqa: BLE001 - over capacity etc: fail closed
        return None
    return {
        "version": qr.version,
        "designator": qr.designator,
        "error": qr.error,
        "modules": qr.version * 4 + 17,
        "svg": qr.svg_inline(scale=4),
    }
