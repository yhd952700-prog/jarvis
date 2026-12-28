"""Network bus shape judgement — sole authority (network-check).

Tampered bus internals (routes/adapters/history/handlers) must fail
closed: garbage rows are skipped, never crash routing/stats/history,
and bare strings are never iterated character by character.

network-check-c residual: exact types only (evil subclass hooks
never run), property hooks on tampered route/message/adapter
objects never run (fields read from the instance dict), scans are
bounded, secret-shaped identities never ride, and the message
projection strips sensitive keys / secret-shaped values /
non-finite numbers before it reaches the wire, the history file
or the gateway history view. Payload cleaning delegates to
export_value.clean_export_value; strict JSON parsing delegates to
atomic_value.strict_json_loads.
"""
from __future__ import annotations

from datetime import datetime

MAX_HISTORY = 10_000
MAX_PAYLOAD = 1_048_576
MAX_SCAN = 10_000
MAX_ROUTES = 10_000
MAX_ADAPTERS = 1_000
MAX_ERRORS = 100
MAX_IDENTITY = 512
MAX_PRIORITY = 1_000_000
MAX_PAYLOAD_NODES = 10_000
MAX_PAYLOAD_DEPTH = 8
_SCOPES = {f"L{i}" for i in range(8)}
_BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {0xFEFF}


def _exact_int(value):
    return type(value) is int


def judged_limit(value, cap=MAX_HISTORY):
    if not _exact_int(value) or not _exact_int(cap):
        return 0
    return max(0, min(value, cap))


def judged_max_history(value):
    if not _exact_int(value) or not 1 <= value <= MAX_HISTORY:
        return MAX_HISTORY
    return value


def _clean_text(value, cap):
    if type(value) is not str or not value or len(value) > cap:
        return None
    for ch in value:
        code = ord(ch)
        if code < 0x20 or code == 0x7F or code in _BIDI \
                or 0xD800 <= code <= 0xDFFF:
            return None
    return value


def judged_history_path(value):
    return _clean_text(value, 4096)


def judged_identity(value):
    """Bounded single-line identity; secret-shaped reads None."""
    cleaned = _clean_text(value, MAX_IDENTITY)
    if cleaned is None or not cleaned.strip():
        return None
    from src.common.redaction import contains_secret

    if contains_secret(cleaned):
        return None
    return cleaned


def judged_identity_or_empty(value):
    if value is None or (type(value) is str and value == ""):
        return ""
    return judged_identity(value)


def judged_scope_or_none(value):
    if type(value) is str and value in _SCOPES:
        return value
    return None


def clean_errors(value):
    if type(value) is not list:
        return []
    rows = value[-MAX_SCAN:]
    return [e[:200] for e in rows[-MAX_ERRORS:] if type(e) is str
            and _clean_text(e, 100000) is not None]


def _field(obj, name):
    """Instance-dict field read; property hooks never run."""
    try:
        data = object.__getattribute__(obj, "__dict__")
    except Exception:
        return None
    if type(data) is not dict:
        return None
    return dict.get(data, name)


def _valid_route(route, route_cls, protocol_cls):
    if not isinstance(route, route_cls):
        return False
    priority = _field(route, "priority")
    return judged_identity(_field(route, "id")) is not None \
        and judged_identity(_field(route, "pattern")) is not None \
        and judged_identity(_field(route, "adapter")) is not None \
        and type(_field(route, "protocol")) is protocol_cls \
        and _exact_int(priority) and abs(priority) <= MAX_PRIORITY \
        and judged_scope_or_none(_field(route, "scope")) is not None


def clean_routes(value, route_cls, protocol_cls):
    if type(value) is not list:
        return []
    return [r for r in value[:MAX_ROUTES]
            if _valid_route(r, route_cls, protocol_cls)]


def adapter_send_or_none(adapter):
    """Bound send callable without running property hooks.

    Instance-dict callables and plain class functions count;
    a ``send`` property (tampered subclass) never does.
    """
    data = None
    try:
        data = object.__getattribute__(adapter, "__dict__")
    except Exception:
        data = None
    if type(data) is dict and "send" in data:
        candidate = dict.get(data, "send")
        return candidate if callable(candidate) else None
    for klass in type(adapter).__mro__:
        if "send" in klass.__dict__:
            candidate = klass.__dict__["send"]
            if isinstance(candidate, property):
                return None
            if callable(candidate):
                return lambda message, _f=candidate, _a=adapter: \
                    _f(_a, message)
            return None
    return None


def clean_adapters(value, protocol_cls):
    if type(value) is not dict:
        return {}
    out = {}
    for key, adapter in list(dict.items(value))[:MAX_ADAPTERS]:
        if type(key) is protocol_cls \
                and adapter_send_or_none(adapter) is not None:
            out[key] = adapter
    return out


def _valid_message(msg, message_cls, protocol_cls, status_cls):
    return isinstance(msg, message_cls) \
        and type(_field(msg, "protocol")) is protocol_cls \
        and type(_field(msg, "status")) is status_cls \
        and judged_identity_or_empty(_field(msg, "source")) is not None \
        and judged_identity_or_empty(
            _field(msg, "destination")) is not None \
        and judged_identity_or_empty(
            _field(msg, "correlation_id")) is not None


def clean_history(value, message_cls, protocol_cls, status_cls):
    if type(value) is not list:
        return []
    return [m for m in value[-MAX_HISTORY:]
            if _valid_message(m, message_cls, protocol_cls, status_cls)]


def clean_handlers(value):
    if type(value) is not dict:
        return {}
    out = {}
    for key, handler in list(dict.items(value))[:MAX_ADAPTERS]:
        if judged_identity(key) is not None and callable(handler):
            out[key] = handler
    return out


def judged_filter(value):
    """History filter: None means unfiltered, garbage matches nothing."""
    if value is None:
        return None
    judged = judged_identity(value)
    return judged if judged is not None else ""


def _payload_ok(value, depth, budget):
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_PAYLOAD_DEPTH:
        return False
    kind = type(value)
    if value is None or kind is bool:
        return True
    if kind is int:
        return value.bit_length() <= 4096
    if kind is float:
        return True  # non-finite reads None in the cleaner
    if kind is str:
        return len(value) <= MAX_PAYLOAD and all(
            not 0xD800 <= ord(ch) <= 0xDFFF for ch in value)
    if kind is list or kind is tuple:
        return all(_payload_ok(item, depth + 1, budget)
                   for item in value)
    if kind is dict:
        return all(
            type(key) is str and len(key) <= 256
            and _payload_ok(item, depth + 1, budget)
            for key, item in dict.items(value))
    # Unknown / evil-subclass shapes read None in the cleaner;
    # only budget, depth, giant ints and overlong/surrogate text
    # refuse the whole payload.
    return True


def judged_payload(value):
    """(ok, cleaned) for message content/headers/metadata.

    Budget walk first (shared-reference DAGs and giant ints never
    reach the cleaner), then export_value cleaning strips
    sensitive keys and secret-shaped values.
    """
    if value is None:
        return True, None
    if not _payload_ok(value, 0, [MAX_PAYLOAD_NODES]):
        return False, None
    from src.common.export_value import clean_export_value

    return True, clean_export_value(value)


def _projection_identity(value):
    judged = judged_identity_or_empty(value)
    return judged if judged is not None else ""


def _projection_ts(value):
    if type(value) is not datetime or not 1970 <= value.year <= 2100:
        return None
    return value.isoformat()


def _projection_count(value):
    if _exact_int(value) and 0 <= value <= MAX_PRIORITY:
        return value
    return 0


def message_projection(message, protocol_cls, priority_cls, status_cls):
    """Judged wire/history projection; (ok, dict).

    Fields read from the instance dict, so a tampered subclass
    ``to_dict``/property never runs. ``ok`` is False when the
    payload exceeds the node/depth budget (serialize refuses;
    the plain projection reads content/headers/metadata empty).
    """
    def _enum(name, cls):
        value = _field(message, name)
        return value.value if type(value) is cls else "invalid"

    ok = True
    cleaned = {}
    for name in ("content", "headers", "metadata"):
        field_ok, value = judged_payload(_field(message, name))
        ok = ok and field_ok
        cleaned[name] = value if field_ok else (
            None if name == "content" else {})
        if name != "content" and type(cleaned[name]) is not dict:
            cleaned[name] = {}
    causation = _projection_identity(_field(message, "causation_id"))
    return ok, {
        "id": _projection_identity(_field(message, "id")),
        "type": _projection_identity(_field(message, "type")),
        "content": cleaned["content"],
        "source": _projection_identity(_field(message, "source")),
        "destination": _projection_identity(
            _field(message, "destination")),
        "protocol": _enum("protocol", protocol_cls),
        "correlation_id": _projection_identity(
            _field(message, "correlation_id")),
        "causation_id": causation or None,
        "priority": _enum("priority", priority_cls),
        "status": _enum("status", status_cls),
        "headers": cleaned["headers"],
        "metadata": cleaned["metadata"],
        "created_at": _projection_ts(_field(message, "created_at")),
        "sent_at": _projection_ts(_field(message, "sent_at")),
        "delivered_at": _projection_ts(_field(message, "delivered_at")),
        "expires_at": _projection_ts(_field(message, "expires_at")),
        "retry_count": _projection_count(_field(message, "retry_count")),
        "max_retries": _projection_count(_field(message, "max_retries")),
    }
