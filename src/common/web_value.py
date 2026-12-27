"""Web preview shape judgement sole authority (web-check).

Browser/research/httpx surfaces stay with their authorities; this
module only judges shapes at the static web preview boundary
(``src.ai.preview_server``). Before this, container root/entry were
``str()``-ified into paths and echoed repr (sensitive fields rode),
surrogate paths crashed raw, garbage ``idle_seconds`` crashed
``float()`` after the socket was bound but before registration
(leaked, unstoppable), env idle ``inf``/``nan`` disabled expiry
forever, ``_self_check`` fetched any URL scheme/host (``file://``
read local files) despite its local-only contract, unhashable
preview ids crashed ``stop``, garbage file limits crashed slicing,
and tampered records echoed container port/root into ``active()``
while garbage ``last_access`` crashed the watchdog delay. Bounded
text delegates to ``action_value``.
"""
from __future__ import annotations

import math
import urllib.parse
from typing import Any, Optional

from .action_value import text_or_none

MAX_PATH_CHARS = 4096
MAX_ID_CHARS = 128
MAX_REASON_CHARS = 128
MAX_IDLE_SECONDS = 7 * 24 * 3600.0
MAX_CHECK_TIMEOUT = 30.0
DEFAULT_FILE_LIMIT = 30
MAX_FILE_LIMIT = 1000


def _has_surrogate(text: str) -> bool:
    return any(0xD800 <= ord(ch) <= 0xDFFF for ch in text)


def web_text_or_none(value: Any,
                     max_chars: int = MAX_PATH_CHARS) -> Optional[str]:
    """Bounded real text or None; surrogates/NUL never ride."""
    text = text_or_none(value, max_chars)
    if text is None or _has_surrogate(text):
        return None
    return text


def path_or_none(value: Any) -> Optional[str]:
    """Non-empty path text or None (root/entry shapes)."""
    text = web_text_or_none(value)
    if text is None or not text.strip():
        return None
    return text


def idle_seconds_or_none(value: Any) -> Optional[float]:
    """Idle expiry: finite number, <=0 disables, capped; else None.

    Bool/string/container/NaN/inf/huge read None (garbage), never a
    silently-never-expiring preview.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number) or number > MAX_IDLE_SECONDS:
        return None
    return number


def env_idle_or_default(raw: Any, default: float) -> float:
    """Env idle text judged; garbage/inf/nan read the default."""
    text = web_text_or_none(raw, 64)
    if text is None or not text.strip():
        return default
    try:
        parsed = float(text.strip())
    except ValueError:
        return default
    judged = idle_seconds_or_none(parsed)
    return default if judged is None else judged


def preview_id_or_none(value: Any) -> Optional[str]:
    text = web_text_or_none(value, MAX_ID_CHARS)
    if text is None or not text.strip():
        return None
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return None
    return text


def reason_or_default(value: Any) -> str:
    text = web_text_or_none(value, MAX_REASON_CHARS)
    if text is None or not text.strip():
        return "unspecified"
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in text):
        return "unspecified"
    return text.strip()


def file_limit_or_default(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return DEFAULT_FILE_LIMIT
    if value <= 0:
        return DEFAULT_FILE_LIMIT
    return min(value, MAX_FILE_LIMIT)


def check_timeout_or_default(value: Any, default: float = 3.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        return default
    return min(number, MAX_CHECK_TIMEOUT)


def local_check_url_or_none(value: Any) -> Optional[str]:
    """Only http://127.0.0.1[:port]/... self-check targets.

    No other scheme/host, no userinfo, valid port, no surrogates.
    """
    text = web_text_or_none(value, 8192)
    if text is None or not text.strip():
        return None
    text = text.strip()
    try:
        parsed = urllib.parse.urlsplit(text)
        port = parsed.port
    except ValueError:
        return None
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1":
        return None
    if parsed.username or parsed.password:
        return None
    if port is not None and not (1 <= port <= 65535):
        return None
    return text


def port_or_none(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 1 <= value <= 65535 else None


def last_access_or_zero(value: Any) -> float:
    """Tampered last_access reads 0 (expired), never crashes/immortal."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    number = float(value)
    return number if math.isfinite(number) and number > 0 else 0.0
