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

network-check-d residual: canonical shadow identity (NFC/Zs
one identity, CGJ/VS/tag/noncharacter/pure-mark refused,
whitespace-split secret refused), canonical-duplicate
handlers/routes, astronomical limit caps, secret/shadow error
text and history-path alias segments, payload total-text
budget with split-secret stripping, and fabricated future /
inconsistent stamps with retry clamping.
"""
from __future__ import annotations

import unicodedata
from functools import lru_cache
from datetime import datetime, timedelta, timezone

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
    # network-check-d: an astronomical cap never widens the bound.
    if not _exact_int(value) or not _exact_int(cap) or cap < 0:
        return 0
    return max(0, min(value, min(cap, MAX_HISTORY)))


def judged_max_history(value):
    if not _exact_int(value) or not 1 <= value <= MAX_HISTORY:
        return MAX_HISTORY
    return value


def _invisible(ch, *, body=False):
    # CGJ / tag / noncharacters / Zl / Zp split one visual text
    # into shadow spellings; variation selectors do the same in
    # identities and paths but stay legitimate in body text
    # (emoji presentation). ZWNJ/ZWJ keep legitimate name use.
    if ch in ("\u200c", "\u200d"):
        return False
    code = ord(ch)
    if code == 0x034F or 0xE0000 <= code <= 0xE007F \
            or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
        return True
    if not body and (0xFE00 <= code <= 0xFE0F
                     or 0xE0100 <= code <= 0xE01EF):
        return True
    return unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")


def _clean_text(value, cap, *, body=False):
    if type(value) is not str or not value or len(value) > cap:
        return None
    for ch in value:
        if _invisible(ch, body=body):
            return None
    return value


@lru_cache(maxsize=1024)
def _contains_secret_short(text):
    return _contains_secret_scan(text)


def _contains_secret(text):
    """Exact or whitespace-split secret, chunked (never quadratic).

    Short texts are cached: clean_errors re-judges the capped
    error list on every recorded history error, and an uncached
    secret scan per error per line is quadratic on bad history.
    """
    if len(text) <= 512:
        return _contains_secret_short(text)
    return _contains_secret_scan(text)


def _contains_secret_scan(text):
    from src.common.redaction import contains_secret

    compact = "".join(
        ch for ch in text if unicodedata.category(ch) != "Zs")
    for candidate in (text, compact):
        if len(candidate) < 8:
            continue
        step = 872
        for start in range(0, len(candidate), step):
            if contains_secret(candidate[start:start + 1000]):
                return True
            if start + 1000 >= len(candidate):
                break
    return False


def judged_history_path(value):
    """History file path; shadow/Windows-alias segments refuse.

    Segment alias judgement delegates to path_value (sole
    authority): CON.json / ADS colon / trailing dot-space never
    name the history file, and invisible/Zs-edge segments never
    split it into a shadow file. Navigation segments and a
    drive prefix stay legitimate caller-chosen paths.
    """
    cleaned = _clean_text(value, 4096)
    if cleaned is None or not cleaned.strip():
        return None
    from src.common.path_value import alias_component_or_none

    parts = cleaned.replace("\\", "/").split("/")
    for index, part in enumerate(parts):
        if part in ("", ".", ".."):
            continue
        if index == 0 and len(part) == 2 and part[1] == ":" \
                and part[0].isalpha():
            continue
        if part != part.strip() or unicodedata.category(
                part[0]) == "Zs" or unicodedata.category(
                part[-1]) == "Zs" \
                or alias_component_or_none(part) is None:
            return None
    return cleaned


def judged_identity(value):
    """Canonical single-line identity; secret-shaped reads None.

    Delegates to catalog_value.label_or_none (sole label
    authority, same judgement router_value already applies at
    construction): NFC/Zs spellings are one identity, CGJ /
    variation-selector / tag / noncharacter / pure-mark shadows
    refuse, and a whitespace-split secret still reads secret.
    """
    from src.common.catalog_value import label_or_none

    cleaned = label_or_none(value, MAX_IDENTITY)
    if cleaned is None or _contains_secret(cleaned):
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
    # network-check-d: secret / split-secret / invisible-shadow
    # error text never rides stats; emoji variation selectors in
    # body text stay legitimate.
    return [e[:200] for e in rows[-MAX_ERRORS:] if type(e) is str
            and _clean_text(e, 100000, body=True) is not None
            and not _contains_secret(e)]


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
    # network-check-d: shadow-duplicate route ids are one route;
    # the first (highest-priority after the bus sort) wins.
    out = []
    seen = set()
    for route in value[:MAX_ROUTES]:
        if not _valid_route(route, route_cls, protocol_cls):
            continue
        route_id = judged_identity(_field(route, "id"))
        if route_id in seen:
            continue
        seen.add(route_id)
        out.append(route)
    return out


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
        # network-check-d: canonical key, first registration wins;
        # NBSP/NFD shadow spellings never split one destination.
        judged = judged_identity(key)
        if judged is not None and judged not in out \
                and callable(handler):
            out[judged] = handler
    return out


def judged_filter(value):
    """History filter: None means unfiltered, garbage matches nothing."""
    if value is None:
        return None
    judged = judged_identity(value)
    return judged if judged is not None else ""


def _payload_ok(value, depth, budget, chars):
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
        # network-check-d: total text across the payload is
        # bounded too, not only each string (5 x 900k refused).
        chars[0] -= len(value)
        return chars[0] >= 0 and all(
            not 0xD800 <= ord(ch) <= 0xDFFF for ch in value)
    if kind is list or kind is tuple:
        return all(_payload_ok(item, depth + 1, budget, chars)
                   for item in value)
    if kind is dict:
        return all(
            type(key) is str and len(key) <= 256
            and _payload_ok(item, depth + 1, budget, chars)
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
    if not _payload_ok(value, 0, [MAX_PAYLOAD_NODES], [MAX_PAYLOAD]):
        return False, None
    from src.common.export_value import clean_export_value

    return True, _strip_shadow(clean_export_value(value))


def _strip_shadow(value):
    """Strip split-secret / invisible-shadow text post-cleaning.

    export_value strips exact secret-shaped values; a secret
    split by a space/NBSP, CGJ/tag/noncharacter shadow text and
    canonical-duplicate keys (NFC/Zs, first wins) are judged
    here so they never ride the wire or the history file.
    Emoji variation selectors in body text stay legitimate.
    """
    kind = type(value)
    if kind is str:
        if any(_invisible(ch, body=True) for ch in value) \
                or _contains_secret(value):
            return None
        return value
    if kind is list:
        return [_strip_shadow(item) for item in value]
    if kind is dict:
        out = {}
        for key, item in dict.items(value):
            canonical = unicodedata.normalize("NFC", key)
            canonical = " ".join(
                "".join(" " if unicodedata.category(ch) == "Zs"
                        else ch for ch in canonical).split())
            if not canonical or canonical in out \
                    or any(_invisible(ch) for ch in key) \
                    or _contains_secret(key):
                continue
            out[canonical] = _strip_shadow(item)
        return out
    return value


def _projection_identity(value):
    judged = judged_identity_or_empty(value)
    return judged if judged is not None else ""


def _aware(value):
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def judged_timestamp(value, *, allow_future=False):
    """Bounded real timestamp or None (network-check-d).

    Created/sent/delivered stamps in the future (beyond a 300s
    clock-skew tolerance) are fabricated and read None; an
    expiry may legitimately lie ahead. Years stay 1970-2100.
    """
    if type(value) is not datetime or not 1970 <= value.year <= 2100:
        return None
    if not allow_future and _aware(value) > datetime.now(
            timezone.utc) + timedelta(seconds=300):
        return None
    return value


def _projection_ts(value, *, allow_future=False):
    judged = judged_timestamp(value, allow_future=allow_future)
    return judged.isoformat() if judged is not None else None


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
    # network-check-d: stamp consistency -- sent before created
    # or delivered before sent/created is fabricated, reads None.
    created = judged_timestamp(_field(message, "created_at"))
    sent = judged_timestamp(_field(message, "sent_at"))
    delivered = judged_timestamp(_field(message, "delivered_at"))
    if sent is not None and created is not None \
            and _aware(sent) < _aware(created):
        sent = None
    if delivered is not None and (
            (created is not None and _aware(delivered) < _aware(created))
            or (sent is not None and _aware(delivered) < _aware(sent))):
        delivered = None
    max_retries = _projection_count(_field(message, "max_retries"))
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
        "created_at": created.isoformat() if created else None,
        "sent_at": sent.isoformat() if sent else None,
        "delivered_at": delivered.isoformat() if delivered else None,
        "expires_at": _projection_ts(
            _field(message, "expires_at"), allow_future=True),
        # retry_count beyond max_retries clamps, never fabricates.
        "retry_count": min(
            _projection_count(_field(message, "retry_count")),
            max_retries),
        "max_retries": max_retries,
    }
