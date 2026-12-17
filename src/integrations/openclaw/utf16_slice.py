"""UTF-16-safe slicing/truncation, code-level ported for Jarvis.

Provenance
----------
Upstream project : OpenClaw (openclaw/openclaw) @ 66c4daa
Upstream path    : packages/normalization-core/src/utf16-slice.ts
                   (read as plain text via git show; not checked out,
                   not executed, not imported)
Copyright header : none in the source file; covered by the repository
                   root LICENSE (MIT, Copyright (c) 2026 OpenClaw
                   Foundation). The upstream root
                   THIRD_PARTY_NOTICES.md does not mention
                   utf16-slice or normalization-core.
License          : MIT; full text bundled verbatim as LICENSE.txt in
                   this package (see THIRD_PARTY_NOTICES.md).

Port type: code-level rewrite TypeScript -> Python. JavaScript string
indices and lengths are UTF-16 code units; Python strings are code
points, so this port works on the UTF-16 code-unit sequence
(utf-16-le with surrogatepass) to keep the upstream index contract
exact: surrogate-pair boundaries are never split, negative indices
count from the end in code units, and lengths are code-unit counts.
Algorithm and boundary rules carried over item by item; no TypeScript
source text is copied verbatim. Modified for Jarvis: feature flag
(default OFF) and Python naming/typing.

Wired into channel outbound truncation in src/ai/channels.py
(Telegram 4096 / WhatsApp 1600 UTF-16 code units, flag default
OFF, fail-open to sending the original text).
"""

from __future__ import annotations

import math
import os
import struct

ENABLED_ENV = "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"


class OpenClawUtf16SliceDisabled(RuntimeError):
    """Raised when the utf16-slice port is used while flag is off."""


def utf16_slice_enabled() -> bool:
    return (os.environ.get(ENABLED_ENV) or "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }


def _require_enabled() -> None:
    if not utf16_slice_enabled():
        raise OpenClawUtf16SliceDisabled(
            f"OpenClaw utf16-slice port is disabled "
            f"(set {ENABLED_ENV}=1 to enable)"
        )


def _units(text: str) -> list[int]:
    raw = text.encode("utf-16-le", "surrogatepass")
    return list(struct.unpack(f"<{len(raw) // 2}H", raw)) if raw else []


def _from_units(units: list[int]) -> str:
    raw = struct.pack(f"<{len(units)}H", *units) if units else b""
    return raw.decode("utf-16-le", "surrogatepass")


def _is_high_surrogate(code_unit: int) -> bool:
    return 0xD800 <= code_unit <= 0xDBFF


def _is_low_surrogate(code_unit: int) -> bool:
    return 0xDC00 <= code_unit <= 0xDFFF


def avoid_trailing_high_surrogate_break(text: str, start: int, end: int) -> int:
    _require_enabled()
    units = _units(text)
    if (
        end <= start
        or end >= len(units)
        or not _is_high_surrogate(units[end - 1])
        or not _is_low_surrogate(units[end])
    ):
        return end
    adjusted = end - 1
    return adjusted if adjusted > start else end + 1


def slice_utf16_safe(input_text: str, start: int, end: int | None = None) -> str:
    _require_enabled()
    units = _units(input_text)
    length = len(units)

    from_index = max(length + start, 0) if start < 0 else min(start, length)
    if end is None:
        to_index = length
    elif end < 0:
        to_index = max(length + end, 0)
    else:
        to_index = min(end, length)

    if to_index <= from_index:
        return ""

    if 0 < from_index < length:
        if _is_low_surrogate(units[from_index]) and _is_high_surrogate(
            units[from_index - 1]
        ):
            from_index += 1

    if 0 < to_index < length:
        if _is_high_surrogate(units[to_index - 1]) and _is_low_surrogate(
            units[to_index]
        ):
            to_index -= 1

    return _from_units(units[from_index:to_index])


def truncate_utf16_safe(input_text: str, max_len: float) -> str:
    _require_enabled()
    limit = max(0, math.floor(max_len))
    if len(_units(input_text)) <= limit:
        return input_text
    return slice_utf16_safe(input_text, 0, limit)


def truncate_with_marker(
    value: str,
    max_len: int,
    *,
    marker: str,
    reserve: int,
    trim_end: bool,
) -> str:
    _require_enabled()
    if len(_units(value)) <= max_len:
        return value
    prefix = truncate_utf16_safe(value, max_len - reserve)
    return f"{prefix.rstrip() if trim_end else prefix}{marker}"
