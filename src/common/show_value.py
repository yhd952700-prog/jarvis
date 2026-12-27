"""Show judgement sole authority (show-check 2026-12-27).

Residual show/display surfaces took tampered shapes straight onto
the screen: container provider/model/target/alert names rode into
user copy via ``str()`` repr (secret fields included),
``enabled="false"`` read enabled, non-mapping rows crashed the
display decorators, ``technical_detail`` echoed secret-named
fields verbatim, a container trace id rode into the 5xx body,
the native error page injected its title unescaped, garbage
port/owner crashed the conflict page, ``show="false"`` showed
the window anyway, and a container tray instance key silently
derived a class name from its repr. Garbage now fails closed:
only bounded real text is shown, only real True shows/enables,
secret-named payload fields are hidden, nothing echoes.
Text judgement delegates to ``open_value.judged_text``.
"""
from __future__ import annotations

import html
import math
import re
from typing import Any, Mapping, Optional

from .open_value import judged_text

__all__ = [
    "display_block",
    "display_text",
    "enabled_label",
    "html_text",
    "judged_port",
    "mapping_or_empty",
    "redacted_payload",
    "show_flag",
    "trace_id_text",
]

_SECRET_KEY_RE = re.compile(
    r"(?i)(?:api[_-]?key|secret|token|password|passwd|credential|"
    r"authorization|private[_-]?key|access[_-]?key)"
)
_TRACE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def display_text(value: Any, max_chars: int = 200) -> str:
    """Bounded real single-line text for display, else empty."""
    return judged_text(value, max_chars)


def display_block(value: Any, max_chars: int = 2000) -> str:
    """Bounded real multi-line text (reason blocks), else empty."""
    if not isinstance(value, str) or len(value) > max_chars:
        return ""
    if any((ord(ch) < 32 and ch not in "\n\t") or ord(ch) == 127
           for ch in value):
        return ""
    return value.strip()


def html_text(value: Any, max_chars: int = 2000) -> str:
    """Judged text, HTML-escaped for native pages; garbage empty."""
    return html.escape(display_block(value, max_chars), quote=True)


def mapping_or_empty(value: Any) -> Mapping[str, Any]:
    """Real mapping only; garbage rows read as empty, never crash."""
    return value if isinstance(value, Mapping) else {}


def enabled_label(value: Any) -> str:
    """None=可用 (legacy), real True/False only, garbage 未知."""
    if value is None:
        return "可用"
    if value is True:
        return "已启用"
    if value is False:
        return "未启用"
    return "未知"


def show_flag(value: Any) -> bool:
    """Only real True shows; ``"false"``/containers never show."""
    return value is True


def judged_port(value: Any) -> Optional[int]:
    """Real int port 1..65535, else None (bool/text never port)."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def trace_id_text(value: Any) -> str:
    """Bounded trace token only; container repr never rides."""
    if not isinstance(value, str):
        return ""
    text = value.strip()
    return text if _TRACE_RE.match(text) else ""


def redacted_payload(value: Any, _depth: int = 0) -> Any:
    """Diagnostic payload copy: secret-named fields hidden.

    Machine fields stay for the diagnostics page, but secret
    values, container reprs and unbounded nesting never ride
    into ``technical_detail``.
    """
    if _depth > 6:
        return "已隐藏"
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key, item in list(value.items())[:100]:
            name = display_text(key, 200) if isinstance(key, str) else ""
            if not name:
                continue
            out[name] = ("已隐藏" if _SECRET_KEY_RE.search(name)
                         else redacted_payload(item, _depth + 1))
        return out
    if isinstance(value, (list, tuple)):
        return [redacted_payload(item, _depth + 1)
                for item in list(value)[:100]]
    if isinstance(value, str):
        return value[:4000]
    if isinstance(value, bool) or value is None:
        return value
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else "已隐藏"
    return f"<{type(value).__name__}>"
