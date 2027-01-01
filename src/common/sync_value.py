"""Sync shape judgement sole authority (sync-check 20261226).

Pairing-check already judged peer registration; the remaining sync
surfaces read stored / peer-supplied shapes raw: a stored
``enabled="false"`` read True at the peer gate, garbage state
shapes (peers as a string, tombstones/crdt_docs as lists) crashed
status and merge bookkeeping, bundle entities with container
kind/id, list payloads or ``deleted="false"`` passed verification
(repr identities, delete-wins on a false string), and conflict
log garbage lines crashed dedupe while arbitrary fields (tokens)
rode into the log.  This module only judges shapes, fail-closed,
delegating text judgement to ``validator_value``.
"""
from __future__ import annotations

import binascii as _binascii
import itertools as _itertools
import json as _json
import math as _math
import re as _re
from typing import Any, Dict, Optional

from .base64_codec import b64_decode as _b64_decode
from .redaction import contains_secret as _contains_secret
from .validator_value import required_text_or_none
from src.common.policy_value import int_in_range_or_none
from src.common.policy_value import EMPTY_DOT_SEGMENTS

MAX_ROWS = 100_000
MAX_SCRUB_NODES = 100_000
MAX_SCRUB_DEPTH = 32

MAX_LABEL = 256
MAX_STAMP = 128
MAX_CRDT_B64 = 16 * 1024 * 1024
MAX_ENTITIES = 100_000

CONFLICT_FIELDS = (
    "kind", "id", "reason", "kept", "local_sha256", "remote_sha256",
    "winner_sha256", "turn", "role", "from_node", "at",
)


def label_or_none(value: Any, cap: int = MAX_LABEL) -> Optional[str]:
    """Bounded single-line label; containers never repr.

    Exact str only (evil strip() hooks manufactured secret labels)
    and secret-shaped labels never judge as identities.
    """
    if type(value) is not str or _contains_secret(value):
        return None
    return required_text_or_none(value, cap)


def path_or_none(value: Any, cap: int = 2048) -> Optional[str]:
    """HTTP path judgement for sync AAD/proof binding.

    ci40: the identity label judgement refused every
    leading-slash path (empty segment), so seal/proof always
    raised.  A path is not an identity: bounded absolute
    path, no query/fragment/backslash/whitespace/control,
    no empty or dot segments, secret-shaped never rides.
    """
    if type(value) is not str or not value.startswith("/") \
            or len(value) > cap or _contains_secret(value):
        return None
    if any(ch.isspace() or ord(ch) < 32 or ord(ch) == 127
           for ch in value) or "?" in value or "#" in value \
            or "\\" in value:
        return None
    segments = value.split("/")[1:]
    if any(seg in EMPTY_DOT_SEGMENTS for seg in segments):
        return None
    return value


def stamp_or_none(value: Any) -> Optional[str]:
    if value is None or (type(value) is str and value == ""):
        return ""
    return label_or_none(value, MAX_STAMP)


def clean_tombstones(value: Any) -> Dict[str, Dict[str, str]]:
    if type(value) is not dict:
        return {}
    out: Dict[str, Dict[str, str]] = {}
    for kind, bucket in _itertools.islice(dict.items(value), MAX_ROWS):
        judged_kind = label_or_none(kind)
        if judged_kind is None or type(bucket) is not dict:
            continue
        clean = {}
        for entity_id, deleted_at in _itertools.islice(
                dict.items(bucket), MAX_ROWS):
            judged_id = label_or_none(entity_id)
            judged_at = stamp_or_none(deleted_at)
            if judged_id is not None and judged_at:
                clean[judged_id] = judged_at
        out[judged_kind] = clean
    return out


def clean_crdt_docs(value: Any) -> Dict[str, str]:
    if type(value) is not dict:
        return {}
    out = {}
    for key, doc in _itertools.islice(dict.items(value), MAX_ROWS):
        judged_key = label_or_none(key, 512)
        if judged_key is None:
            continue
        # Garbage / secret-shaped docs are not CRDT updates; the
        # stored alphabet (padding optional in legacy rows) only.
        if type(doc) is str and doc and len(doc) <= MAX_CRDT_B64 \
                and all(c.isalnum() or c in "+/=" for c in doc):
            out[judged_key] = doc
    return out


def clean_conflict(record: Any) -> Optional[Dict[str, Any]]:
    """Whitelisted scalar conflict fields only; secrets never log."""
    if type(record) is not dict:
        return None
    out: Dict[str, Any] = {}
    for field in CONFLICT_FIELDS:
        if field not in record:
            continue
        value = record[field]
        if value is None:
            out[field] = None
        elif type(value) is int:
            out[field] = value
        elif type(value) is float and _math.isfinite(value):
            out[field] = value
        else:
            judged = label_or_none(value, 512)
            if judged is not None:
                out[field] = judged
    return out or None


ENTITY_FIELDS = frozenset({
    "kind", "id", "updated_at", "deleted", "payload", "sha256", "crdt",
})


def entity_shape_ok(entity: Any) -> bool:
    if type(entity) is not dict or not set(entity) <= ENTITY_FIELDS:
        return False
    if label_or_none(entity.get("kind")) is None:
        return False
    if label_or_none(entity.get("id")) is None:
        return False
    if type(entity.get("deleted", False)) is not bool:
        return False
    payload = entity.get("payload")
    if payload is not None and type(payload) is not dict:
        return False
    if stamp_or_none(entity.get("updated_at")) is None:
        return False
    crdt = entity.get("crdt")
    if crdt is not None and not crdt_b64_ok(crdt):
        return False
    sha = entity.get("sha256")
    return type(sha) is str and len(sha) == 64 and all(
        c in "0123456789abcdef" for c in sha)


CREDENTIAL_KEY_PARTS = (
    "api_key",
    "apikey",
    "password",
    "passwd",
    "secret",
    "token",
    "credential",
    "private_key",
    "access_key",
    "approval_id",
)
MAX_TURNS = 100_000
MAX_TURN = 10_000_000


def _credential_key(key: str) -> bool:
    norm = _re.sub(r"[^a-z0-9]", "", key.lower())
    parts = tuple(part.replace("_", "") for part in CREDENTIAL_KEY_PARTS)
    return any(part in norm for part in parts)


def scrub_credentials(value: Any) -> Any:
    """Credential plaintext / approval ids never ride a sync bundle.

    Exact containers only (evil items()/__iter__ hooks never run),
    secret-shaped values under benign keys stripped, camelCase
    credential keys (privateKey) judged, ``*_ref`` kept only as a
    bounded non-secret reference, node/depth budget so a shared
    DAG cannot expand without bound.
    """
    budget = [MAX_SCRUB_NODES]

    def scrub(item: Any, depth: int) -> Any:
        if budget[0] <= 0 or depth > MAX_SCRUB_DEPTH:
            return None
        budget[0] -= 1
        if type(item) is dict:
            out: Dict[str, Any] = {}
            for key, sub in _itertools.islice(dict.items(item), MAX_ROWS):
                if type(key) is not str or len(key) > 256:
                    continue
                lowered = key.lower()
                if lowered.endswith("_ref") or lowered == "vault_ref":
                    if type(sub) is str and len(sub) <= 512 \
                            and not _contains_secret(sub):
                        out[key] = sub
                elif _credential_key(key):
                    continue
                else:
                    cleaned = scrub(sub, depth + 1)
                    if cleaned is not None or sub is None:
                        out[key] = cleaned
            return out
        if type(item) in (list, tuple):
            return [scrub(sub, depth + 1) for sub in item[:MAX_ROWS]
                    if not (type(sub) is str and _contains_secret(sub))]
        if type(item) is str:
            return None if _contains_secret(item) else item
        if type(item) is float:
            return item if _math.isfinite(item) else None
        if type(item) in (int, bool) or item is None:
            return item
        return None

    if type(value) not in (dict, list, tuple) and value is not None \
            and type(value) not in (str, int, float, bool):
        return None
    return scrub(value, 0)


def payload_or_none(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return {}
    return dict(value) if type(value) is dict else None


def clean_turns(value: Any) -> list:
    """Append-only turns: only true int turn, text role/content."""
    if type(value) is not list:
        return []
    out = []
    for turn in value[:MAX_TURNS]:
        if type(turn) is not dict:
            continue
        number = turn.get("turn")
        if type(number) is not int:
            continue
        if number < 0 or number > MAX_TURN:
            continue
        role = label_or_none(turn.get("role"), 64)
        content = turn.get("content")
        if role is None or type(content) is not str:
            continue
        out.append({"turn": number, "role": role, "content": content})
    return out


# --- sync-check 20261227 residual: envelope / clock / bundle / status ---

MAX_CT_B64 = 128 * 1024 * 1024
BUNDLE_FIELDS = frozenset({
    "format", "node_id", "owner", "created_at", "entities",
    "bundle_sha256", "collect_errors",
})


def finite_clock_or_none(value: Any) -> Optional[float]:
    """Wall-clock reading: only finite true numbers judge time."""
    if type(value) not in (int, float):
        return None
    try:
        number = float(value)
    except OverflowError:
        return None
    return number if _math.isfinite(number) else None


def envelope_parts(value: Any, version: int):
    """(pub, ct) of a judged transport envelope, else None.

    Non-dict envelopes crashed open with AttributeError and the
    version field was never checked, so a tampered ``v`` rode a
    valid ciphertext through.
    """
    if type(value) is not dict:
        return None
    # envelope-check-c: unknown/shadow/encoded fields rode as
    # a second payload beside the judged envelope and garbage
    # non-base64 ct passed shape judgement; the producer
    # emits exactly {v, pub, ct} with base64 ct.
    keys = list(dict.keys(value))
    if not all(type(k) is str for k in keys) \
            or set(keys) != {"v", "pub", "ct"}:
        return None
    judged_v = dict.get(value, "v")
    if type(judged_v) is not int or type(version) is not int \
            or judged_v != version:
        return None
    # pub is X25519 key material, not an identity label: the
    # secret-shaped label judgement randomly refused ~2% of
    # well-formed public keys (same root as transport proof
    # material, ci43), so a sealed response intermittently
    # read as a malformed envelope. Exact bounded base64
    # charset only; the key exchange itself judges the bytes.
    pub = dict.get(value, "pub")
    if type(pub) is not str or not pub or len(pub) > 4096 \
            or not crdt_b64_ok(pub):
        return None
    ct = dict.get(value, "ct")
    if type(ct) is not str or not ct \
            or len(ct) > MAX_CT_B64 or not crdt_b64_ok(ct):
        return None
    return pub, ct


def peer_rows(value: Any) -> list:
    """Dict peer rows only; a bare string never iterates chars."""
    if type(value) is not list:
        return []
    return [row for row in value[:MAX_ROWS] if type(row) is dict]


def count_of(value: Any) -> int:
    """Stored collection count: only true list/dict count."""
    return len(value) if type(value) in (list, dict) else 0


def crdt_b64_ok(value: Any) -> bool:
    if type(value) is not str or not value \
            or len(value) > MAX_CRDT_B64:
        return False
    if any(ch.isspace() for ch in value):
        return False  # authority compacts whitespace; legacy refused it
    try:
        _b64_decode(value)
    except (_binascii.Error, ValueError):
        return False
    return True


def json_shape_ok(value: Any) -> bool:
    """JSON-shaped without repr coercion (default=str never hashes).

    Exact JSON types only, finite numbers (NaN never hashes as
    ``NaN``), bounded nodes/depth so deep/DAG shapes refuse
    instead of crashing or expanding in the canonical dump.
    """
    budget = [MAX_SCRUB_NODES]
    stack = [(value, 0)]
    while stack:
        item, depth = stack.pop()
        budget[0] -= 1
        if budget[0] < 0 or depth > MAX_SCRUB_DEPTH:
            return False
        if type(item) is dict:
            for key, sub in dict.items(item):
                if type(key) is not str:
                    return False
                stack.append((sub, depth + 1))
        elif type(item) is list:
            stack.extend((sub, depth + 1) for sub in item)
        elif type(item) is float:
            if not _math.isfinite(item):
                return False
        elif type(item) not in (str, int, bool) and item is not None:
            return False
    try:
        _json.dumps(value, ensure_ascii=False, sort_keys=True,
                    allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        return False
    return True


def bundle_shape_ok(bundle: Any) -> bool:
    """Whitelisted bundle fields with judged scalar shapes.

    Extra fields (secrets included) and container node/created_at
    passed verification and rode into reports/logs before.
    """
    if type(bundle) is not dict:
        return False
    if not set(bundle) <= BUNDLE_FIELDS:
        return False
    if label_or_none(bundle.get("node_id")) is None:
        return False
    if label_or_none(bundle.get("owner")) is None:
        return False
    if stamp_or_none(bundle.get("created_at")) is None:
        return False
    errors = bundle.get("collect_errors")
    if errors is not None:
        if type(errors) is not dict:
            return False
        for kind, err in _itertools.islice(dict.items(errors), MAX_ROWS):
            if label_or_none(kind) is None \
                    or label_or_none(err) is None:
                return False
    return True


# --- crdt-check 20261227: materialized Doc field judgement ---

MAX_CRDT_FIELDS = 10_000
DELETED_KEY = "__deleted__"
DELETED_MARKER = "1"


def judged_client_id(value: Any) -> Optional[int]:
    """CRDT client id: exact int in u64 range, never bool/str hooks."""
    return int_in_range_or_none(value, 1, 2 ** 64 - 1)


def _strict_field_json(encoded: str) -> Any:
    from src.common.json_codec import strict_object_pairs as no_dupes, finite_parse_float

    def no_constant(_name):
        raise ValueError("non-finite constant")

    return _json.loads(encoded, object_pairs_hook=no_dupes,
                       parse_constant=no_constant, parse_float=finite_parse_float)


def clean_crdt_fields(fields: Any):
    """(payload, deleted) of a materialized CRDT Map, judged.

    Peer-crafted Docs materialized raw before: NaN / nested-Map
    values crashed winner hashing after the poisoned Doc was
    already saved to the ledger, duplicate keys last-won, plain
    non-JSON strings became payload, huge keys / unbounded field
    counts rode in, and any ``__deleted__`` value (even "0")
    counted as deletion while a legit payload field of that name
    was swallowed.  Invalid shapes raise ValueError so the caller
    keeps local state and never saves the Doc; credential fields
    are scrubbed (caller purges them from the Doc).  The legacy
    delete marker is exactly ``"1"``; any other value under the
    key is a payload field (int 1 is the one ambiguous encoding
    and reads as the marker, delete-wins).
    """
    if type(fields) is not dict or len(fields) > MAX_CRDT_FIELDS:
        raise ValueError("crdt fields must be a bounded object")
    payload: Dict[str, Any] = {}
    deleted = False
    for key, encoded in dict.items(fields):
        if type(encoded) is not str or len(encoded) > MAX_CRDT_B64:
            raise ValueError("crdt field value must be bounded JSON text")
        if key == DELETED_KEY and encoded == DELETED_MARKER:
            deleted = True
            continue
        if label_or_none(key) is None and key != DELETED_KEY:
            raise ValueError("crdt field name must be a bounded label")
        try:
            value = _strict_field_json(encoded)
        except (ValueError, RecursionError):
            raise ValueError("crdt field value must be strict JSON") from None
        if not json_shape_ok(value):
            raise ValueError("crdt field value must be JSON-shaped")
        payload[key] = value
    scrubbed = scrub_credentials(payload)
    if type(scrubbed) is not dict:
        scrubbed = {}
    return scrubbed, deleted, scrubbed != payload
