"""Font file metadata single exit, backed by fontTools.

fontTools (MIT, Copyright (c) 2017 Just van Rossum) is the sole
authority for parsing font binaries (TrueType/OpenType/WOFF) in
Jarvis; callers must not hand-roll sfnt table parsing or import
fontTools elsewhere. Image metadata stays with Pillow (image_job
EXIF stripping) -- different job, no dual authority. Only summary
metadata is exposed (names, units-per-em, glyph/codepoint counts,
table tags); glyph outlines are never exported. Font collections
(.ttc) are refused rather than silently reading the first face.
Fail-closed: non-bytes, empty/oversized (>32 MiB), truncated or
unparseable input returns None, never raises. Daily entry:
text-tools ``font-check`` (patrol-entry-wiring2); real backend
cutover still owed before Hughes can run it live.
"""
from __future__ import annotations

import io

from fontTools.ttLib import TTFont

__all__ = ["font_info"]

_MAX_FONT_BYTES = 32 * 1024 * 1024


def font_info(data: object) -> dict | None:
    if not isinstance(data, (bytes, bytearray)):
        return None
    raw = bytes(data)
    if not raw or len(raw) > _MAX_FONT_BYTES:
        return None
    if raw[:4] == b"ttcf":
        return None
    try:
        font = TTFont(io.BytesIO(raw), lazy=True)
    except Exception:
        return None
    try:
        units = int(font["head"].unitsPerEm)
        glyphs = int(font["maxp"].numGlyphs)
        if units <= 0 or glyphs <= 0:
            return None
        name = font["name"] if "name" in font else None

        def _name(name_id: int) -> str | None:
            if name is None:
                return None
            value = name.getDebugName(name_id)
            return value.strip() if isinstance(value, str) and value.strip() else None

        mapped = 0
        if "cmap" in font:
            best = font.getBestCmap()
            mapped = len(best) if best else 0
        tables = tuple(sorted(
            tag for tag in font.keys() if tag != "GlyphOrder"
        ))
        return {
            "family": _name(16) or _name(1),
            "subfamily": _name(17) or _name(2),
            "full_name": _name(4),
            "postscript_name": _name(6),
            "units_per_em": units,
            "glyph_count": glyphs,
            "mapped_codepoints": mapped,
            "tables": tables,
            "flavor": font.flavor,
        }
    except Exception:
        return None
    finally:
        font.close()
