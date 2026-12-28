"""Plugin shape judgement sole authority (plugin-check 20261226).

Plugin registries (kernel index, ``src.plugins`` registry/manager)
read stored/caller shapes at the exact point where a wrong reading
crashes startup, splits a bare capability string into single
characters, or lets a stored ``"false"`` auto-start a plugin. This
module only judges shapes, fail-closed: text is never str()-ified
from containers, a bare string is never a capability list, safety
flags are on only for the real ``True``, and bad stored rows are
skipped/cleaned instead of poisoning the whole registry. Whether a
plugin may activate stays with the kernel/gateway gates.
"""
from __future__ import annotations

import math
import unicodedata
from typing import Any, Optional

MAX_LABEL = 128
MAX_ID = 200
MAX_TEXT = 2000
MAX_CAPABILITIES = 128

_SCOPES = {f"L{i}" for i in range(8)}


def _secret_shaped(text: str) -> bool:
    from src.common.redaction import contains_secret
    return contains_secret(text)


def _clean(value: Any, high: int) -> Optional[str]:
    # plugin-check-e: exact str only -- an evil subclass strip()
    # forged a secret-shaped label/id; secret-shaped text itself
    # never rides as a name/id/capability.  Length is judged
    # before any copy so a giant string is refused cheaply.
    if type(value) is not str or len(value) > high + 128:
        return None
    text = unicodedata.normalize("NFC", value).strip()
    if not text or len(text) > high:
        return None
    if any(unicodedata.category(ch).startswith("C") for ch in text):
        return None
    if _secret_shaped(text):
        return None
    return text


def label_or_none(value: Any, high: int = MAX_LABEL) -> Optional[str]:
    """Single-line bounded label (name/version/kernel type)."""
    return _clean(value, high)


def plugin_id_or_none(value: Any) -> Optional[str]:
    """Plugin id: bounded, no whitespace/control, no path traversal."""
    text = _clean(value, MAX_ID)
    if text is None or any(ch.isspace() for ch in text):
        return None
    if text.startswith((".", "/", "\\")) or ".." in text \
            or "/" in text or "\\" in text:
        return None
    return text


def module_path_or_none(value: Any) -> Optional[str]:
    """Dotted import path; garbage never reaches importlib."""
    text = _clean(value, MAX_ID)
    if text is None or text.startswith(".") or ".." in text:
        return None
    parts = text.split(".")
    if any(not part or not all(
            ch.isalnum() or ch in "_-" for ch in part) for part in parts):
        return None
    return text


def scope_or_none(value: Any) -> Optional[str]:
    """L0-L7 scope, case/whitespace-normalised; garbage reads None."""
    if type(value) is not str or len(value) > 16:
        return None
    scope = value.strip().upper()
    return scope if scope in _SCOPES else None


def capabilities_or_none(value: Any) -> Optional[list]:
    """Write surface: a real list/tuple/set of labels, deduped.

    A bare string is rejected whole -- ``"readwrite"`` must never
    become single-character capabilities.
    """
    if type(value) not in (list, tuple, set, frozenset):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: list = []
    for item in value:
        label = label_or_none(item, 64)
        if label is None:
            return None
        if label not in out:
            out.append(label)
    return out


def capabilities_or_empty(value: Any) -> list:
    """Read surface: valid entries only; bare string reads empty."""
    if type(value) not in (list, tuple, set, frozenset):
        return []
    out: list = []
    for item in list(value)[:MAX_CAPABILITIES]:
        label = label_or_none(item, 64)
        if label is not None and label not in out:
            out.append(label)
    return out


def _judged_dict(value: Any) -> Optional[dict]:
    # plugin-check-e: exact dict only (evil get() forged rows),
    # bounded judged copy -- secret keys/values dropped, cycles
    # and garbage neutral, so metadata can never persist a
    # secret or crash the registry index save.
    if type(value) is not dict:
        return None
    from src.common.log_value import judged_jsonable
    cleaned = judged_jsonable(
        value, redact=lambda t: "" if _secret_shaped(t) else t)
    return cleaned if type(cleaned) is dict else None


def dict_or_none(value: Any) -> Optional[dict]:
    """None means unset ({}); a non-dict container is garbage."""
    if value is None:
        return {}
    return _judged_dict(value)


def dict_or_empty(value: Any) -> dict:
    return _judged_dict(value) or {}


def text_or_empty(value: Any, high: int = MAX_TEXT) -> str:
    """Stored text: strings only, bounded; containers read empty."""
    if type(value) is not str:
        return ""
    text = unicodedata.normalize("NFC", value)[:high]
    if any(unicodedata.category(ch) in ("Cf", "Cs") for ch in text):
        return ""
    if _secret_shaped(text):
        return ""
    return text


def true_flag(value: Any) -> bool:
    """Auto-start/internet/singleton on only for the real True."""
    return value is True


def label_or_empty(value: Any, high: int = MAX_LABEL) -> str:
    return label_or_none(value, high) or ""


def tools_or_empty(value: Any) -> list:
    """Declared tools read surface: dict rows with a real name only.

    A bare string is never split into single-character tools and
    container name/description never rides to the frontend.
    """
    if type(value) not in (list, tuple):
        return []
    out: list = []
    for item in list(value)[:MAX_CAPABILITIES]:
        if type(item) is not dict:
            continue
        name = label_or_none(item.get("name"), 64)
        if name is None or any(t["name"] == name for t in out):
            continue
        out.append({"name": name,
                    "description": text_or_empty(item.get("description"))})
    return out


def tool_names_or_empty(value: Any) -> set:
    return {tool["name"] for tool in tools_or_empty(value)}


def permissions_or_empty(value: Any, allowed: Any) -> list:
    """Declared permissions: allowed labels only, bare string empty."""
    allowed_set = {a for a in allowed if type(a) is str} \
        if type(allowed) in (list, tuple, set, frozenset) else set()
    return [p for p in capabilities_or_empty(value) if p in allowed_set]


def vault_ref_or_none(value: Any) -> Optional[Any]:
    """Public vault_ref: only the declared reference fields ride.

    Extra/container fields (a stored secret included) never reach
    the frontend; garbage reads None.
    """
    def _one(item: Any) -> Optional[dict]:
        if type(item) is not dict:
            return None
        entry = label_or_none(item.get("entry_id"), MAX_ID)
        field = label_or_none(item.get("field"), 64)
        inject = label_or_none(item.get("inject_as"), 64)
        if entry is None or field is None or inject is None:
            return None
        return {"entry_id": entry, "field": field, "inject_as": inject}

    if type(value) is dict:
        return _one(value)
    if type(value) in (list, tuple) and value:
        refs = [_one(item) for item in list(value)[:8]]
        return refs if all(ref is not None for ref in refs) else None
    return None


# --- plugin list dual-engine adapter judgement (plugin-check-d) ---
# Envelope/build/unwrap/client/sidecar/judge shapes for the
# plugin-list visibility core; delegates failure_value, no copy.

def judged_plugin_space(value: Any) -> Optional[str]:
    from src.common.failure_value import failure_space_or_none
    return failure_space_or_none(value)


def judged_plugin_method(value: Any, methods: Any) -> Optional[str]:
    from src.common.failure_value import failure_method_or_none
    return failure_method_or_none(value, methods)


def judged_plugin_params(value: Any) -> Optional[dict]:
    from src.common.failure_value import failure_params_or_none
    return failure_params_or_none(value)


def plugin_error_parts(error: Any, fallback: str) -> dict:
    from src.common.failure_value import failure_error_parts
    parts = failure_error_parts(error)
    if parts["message"] == "model failure core refused":
        parts["message"] = fallback
    return parts


def plugin_list_plan_or_none(value: Any, count: Any) -> Optional[dict]:
    """TS plugin-list verdict refill judgement; garbage reads None.

    Only the shape the TS core really emits crosses: visible
    indices are true ints in range, unique, total is their count,
    hidden is the remainder, active is a true count within total.
    A negative index must never wrap, counts must never lie.
    """
    if type(value) is not dict:
        return None
    if type(count) is not int or count < 0:
        return None
    indices = value.get("visible_indices")
    if type(indices) is not list or len(indices) > count:
        return None
    seen = set()
    for index in indices:
        if type(index) is not int \
                or index < 0 or index >= count or index in seen:
            return None
        seen.add(index)
    total = value.get("total")
    active = value.get("active")
    hidden = value.get("hidden")
    for number in (total, active, hidden):
        if type(number) is not int:
            return None
    if total != len(indices) or hidden != count - len(indices) \
            or active < 0 or active > total:
        return None
    return {"visible_indices": list(indices), "total": total,
            "active": active, "hidden": hidden}


def _instance_field(value: Any, name: str) -> Any:
    """Stored field only: instance __dict__, else a plain class
    attribute.  Property/descriptor hooks never run, so a fake
    result cannot forge ACTIVE or secret text (plugin-check-e);
    real dataclass/SimpleNamespace/class-attr results still read.
    """
    fields = getattr(value, "__dict__", None)
    if type(fields) is dict and name in fields:
        return fields[name]
    for klass in type(value).__mro__:
        raw = vars(klass).get(name, None)
        if raw is not None:
            if hasattr(raw, "__get__"):
                return None
            return raw
    return None


def activation_result_ok(value: Any, plugin_id: Any) -> bool:
    """activation-check-b: a plugin activation result is success
    only when it is the same plugin, really ACTIVE.

    The gateway returned HTTP 200 success-shaped bodies for a
    FAILED result (raw error riding), a garbage dict (empty
    fields), another plugin's result and an evil-eq status.
    Exact plugin_id match and an exact enum/str ``active``
    status only; anything else is a neutral failure.
    """
    from enum import Enum

    judged_id = plugin_id_or_none(plugin_id)
    if judged_id is None or value is None:
        return False
    # plugin-check-e: instance __dict__ only -- a property hook
    # faked ACTIVE, and an evil-eq enum value faked "active".
    raw_id = _instance_field(value, "plugin_id")
    if type(raw_id) is not str or raw_id != judged_id:
        return False
    status = _instance_field(value, "status")
    if type(status) is str:
        return status == "active"
    return (isinstance(status, Enum)
            and type(status.value) is str
            and status.value == "active")


def translate_result_or_none(value: Any) -> Optional[dict]:
    """activation-check: translate plugin result shape.

    The gateway activation endpoint returned result fields raw:
    container source text rode its repr (secret included), a
    100k translated text and NaN confidence crossed, and
    from_cache="false" read as a cache hit.  Only the exact
    emitted shape crosses; garbage reads None (neutral 503).
    """
    def _text(field: str, high: int) -> Optional[str]:
        raw = _instance_field(value, field)
        if type(raw) is not str or len(raw) > high:
            return None
        if _secret_shaped(raw):
            return None
        return raw

    source_text = _text("source_text", 5000)
    translated_text = _text("translated_text", 20000)
    source_language = _text("source_language", 50)
    target_language = _text("target_language", 50)
    confidence = _instance_field(value, "confidence")
    from_cache = _instance_field(value, "from_cache")
    if (source_text is None or translated_text is None
            or not source_language or not target_language
            or type(confidence) not in (int, float)
            or not math.isfinite(confidence)
            or not 0.0 <= confidence <= 1.0
            or type(from_cache) is not bool):
        return None
    return {
        "source_text": source_text,
        "translated_text": translated_text,
        "source_language": source_language,
        "target_language": target_language,
        "confidence": float(confidence),
        "from_cache": from_cache,
    }
