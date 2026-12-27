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
    "MAX_VIDEO_FRAMES",
    "media_even_side",
    "media_fps",
    "media_number",
    "media_out_path",
    "media_path",
    "judged_media_method",
    "judged_media_params",
    "judged_media_space",
    "media_error_parts",
    "video_frame_ok",
    "video_max_frames",
]

MAX_VIDEO_FRAMES = 60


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


def video_max_frames(value: Any) -> Optional[int]:
    """True-int frame budget clamped 1..60; bool/float/str never.

    Direct ``_extract_video_frames`` callers bypassed the
    VideoPerceiver constructor clamp: 0 divided by zero, True
    read one frame, 2.9 truncated, "3" crashed, 99999 unbounded.
    """
    if type(value) is not int:
        return None
    return max(1, min(MAX_VIDEO_FRAMES, value)) if value > 0 else None


# media-check 2026-12-27: dual-engine media-video adapter
# envelope judgement delegates failure_value, no second copy.
def judged_media_space(value):
    """Bounded single-token envelope Space; garbage reads None."""
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_media_method(value, methods):
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_media_params(value):
    """Real mapping params, secret-named keys dropped; else None."""
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def media_error_parts(error, label):
    """Judged error parts; neutral message carries the core label."""
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = f"{label} core refused"
    return parts


def video_frame_ok(width: Any, height: Any) -> bool:
    """Decoded frame sides: true positive ints within pixel cap.

    An 8000x8000 frame previously decoded and PNG-encoded whole
    (64M pixels) with no cap.
    """
    if type(width) is not int or type(height) is not int:
        return False
    return width > 0 and height > 0 and width * height <= MAX_PIXELS
