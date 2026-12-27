"""Settings judgement sole authority (settings-check 2026-12-27).

Residual settings surfaces took tampered shapes at face value:
``set_chat_tool_enabled(tid, "false")`` bool()-read True and
enabled the tool, a container tool id rode its repr (secret
included) into the refusal, stored unknown/unbounded override
keys were rewritten forever, the system-settings aggregate
echoed section exception text and container model ids, a
tampered voice verdict (``ok="false"``) read as a pass and a
missing stored value leaked the sentinel object, and the dual
voice contract crashed / echoed on garbage envelopes. Shape
judgement lives here; flag truth delegates to
``restart_value.judged_flag``, bounded text to
``open_value.judged_text``. Voice tuning semantics stay with
the TS core -- this module only judges verdict shape.
"""
from __future__ import annotations

import math
import os
from typing import Any, Iterable, Optional

from .open_value import judged_text
from .restart_value import judged_flag

__all__ = [
    "judged_account_settings",
    "judged_enabled",
    "judged_reminder_method",
    "judged_reminder_params",
    "judged_reminder_space",
    "reminder_error_parts",
    "judged_flag",
    "judged_grade",
    "judged_overrides",
    "judged_settings_document",
    "judged_voice_save",
    "judged_path",
    "judged_tool_id",
    "voice_load_verdict",
    "voice_validate_verdict",
]

MAX_TOOL_ID_CHARS = 128
MAX_PATH_CHARS = 4096
_VOICE_FIELDS = frozenset({"silence", "interrupt_min", "cooldown"})
_VOICE_SOURCES = frozenset({"stored", "default", "env"})


def judged_tool_id(value: Any) -> str:
    """Bounded single-token tool id, else empty (never a repr)."""
    text = judged_text(value, MAX_TOOL_ID_CHARS)
    if not text or any(ch.isspace() for ch in text):
        return ""
    return text


def judged_enabled(value: Any) -> Optional[bool]:
    """Only a real bool is a switch position; garbage is None."""
    return value if isinstance(value, bool) else None


def judged_path(value: Any) -> Optional[str]:
    """Settings file path: bounded str/PathLike, else None."""
    if value is None:
        return None
    if isinstance(value, os.PathLike):
        value = os.fspath(value)
    if not isinstance(value, str) or not value \
            or len(value) > MAX_PATH_CHARS or "\x00" in value:
        return None
    return value


def judged_overrides(raw: Any, known: Iterable[str]) -> dict:
    """Stored overrides: known tool ids with real-bool values only."""
    if not isinstance(raw, dict):
        return {}
    known_set = set(known)
    return {
        tool_id: value
        for tool_id, value in raw.items()
        if tool_id in known_set and isinstance(value, bool)
    }


def _judged_ms(value: Any) -> Optional[int]:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value if 0 <= value <= 60000 else None


def _judged_stored_ms(value: Any) -> Any:
    # TS core already judged stored semantics (float silence /
    # bool cooldown quirks preserved); shape only: a finite
    # number in band, never a container/sentinel/string.
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        return value if 0 <= value <= 60000 else None
    if isinstance(value, float) and math.isfinite(value) \
            and 0 <= value <= 60000:
        return value
    return None


def voice_validate_verdict(verdict: Any) -> Optional[str]:
    """Refused field, None on a real pass, ValueError on garbage."""
    if not isinstance(verdict, dict):
        raise ValueError("voice settings verdict malformed")
    if verdict.get("ok") is True:
        return None
    field = verdict.get("field")
    if verdict.get("ok") is False and field in _VOICE_FIELDS:
        return field
    raise ValueError("voice settings verdict malformed")


def voice_load_verdict(verdict: Any, stored: dict) -> dict:
    """Resolved voice values from a judged load verdict.

    ``stored`` maps silence/interrupt_min/cooldown to the raw
    stored values; a "stored" source with a garbage stored
    value fails closed instead of leaking it (or a sentinel).
    """
    if not isinstance(verdict, dict):
        raise ValueError("voice settings verdict malformed")
    out = {}
    for prefix, name, key in (
            ("silence", "silence", "min_silence_duration_ms"),
            ("interrupt", "interrupt_min", "interrupt_min_ms"),
            ("cooldown", "cooldown", "interrupt_cooldown_ms")):
        source = verdict.get(f"{prefix}_source")
        if source not in _VOICE_SOURCES:
            raise ValueError("voice settings verdict malformed")
        if source == "stored":
            value = _judged_stored_ms(stored.get(name))
        else:
            value = _judged_ms(verdict.get(f"{prefix}_value"))
        if value is None:
            raise ValueError("voice settings verdict malformed")
        out[key] = value
    out["env_override"] = judged_flag(verdict.get("env_override"))
    return out


def judged_reminder_space(value: Any) -> Optional[str]:
    """Bounded single-token envelope Space; garbage reads None."""
    from .failure_value import failure_space_or_none

    return failure_space_or_none(value)


def judged_reminder_method(value: Any, methods: Any) -> Optional[str]:
    from .failure_value import failure_method_or_none

    return failure_method_or_none(value, methods)


def judged_reminder_params(value: Any) -> Optional[dict]:
    """Real mapping params, secret-named keys dropped; else None."""
    from .failure_value import failure_params_or_none

    return failure_params_or_none(value)


def reminder_error_parts(error: Any) -> dict:
    from .failure_value import failure_error_parts

    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = "reminder_settings core refused"
    return parts


def judged_account_settings(raw: Any) -> dict:
    """Stored account policy: known keys with judged values only.

    Unknown/unbounded keys (and secret-bearing values under them)
    are dropped instead of being rewritten forever on each save;
    the source file itself is not rewritten by a read.
    """
    if not isinstance(raw, dict):
        return {}
    out = {}
    allow = judged_enabled(raw.get("allow_self_registration"))
    if allow is not None:
        out["allow_self_registration"] = allow
    from .lock_value import idle_timeout_int_or_none

    idle = idle_timeout_int_or_none(
        raw.get("idle_lock_timeout_seconds"))
    if idle is not None:
        out["idle_lock_timeout_seconds"] = idle
    return out


def judged_settings_document(text: Any) -> dict:
    """Stored settings JSON: bounded, duplicate keys rejected.

    Delegates to config_value's sole JSON-config judgement;
    garbage/deep/unbounded reads empty instead of crashing or
    last-wins shadowing an earlier setting.
    """
    from .config_value import parse_json_config_mapping

    parsed = parse_json_config_mapping(text)
    return parsed if isinstance(parsed, dict) else {}


def judged_grade(entry: Any) -> dict:
    """Deep-enough grade copy: caller mutation cannot poison
    the registry (permissions list is copied, scalars judged)."""
    if not isinstance(entry, dict):
        return {}
    out = {}
    for key in ("grade", "confirm", "source_kind"):
        text = judged_text(entry.get(key), 64)
        if text:
            out[key] = text
    perms = entry.get("permissions")
    out["permissions"] = [
        p for p in perms if judged_text(p, 64)
    ][:16] if isinstance(perms, list) else []
    out["default_enabled"] = entry.get("default_enabled") is True
    return out


def judged_voice_save(silence: Any, interrupt: Any,
                      cooldown: Any) -> Optional[dict]:
    """Save payload shape: real ints in band, else None.

    A tampered ok-verdict must not write containers/secrets;
    band semantics stay with the TS core, shape is judged here.
    """
    values = {}
    for key, value, lo, hi in (
            ("min_silence_duration_ms", silence, 0, 60000),
            ("interrupt_min_ms", interrupt, 0, 60000),
            ("interrupt_cooldown_ms", cooldown, 0, 60000)):
        if isinstance(value, bool) or not isinstance(value, int) \
                or not lo <= value <= hi:
            return None
        values[key] = value
    return values
