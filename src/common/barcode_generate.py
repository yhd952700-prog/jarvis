"""Barcode generation single exit.

Backed by python-barcode (MIT) used directly as a library -- no
barcode encoding tables reimplemented here.  Decoding stays with
``src.common.barcode_decode``; this module only generates.
Fail-closed: unknown format, wrong digit count, empty/oversized
or non-printable code returns ``None`` instead of a guessed or
silently truncated barcode (upstream accepts an empty Code128
and ignores a 13th EAN13 character, so strict validation happens
here before delegating).
"""

from __future__ import annotations

import io
import re

import barcode
from barcode.writer import SVGWriter

_DIGIT_FORMATS = {"ean13": 12, "ean8": 7, "upca": 11, "isbn13": 12}
_MAX_CODE128 = 64


def generate_barcode_svg(fmt: object, code: object) -> dict | None:
    """Generate an SVG barcode, or ``None`` if input is invalid."""
    if not isinstance(fmt, str) or not isinstance(code, str):
        return None
    if fmt in _DIGIT_FORMATS:
        if not re.fullmatch(r"[0-9]{%d}" % _DIGIT_FORMATS[fmt], code):
            return None
    elif fmt == "code128":
        if not 1 <= len(code) <= _MAX_CODE128:
            return None
        if not all(32 <= ord(ch) <= 126 for ch in code):
            return None
    else:
        return None
    try:
        obj = barcode.get(fmt, code, writer=SVGWriter())
        buf = io.BytesIO()
        obj.write(buf)
        svg = buf.getvalue().decode("utf-8")
        fullcode = obj.get_fullcode()
    except Exception:
        return None
    if "<svg" not in svg or not isinstance(fullcode, str) or not fullcode:
        return None
    return {"format": fmt, "fullcode": fullcode, "svg": svg}
