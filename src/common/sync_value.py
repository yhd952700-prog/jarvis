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
import json as _json
import math as _math
from typing import Any, Dict, Optional

from .base64_codec import b64_decode as _b64_decode
from .validator_value import required_text_or_none

MAX_LABEL = 256
MAX_STAMP = 128
MAX_CRDT_B64 = 16 * 1024 * 1024
MAX_ENTITIES = 100_000

CONFLICT_FIELDS = (
    "kind", "id", "reason", "kept", "local_sha256", "remote_sha256",
    "winner_sha256", "turn", "role", "from_node", "at",
)


def label_or_none(value: Any, cap: int = MAX_LABEL) -> Optional[str]:
    """Bounded single-line label; containers never repr."""
    return required_text_or_none(value, cap)


def stamp_or_none(value: Any) -> Optional[str]:
    if value is None or value == "":
        return ""
    return required_text_or_none(value, MAX_STAMP)


def clean_tombstones(value: Any) -> Dict[str, Dict[str, str]]:
    if not isinstance(value, dict):
        return {}
    out: Dict[str, Dict[str, str]] = {}
    for kind, bucket in value.items():
        judged_kind = label_or_none(kind)
        if judged_kind is None or not isinstance(bucket, dict):
            continue
        clean = {}
        for entity_id, deleted_at in bucket.items():
            judged_id = label_or_none(entity_id)
            judged_at = stamp_or_none(deleted_at)
            if judged_id is not None and judged_at:
                clean[judged_id] = judged_at
        out[judged_kind] = clean
    return out


def clean_crdt_docs(value: Any) -> Dict[str, str]:
    if not isinstance(value, dict):
        return {}
    out = {}
    for key, doc in value.items():
        judged_key = label_or_none(key, 512)
        if judged_key is None:
            continue
        if isinstance(doc, str) and len(doc) <= MAX_CRDT_B64:
            out[judged_key] = doc
    return out


def clean_conflict(record: Any) -> Optional[Dict[str, Any]]:
    """Whitelisted scalar conflict fields only; secrets never log."""
    if not isinstance(record, dict):
        return None
    out: Dict[str, Any] = {}
    for field in CONFLICT_FIELDS:
        if field not in record:
            continue
        value = record[field]
        if value is None:
            out[field] = None
        elif isinstance(value, (int, float)) and not isinstance(value, bool):
            out[field] = value
        else:
            judged = label_or_none(value, 512)
            if judged is not None:
                out[field] = judged
    return out or None


def entity_shape_ok(entity: Any) -> bool:
    if not isinstance(entity, dict):
        return False
    if label_or_none(entity.get("kind")) is None:
        return False
    if label_or_none(entity.get("id")) is None:
        return False
    if not isinstance(entity.get("deleted", False), bool):
        return False
    if not isinstance(entity.get("payload") or {}, dict):
        return False
    if stamp_or_none(entity.get("updated_at")) is None:
        return False
    crdt = entity.get("crdt")
    if crdt is not None and not crdt_b64_ok(crdt):
        return False
    sha = entity.get("sha256")
    return isinstance(sha, str) and len(sha) == 64 and all(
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


def scrub_credentials(value: Any) -> Any:
    """Credential plaintext / approval ids never ride a sync bundle."""
    if isinstance(value, dict):
        out: Dict[str, Any] = {}
        for key, item in value.items():
            if not isinstance(key, str):
                continue
            lowered = key.lower()
            if lowered.endswith("_ref") or lowered == "vault_ref":
                out[key] = item
            elif any(part in lowered for part in CREDENTIAL_KEY_PARTS):
                continue
            else:
                out[key] = scrub_credentials(item)
        return out
    if isinstance(value, list):
        return [scrub_credentials(item) for item in value]
    return value


def payload_or_none(value: Any) -> Optional[Dict[str, Any]]:
    if value is None:
        return {}
    return dict(value) if isinstance(value, dict) else None


def clean_turns(value: Any) -> list:
    """Append-only turns: only true int turn, text role/content."""
    if not isinstance(value, list):
        return []
    out = []
    for turn in value[:MAX_TURNS]:
        if not isinstance(turn, dict):
            continue
        number = turn.get("turn")
        if not isinstance(number, int) or isinstance(number, bool):
            continue
        if number < 0 or number > MAX_TURN:
            continue
        role = label_or_none(turn.get("role"), 64)
        content = turn.get("content")
        if role is None or not isinstance(content, str):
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
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if _math.isfinite(value) else None


def envelope_parts(value: Any, version: int):
    """(pub, ct) of a judged transport envelope, else None.

    Non-dict envelopes crashed open with AttributeError and the
    version field was never checked, so a tampered ``v`` rode a
    valid ciphertext through.
    """
    if not isinstance(value, dict):
        return None
    judged_v = value.get("v")
    if not isinstance(judged_v, int) or isinstance(judged_v, bool) \
            or judged_v != version:
        return None
    pub = label_or_none(value.get("pub"), 4096)
    ct = value.get("ct")
    if pub is None or not isinstance(ct, str) or not ct \
            or len(ct) > MAX_CT_B64:
        return None
    return pub, ct


def peer_rows(value: Any) -> list:
    """Dict peer rows only; a bare string never iterates chars."""
    if not isinstance(value, list):
        return []
    return [row for row in value if isinstance(row, dict)]


def count_of(value: Any) -> int:
    """Stored collection count: only true list/dict count."""
    return len(value) if isinstance(value, (list, dict)) else 0


def crdt_b64_ok(value: Any) -> bool:
    if not isinstance(value, str) or not value \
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
    """JSON-shaped without repr coercion (default=str never hashes)."""
    try:
        _json.dumps(value, ensure_ascii=False, sort_keys=True)
    except (TypeError, ValueError):
        return False
    return True


def bundle_shape_ok(bundle: Any) -> bool:
    """Whitelisted bundle fields with judged scalar shapes.

    Extra fields (secrets included) and container node/created_at
    passed verification and rode into reports/logs before.
    """
    if not isinstance(bundle, dict):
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
        if not isinstance(errors, dict):
            return False
        for kind, err in errors.items():
            if label_or_none(kind) is None \
                    or label_or_none(err) is None:
                return False
    return True
