"""Media (video) shape judgement sole authority (media-check).

Residual surface after image/vision/multimodal/download checks:
``video_generate`` shadowed the imported ``image_path`` shape
function with its own parameter, so any truthy image_path/out_path
crashed with ``TypeError: 'str' object is not callable``;
``image_to_video`` int()-truncated float fps, accepted bool
duration/fps/zoom, crashed on container src/out paths, existing-dir
out paths and file parents, failed odd-dimension sources inside
ffmpeg (yuv420p needs even sides), had no pixel cap, and
``MediaVideo`` direct construction stored garbage.  Clamp/range
judgement stays with the TS cores; this module only judges shapes,
delegating path/prompt/int/token shapes to ``image_value``.
"""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any, Optional

from src.common.image_value import MAX_PIXELS, image_int, image_path

_NUM_RE = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?\Z")

__all__ = [
    "MAX_PIXELS",
    "media_even_side",
    "media_fps",
    "media_number",
    "media_out_path",
    "media_path",
]


def media_path(value: Any) -> Optional[Path]:
    """Source media path shape (delegates image_value)."""
    return image_path(value)


def media_out_path(value: Any) -> Optional[Path]:
    """Output file path: not an existing dir, parent not a file."""
    path = image_path(value)
    if path is None:
        return None
    try:
        if path.is_dir():
            return None
        parent = path.parent
        if parent.exists() and not parent.is_dir():
            return None
    except OSError:
        return None
    return path


def media_number(value: Any) -> Optional[float]:
    """True finite number or numeric string; bool/container never."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
    elif isinstance(value, str) and _NUM_RE.fullmatch(value.strip()):
        number = float(value.strip())
    else:
        return None
    return number if math.isfinite(number) else None


def media_fps(value: Any) -> Optional[int]:
    """True integer fps; bool/float never truncate."""
    return image_int(value)


def media_even_side(value: int) -> int:
    """Even side for yuv420p encoding (127 -> 126)."""
    return value - (value % 2)
