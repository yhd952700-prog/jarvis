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
import unicodedata
from typing import Any, Iterable, Optional

from .open_value import judged_text
from .restart_value import judged_flag

__all__ = [
    "judged_account_settings",
    "judged_authority_settings",
    "judged_privacy_settings",
    "judged_wake_settings",
    "judged_workspace_settings",
    "judged_key_status",
    "judged_retention_report",
    "judged_retention_settings",
    "judged_voice_fact",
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


def _unsafe_text(text: str) -> bool:
    return any(
        ch not in ("\u200c", "\u200d")
        and unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")
        for ch in text)


def _noncharacter(text: str) -> bool:
    return any(0xFDD0 <= ord(ch) <= 0xFDEF
               or ord(ch) & 0xFFFE == 0xFFFE for ch in text)


def _has_substance(text: str) -> bool:
    return any(unicodedata.category(ch)[0] in "LN"
               or unicodedata.category(ch) == "So" for ch in text)


def _canonical_key(key: str) -> str:
    from .principal_names import shadow_fold_text

    return shadow_fold_text(key).strip()


def _matches(raw: Any, key: str) -> list:
    """Values under exact/shadow spellings of a known key (g).

    A stored explicit ``false`` under a ZWSP key was ignored and
    fell back to the default-open product default; evil str
    subclass keys crashed the lookup. Exact str keys only,
    canonical spelling match, bounded scan past garbage rows.
    """
    if not isinstance(raw, dict):
        return []
    from itertools import islice

    exact, shadow = [], []
    for k, value in islice(dict.items(raw), 65536):
        if type(k) is not str or len(k) > 128:
            continue
        if k == key:
            exact.append(value)
        elif _canonical_key(k) == key:
            shadow.append(value)
    return exact + shadow


def _field(raw: Any, key: str) -> Any:
    values = _matches(raw, key)
    return values[0] if values else None


def _field_bool(raw: Any, key: str, judge) -> Optional[bool]:
    """Judged switch across spellings; safer False wins (g)."""
    seen = [judge(v) for v in _matches(raw, key)]
    if False in seen:
        return False
    if True in seen:
        return True
    return None


def _judged_stamp(value: Any) -> str:
    """Real past ISO stamp, canonical; fake/future reads empty."""
    text = _exact_text(value, 64)
    if not text:
        return ""
    from datetime import datetime, timezone

    try:
        parsed = datetime.fromisoformat(
            text[:-1] + "+00:00" if text.endswith(("Z", "z"))
            else text)
    except ValueError:
        return ""
    if parsed.year < 2000:
        return ""
    moment = parsed if parsed.tzinfo else parsed.replace(
        tzinfo=timezone.utc)
    if moment.timestamp() > datetime.now(timezone.utc).timestamp() + 300:
        return ""
    return parsed.isoformat()


def _secret_shaped(text: str) -> bool:
    from .session_value import secret_shaped_text

    return secret_shaped_text(text)


def _exact_text(value: Any, max_chars: int) -> str:
    """Exact str only: subclass hooks never run, never a repr.

    Secret-shaped / bidi / surrogate text never rides a
    settings read face (f): a stored ``sk-...`` workspace name,
    authority stamp or key-status label rode verbatim before.
    """
    if type(value) is not str:
        return ""
    text = judged_text(value, max_chars)
    if not text or _unsafe_text(text) or _noncharacter(text) \
            or _secret_shaped(text) or not _has_substance(text):
        return ""
    # One identity: NFC + Zs fold + whitespace collapse, so a
    # NBSP/NFD spelling is not a second row beside the plain one.
    text = unicodedata.normalize("NFC", text)
    text = "".join(" " if unicodedata.category(ch) == "Zs" else ch
                   for ch in text)
    return " ".join(text.split())


def _identity_text(value: Any, max_chars: int) -> str:
    """Canonical single-token identity (tool/permission/model)."""
    if type(value) is not str or len(value) > max_chars * 4:
        return ""
    text = unicodedata.normalize(
        "NFC", unicodedata.normalize("NFKC", value)).strip()
    # Invisible format chars are shadow spelling, not a second
    # identity beside the plain one (ZWJ/ZWNJ names keep theirs).
    text = "".join(ch for ch in text
                   if ch in ("\u200c", "\u200d")
                   or unicodedata.category(ch) != "Cf")
    if not text or len(text) > max_chars \
            or any(ch.isspace() for ch in text) \
            or _unsafe_text(text) or _noncharacter(text) \
            or _secret_shaped(text) or not _has_substance(text):
        return ""
    return text


def _identity_list(raw: Any, cap: int, limit: int) -> list:
    if type(raw) is not list:
        return []
    out, seen = [], set()
    for item in list.__getitem__(raw, slice(1000)):
        text = _identity_text(item, cap)
        if text and text not in seen:
            seen.add(text)
            out.append(text)
            if len(out) >= limit:
                break
    return out


def _exact_int(value: Any, lo: int, hi: int) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if lo <= value <= hi else None


def _exact_number(value: Any,
                  nonnegative: bool = False) -> Optional[float]:
    if type(value) is int:
        number = float(value) if abs(value) <= 10 ** 15 else None
    elif type(value) is float and math.isfinite(value) \
            and abs(value) <= 10 ** 15:
        number = value + 0.0  # -0.0 canonicalises to 0.0
    else:
        number = None
    if number is not None and nonnegative and number < 0:
        return None
    return number


def judged_tool_id(value: Any) -> str:
    """Bounded single-token tool id, else empty (never a repr)."""
    return _identity_text(value, MAX_TOOL_ID_CHARS)


def judged_enabled(value: Any) -> Optional[bool]:
    """Only a real bool is a switch position; garbage is None."""
    return value if type(value) is bool else None


def judged_path(value: Any) -> Optional[str]:
    """Settings file path: bounded str/PathLike, else None."""
    if value is None:
        return None
    # Exact str / concrete PosixPath/WindowsPath only (type is
    # Path never matches a real Path): a PathLike subclass hook
    # must not run (it can crash and throw its secret).
    from pathlib import Path, PosixPath, WindowsPath

    if type(value) in (Path, PosixPath, WindowsPath):
        value = str(value)
    if type(value) is not str or not value \
            or len(value) > MAX_PATH_CHARS or "\x00" in value \
            or _unsafe_text(value) or _noncharacter(value) \
            or _secret_shaped(value):
        return None
    # Windows alias segments (ADS colon, reserved stems,
    # trailing dot) name a different file than they read (g);
    # segment judgement delegates to path_value's authority.
    from .path_value import alias_component_or_none

    segments = value.replace("\\", "/").split("/")
    for index, segment in enumerate(segments):
        if not segment or segment in (".", ".."):
            continue
        if index == 0 and len(segment) == 2 and segment[1] == ":" \
                and segment[0].isalpha():
            continue
        if alias_component_or_none(segment) is None:
            return None
    return value


def judged_overrides(raw: Any, known: Iterable[str]) -> dict:
    """Stored overrides: known tool ids with real-bool values only."""
    if not isinstance(raw, dict):
        return {}
    # Known registry only as an exact container read from
    # storage: an evil iterable hook crashed / threw its secret,
    # and a huge stored dict was walked whole (f). Iterate the
    # bounded judged registry and look each id up instead.
    from itertools import islice

    if type(known) is dict:
        entries = list(islice(dict.keys(known), 10000))
    elif type(known) is list:
        entries = list.__getitem__(known, slice(10000))
    elif type(known) is tuple:
        entries = tuple.__getitem__(known, slice(10000))
    elif type(known) in (set, frozenset):
        entries = list(islice(set.__iter__(known), 10000))
    else:
        return {}
    # Stored shadow spellings match the known identity; a
    # conflicting duplicate disable wins over enable (g).
    stored = {}
    for k, value in islice(dict.items(raw), 65536):
        if type(value) is not bool:
            continue
        tool_id = judged_tool_id(k)
        if tool_id and stored.get(tool_id) is not False:
            stored[tool_id] = value
    out = {}
    for entry in entries:
        tool_id = judged_tool_id(entry)
        if tool_id and tool_id in stored and tool_id not in out:
            out[tool_id] = stored[tool_id]
    return out


def _judged_ms(value: Any) -> Optional[int]:
    if type(value) is not int:
        return None
    return value if 0 <= value <= 60000 else None


def _judged_stored_ms(value: Any) -> Any:
    # TS core already judged stored semantics (float silence /
    # bool cooldown quirks preserved); shape only: a finite
    # number in band, never a container/sentinel/string.
    if type(value) is bool:
        return value
    if type(value) is int:
        return value if 0 <= value <= 60000 else None
    if type(value) is float and math.isfinite(value) \
            and 0 <= value <= 60000:
        return value + 0.0
    return None


def voice_validate_verdict(verdict: Any) -> Optional[str]:
    """Refused field, None on a real pass, ValueError on garbage."""
    if not isinstance(verdict, dict):
        raise ValueError("voice settings verdict malformed")
    if _field(verdict, "ok") is True:
        return None
    field = _field(verdict, "field")
    if _field(verdict, "ok") is False and type(field) is str \
            and _canonical_key(field) in _VOICE_FIELDS:
        return _canonical_key(field)
    raise ValueError("voice settings verdict malformed")


def voice_load_verdict(verdict: Any, stored: dict) -> dict:
    """Resolved voice values from a judged load verdict.

    ``stored`` maps silence/interrupt_min/cooldown to the raw
    stored values; a "stored" source with a garbage stored
    value fails closed instead of leaking it (or a sentinel).
    """
    if not isinstance(verdict, dict) \
            or not isinstance(stored, dict):
        raise ValueError("voice settings verdict malformed")
    out = {}
    for prefix, name, key in (
            ("silence", "silence", "min_silence_duration_ms"),
            ("interrupt", "interrupt_min", "interrupt_min_ms"),
            ("cooldown", "cooldown", "interrupt_cooldown_ms")):
        source = _field(verdict, f"{prefix}_source")
        if type(source) is str:
            source = _canonical_key(source)
        if type(source) is not str or source not in _VOICE_SOURCES:
            raise ValueError("voice settings verdict malformed")
        if source == "stored":
            value = _judged_stored_ms(_field(stored, name))
        else:
            value = _judged_ms(_field(verdict, f"{prefix}_value"))
        if value is None:
            raise ValueError("voice settings verdict malformed")
        out[key] = value
    out["env_override"] = judged_flag(
        _field(verdict, "env_override"))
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
    allow = _field_bool(raw, "allow_self_registration",
                        judged_enabled)
    if allow is not None:
        out["allow_self_registration"] = allow
    from .lock_value import idle_timeout_int_or_none

    idle = idle_timeout_int_or_none(
        _field(raw, "idle_lock_timeout_seconds"))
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
        text = _exact_text(_field(entry, key), 64)
        if text:
            out[key] = text
    out["permissions"] = _identity_list(
        _field(entry, "permissions"), 64, 16)
    out["default_enabled"] = _field(entry, "default_enabled") is True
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
        if type(value) is not int or not lo <= value <= hi:
            return None
        values[key] = value
    return values


def judged_voice_fact(value: Any) -> dict:
    """Typed fact for the TS voice core; garbage reads ``other``.

    A huge int crashed str() conversion (digit limit) and an
    unbounded env/int string rode IPC; exact shapes only, ints
    bounded well past every tuning band.
    """
    if value is None:
        return {"kind": "null", "value": None}
    if type(value) is bool:
        return {"kind": "bool", "value": value}
    if type(value) is int:
        if abs(value) > 10 ** 9:
            return {"kind": "other", "value": None}
        return {"kind": "int", "value": str(value)}
    if type(value) is float:
        if math.isfinite(value):
            return {"kind": "float", "value": value + 0.0}
        tag = "nan" if math.isnan(value) else (
            "inf" if value > 0 else "-inf")
        return {"kind": "float", "value": tag}
    if type(value) is str:
        return {"kind": "string", "value": None}
    return {"kind": "other", "value": None}


def judged_retention_settings(raw: Any) -> dict:
    """Stored log-retention preference: known judged keys only.

    Unknown/secret keys are dropped instead of being rewritten
    forever on each save (source file untouched by reads).
    """
    if not isinstance(raw, dict):
        return {}
    from .journal_value import (
        retention_bytes_or_none, retention_days_or_none)

    out = {}
    days = retention_days_or_none(_field(raw, "retention_days"))
    if days is not None:
        out["retention_days"] = days
    cap = retention_bytes_or_none(_field(raw, "max_total_bytes"))
    if cap is not None:
        out["max_total_bytes"] = cap
    updated = _judged_stamp(_field(raw, "updated_at"))
    if updated:
        out["updated_at"] = updated
    return out


def _judged_report_rows(raw: Any) -> list:
    if type(raw) is not list:
        return []
    rows = []
    for item in list.__getitem__(raw, slice(1000)):
        if not isinstance(item, dict):
            continue
        rows.append({
            "name": _exact_text(_field(item, "name"), 200),
            "bytes": _exact_int(_field(item, "bytes"), 0, 10 ** 15)
            or 0,
            "reason": _exact_text(_field(item, "reason"), 500),
            "age_days": _exact_number(_field(item, "age_days"), True),
            "active": _field(item, "active") is True,
        })
        if len(rows) >= 200:
            break
    return rows


def judged_retention_report(raw: Any) -> dict:
    """Last prune report read face: whitelist, judged, bounded.

    A tampered report rode secret keys / unbounded names
    straight to the settings page; only the report's own
    fields survive, flags only real True.
    """
    raw = raw if isinstance(raw, dict) else {}
    from .journal_value import (
        retention_bytes_or_none, retention_days_or_none)

    env = _field(raw, "env_override")
    env = env if isinstance(env, dict) else {}
    return {
        "generated_at": _judged_stamp(_field(raw, "generated_at")),
        "status": _exact_text(_field(raw, "status"), 64),
        "notice": _exact_text(_field(raw, "notice"), 500),
        "policy": _exact_text(_field(raw, "policy"), 500),
        "retention_days": retention_days_or_none(
            _field(raw, "retention_days")),
        "max_total_bytes": retention_bytes_or_none(
            _field(raw, "max_total_bytes")),
        "env_override": {
            "retention_days": _field(env, "retention_days") is True,
            "max_total_bytes": _field(env, "max_total_bytes") is True,
        },
        "kept": _judged_report_rows(_field(raw, "kept")),
        "deleted": _judged_report_rows(_field(raw, "deleted")),
        "failed": _judged_report_rows(_field(raw, "failed")),
        "total_bytes_before": _exact_int(
            _field(raw, "total_bytes_before"), 0, 10 ** 15) or 0,
        "total_bytes_after": min(
            _exact_int(_field(raw, "total_bytes_after"),
                       0, 10 ** 15) or 0,
            _exact_int(_field(raw, "total_bytes_before"),
                       0, 10 ** 15) or 0),
        "report_written": _field(raw, "report_written") is True,
    }


def _judged_spend(raw: Any) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    return {
        "days": _exact_int(_field(raw, "days"), 0, 3650),
        "cost": _exact_number(_field(raw, "cost"), True),
        "pricing_status": _exact_text(
            _field(raw, "pricing_status"), 64),
        "calls": _exact_int(_field(raw, "calls"), 0, 10 ** 12),
        "total_tokens": _exact_int(
            _field(raw, "total_tokens"), 0, 10 ** 15),
        "last_used_at": _judged_stamp(_field(raw, "last_used_at")),
    }


def judged_key_status(raw: Any) -> dict:
    """Model Key status read face: status only, never key matter.

    The aggregate rode the raw status dict; a tampered row's
    secret-named keys / containers reached the settings page.
    Whitelist fields, judged shapes, flags only real True.
    """
    raw = raw if isinstance(raw, dict) else {}
    allowed = _field(raw, "allowed_models")
    return {
        "id": _exact_text(_field(raw, "id"), 200),
        "name": _exact_text(_field(raw, "name"), 200),
        "provider": _exact_text(_field(raw, "provider"), 200),
        "vendor": _exact_text(_field(raw, "vendor"), 200),
        "model": _exact_text(_field(raw, "model"), 200),
        "enabled": _field(raw, "enabled") is True,
        "key_present": _field(raw, "key_present") is True,
        "validity": _exact_text(_field(raw, "validity"), 64),
        "last_verified_at": _exact_text(
            _field(raw, "last_verified_at"), 64),
        "limit_status": _exact_text(_field(raw, "limit_status"), 64),
        "limits_invalid": _field(raw, "limits_invalid") is True,
        "allowed_models": _identity_list(allowed, 200, 64)
        if type(allowed) is list else None,
        "period_days": _exact_int(_field(raw, "period_days"), 0, 3650),
        "spend_cap": _exact_number(_field(raw, "spend_cap"), True),
        "spend_period": _judged_spend(_field(raw, "spend_period")),
        "spend_30d": _judged_spend(_field(raw, "spend_30d")),
        "last_used_at": _judged_stamp(_field(raw, "last_used_at")),
    }


def judged_workspace_settings(raw: Any) -> dict:
    """Stored workspace name: judged name slots only.

    A container name rode its repr (secret included) as the
    brand and a 100k name rode whole; unknown/secret keys were
    rewritten forever on each rename. Caps match the rename
    write caps (zh 40 / en 80); garbage slots drop to defaults.
    """
    if not isinstance(raw, dict):
        return {}
    out = {}
    for key, cap in (("name_zh", 40), ("name_en", 80)):
        text = _exact_text(_field(raw, key), cap)
        if text:
            out[key] = text
    return out


def judged_privacy_settings(raw: Any) -> dict:
    """Stored web-research preference: known judged keys only.

    Unknown/secret keys are dropped instead of being rewritten
    forever on each toggle (source file untouched by reads).
    The toggle keeps its explicit shapes via research_value.
    """
    if not isinstance(raw, dict):
        return {}
    out = {}
    from .research_value import enabled_value_or_none

    enabled = _field_bool(raw, "web_research_enabled",
                          enabled_value_or_none)
    if enabled is not None:
        out["web_research_enabled"] = enabled
    updated = _judged_stamp(_field(raw, "updated_at"))
    if updated:
        out["updated_at"] = updated
    return out


def judged_wake_settings(raw: Any) -> dict:
    """Stored wake-listening preference: the switch only.

    Unknown/secret keys never ride a rewrite; only a real
    bool is a listening position (garbage reads default-off
    at the consumer, never a stored ``"false"`` string).
    """
    if not isinstance(raw, dict):
        return {}
    value = _field_bool(raw, "listening_enabled", judged_enabled)
    return {} if value is None else {"listening_enabled": value}


def judged_authority_settings(raw: Any) -> dict:
    """Stored authority mode: mode + bounded stamps only.

    The mode text itself is judged by the consumer's whitelist
    (``parse_mode``); here only exact bounded text survives so
    a container/secret mode never rides and unknown keys are
    not rewritten forever.
    """
    if not isinstance(raw, dict):
        return {}
    out = {}
    mode = _exact_text(_field(raw, "mode"), 64)
    if mode:
        out["mode"] = mode
    stamp = _judged_stamp(_field(raw, "updated_at"))
    if stamp:
        out["updated_at"] = stamp
    by = _exact_text(_field(raw, "updated_by"), 256)
    if by:
        out["updated_by"] = by
    return out
