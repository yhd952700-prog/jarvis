"""HD-06 — migration compatibility for lifecycle metadata.

Lifecycle metadata is serialized inside a versioned envelope so future schema
changes can be applied forward-compatibly. The current writer stamps
``schema_version``; readers tolerate unknown future fields and fill missing
current fields with safe defaults. This keeps the retention subsystem safe to
evolve without a disruptive migration of historical metadata.
"""

from __future__ import annotations

from typing import Any, Dict

from src.common.policy_value import strict_int
from src.common.retention_value import (
    epoch_or_none,
    extra_copy_or_none,
    hold_ids_or_none,
    record_id_or_none,
    reserved_word_is,
    text_or_none,
)

from .lifecycle import LifecycleMetadata, LifecycleState, RecordClass

CURRENT_RETENTION_METADATA_VERSION = 1


def serialize_lifecycle(meta: LifecycleMetadata) -> Dict[str, Any]:
    """Serialize metadata into a versioned, forward-compatible envelope."""
    # Exact type + re-judged fields (legalhold-check-b): an evil
    # subclass to_dict fabricated an envelope with the hold ids
    # dropped and the state flipped to EXPIRED.
    if type(meta) is not LifecycleMetadata:
        raise ValueError("lifecycle metadata shape invalid")
    envelope = LifecycleMetadata.to_dict(meta)
    envelope["_retention_meta_version"] = CURRENT_RETENTION_METADATA_VERSION
    return envelope


def _coerce_record_class(value: Any) -> RecordClass:
    try:
        return RecordClass(value)
    except (ValueError, TypeError):
        pass
    # Encoded class reads its true word (legalhold-check-c);
    # garbage still reads the safest class.
    if reserved_word_is(value, "derivative"):
        return RecordClass.DERIVATIVE
    return RecordClass.IMMUTABLE_ORIGINAL  # safest default for unknown class


def _coerce_state(value: Any) -> LifecycleState:
    try:
        return LifecycleState(value)
    except (ValueError, TypeError):
        pass
    # A shadow spelling of HELD is still a hold (legalhold-
    # check-b/c): "held"/padded/fullwidth and encoded/wrapped/
    # leet spellings (``h=65ld`` / ``[held]`` / ``h31d``) read
    # ACTIVE and the hold vanished.  Other shadow states stay
    # ACTIVE (safe).
    if reserved_word_is(value, "held"):
        return LifecycleState.HELD
    return LifecycleState.ACTIVE


def deserialize_lifecycle(data: Dict[str, Any]) -> LifecycleMetadata:
    """Reconstruct metadata from an envelope, tolerating future/unknown fields.

    Unknown future keys are preserved under ``extra``; missing current keys fall
    back to safe defaults. Never raises on a slightly-newer envelope.
    Garbage shapes (retention-check) raise ValueError instead of
    crashing later or reading a bare-string hold list as its
    characters: corrupt metadata must not feed a deletion decision.
    """
    # Exact dict (legalhold-e): an evil subclass get() lied
    # about legal_hold_ids/state and the hold dropped.
    if type(data) is not dict:
        raise ValueError("lifecycle envelope must be a dict")
    # Garbage-key flood (legalhold-check-c): 20k unknown keys
    # were absorbed one by one (~8s) before the extra cap
    # refused.  Known keys + the extra dict cap (256) bound a
    # real envelope; refuse before scanning.
    if len(data) > 266:
        raise ValueError("lifecycle envelope shape invalid")
    record_id = record_id_or_none(data.get("record_id"))
    created_at = epoch_or_none(data.get("created_at", 0.0))
    archived_raw = data.get("archived_at")
    archived_at = None if archived_raw is None else epoch_or_none(archived_raw)
    hold_ids = hold_ids_or_none(data.get("legal_hold_ids", []))
    origin_raw = data.get("origin_hash")
    origin_hash = None if origin_raw is None else text_or_none(origin_raw)
    version = strict_int(data.get(
        "_retention_meta_version",
        data.get("schema_version", CURRENT_RETENTION_METADATA_VERSION)))
    extra = extra_copy_or_none(data.get("extra", {}))
    if record_id is None or created_at is None or hold_ids is None \
            or extra is None or version is None \
            or not 1 <= version <= 9999 \
            or (archived_raw is not None and archived_at is None) \
            or (origin_raw is not None and origin_hash is None):
        raise ValueError("lifecycle envelope shape invalid")
    # Absorb any unexpected top-level keys into extra so nothing is silently lost.
    known = {
        "record_id", "record_class", "state", "created_at", "archived_at",
        "legal_hold_ids", "origin_hash", "schema_version", "extra",
        "_retention_meta_version",
    }
    # Shadow known keys (legalhold-check-b/c): padded/fullwidth/
    # case/hyphen and QP/variant/wrapped/camel spellings
    # (``legal_hold=5fids`` / ``[legal_hold_ids]`` /
    # ``legal•hold•ids``) were absorbed into extra while the
    # canonical key defaulted empty -- the hold silently
    # dropped and the record read deletable.  Judgement
    # delegates to the catalog shadow-known-key authority.
    from src.common.catalog_value import shadow_known_key
    for key in data:
        if shadow_known_key(key, known):
            raise ValueError("lifecycle envelope shape invalid")
    for key, val in data.items():
        if key not in known and key not in extra:
            absorbed = extra_copy_or_none({key: val})
            if absorbed is None:
                raise ValueError("lifecycle envelope extra shape invalid")
            extra.update(absorbed)

    return LifecycleMetadata(
        record_id=record_id,
        record_class=_coerce_record_class(data.get("record_class")),
        state=_coerce_state(data.get("state", "ACTIVE")),
        created_at=created_at,
        archived_at=archived_at,
        legal_hold_ids=hold_ids,
        origin_hash=origin_hash,
        # The canonical envelope version key is ``_retention_meta_version``; fall
        # back to a legacy ``schema_version`` key, then the current default, so a
        # far-future envelope stamps its own version through (never downgraded).
        schema_version=version,
        extra=extra,
    )


def migrate(data: Dict[str, Any]) -> Dict[str, Any]:
    """Apply forward migrations in place. Placeholder for future version bumps.

    Each step migrates from version N to N+1. Today there is only the initial
    version, so this is a pass-through that stamps the current version.
    """
    if type(data) is not dict:
        raise ValueError("lifecycle envelope must be a dict")
    # Shadow version key (legalhold-e): a wrapped spelling
    # stamped a second schema identity beside the canonical.
    from src.common.catalog_value import shadow_known_key
    for key in data:
        if shadow_known_key(key, {"_retention_meta_version"}):
            raise ValueError("lifecycle envelope shape invalid")
    version = strict_int(data.get(
        "_retention_meta_version", CURRENT_RETENTION_METADATA_VERSION))
    if version is None or not 1 <= version <= 9999:
        raise ValueError("lifecycle envelope version shape invalid")
    # Future: while version < TARGET: data = _migrate_vN_to_vN1(data); version += 1
    # Never downgrade a newer envelope (retention-check): stamping
    # current over 99 silently rewrote its schema identity.
    data["_retention_meta_version"] = max(
        version, CURRENT_RETENTION_METADATA_VERSION)
    return data
