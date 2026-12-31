"""Windows observer/backend shape judgement sole authority
(windows-check 20261226).

The injectable Win32/UIA surface returns whatever a backend (or a
test double, or a half-broken pywin32) hands back.  Before this,
``available="false"`` read as available, a bare-string handle list
split into fake windows/elements, garbage handles crashed
``int()``, container titles/class names were ``str()``-repr-ridden
past the contracts' read-surface cleaning (token fields included),
bool/float pid/handle/control-id truncated into facts, a 2-tuple
rect crashed fullscreen unpacking, ``offscreen="false"`` and
garbage locator fields rode into click targets, a bare-string
child list counted as elements, BGRA bool/float dims and str raw
crashed or encoded, ``mouse_click(button="middle")`` silently
became a LEFT click, and injected ``allowed_apps`` specs could
carry arbitrary exe paths past the bare-name whitelist promise.

Read faces clean garbage to empty/unknown and count read errors;
write/input faces refuse ValueError before any platform call.
Text/flag/int/bounds judgement delegates to ``action_value``.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from .action_value import clean_bounds, clean_text, flag_or_false
from .policy_value import safe_attr, strict_int
from src.common.policy_value import flag_unless_exact_false as _flag_unless_exact_false
offscreen_or_true = _flag_unless_exact_false  # sole authority: policy_value.flag_unless_exact_false (ci-other-cluster-a21)

MAX_COORD = 100000
MAX_PIXELS = 64_000_000
MAX_DIM = 32768
MAX_KEY_TEXT = 10000
_EXE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.exe$", re.IGNORECASE)
_APP_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def handle_or_none(value: Any) -> Optional[int]:
    """Real positive HWND only; bool/float/str/negative are garbage."""
    number = strict_int(value)
    return number if number is not None and number > 0 else None


def handle_list(value: Any) -> Optional[Tuple[List[int], int]]:
    """(judged handles, garbage count); non-list/tuple reads None.

    A bare string is one garbage value, never a sequence of
    one-character fake handles.
    """
    if type(value) not in (list, tuple):
        return None
    handles: List[int] = []
    bad = 0
    for item in value:
        judged = handle_or_none(item)
        if judged is None:
            bad += 1
        else:
            handles.append(judged)
    return handles, bad


def pid_or_none(value: Any) -> Optional[int]:
    number = strict_int(value)
    return number if number is not None and number > 0 else None


def rect_or_none(value: Any) -> Optional[Tuple[int, int, int, int]]:
    return clean_bounds(value)


def text_or_empty(value: Any, high: int = 2000) -> str:
    if type(high) is not int:
        return ""
    return clean_text(value, high)


def flag(value: Any) -> bool:
    return flag_or_false(value)


def process_tuple(value: Any) -> Tuple[str, str, str]:
    """(name, exe, error) read surface; garbage cleans, never repr."""
    if type(value) not in (list, tuple) or len(value) != 3:
        return "", "", "process_unavailable:shape"
    name, exe, error = value
    return (clean_text(name, 512), clean_text(exe, 4096),
            clean_text(error, 512))


def bounds_dict(rect: Any) -> Optional[Dict[str, int]]:
    """UIA BoundingRectangle -> dict; strict ints, positive area."""
    parts = [strict_int(safe_attr(rect, name))
             for name in ("left", "top", "right", "bottom")]
    if any(part is None for part in parts):
        return None
    left, top, right, bottom = parts  # type: ignore[misc]
    if right <= left or bottom <= top:
        return None
    return {"left": left, "top": top, "right": right, "bottom": bottom}


def locator_index(value: Any) -> int:
    number = strict_int(value)
    return number if number is not None and number >= 0 else -1


def children_list(value: Any) -> Optional[List[Any]]:
    if type(value) not in (list, tuple):
        return None
    return list(value)


def center_or_none(value: Any) -> Optional[Dict[str, int]]:
    if not type(value) is dict:
        return None
    x, y = strict_int(value.get("x")), strict_int(value.get("y"))
    if x is None or y is None:
        return None
    if abs(x) > MAX_COORD or abs(y) > MAX_COORD:
        return None
    return {"x": x, "y": y}


def bgra_shape(raw: Any, width: Any, height: Any) -> Tuple[bytes, int, int]:
    """Write face: bytes-like raw + strict bounded dims or ValueError."""
    w, h = strict_int(width), strict_int(height)
    if w is None or h is None or not (0 < w <= MAX_DIM) \
            or not (0 < h <= MAX_DIM) or w * h > MAX_PIXELS:
        raise ValueError("截图像素缓冲与尺寸不符："
                         f"{width if type(width) is int else type(width).__name__}x"
                         f"{height if type(height) is int else type(height).__name__}")
    if not isinstance(raw, (bytes, bytearray, memoryview)):
        raise ValueError("截图像素缓冲不是字节")
    data = bytes(raw)
    if len(data) != w * h * 4:
        raise ValueError(
            f"截图像素缓冲与尺寸不符：{w}x{h} vs {len(data)} 字节")
    return data, w, h


def coord_or_raise(value: Any, name: str) -> int:
    number = strict_int(value)
    if number is None or abs(number) > MAX_COORD:
        raise ValueError(f"invalid {name} coordinate")
    return number


def button_or_raise(value: Any) -> str:
    if type(value) is not str or value not in ("left", "right"):
        raise ValueError("unsupported mouse button")
    return value  # type: ignore[return-value]


def keys_or_raise(value: Any, vk_names: Any) -> List[str]:
    """Key combo write face: list/tuple of VK names or single chars.

    A bare string is refused (it would split into per-char presses
    the caller never asked for as a combo)."""
    if type(value) not in (list, tuple) or not value:
        raise ValueError("unsupported key combo")
    keys: List[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ValueError("unsupported key in combo")
        lowered = item.lower()
        if lowered in vk_names:
            keys.append(lowered)
        elif len(item) == 1 and item.isprintable() \
                and not (0xD800 <= ord(item) <= 0xDFFF):
            keys.append(item)
        else:
            raise ValueError("unsupported key in combo")
    return keys


def key_text_or_raise(value: Any) -> str:
    if not isinstance(value, str) or len(value) > MAX_KEY_TEXT \
            or "\x00" in value \
            or any(0xD800 <= ord(ch) <= 0xDFFF for ch in value):
        raise ValueError("unsupported key text")
    return value


def allowed_apps_or_raise(value: Any) -> Dict[str, Dict[str, str]]:
    """Whitelist write face: bare exe names only, never paths.

    The empty exe is the fixed default-browser entry; every other
    entry must be a bare ``*.exe`` file name so ``_open`` can never
    be steered to an arbitrary path/command by a garbage spec."""
    if not isinstance(value, dict) or not value:
        raise ValueError("invalid allowed_apps shape")
    judged: Dict[str, Dict[str, str]] = {}
    for app, spec in value.items():
        if not isinstance(app, str) or not _APP_RE.match(app) \
                or not isinstance(spec, dict):
            raise ValueError("invalid allowed_apps shape")
        exe, label = spec.get("exe"), spec.get("label")
        if not isinstance(exe, str) or not isinstance(label, str) \
                or not label or len(label) > 128 \
                or (exe and not _EXE_RE.match(exe)):
            raise ValueError("invalid allowed_apps shape")
        judged[app] = {"exe": exe, "label": label}
    return judged
