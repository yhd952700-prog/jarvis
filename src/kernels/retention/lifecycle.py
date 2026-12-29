"""HD-06 — lifecycle metadata for retention records.

Every retained artifact is described by :class:`LifecycleMetadata`, which records
its :class:`RecordClass` (original vs derivative) and :class:`LifecycleState`.
The ``record_class`` is the linchpin of the immutable-history guarantee: only
:attr:`RecordClass.DERIVATIVE` records may ever be deleted, and only when they
are not under an active legal hold.
"""

from __future__ import annotations

import copy
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Optional

from src.common.policy_value import strict_int
from src.common.retention_value import (
    epoch_or_none,
    extra_copy_or_none,
    hold_ids_or_none,
    record_id_or_none,
    reserved_word_is,
    text_or_none,
)


class RecordClass(str, Enum):
    """What kind of record this is -- the basis of the no-delete invariant.

    ERASURE LIMITATION (governance-legal; see HD-06 / U36 / U52 / U37): because
    an ``IMMUTABLE_ORIGINAL`` can never be deleted, overwritten, or destroyed by
    any retention policy, a data-subject erasure request -- GDPR Art. 17, CCPA
    §1798.105, PIPL Art. 47 -- CANNOT be honored by deletion for any original
    that is personal data. The final erasure / retention policy is a HUMAN
    DECISION (HD-06); where erasure is legally required it must be handled
    OUTSIDE this invariant (per-subject crypto-shredding of derivative copies,
    or a documented Art. 17(3) exemption for the non-erasable residue). There is
    currently NO data-subject-rights mechanism in the product (U36), so this
    invariant is an evidence-preservation guarantee AND an erasure limitation --
    both must be disclosed, not only the former.
    """

    #: The canonical, authoritative copy (e.g. the audit/evidence chain). Never
    #: deletable, overwritable, or destroyable by any retention policy.
    IMMUTABLE_ORIGINAL = "IMMUTABLE_ORIGINAL"
    #: A copy or derived artifact (e.g. an archive, an export). May be purged
    #: under an explicit, configured policy once its horizon passes and no hold
    #: applies. Never the source of truth.
    DERIVATIVE = "DERIVATIVE"


class LifecycleState(str, Enum):
    """Where a record is in its retention lifecycle."""

    ACTIVE = "ACTIVE"      #: live, retained
    ARCHIVED = "ARCHIVED"  #: copied to cold storage; original still retained
    HELD = "HELD"          #: under an active legal hold (deletion suspended)
    EXPIRED = "EXPIRED"    #: past its retention horizon (derivatives only)
    PURGED = "PURGED"      #: derivative copy removed (originals never reach this)


@dataclass
class LifecycleMetadata:
    """Per-record lifecycle metadata (versioned for migration compatibility)."""

    record_id: str
    record_class: RecordClass
    state: LifecycleState = LifecycleState.ACTIVE
    created_at: float = field(default_factory=time.time)
    archived_at: Optional[float] = None
    legal_hold_ids: list = field(default_factory=list)
    #: Integrity anchor (e.g. a hash of the original) so a copy can be verified
    #: against its source even after the source has been archived.
    origin_hash: Optional[str] = None
    #: Schema version of this metadata envelope (forward-compatible migrations).
    schema_version: int = 1
    extra: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        # Shape judgement (retention-check): string class/state
        # crashed to_dict, a bare-string hold list read as its
        # characters, and extra was aliased to the caller.
        record_id = record_id_or_none(self.record_id)
        record_class = self.record_class
        if isinstance(record_class, str) and not isinstance(
                record_class, RecordClass):
            record_class = RecordClass.__members__.get(record_class)
        state = self.state
        if isinstance(state, str) and not isinstance(state, LifecycleState):
            state = LifecycleState.__members__.get(state)
        created_at = epoch_or_none(self.created_at)
        archived_at = None if self.archived_at is None else epoch_or_none(
            self.archived_at)
        hold_ids = hold_ids_or_none(self.legal_hold_ids)
        origin_hash = None if self.origin_hash is None else text_or_none(
            self.origin_hash)
        schema_version = strict_int(self.schema_version)
        extra = extra_copy_or_none(self.extra)
        if record_id is None or record_class is None or state is None \
                or created_at is None or hold_ids is None \
                or extra is None or schema_version is None \
                or not 1 <= schema_version <= 9999 \
                or (self.archived_at is not None and archived_at is None) \
                or (self.origin_hash is not None and origin_hash is None):
            raise ValueError("lifecycle metadata shape invalid")
        self.record_id = record_id
        self.record_class = record_class
        self.state = state
        self.created_at = created_at
        self.archived_at = archived_at
        self.legal_hold_ids = hold_ids
        self.origin_hash = origin_hash
        self.schema_version = schema_version
        self.extra = extra

    def copy(self) -> "LifecycleMetadata":
        return copy.deepcopy(self)

    def is_immutable_original(self) -> bool:
        return self.record_class is RecordClass.IMMUTABLE_ORIGINAL

    def is_under_hold(self) -> bool:
        # HELD state is a hold even with no ids, and garbage ids
        # fail closed (legalhold-check-b).
        if self.state is LifecycleState.HELD:
            return True
        # Shadow HELD spellings (legalhold-check-c): fullwidth/
        # QP/wrapped tampered state read not-held here while
        # deserialize already read it HELD.
        if reserved_word_is(self.state, "held"):
            return True
        judged = hold_ids_or_none(self.legal_hold_ids) \
            if self.legal_hold_ids is not None else None
        return judged is None or bool(judged)

    def is_deletable(self) -> bool:
        """True only for derivative records that are not under an active hold.

        Originals are NEVER deletable. This is the single source of truth the
        manager consults before any destructive action.
        """
        # Exact enum types: a tampered string state "EXPIRED"
        # compared equal to the str-Enum member and read deletable.
        judged = hold_ids_or_none(self.legal_hold_ids) \
            if self.legal_hold_ids is not None else None
        return (
            type(self.record_class) is RecordClass
            and self.record_class is RecordClass.DERIVATIVE
            and judged == []
            and type(self.state) is LifecycleState
            and self.state in (LifecycleState.EXPIRED, LifecycleState.ARCHIVED)
        )

    def to_dict(self) -> Dict[str, Any]:
        # Re-judged (legalhold-check-b): tampered fields crashed
        # with AttributeError or rode into the envelope; garbage
        # raises ValueError and only judged values serialize.
        if type(self.record_class) is not RecordClass \
                or type(self.state) is not LifecycleState:
            raise ValueError("lifecycle metadata shape invalid")
        judged = LifecycleMetadata(
            record_id=self.record_id, record_class=self.record_class,
            state=self.state, created_at=self.created_at,
            archived_at=self.archived_at,
            legal_hold_ids=self.legal_hold_ids,
            origin_hash=self.origin_hash,
            schema_version=self.schema_version, extra=self.extra)
        return {
            "record_id": judged.record_id,
            "record_class": judged.record_class.value,
            "state": judged.state.value,
            "created_at": judged.created_at,
            "archived_at": judged.archived_at,
            "legal_hold_ids": list(judged.legal_hold_ids),
            "origin_hash": judged.origin_hash,
            "schema_version": judged.schema_version,
            "extra": copy.deepcopy(judged.extra),
        }
