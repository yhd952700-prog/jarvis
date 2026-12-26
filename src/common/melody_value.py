"""Melody boundary validation (melody-sweep 2026-12-26).

Single authority for "is this a key" at product
boundaries: an SMF key signature is the 2-byte meta
payload ``sf mi`` -- sharps/flats as a signed count in
-7..7 (positive sharps, negative flats) and a mode flag
that is major (0) or minor (1), nothing else. More than
seven sharps/flats is not a key and never validates;
bool, floats (even integral, NaN, Inf), numeric strings
and junk refuse as ``None`` so callers fail closed
instead of guessing. The parse judgement itself stays
in the TS midi core, which refuses malformed
key-signature events the same way instead of silently
ignoring them.
"""
from __future__ import annotations

from typing import Any, Optional

# SMF default when no key-signature event is written:
# C major / A minor, no sharps or flats.
DEFAULT_KEY_SIGNATURE = (0, 0)


def _strict_int(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if type(value).__name__ in ("bool_", "bool8"):
        return None
    return value


def key_signature_or_none(
    sharps_flats: Any,
    minor: Any,
) -> Optional[tuple[int, int]]:
    """Key signature ``(sf, mi)`` if sharps/flats is a
    strict int in -7..7 and the mode flag is 0 or 1."""
    sf = _strict_int(sharps_flats)
    mi = _strict_int(minor)
    if sf is None or mi is None:
        return None
    if sf < -7 or sf > 7 or mi not in (0, 1):
        return None
    return (sf, mi)


def key_signature_tonic_pitch_class(
        sharps_flats: Any, minor: Any) -> Optional[int]:
    """Tonic pitch class (C=0) of a valid key signature,
    else ``None``. Each sharp raises the major tonic a
    fifth; the minor tonic sits a minor third below its
    relative major."""
    signature = key_signature_or_none(sharps_flats, minor)
    if signature is None:
        return None
    sf, mi = signature
    return (7 * sf + (9 if mi else 0)) % 12
