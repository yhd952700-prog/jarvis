"""Screen producer shape judgement sole authority (screen-check).

The SSE consumer face was judged in sse-check, but the producer
side still took backend shapes on trust: ``is_real_backend="false"``
read as a real backend so a fake frame could render as a live
screen, capture converted list data to bytes and logged empty
frames ok+verified, an empty/garbage screenshot still issued the
verify-before-click observation token, and an evil-``__eq__``
epoch+sha256 token passed that verification.  Expected-element
re-observation likewise took ``supported="false"`` and evil-eq
identity values as verified.  Garbage now fails closed: only a
literal ``True`` real flag, exact bounded frame bytes (delegated
to the sse authority), exact-type observation tokens and exact
element identity/bounds verify anything.
"""
from __future__ import annotations

import hmac
import re
from typing import Any, Dict, Optional, Tuple

from src.common.sse_value import screenshot_bytes_or_none

__all__ = [
    "element_covers",
    "element_identity_or_none",
    "elements_payload_supported",
    "frame_bytes_or_none",
    "frame_change_ratio_or_none",
    "frame_grid_or_none",
    "frame_worth_sending",
    "grounding_point_to_pixel",
    "judged_click_point",
    "observation_matches",
    "real_backend_flag",
]

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_MAX_ELEMENTS = 10000
_MAX_IDENTITY_CHARS = 512
_IDENTITY_KEYS = ("automation_id", "control_type", "index")


def real_backend_flag(backend: Any) -> bool:
    """Only a literal ``True`` is a real backend; a raising or
    false-string flag is not real (never render a fake screen)."""
    if backend is None:
        return False
    try:
        return getattr(backend, "is_real_backend", False) is True
    except Exception:
        return False


def frame_bytes_or_none(value: Any) -> Optional[bytes]:
    """Exact bounded non-empty frame bytes; garbage reads None.

    The byte judgement itself is the sse authority's -- one cap,
    one shape, no second copy to drift.
    """
    return screenshot_bytes_or_none(value)


def _judged_token(token: Any) -> Optional[Tuple[int, str]]:
    if type(token) is not dict:
        return None
    epoch = token.get("epoch")
    digest = token.get("sha256")
    if type(epoch) is not int or epoch < 1:
        return None
    if type(digest) is not str or not _SHA256_RE.match(digest):
        return None
    return epoch, digest


def observation_matches(expected: Any, issued: Any) -> bool:
    """Exact-type epoch + sha256 match; evil-__eq__ never verifies."""
    wanted = _judged_token(expected)
    actual = _judged_token(issued)
    if wanted is None or actual is None:
        return False
    return wanted[0] == actual[0] and hmac.compare_digest(
        wanted[1], actual[1])


def elements_payload_supported(payload: Any) -> bool:
    """Only a plain dict payload with literal ``supported is True``."""
    return type(payload) is dict and payload.get("supported") is True


def element_identity_or_none(
        expected: Any) -> Optional[Dict[str, Any]]:
    """Judged element identity, or None when nothing exact is given."""
    if type(expected) is not dict:
        return None
    wanted: Dict[str, Any] = {}
    for key in _IDENTITY_KEYS:
        value = expected.get(key)
        if value is None or (type(value) is str and value == ""):
            continue
        if key == "index":
            if type(value) is not int or value < 0:
                return None
        elif type(value) is not str or len(value) > _MAX_IDENTITY_CHARS:
            return None
        wanted[key] = value
    return wanted or None


def _judged_bounds(element: Dict[str, Any]) -> Optional[Tuple[int, int, int, int]]:
    bounds = element.get("bounds")
    if type(bounds) is not dict:
        return None
    coords = []
    for key in ("left", "top", "right", "bottom"):
        value = bounds.get(key)
        if type(value) is not int:
            return None
        coords.append(value)
    return coords[0], coords[1], coords[2], coords[3]


def element_covers(payload: Any, wanted: Dict[str, Any],
                   x: Any, y: Any) -> Optional[bool]:
    """True covers, False identity matched but moved, None absent.

    Identity compares exact type and value (evil-__eq__ values in
    the re-observed payload never match), offscreen only counts on
    a literal True, bounds are exact ints, and the element list is
    an exact bounded list/tuple -- a bare string never iterates.
    """
    if type(x) is not int or type(y) is not int:
        return None
    elements = payload.get("elements") if type(payload) is dict else None
    if type(elements) not in (list, tuple) or len(elements) > _MAX_ELEMENTS:
        return None
    for element in elements:
        if type(element) is not dict or element.get("offscreen") is True:
            continue
        matched = True
        for key, value in wanted.items():
            actual = element.get(key)
            if type(actual) is not type(value) or actual != value:
                matched = False
                break
        if not matched:
            continue
        bounds = _judged_bounds(element)
        if bounds is None:
            return False
        left, top, right, bottom = bounds
        return left <= x < right and top <= y < bottom
    return None


# Frame-change gating (MiniSkydive audit 2026-12-29, design learned
# from MiG-NJU/MiniSkydive Apache-2.0: watch continuously, send on
# change). A live watch compares small grayscale grids; only a real
# change is worth a model frame. Judgement only -- capture/transport
# stay with their owners.
_MAX_GRID_CELLS = 16384
_DEFAULT_CELL_DELTA = 8
_DEFAULT_CHANGE_THRESHOLD = 0.01


def frame_grid_or_none(value: Any) -> Optional[Tuple[int, ...]]:
    """Exact bounded grayscale grid; garbage reads None.

    Plain bytes/list/tuple of exact ints 0..255 only -- bool, str,
    subclasses and oversize grids refuse, so a tampered grid cannot
    fake an unchanged screen.
    """
    if type(value) is bytes:
        cells = tuple(value)
    elif type(value) in (list, tuple):
        cells = tuple(value)
    else:
        return None
    if not cells or len(cells) > _MAX_GRID_CELLS:
        return None
    if any(type(c) is not int or c < 0 or c > 255 for c in cells):
        return None
    return cells


def frame_change_ratio_or_none(prev: Any, cur: Any, *,
                               cell_delta: Any = _DEFAULT_CELL_DELTA
                               ) -> Optional[float]:
    """Fraction of grid cells changed beyond ``cell_delta``.

    Length mismatch, garbage grids or a garbage delta read None --
    never a fabricated 0.0 that would suppress a real change.
    """
    if type(cell_delta) is not int or cell_delta < 0 or cell_delta > 255:
        return None
    a = frame_grid_or_none(prev)
    b = frame_grid_or_none(cur)
    if a is None or b is None or len(a) != len(b):
        return None
    changed = sum(1 for x, y in zip(a, b) if abs(x - y) > cell_delta)
    return changed / len(a)


def frame_worth_sending(prev: Any, cur: Any, *,
                        threshold: Any = _DEFAULT_CHANGE_THRESHOLD,
                        cell_delta: Any = _DEFAULT_CELL_DELTA) -> bool:
    """True when the frame changed enough to spend a model frame.

    Unjudgeable input or threshold reads True: never silently drop
    a frame we cannot prove unchanged.
    """
    if type(threshold) not in (int, float) or isinstance(threshold, bool):
        return True
    if threshold != threshold or threshold < 0 or threshold > 1:
        return True
    ratio = frame_change_ratio_or_none(prev, cur, cell_delta=cell_delta)
    if ratio is None:
        return True
    return ratio >= threshold


# Grounding coordinates (Agent S audit 2026-12-29, design learned
# from simular-ai/Agent-S Apache-2.0: a grounding model emits
# normalized 0..1000 points). Judged here, sole authority: exact
# ints only, garbage refuses -- never int() coercion turning
# True/1.9/"5" into a real click point.
_MAX_SCREEN_DIM = 100000


def judged_click_point(x: Any, y: Any) -> Optional[Tuple[int, int]]:
    """Exact bounded pixel point, or None for anything else."""
    if type(x) is not int or type(y) is not int:
        return None
    if not (0 <= x <= _MAX_SCREEN_DIM and 0 <= y <= _MAX_SCREEN_DIM):
        return None
    return x, y


def grounding_point_to_pixel(nx: Any, ny: Any, width: Any,
                             height: Any) -> Optional[Tuple[int, int]]:
    """Normalized 0..1000 grounding point -> pixel inside the frame.

    1000 is the far edge and lands on the last pixel, never
    off-screen. Garbage point or dimensions read None.
    """
    if type(nx) is not int or type(ny) is not int:
        return None
    if not (0 <= nx <= 1000 and 0 <= ny <= 1000):
        return None
    if type(width) is not int or type(height) is not int:
        return None
    if not (1 <= width <= _MAX_SCREEN_DIM
            and 1 <= height <= _MAX_SCREEN_DIM):
        return None
    px = min(nx * width // 1000, width - 1)
    py = min(ny * height // 1000, height - 1)
    return px, py
