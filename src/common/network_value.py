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

network-check-f residual: traversal/empty-segment/backslash/
double-colon identities, separator-split secret and PUA/
unassigned shadow text in errors/payload/history path,
expiry-before-created fabrication, adapter endpoint scheme/
host/secret judgement (delegating provider base-url), and
-0.0 payload normalisation.

network-check-h residual: entity/legacy/injection/edge
identities, encoded secret and blank-glyph text, garbage-
prefix scans hiding real rows, shadow scope spellings, and
payload encoded-duplicate / secret-synonym keys with unsafe
integers.
"""
from __future__ import annotations

from src.common.policy_value import JOINER_CHARS, HTTP_SCHEMES, DOT_SEGMENTS
from src.common.policy_value import UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES

import unicodedata
from functools import lru_cache
from datetime import datetime, timedelta, timezone
from src.common.policy_value import is_exact_int
from src.common.policy_value import EMPTY_DOT_SEGMENTS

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
_SECRET_SYNONYM_KEYS = frozenset({
    "jwt", "signature", "csrf", "dsn", "database_url",
    "connection_string", "backup_code", "access_key",
    "master_key", "recovery_key", "auth_code",
    "verification_code", "one_time_code", "cookie",
    "authorization"})
_BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {0xFEFF}


_exact_int = is_exact_int  # sole authority (ci-other-cluster-a18)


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
    if ch in JOINER_CHARS:
        return False
    # network-check-h: blank glyphs with a visible category
    # (braille blank / Hangul filler / object replacement)
    # rode errors and payload as invisible shadow text.
    from src.common.principal_names import _INVISIBLE_FILLERS
    if ch in _INVISIBLE_FILLERS:
        return True
    code = ord(ch)
    if code == 0x034F or 0xE0000 <= code <= 0xE007F \
            or 0xFDD0 <= code <= 0xFDEF or code & 0xFFFE == 0xFFFE:
        return True
    if body is not True and (0xFE00 <= code <= 0xFE0F
                             or 0xE0100 <= code <= 0xE01EF):
        return True
    # network-check-f: PUA / unassigned glyphs are shadow text
    # (catalog authority refuses Co/Cn in labels); they rode
    # errors, payload and the history path as invisible filler.
    return unicodedata.category(ch) in UNSAFE_UNASSIGNED_PRIVATE_CATEGORIES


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


_SECRET_SEPARATORS = (
    " |./:\\·•・@#_+=~‐‑‒–—―−")


def _contains_secret_scan(text):
    from src.common.redaction import contains_secret

    compact = "".join(
        ch for ch in text if unicodedata.category(ch) != "Zs")
    # network-check-f: a secret split by a separator (s.k-…,
    # s@k-…, ghp/.… for ghp_…) read clean when only whitespace
    # was compacted; judge separator-removed and separator-
    # folded spellings too (same fold catalog labels apply).
    # Word boundaries stay: "fail s.k-…" compacts per word to
    # "fail sk-…" (whole-text compaction glues "failsk-…" and
    # the secret prefix boundary is lost).
    stripped = "".join(
        " " if unicodedata.category(ch) == "Zs" else ch
        for ch in text if ch not in _SECRET_SEPARATORS
        or unicodedata.category(ch) == "Zs")

    def _folded(mark):
        out = []
        for ch in text:
            if unicodedata.category(ch) == "Zs":
                out.append(" ")
            elif ch in _SECRET_SEPARATORS:
                if not out or out[-1] not in (mark, " "):
                    out.append(mark)
            else:
                out.append(ch)
        return "".join(out)

    # network-check-h: entity/percent/escape-encoded secret
    # (%73k-…, sk&#45;…, \u0073k-…) read clean; decoding
    # delegates to the protocol authority.
    from src.common.protocol_value import decoded_identity_text
    decoded = decoded_identity_text(text)
    candidates = (text, compact, stripped,
                  _folded("-"), _folded("_"))
    if decoded != text:
        candidates += (decoded,)
    for candidate in candidates:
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
        if part in EMPTY_DOT_SEGMENTS:
            continue
        if index == 0 and len(part) == 2 and part[1] == ":" \
                and part[0].isalpha():
            continue
        if part != part.strip() or unicodedata.category(
                part[0]) == "Zs" or unicodedata.category(
                part[-1]) == "Zs" \
                or alias_component_or_none(part) is None:
            return None
        # network-check-h: an entity segment (alice&ampbob.json)
        # is a shadow spelling beside the bare file.
        from src.common.grant_value import _named_entity_shadow
        if _named_entity_shadow(part):
            return None
        # network-check-f: an encoded traversal segment (%2e%2e,
        # a%2fb) is a shadow spelling of a navigation segment.
        import urllib.parse

        decoded = urllib.parse.unquote(part)
        if decoded != part and (decoded in DOT_SEGMENTS
                                or "/" in decoded
                                or "\\" in decoded):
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
    # network-check-f: traversal / empty-segment / backslash /
    # double-colon spellings (../alice, a/../b, ./alice,
    # alice//bob, alice\bob, alice::bob) posed as a second
    # destination beside the bare one; single-colon labels
    # (llama3:8b, read:docs) and wildcard patterns keep.
    if "\\" in cleaned or "::" in cleaned:
        return None
    # network-check-h: entity/legacy/injection/edge spellings
    # (alice&ampbob, alice;bob, .alice, [alice], alice..bob)
    # posed beside the bare destination.  Shape/edge delegate
    # to principal, named entities to grant; wildcard patterns
    # (svc.*, *) keep their trailing star.
    from src.common.grant_value import _named_entity_shadow
    from src.common.principal_names import (
        identity_edge_refused, identity_shape_refused)
    if identity_shape_refused(cleaned) \
            or _named_entity_shadow(cleaned) \
            or any(ch in cleaned for ch in ";|<>?#,"):
        return None
    if not cleaned.endswith("*") \
            and identity_edge_refused(cleaned):
        return None
    if any(segment in EMPTY_DOT_SEGMENTS
           for segment in cleaned.split("/")):
        return None
    return cleaned


def judged_identity_or_empty(value):
    if value is None or (type(value) is str and value == ""):
        return ""
    return judged_identity(value)


def judged_scope_or_none(value):
    # network-check-h: shadow scope spellings (fullwidth/case)
    # read no scope and the route/message silently mismatched;
    # fold to the one canonical scope.
    if type(value) is not str:
        return None
    folded = unicodedata.normalize("NFKC", value).strip().upper()
    return folded if folded in _SCOPES else None


def clean_errors(value):
    if type(value) is not list:
        return []
    rows = value[-MAX_SCAN:]
    # network-check-d: secret / split-secret / invisible-shadow
    # error text never rides stats; emoji variation selectors in
    # body text stay legitimate.
    # network-check-h: garbage tail rows hid real errors when
    # only the last MAX_ERRORS raw rows were judged.
    return [e[:200] for e in rows if type(e) is str
            and _clean_text(e, 100000, body=True) is not None
            and not _contains_secret(e)][-MAX_ERRORS:]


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
    # network-check-h: garbage-prefix rows hid real routes.
    for route in value[:MAX_ROUTES * 10]:
        if len(out) >= MAX_ROUTES:
            break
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
    for key, adapter in list(dict.items(value))[:MAX_ADAPTERS * 10]:
        if len(out) >= MAX_ADAPTERS:
            break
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
    # network-check-h: garbage tail rows hid real history.
    return [m for m in value[-MAX_HISTORY * 10:]
            if _valid_message(
                m, message_cls, protocol_cls, status_cls)][-MAX_HISTORY:]


def clean_handlers(value):
    if type(value) is not dict:
        return {}
    out = {}
    # network-check-h: garbage-prefix keys hid real handlers.
    for key, handler in list(dict.items(value))[:MAX_ADAPTERS * 10]:
        if len(out) >= MAX_ADAPTERS:
            break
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
    if kind is int:
        # network-check-h: unsafe integers read back as a
        # different number across the JS sidecar.
        return value if abs(value) <= 9007199254740991 else None
    if kind is float:
        # network-check-f: -0.0 is a non-canonical zero spelling.
        return 0.0 if value == 0 else value
    if kind is str:
        if any(_invisible(ch, body=True) for ch in value) \
                or _contains_secret(value):
            return None
        return value
    if kind is list:
        return [_strip_shadow(item) for item in value]
    if kind is dict:
        out = {}
        seen_ids = set()
        for key, item in dict.items(value):
            canonical = unicodedata.normalize("NFC", key)
            canonical = " ".join(
                "".join(" " if unicodedata.category(ch) == "Zs"
                        else ch for ch in canonical).split())
            # network-check-h: encoded-duplicate keys (%61 beside
            # a) were a second payload identity, and secret-
            # synonym keys (jwt/signature/csrf/…) rode the wire.
            from src.common.protocol_value import (
                decoded_identity_text)
            key_id = decoded_identity_text(canonical).casefold()
            if not canonical or canonical in out \
                    or key_id in seen_ids \
                    or key_id in _SECRET_SYNONYM_KEYS \
                    or any(_invisible(ch) for ch in key) \
                    or _contains_secret(key):
                continue
            seen_ids.add(key_id)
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
    try:
        if allow_future is not True and _aware(value) > datetime.now(
                timezone.utc) + timedelta(seconds=300):
            return None
    except Exception:
        return None  # broken tzinfo hooks read garbage (a27)
    return value


def _projection_ts(value, *, allow_future=False):
    judged = judged_timestamp(value, allow_future=allow_future)
    return judged.isoformat() if judged is not None else None


def _projection_count(value):
    if _exact_int(value) and 0 <= value <= MAX_PRIORITY:
        return value
    return 0


_ENDPOINT_SCHEMES = {
    "internal": ("inproc",),
    "http": HTTP_SCHEMES,
    "websocket": ("ws", "wss"),
    "a2a": ("a2a", "http", "https"),
    "mcp": ("mcp", "http", "https"),
    "grpc": ("grpc", "grpcs", "https"),
}


def judged_endpoint(value, protocol):
    """Adapter endpoint for a protocol, or None (network-check-f).

    javascript:/space-host/query/secret-path endpoints rode
    AdapterConfig as a transport target; scheme must match the
    protocol and host/path judgement delegates to the provider
    base-url authority (userinfo/query/fragment/traversal/
    split-secret refused, canonical scheme/host). inproc is
    the internal/a2a/mcp local spelling only.
    """
    if type(value) is not str or type(protocol) is not str \
            or not value or len(value) > 2048:
        return None
    schemes = _ENDPOINT_SCHEMES.get(protocol)
    if schemes is None or "://" not in value:
        return None
    scheme, rest = value.split("://", 1)
    scheme = scheme.lower()
    if scheme not in schemes:
        return None
    if scheme == "inproc":
        # ci38: inproc://<adapter-name> is the named internal
        # endpoint spelling (inproc://false in audit truth);
        # a judged identity segment only, never a path/query.
        if rest in ("", "inproc"):
            return "inproc://"
        return f"inproc://{rest}" if judged_identity(rest) == rest \
            and "/" not in rest else None
    if rest in ("inproc",) and scheme in ("a2a", "mcp"):
        return f"{scheme}://inproc"
    from src.common.provider_value import base_url_or_none

    judge_scheme = {"ws": "http", "wss": "https"}.get(scheme, scheme)
    if judge_scheme not in HTTP_SCHEMES:
        judge_scheme = "https"
    judged = base_url_or_none(f"{judge_scheme}://{rest}")
    if judged is None:
        return None
    judged_rest = judged.split("://", 1)[1]
    # Preserve an explicit port the https canonicalisation
    # dropped as its default (grpc://host:443 is not :443-less).
    import urllib.parse

    try:
        original_port = urllib.parse.urlparse(value).port
        judged_port = urllib.parse.urlparse(judged).port
    except ValueError:
        return None
    if original_port and not judged_port \
            and scheme not in ("http", "https", "ws", "wss"):
        host_part, sep, path_part = judged_rest.partition("/")
        judged_rest = f"{host_part}:{original_port}{sep}{path_part}"
    return f"{scheme}://{judged_rest}"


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
    # network-check-f: expiry before creation is fabricated
    # (already expired at birth); it read as a real deadline.
    expires = judged_timestamp(
        _field(message, "expires_at"), allow_future=True)
    if expires is not None and created is not None \
            and _aware(expires) < _aware(created):
        expires = None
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
        "expires_at": expires.isoformat() if expires else None,
        # retry_count beyond max_retries clamps, never fabricates.
        "retry_count": min(
            _projection_count(_field(message, "retry_count")),
            max_retries),
        "max_retries": max_retries,
    }
