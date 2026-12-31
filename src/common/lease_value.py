"""Lease residual shape judgement (lease-check 20261226).

Lease *decisions* stay with their authorities -- the TS computer
lease core, the distributed coordination backends. This module only
judges shapes at the persistence/calling boundaries: a ``"false"``
desktop switch read as enabled, container ids stored as their repr
(Space isolation by repr), bare-string capabilities split into
characters, garbage era/TTL coerced into a held lease, and garbage
TS verdicts persisted before the reader crashed on them. Finite/TTL
judgement delegates to ``expiry_value``; single-line/text judgement
delegates to ``capability_value`` -- no second numeric/text authority.
"""
from __future__ import annotations

from src.common.policy_value import UNSAFE_TEXT_CATEGORIES, DOT_SEGMENTS
from src.common.policy_value import finite_number_or_none

import math
import unicodedata
from typing import Any, List, Optional, Tuple

from src.common.capability_value import single_line_or_none, text_or_none
from src.common.expiry_value import epoch_or_none, positive_ttl_or_none
from src.common.policy_value import exact_bool_or_none as _exact_bool_or_none
from src.common.policy_value import stored_flag_is_on as _stored_flag_is_on
from src.common.policy_value import true_bool as _true_bool
from src.common.policy_value import int_in_range_or_none
bool_or_none = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)
etcd_flag_or_none = _exact_bool_or_none  # sole authority: policy_value.exact_bool_or_none (ci-other-cluster-a21)
stored_switch_on = _stored_flag_is_on  # sole authority: policy_value.stored_flag_is_on (ci-other-cluster-a21)
true_flag = _true_bool  # sole authority: policy_value.true_bool (ci-other-cluster-a21)

MAX_ID_CHARS = 256
MAX_PATH_CHARS = 4096
MAX_CAPABILITIES = 128


def _unsafe_text(text: str) -> bool:
    # Bidi/format/surrogate/line-separator characters disguise an
    # identity in logs and UIs; secret-shaped text is not an id.
    # PUA/leading-mark shadow glyphs and separator-split secrets
    # are the same second identity (lease-check-e); judgement
    # delegates to the org authority, no second scan copy.
    if any(unicodedata.category(ch) in UNSAFE_TEXT_CATEGORIES
           for ch in text):
        return True
    from src.common.distill_value import secret_shaped
    from src.common.grant_value import _named_entity_shadow
    from src.common.org_value import _shadow_text, _split_secret
    from src.common.principal_names import _INVISIBLE_FILLERS

    if not text:
        return False
    # Filler glyphs, named-entity spellings and quoted-printable
    # secrets rode lease text beside the spellings already
    # refused (lease-check-f); filler set delegates to the
    # principal authority, entity to grant, secret shape to
    # distill -- no second copies.  Bare & / a=20b prose keeps.
    if any(ch in _INVISIBLE_FILLERS for ch in text) \
            or _named_entity_shadow(text) \
            or secret_shaped(text):
        return True
    if _shadow_text(text) or _split_secret(text):
        return True
    # A split secret hiding in one path segment is still the
    # secret (``/lease/s.k-...`` compacted whole loses the
    # ``sk-`` shape behind the prefix segment).
    return any(_split_secret(segment)
               for segment in text.replace("\\", "/").split("/"))


# Injection separators and unicode dot/dash/middot spellings
# address beside the bare identity (lease-check-f, principal
# shape): alice;bob / alice<ideographic dot>bob grouped as a
# second lease holder while alice.bob / mary-ann keep.
_SHADOW_SEPARATORS = frozenset(
    ";|,?#\u3002\u00b7\u30fb\u2010\u2011\u2012\u2013\u2014"
    "\u2015\u2212\ufe58\ufe63\ufffd")


def _identity_shadow(text: str) -> bool:
    """Entity/QP/escape/injection/lookalike second identity."""
    import re

    from src.common.principal_names import _HOMOGLYPHS
    from src.common.protocol_value import decoded_identity_text

    if any(ch in _SHADOW_SEPARATORS for ch in text):
        return True
    # Quoted-printable spelling (=61lice) decodes beside the
    # bare name; a bare equals keeps.
    if re.search(r"=[0-9A-Fa-f]{2}", text):
        return True
    # Entity/percent/escape decoding delegates to the protocol
    # authority; bare & / % that decode to nothing keep.
    if decoded_identity_text(text) != text:
        return True
    # Small-caps/regional/Cherokee/Lisu lookalike inside an
    # ASCII name is a second identity (principal table).
    return any(ch in _HOMOGLYPHS for ch in text) and any(
        ch.isascii() and ch.isalpha() for ch in text)


def id_or_none(value: Any) -> Optional[str]:
    """Bounded single-line identity, or None (never a repr).

    Fullwidth spelling folds to the one identity; encoded,
    Windows-device, ADS-stream and edge-punctuation spellings
    are second identities beside the bare one (lease-check-e).
    Prefix (``jarvis:lease:``), endpoint (``localhost:2379``),
    model-scope (``llama3:8b``) and dotted capability names keep.
    """
    if type(value) is not str or len(value) > MAX_ID_CHARS + 64:
        return None
    judged = single_line_or_none(
        unicodedata.normalize("NFKC", value), MAX_ID_CHARS)
    if judged is None or _unsafe_text(judged):
        return None
    from src.common.grant_value import _encoded_shadow
    from src.common.path_value import _windows_alias_stem

    if _encoded_shadow(judged) or _windows_alias_stem(judged) \
            or _identity_shadow(judged):
        return None
    if judged[0] in ".-" or judged.endswith("."):
        return None
    segments = judged.split(":")
    if any(seg.casefold() == "ads" or seg.startswith("$")
           for seg in segments[1:]):
        return None
    return judged


def optional_text_or_none(value: Any) -> Optional[str]:
    """Optional bounded path/label text; None/empty reads empty."""
    if value is None or (type(value) is str and value == ""):
        return ""
    judged = text_or_none(value, MAX_PATH_CHARS)
    if judged is None or _unsafe_text(judged):
        return None
    return judged


def ttl_seconds_or_none(value: Any) -> Optional[float]:
    """Positive finite lease TTL seconds, or None (refuse)."""
    return positive_ttl_or_none(value)


def epoch_seconds_or_none(value: Any) -> Optional[float]:
    """Finite renderable epoch seconds, or None."""
    return epoch_or_none(value)


def fence_or_none(value: Any) -> Optional[int]:
    """Non-negative fencing counter (real int only), or None.

    FencingToken is an int subclass (the canonical token type);
    read its underlying int value directly so subclass hooks
    cannot manufacture a different counter. Bool never counts.
    """
    if type(value) is not int and not (
            type(value).__name__ == "FencingToken"
            and type(value).__module__ == "src.distribution.coordination"):
        return None
    number = int.__int__(value)
    if 0 <= number <= 2**63 - 1:
        return number
    return None


def era_or_none(value: Any) -> Optional[int]:
    """Optional era: None stays None, else a real non-negative int.

    Returns ``-1`` sentinel for garbage so callers can tell
    "no era" from "malformed era" (which must refuse, not store).
    """
    if value is None:
        return None
    judged = fence_or_none(value)
    return judged if judged is not None else -1


def capabilities_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Granted capabilities: bare string is ONE, garbage is None."""
    if value is None:
        return ()
    if type(value) is str:
        one = id_or_none(value)
        return (one,) if one else None
    if type(value) not in (list, tuple, set, frozenset):
        return None
    if len(value) > MAX_CAPABILITIES:
        return None
    out: List[str] = []
    seen = set()
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        # Case/fullwidth shadow duplicates are one capability,
        # first spelling wins (lease-check-e).
        fold = judged.casefold()
        if fold not in seen:
            seen.add(fold)
            out.append(judged)
    return tuple(out)


def id_list_or_none(value: Any) -> Optional[List[str]]:
    """Verdict id list: only a real list/tuple of identities."""
    if type(value) not in (list, tuple) or len(value) > 1024:
        return None
    out: List[str] = []
    seen = set()
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        fold = judged.casefold()
        if fold not in seen:
            seen.add(fold)
            out.append(judged)
    return out


def heartbeat_interval_seconds(value: Any, default: float = 300.0) -> float:
    """Renewal interval clamped [0.01, 600]; garbage reads default.

    A NaN interval made ``Event.wait(nan)`` return immediately, so the
    renewer busy-looped heartbeats; a container/string interval
    crashed the thread. Only a finite real number is honoured.
    """
    # The default itself is judged: a NaN/negative/evil default
    # returned verbatim re-created the busy-loop it guards against.
    default_number = finite_number_or_none(default)
    if default_number is not None and default_number > 0:
        judged_default = min(max(default_number, 0.01), 600.0)
    else:
        judged_default = 300.0
    number = finite_number_or_none(value)
    if number is None or number <= 0:
        return judged_default
    return min(max(number, 0.01), 600.0)


def expiry_ms_or_none(value: Any) -> Optional[int]:
    """TS verdict expiry: real non-negative int ms, or None.

    ``int("123")``/``int(True)``/``int(1.9)`` coerced garbage verdicts
    into a held lease expiry; NaN crashed the caller.
    """
    return int_in_range_or_none(value, 0, 2**63 - 1)


def _plain_snapshot(value: Any, depth: int, budget: List[int]):
    """Exact bounded plain-JSON snapshot, or None (fail closed).

    A shallow ``dict(item)`` aliased nested input (later mutation
    rewrote the judged lease, secret included), evil dict hooks
    fabricated rows, and unbounded/deep/NaN values rode into IPC.
    """
    budget[0] -= 1
    if budget[0] < 0 or depth > 6:
        return None
    if value is None or type(value) is bool:
        return value
    if type(value) is int:
        return value if -(2**63) <= value <= 2**63 - 1 else None
    if type(value) is float:
        return value + 0.0 if math.isfinite(value) else None
    if type(value) is str:
        if len(value) > MAX_PATH_CHARS or _unsafe_text(value):
            return None
        return value
    if type(value) in (list, tuple):
        if len(value) > 1024:
            return None
        out_list = []
        for item in value:
            judged = _plain_snapshot(item, depth + 1, budget)
            if judged is None and item is not None:
                return None
            out_list.append(judged)
        return out_list
    if type(value) is dict:
        if len(value) > 128:
            return None
        out_dict = {}
        seen_keys = set()
        for key, item in value.items():
            if type(key) is not str or not key \
                    or len(key) > MAX_ID_CHARS or _unsafe_text(key):
                return None
            # Sensitive-synonym keys (csrf/jwt/pass_word) and
            # case-shadow duplicate keys rode the snapshot beside
            # the real fields (lease-check-e); sensitive judgement
            # delegates to the auth authority, author keeps.
            # Encoded/QP shadow keys (n&#97;me beside name) and
            # database_url/connection_string synonyms rode too
            # (lease-check-f); decoding delegates to protocol,
            # synonym judgement to the event authority.
            import re

            from src.common.auth_value import _sensitive_key
            from src.common.event_value import (
                _sensitive_key as _event_sensitive_key)
            from src.common.protocol_value import (
                decoded_identity_text)

            decoded_key = decoded_identity_text(key)
            fold = unicodedata.normalize(
                "NFKC", decoded_key).casefold()
            if decoded_key != key \
                    or re.search(r"=[0-9A-Fa-f]{2}", key) \
                    or _sensitive_key(key) \
                    or _event_sensitive_key(decoded_key) \
                    or fold in seen_keys:
                return None
            seen_keys.add(fold)
            judged = _plain_snapshot(item, depth + 1, budget)
            if judged is None and item is not None:
                return None
            out_dict[key] = judged
        return out_dict
    return None


def mapping_or_none(value: Any) -> Optional[dict]:
    """One lease mapping: exact dict, judged plain snapshot."""
    if type(value) is not dict:
        return None
    judged = _plain_snapshot(value, 0, [8192])
    return judged if type(judged) is dict else None


def mapping_list_or_none(value: Any) -> Optional[List[dict]]:
    """Lease snapshot list: only a real list/tuple of mappings."""
    if type(value) not in (list, tuple) or len(value) > 4096:
        return None
    out: List[dict] = []
    for item in value:
        judged = mapping_or_none(item)
        if judged is None:
            return None
        out.append(judged)
    return out


def epoch_ms_or_none(value: Any) -> Optional[int]:
    """Epoch seconds (real finite number) -> int ms, or None.

    String/container/bool/NaN/inf/huge times crashed the abandoned
    claim check or multiplied into garbage; judged via the epoch
    authority and bounded non-negative.
    """
    if type(value) not in (int, float):
        return None
    judged = epoch_seconds_or_none(value)
    if judged is None or judged < 0:
        return None
    return int(round(judged * 1000))


def decision_or_none(value: Any) -> Optional[str]:
    """Bounded single-line verdict decision/action, or None."""
    return id_or_none(value)


def endpoint_list_or_none(value: Any) -> Optional[List[str]]:
    """Backend endpoints: real list/tuple of bounded labels.

    A bare string split per character (``"localhost:2379"`` became
    14 one-char endpoints); container entries repr-rode into keys.
    """
    if type(value) not in (list, tuple) or not value \
            or len(value) > 64:
        return None
    out: List[str] = []
    seen = set()
    for item in value:
        judged = id_or_none(item)
        if judged is None:
            return None
        fold = judged.casefold()
        if fold not in seen:
            seen.add(fold)
            out.append(judged)
    return out


def connect_timeout_or_none(value: Any) -> Optional[float]:
    """Positive finite connect timeout seconds, or None."""
    return positive_ttl_or_none(value)


# --- redis-check: RedisLease reply/stored shapes ---------------------------
# Lua replies and stored rows are backend-controlled text: int()
# coercion crashed on garbage, read True/"1" as a held lease, and
# secret/bidi holders and capabilities rode into LeaseView.

MAX_REDIS_COUNTER = 2 ** 63 - 1
MAX_REDIS_SCAN_KEYS = 100000


def redis_counter_or_none(value: Any, *, low: int = 0) -> Optional[int]:
    """Exact redis counter: int, or bounded decimal text/bytes.

    Lua returns the fencing token as text and INCR/epoch rows are
    stored decimal; bool/subclass/float/huge/negative never count.
    """
    if type(low) is not int or not 0 <= low <= MAX_REDIS_COUNTER:
        return None
    if type(value) is int:
        return value if low <= value <= MAX_REDIS_COUNTER else None
    if type(value) is bytes:
        try:
            value = value.decode("ascii")
        except UnicodeDecodeError:
            return None
    if type(value) is not str or not value or len(value) > 19:
        return None
    # A signed spelling (-0) is a second counter beside 0
    # (lease-check-f); counters are never negative here.
    if value.startswith("-"):
        return None
    digits = value
    # ASCII digits only: fullwidth/Arabic digits parsed as a
    # second counter spelling and superscript digits crashed
    # int() outright (lease-check-e).
    if not digits or any(ch not in "0123456789" for ch in digits) \
            or (len(digits) > 1 and digits.startswith("0")):
        return None
    parsed = int(value)
    return parsed if low <= parsed <= MAX_REDIS_COUNTER else None


def redis_flag_or_none(value: Any) -> Optional[bool]:
    """Lua 0/1 reply as a real bool; garbage is None (fail closed)."""
    judged = redis_counter_or_none(value)
    if judged == 1 and type(value) is int:
        return True
    if judged == 0 and type(value) is int:
        return False
    return None


def redis_text_or_none(value: Any, max_len: int = 4096) -> Optional[str]:
    """Exact bounded redis text/bytes decoded, or None."""
    if type(max_len) is not int or not 1 <= max_len <= 1048576:
        return None
    if type(value) is bytes:
        if len(value) > max_len:
            return None
        try:
            value = value.decode("utf-8")
        except UnicodeDecodeError:
            return None
    if type(value) is not str or len(value) > max_len \
            or _unsafe_text(value):
        return None
    return value


def redis_acquire_result_or_none(value: Any):
    """Acquire Lua reply ``(flag, token, status)`` judged, or None.

    Returns ``(True, token)`` / ``(False, None)`` only for the exact
    shapes the script emits; a garbage status or token must never
    read as a held lease.
    """
    if type(value) not in (list, tuple) or len(value) != 3:
        return None
    flag = redis_flag_or_none(value[0])
    status = redis_text_or_none(value[2], 64)
    if flag is None or status is None:
        return None
    if flag:
        token = redis_counter_or_none(value[1], low=1)
        if token is None or status not in ("acquired", "renewed"):
            return None
        return (True, token)
    if status not in ("", "malformed", "era-changed"):
        return None
    return (False, None)


def redis_capabilities_or_none(value: Any) -> Optional[Tuple[str, ...]]:
    """Stored capabilities row: strict JSON list of judged names.

    A bare JSON string split per character, a dict yielded its
    keys, nested/secret entries rode verbatim, and 100k entries
    were materialised whole.
    """
    text = redis_text_or_none(value, 65536)
    if text is None:
        return None
    from src.common.atomic_value import strict_json_loads

    ok, parsed = strict_json_loads(text)
    if not ok or type(parsed) is not list:
        return None
    judged = capabilities_or_none(parsed)
    if judged is None:
        return None
    if any(redis_holder_or_none(cap) is None for cap in judged):
        return None
    return judged


def redis_holder_or_none(value: Any) -> Optional[str]:
    """Stored lease holder: judged identity, never secret/bidi.

    A namespace spelling (``agent:alice`` / ``human/alice``) is
    a second holder beside the bare one (lease-check-e);
    reserved judgement delegates to the principal authority.
    """
    judged = id_or_none(value)
    if judged is None or "|" in judged:
        return None
    from src.common.principal_names import reserved_principal_identity

    if reserved_principal_identity(judged):
        return None
    return judged


# --- etcd-check: EtcdLease reply/stored/adapter shapes ---------------------
# The etcd row/counter/caps shapes are the same backend-controlled
# text redis-check judged; delegate to those judgements above, no
# second counter/caps/holder authority. What is etcd-specific is
# the pipe row, the bool CAS reply, endpoint/base-url, and the
# gateway kvs envelope.

MAX_ETCD_SCAN_KEYS = 100000
MAX_ETCD_KEY_CHARS = 8192
MAX_ETCD_VALUE_BYTES = 1048576


def etcd_counter_or_none(value: Any, *, low: int = 0) -> Optional[int]:
    """Exact etcd counter (token/epoch/era): redis judgement."""
    return redis_counter_or_none(value, low=low)


def etcd_row_or_none(value: Any):
    """Stored lease row ``holder|token|era|caps_json`` judged.

    Returns ``(holder, token, era, caps)`` or None: garbage token/
    era crashed int() in validate/current, a bare-string caps
    split per character, dict caps yielded keys, and secret/bidi
    holder/caps rode into LeaseView.
    """
    text = redis_text_or_none(value, 73728)
    if not text:
        return None
    parts = text.split("|", 3)
    if len(parts) < 3:
        return None
    holder = redis_holder_or_none(parts[0])
    token = etcd_counter_or_none(parts[1], low=1)
    era = None if parts[2] == "" else etcd_counter_or_none(parts[2])
    caps_s = parts[3] if len(parts) > 3 else ""
    caps = (() if caps_s == ""
            else redis_capabilities_or_none(caps_s))
    if holder is None or token is None or caps is None or (
            parts[2] != "" and era is None):
        return None
    return holder, token, era, caps


def _etcd_host_or_none(host: str) -> Optional[str]:
    """Canonical etcd host, or None (one spelling per host).

    Underscore/trailing-dot/over-long-label hosts are second
    endpoint spellings beside the real host (lease-check-e);
    hex/octal/decimal IP forms and fullwidth hosts are the
    same second identity (etcd-check-b: ``0x7f000001``,
    ``0177.0.0.1``, ``2130706433``, fullwidth localhost rode
    the gateway URL beside ``127.0.0.1``/``localhost``).
    Labels are DNS-shaped ASCII; case folds to one host.
    """
    if not host or len(host) > 253 or host.endswith(".") \
            or host.startswith((".", "-")) or ".." in host:
        return None
    labels = host.split(".")
    if any(not label or len(label) > 63
           or label.startswith("-") or label.endswith("-")
           or any(not (ch.isascii() and ch.isalnum())
                  and ch != "-" for ch in label)
           for label in labels):
        return None
    if all(label.isdigit() for label in labels):
        # Numeric host: only a canonical dotted quad; a single
        # decimal integer or leading-zero (octal) labels are
        # second spellings of the same address.
        if len(labels) != 4 or any(
                len(label) > 1 and label.startswith("0")
                or int(label) > 255 for label in labels):
            return None
    elif len(labels) == 1 and labels[0].casefold().startswith("0x"):
        return None
    return host.casefold()


def etcd_endpoint_or_none(value: Any) -> Optional[Tuple[str, int]]:
    """One etcd endpoint ``host[:port]`` / ``[ipv6][:port]``.

    Returns ``(host_for_url, port)``; a garbage port crashed
    connect() with a bare ValueError and scheme/userinfo/path
    remnants rode into the gateway URL.
    """
    judged = id_or_none(value)
    if judged is None or any(ch in judged for ch in "/?#@ \t"):
        return None
    host, port = judged, 2379
    if judged.startswith("["):
        end = judged.find("]")
        if end < 0:
            return None
        host, rest = judged[:end + 1], judged[end + 1:]
        inner = host[1:-1]
        # Garbage IPv6 (``::ffff:999.1.1.1``, nine groups,
        # ``12345::``) rode connect() beside the real address
        # (etcd-check-b); the stdlib parser is the judgement.
        import ipaddress

        # Zone ids (``fe80::1%eth0``) and IPv4-mapped/compatible
        # forms are second spellings of one host beside the
        # dotted quad (etcd-check-c); the zone spelling also
        # rode unencoded into the gateway URL.
        if "%" in inner:
            return None
        try:
            addr = ipaddress.IPv6Address(inner)
        except ValueError:
            return None
        if addr.ipv4_mapped is not None or (
                int(addr) >> 32 == 0 and int(addr) > 1):
            return None
        host = f"[{addr.compressed}]"
        if rest:
            if not rest.startswith(":"):
                return None
            port = etcd_counter_or_none(rest[1:], low=1)
            if port is None or port > 65535:
                return None
    elif ":" in judged:
        host, _, port_s = judged.rpartition(":")
        port = etcd_counter_or_none(port_s, low=1)
        if port is None or port > 65535 or ":" in host:
            return None
    if not host:
        return None
    if not host.startswith("["):
        judged_host = _etcd_host_or_none(host)
        if judged_host is None:
            return None
        host = judged_host
    return host, port


def etcd_base_url_or_none(value: Any) -> Optional[str]:
    """Gateway base URL: exact http(s), host, no credentials.

    Delegates the base shape to ``catalog_value``; query/fragment
    and a garbage port are refused here. A ``file:`` URL or a
    userinfo secret must never reach the httpx client.
    """
    if type(value) is not str or not value or len(value) > 2048:
        return None
    from src.common.catalog_value import base_url_or_none
    from urllib.parse import urlsplit

    judged = base_url_or_none(value)
    # ci40: judged is the canonical spelling (scheme/host
    # case folded); requiring judged == raw refused
    # HTTP://LOCALHOST beside http://localhost.
    if not judged:
        return None
    try:
        parts = urlsplit(judged)
        port = parts.port
    except ValueError:
        return None
    if parts.query or parts.fragment or (
            port is not None and not 1 <= port <= 65535):
        return None
    # A QP/entity secret in the path rode the gateway URL
    # beside the exact spelling already refused (lease-check-f).
    if parts.path and _unsafe_text(parts.path):
        return None
    # Host second spellings (trailing dot, hex/octal/decimal
    # IP, fullwidth) rode the gateway URL beside the real
    # host (etcd-check-b); same host judgement as endpoints,
    # scheme/host case folds to one URL identity.
    hostname = parts.hostname
    if not hostname:
        return None
    # ci40: canonicalisation strips a trailing dot, so the
    # raw host spelling must match the judged host (case
    # aside) or localhost. rides beside localhost.
    try:
        raw_hostname = urlsplit(value.strip()).hostname
    except ValueError:
        return None
    if raw_hostname is None \
            or raw_hostname.casefold() != hostname.casefold():
        return None
    if ":" in hostname:
        import ipaddress

        try:
            host = f"[{ipaddress.IPv6Address(hostname).compressed}]"
        except ValueError:
            return None
    else:
        host = _etcd_host_or_none(hostname)
        if host is None:
            return None
    netloc = host if port is None else f"{host}:{port}"
    return f"{parts.scheme.casefold()}://{netloc}" \
        f"{parts.path.rstrip('/')}"


def etcd_key_or_none(value: Any) -> Optional[str]:
    """Exact bounded etcd key; containers never repr-ride.

    Encoded/fullwidth/ADS/device/dot-segment spellings are
    second keys beside the bare lease key (etcd-check-b:
    ``jarvis%3alease%3aalice`` and the fullwidth spelling
    counted/scanned as a different lease, ``alice:ads`` /
    ``CON`` segments rode count_live). Encoded judgement
    delegates to grant, device stems to path -- no copies.
    """
    if type(value) is not str or not value \
            or len(value) > MAX_ETCD_KEY_CHARS or _unsafe_text(value):
        return None
    if unicodedata.normalize("NFKC", value) != value \
            or value != value.strip() or value.endswith("."):
        return None
    from src.common.grant_value import _encoded_shadow
    from src.common.path_value import _windows_alias_stem

    if _encoded_shadow(value) or _identity_shadow(value):
        return None
    segments = value.replace("\\", "/").replace(":", "/").split("/")
    if any(segment in DOT_SEGMENTS
           or segment.casefold() == "ads"
           or segment.startswith("$")
           or _windows_alias_stem(segment)
           for segment in segments if segment):
        return None
    return value


def etcd_value_or_none(value: Any) -> Optional[bytes]:
    """Exact bounded etcd value bytes (exact str encodes).

    Secret/shadow text in bytes form rode the same judgement
    the str form refused (lease-check-e); lease values are
    text rows, so undecodable bytes refuse too.
    """
    if type(value) is str:
        if len(value) > MAX_ETCD_VALUE_BYTES or _unsafe_text(value):
            return None
        return value.encode("utf-8")
    if type(value) is not bytes or len(value) > MAX_ETCD_VALUE_BYTES:
        return None
    try:
        text = value.decode("utf-8")
    except UnicodeDecodeError:
        return None
    if _unsafe_text(text):
        return None
    return value


def _shadow_envelope_keys(value: dict, exact) -> bool:
    """Shadow spelling of a judged envelope/item field.

    ``More``/``Count``/``Kvs``/``Value`` were ignored beside
    the exact fields, so a truncated scan read complete, a
    count mismatch hid, and a shadow row read as absence
    (lease-check-f).  Decoding delegates to protocol.
    """
    from src.common.policy_value import exact_str_items
    from src.common.protocol_value import decoded_identity_text

    exact = exact_str_items(exact)
    for key in value:
        if type(key) is not str:
            return True
        if key in exact:
            continue
        fold = unicodedata.normalize(
            "NFKC", decoded_identity_text(key)).casefold()
        if fold in {field.casefold() for field in exact}:
            return True
    return False


_ETCD_HEADER_FIELDS = ("cluster_id", "member_id", "revision",
                       "raft_term")
_ETCD_ITEM_FIELDS = ("key", "value", "version", "create_revision",
                     "mod_revision", "lease")
_ETCD_ERROR_FIELDS = ("error", "code", "message", "details")


def etcd_reply_or_none(value: Any, shadow_exact=()):
    """Gateway reply judged: no error envelope, no shadow fields.

    An error envelope (``{"code": 14, "message": ...}``) read
    as an empty range / version 0 / fake ping-put-delete
    success, and shadow ``id``/``Succeeded`` spellings rode
    beside the exact grant/CAS fields (etcd-check-c).  The
    reply itself is returned unchanged when judged clean.
    """
    if type(value) is not dict:
        return None
    if _shadow_envelope_keys(value, _ETCD_ERROR_FIELDS):
        return None
    if any(key in _ETCD_ERROR_FIELDS for key in value):
        return None
    if type(shadow_exact) in (tuple, list, set, frozenset, dict) \
            and shadow_exact \
            and _shadow_envelope_keys(value, shadow_exact):
        return None
    return value


def _etcd_header_ok(value: dict) -> bool:
    header = value.get("header")
    if header is None:
        return "header" not in value
    if type(header) is not dict or any(
            key not in _ETCD_HEADER_FIELDS for key in header):
        return False
    from src.common.version_value import judged_counter_version

    # cluster_id/member_id are proto3 uint64 (real etcd values
    # exceed the int64 counter cap, CI 53033426177); judge them
    # as canonical uint64 text/int, revision/raft_term as counters.
    def _uint64_ok(item) -> bool:
        if type(item) is int:
            return 0 <= item <= 2**64 - 1
        return (type(item) is str and item.isdigit()
                and len(item) <= 20
                and (len(item) == 1 or not item.startswith("0"))
                and int(item) <= 2**64 - 1)

    return all(
        _uint64_ok(item)
        if field in ("cluster_id", "member_id")
        else judged_counter_version(item, allow_text=True) is not None
        for field, item in header.items())


def _etcd_envelope_ok(value: dict, rows: int) -> bool:
    """Range envelope consistency: known fields, count, more.

    Synonym envelopes (``rows``/``keys``/``items``) and extra
    secret fields read as an empty range hiding live leases;
    count is proto3 int64 text (``"1"``) or exact int, judged
    by the version authority (etcd-check-c; the int-only
    reading refused every real gateway reply).
    """
    if any(key not in ("header", "kvs", "count", "more")
           for key in value):
        return False
    if not _etcd_header_ok(value):
        return False
    if "count" in value:
        from src.common.version_value import judged_counter_version

        count = judged_counter_version(
            value.get("count"), allow_text=True)
        if count is None or count != rows:
            return False
    return "more" not in value or value.get("more") is False


def _etcd_item_counters_ok(item: dict) -> bool:
    if any(key not in _ETCD_ITEM_FIELDS for key in item):
        return False
    from src.common.version_value import judged_counter_version

    return all(judged_counter_version(
        item[field], allow_text=True) is not None
        for field in _ETCD_ITEM_FIELDS[2:] if field in item)


def etcd_kvs_or_none(value: Any):
    """Gateway ``kvs`` envelope judged: ``[(key, value), ...]``.

    Garbage kvs/item/value shapes crashed get/get_prefix with
    bare AttributeError/binaries errors; an unbounded prefix
    scan materialised the whole store. Strict base64 via the
    codec authority; keys must be bounded UTF-8 text.
    """
    if type(value) is not dict:
        return None
    if _shadow_envelope_keys(
            value, ("header", "kvs", "count", "more")):
        return None
    kvs = value.get("kvs")
    if kvs is None:
        kvs = []
    if type(kvs) is not list or len(kvs) > MAX_ETCD_SCAN_KEYS:
        return None
    # Envelope consistency (etcd-check-b): a count that does
    # not match the rows, or a truncated (``more``) scan read
    # as complete, silently hid live leases from count_live;
    # duplicate keys last-won in get_prefix (mallory row
    # replaced alice). Garbage shapes fail closed.
    if not _etcd_envelope_ok(value, len(kvs)):
        return None
    from src.common.base64_codec import b64_decode

    out = []
    seen = set()
    for item in kvs:
        if type(item) is not dict:
            return None
        if _shadow_envelope_keys(item, _ETCD_ITEM_FIELDS) \
                or not _etcd_item_counters_ok(item):
            return None
        raw_key, raw_value = item.get("key"), item.get("value", "")
        if type(raw_key) is not str or type(raw_value) is not str \
                or len(raw_key) > 16384 \
                or len(raw_value) > 2 * MAX_ETCD_VALUE_BYTES:
            return None
        try:
            key = b64_decode(raw_key) if raw_key else b""
            val = b64_decode(raw_value) if raw_value else b""
            key_text = key.decode("utf-8")
        except Exception:  # noqa: BLE001 - garbage gateway shape
            return None
        if etcd_key_or_none(key_text) is None \
                or etcd_value_or_none(val) is None \
                or key_text in seen:
            return None
        seen.add(key_text)
        out.append((key_text, val))
    return out


def etcd_version_or_none(value: Any, key: Any) -> Optional[int]:
    """Gateway range reply judged for one key's version.

    Another key's row (or several rows) read as this key's
    version (etcd-check-b), so CAS expected-version was
    judged against a foreign counter. Exactly the asked
    key's single row counts; absence is version 0. Version
    text judgement delegates to version_value.
    """
    judged_key = etcd_key_or_none(key)
    if judged_key is None or type(value) is not dict:
        return None
    if _shadow_envelope_keys(
            value, ("header", "kvs", "count", "more")):
        return None
    kvs = value.get("kvs")
    if kvs is None:
        kvs = []
    if type(kvs) is not list or len(kvs) > 1:
        return None
    # Same envelope consistency as the kvs judgement: an
    # error/synonym envelope or count/more mismatch read as
    # version 0 (absence) beside the real counter
    # (etcd-check-c).
    if not _etcd_envelope_ok(value, len(kvs)):
        return None
    if not kvs:
        return 0
    item = kvs[0]
    if type(item) is not dict:
        return None
    if _shadow_envelope_keys(item, _ETCD_ITEM_FIELDS) \
            or not _etcd_item_counters_ok(item):
        return None
    raw_key = item.get("key")
    if type(raw_key) is not str or len(raw_key) > 16384:
        return None
    from src.common.base64_codec import b64_decode
    from src.common.version_value import judged_counter_version

    try:
        key_text = b64_decode(raw_key).decode("utf-8") \
            if raw_key else ""
    except Exception:  # noqa: BLE001 - garbage gateway shape
        return None
    if key_text != judged_key:
        return None
    return judged_counter_version(item.get("version"),
                                  allow_text=True)
