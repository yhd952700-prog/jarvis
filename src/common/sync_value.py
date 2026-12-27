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

from typing import Any, Dict, Optional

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
    if crdt is not None and not (
            isinstance(crdt, str) and len(crdt) <= MAX_CRDT_B64):
        return False
    sha = entity.get("sha256")
    return isinstance(sha, str) and len(sha) == 64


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
