"""Session identity/shape judgement (session check b 2026-12-26).

Single authority for what may name or shape a session across the
automation, terminal, device-relay and voice session faces.
Before this, each face str()-ified its own inputs: a list
principal became the repr principal ``"['alice']"``, a bare
secret-name string was split into single characters before the
vault lookup, a NaN terminal timeout rode into the approval
hash and the runner, a corrupt ``lan_access.json`` (a JSON list)
crashed device-token issue with AttributeError, and a garbage
voice ``agent_id`` silently bound listening state to a repr --
or, when blank-ish, to the Jarvis body itself.

Write faces refuse (None / caller raises); read faces clean
garbage to empty/unknown and never match a real session.
Principal judgement delegates to ``principal_names`` (the
principal authority); label text delegates to ``draft_value``.
"""
from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Dict, List, Optional

from .draft_value import draft_body_or_none, draft_label_or_none
from .principal_names import principal_or_none

SESSION_ID_MAX_CHARS = 128
DEVICE_ID_MIN_CHARS = 4
DEVICE_ID_MAX_CHARS = 64
REASON_MAX_CHARS = 1000
PREVIEW_MAX_CHARS = 2000
ACTION_MAX_CHARS = 128
SECRET_NAME_MAX_CHARS = 128
MAX_SECRET_NAMES = 32
PARAMS_MAX_KEYS = 64
PARAM_KEY_MAX_CHARS = 128

_TOKEN_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:\-]*$")
_SECRET_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def session_id_or_none(value: Any,
                       max_chars: int = SESSION_ID_MAX_CHARS
                       ) -> Optional[str]:
    """Bounded single-token session/bot/space id, or None."""
    if not isinstance(value, str):
        return None
    token = value.strip()
    if not token or len(token) > max_chars:
        return None
    return token if _TOKEN_RE.match(token) else None


def session_principal_or_none(value: Any) -> Optional[str]:
    """Canonical principal for a session owner, or None."""
    return principal_or_none(value)


def principal_kind_or_unknown(value: Any) -> str:
    """Principal kind token; garbage reads ``unknown`` (closed)."""
    if not isinstance(value, str):
        return "unknown"
    kind = value.strip().lower()
    if not kind or len(kind) > 64 or not _TOKEN_RE.match(kind):
        return "unknown"
    return kind


def session_label_or_none(value: Any, max_chars: int) -> Optional[str]:
    """Bounded single-line label; blank/None reads ``""``."""
    label = draft_label_or_none(value)
    if label is None or len(label) > max_chars:
        return None
    return label


def session_reason_clean(value: Any) -> str:
    """Close/freeze reason: always cleanable, never a repr.

    Closing or freezing must never fail because the reason was
    garbage, so an invalid reason reads empty instead of
    refusing the safety action.
    """
    label = session_label_or_none(value, REASON_MAX_CHARS)
    return label if label else ""


def session_preview_or_none(value: Any) -> Optional[str]:
    if not isinstance(value, str) or len(value) > PREVIEW_MAX_CHARS:
        return None
    body = draft_body_or_none(value)
    return body if body else None


def _json_native(value: Any, depth: int = 0) -> bool:
    if depth > 8:
        return False
    if value is None or isinstance(value, (bool, str)):
        return not isinstance(value, str) or len(value) <= 100_000
    if isinstance(value, int):
        return abs(value) <= 10 ** 18
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return len(value) <= 1000 and all(
            _json_native(item, depth + 1) for item in value)
    if isinstance(value, dict):
        return len(value) <= PARAMS_MAX_KEYS and all(
            isinstance(key, str)
            and session_label_or_none(key, PARAM_KEY_MAX_CHARS)
            and _json_native(item, depth + 1)
            for key, item in value.items())
    return False


def session_params_or_none(value: Any) -> Optional[Dict[str, Any]]:
    """Action params: a bounded JSON-native mapping, or None.

    ``None`` reads the empty mapping (unset).  A list of pairs,
    non-string keys, arbitrary objects (whose repr would enter
    the fingerprint/audit) and NaN/inf are refused.
    """
    if value is None:
        return {}
    if not isinstance(value, dict) or len(value) > PARAMS_MAX_KEYS:
        return None
    if not _json_native(value):
        return None
    return dict(value)


def session_timeout_or_none(value: Any, *, default: float,
                            low: float, high: float) -> Optional[float]:
    """Strict finite timeout clamped to [low, high], or None.

    ``None`` reads ``default``.  Bool/str/NaN/inf are refused:
    NaN previously survived min/max clamping into the approval
    hash and the runner.
    """
    if value is None:
        return float(default)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return min(max(number, float(low)), float(high))


def secret_names_or_none(value: Any) -> Optional[List[str]]:
    """Vault secret names: env-var tokens, deduped, or None.

    A bare string is ONE name, never its characters (``"API_KEY"``
    previously reached the vault as ``['A', 'P', 'I', ...]``).
    """
    if value is None:
        return []
    if isinstance(value, str):
        items: List[Any] = [value]
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return None
    if len(items) > MAX_SECRET_NAMES:
        return None
    names: List[str] = []
    for item in items:
        if not isinstance(item, str):
            return None
        name = item.strip()
        if not name or len(name) > SECRET_NAME_MAX_CHARS \
                or not _SECRET_NAME_RE.match(name):
            return None
        if name not in names:
            names.append(name)
    return names


def device_id_or_none(value: Any) -> Optional[str]:
    token = session_id_or_none(value, DEVICE_ID_MAX_CHARS)
    if token is None or len(token) < DEVICE_ID_MIN_CHARS:
        return None
    return token


def stored_config_principal(settings: Any) -> Optional[str]:
    """Principal from a stored relay config mapping, or None.

    A corrupt config (JSON list, list principal, reserved name)
    reads None so the caller falls back to the root account
    instead of crashing or issuing for a repr principal.
    """
    if not isinstance(settings, dict):
        return None
    return principal_or_none(settings.get("principal"))


def session_text_clean(value: Any, max_chars: int) -> str:
    """Read-face cleaning for header/audit text: garbage reads ""."""
    if not isinstance(value, str):
        return ""
    text = value.strip()[:max_chars]
    if any(unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
           and ch not in ("\u200c", "\u200d") for ch in text):
        return ""
    return text
