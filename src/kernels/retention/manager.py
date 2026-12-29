"""HD-06 — retention manager (orchestrator + immutable-history enforcement).

The manager ties together the policy, legal-hold registry, archival target, and
observability. It is the **single enforcement point** for the hard invariant:

    original immutable history is NEVER deleted, overwritten, or destroyed.

It does this two ways:
  1. :meth:`register_original` refuses to overwrite an existing original.
  2. :meth:`_apply_decision` refuses to delete any ``IMMUTABLE_ORIGINAL`` even
     if a configured policy (e.g. DELETE_AFTER_DAYS) asks for it -- only
     derivative copies may be purged, and only when not under a legal hold.

All destructive actions are gated; observability is fail-soft.

ERASURE LIMITATION (governance-legal; HD-06 / U36 / U52 / U37): the same hard
invariant that makes this an evidence-preservation guarantee also means a
data-subject erasure request (GDPR Art. 17 / CCPA §1798.105 / PIPL Art. 47)
CANNOT be honored by deletion for any ``IMMUTABLE_ORIGINAL`` that is personal
data. "Delete after N years" is therefore impossible on the audit/evidence
chain without breaking integrity (U52) -- only (a) keep-forever, (b) retire
whole shard files, or (c) crypto-shredding (per-subject key destruction) are
structurally possible, and crypto-shredding still proves *that* an event
happened to *whom* at *what time*; only the payload becomes unreadable, which
does NOT satisfy an erasure obligation. The final erasure / retention policy is
a HUMAN DECISION (HD-06). There is currently NO data-subject-rights mechanism
(U36). This module must not be read as "we delete your data on request"; it is
the opposite for originals, and the owner must decide the lawful reconciliation.
"""

from __future__ import annotations

import time
from typing import Dict, Optional

from .archival import ArchivalTarget, LocalFsArchiveTarget
from .config import RetentionConfig, load_retention_config
from .legal_hold import LegalHold, LegalHoldRegistry
from .lifecycle import LifecycleMetadata, LifecycleState, RecordClass
from .observability import RetentionEventSink, RetentionMetrics, default_event_sink
from .policy import (
    ConfigurableRetentionPolicy,
    RetentionDecision,
    RetentionPolicy,
)
from src.common.retention_value import (
    MAX_RECORDS,
    epoch_or_none,
    hold_ids_or_none,
    payload_bytes_or_none,
    record_id_or_none,
    text_or_none,
)


class RetentionManager:
    """Policy-neutral retention orchestrator with a hard no-destroy-original guard."""

    def __init__(
        self,
        config: Optional[RetentionConfig] = None,
        cold_root: Optional[str] = None,
        policy: Optional[RetentionPolicy] = None,
        event_sink: Optional[RetentionEventSink] = None,
        holds: Optional[LegalHoldRegistry] = None,
    ) -> None:
        if config is not None and not isinstance(config, RetentionConfig):
            raise ValueError("retention config shape invalid")
        if policy is not None and not callable(
                getattr(policy, "decide", None)):
            raise ValueError("retention policy shape invalid")
        # Exact type (legalhold-check-b): an evil registry
        # subclass overrode is_held to lift every hold.
        if holds is not None and type(holds) is not LegalHoldRegistry:
            raise ValueError("retention holds shape invalid")
        if event_sink is not None and not callable(event_sink):
            raise ValueError("retention event sink shape invalid")
        if cold_root is not None and not text_or_none(cold_root, 4096):
            raise ValueError("retention cold root shape invalid")
        self.config = config or load_retention_config()
        self.policy = policy or ConfigurableRetentionPolicy()
        self.holds = holds or LegalHoldRegistry()
        self.metrics = RetentionMetrics()
        self._sink = event_sink or default_event_sink
        cold = cold_root or self.config.cold_storage_root
        self._archiver: ArchivalTarget = LocalFsArchiveTarget(cold)
        self._records: Dict[str, LifecycleMetadata] = {}

    # ------------------------------------------------------------------ registry
    def _register(self, record_id, record_class, origin_hash,
                  payload, created_at):
        one = record_id_or_none(record_id)
        if type(self._records) is not dict \
                or one is None or payload_bytes_or_none(payload) is None:
            raise ValueError("retention record shape invalid")
        if origin_hash is not None and text_or_none(origin_hash) is None:
            raise ValueError("retention origin shape invalid")
        if created_at is not None and epoch_or_none(created_at) is None:
            raise ValueError("retention created_at shape invalid")
        if len(self._records) >= MAX_RECORDS:
            raise ValueError("retention registry full")
        existing = self._records.get(one)
        if existing is not None:
            # Identity is immutable (retention-check): a derivative
            # registration previously overwrote an original and
            # reclassified it as purgeable; any re-registration of
            # an existing id is refused, whatever the class.
            self._emit(
                "immutable_write_rejected",
                {"record_id": one, "reason": "record already exists"},
            )
            raise ValueError(
                f"refusing to overwrite retention record {one!r}")
        meta = LifecycleMetadata(
            record_id=one,
            record_class=record_class,
            created_at=(epoch_or_none(created_at)
                        if created_at is not None else time.time()),
            origin_hash=origin_hash,
        )
        self._records[one] = meta
        return meta.copy()

    def register_original(
        self, record_id: str, payload: bytes,
        origin_hash: Optional[str] = None,
        created_at: Optional[float] = None,
    ) -> LifecycleMetadata:
        """Register an immutable original. Never overwrites an existing record."""
        return self._register(
            record_id, RecordClass.IMMUTABLE_ORIGINAL, origin_hash,
            payload, created_at)

    def register_derivative(
        self, record_id: str, source_original_id: str, payload: bytes,
        created_at: Optional[float] = None,
    ) -> LifecycleMetadata:
        """Register a derivative copy (may be purged under explicit policy)."""
        if record_id_or_none(source_original_id) is None:
            raise ValueError("retention source shape invalid")
        return self._register(
            record_id, RecordClass.DERIVATIVE, source_original_id,
            payload, created_at)

    def get(self, record_id: str) -> Optional[LifecycleMetadata]:
        one = record_id_or_none(record_id)
        meta = self._records.get(one) if one and type(
            self._records) is dict else None
        if type(meta) is not LifecycleMetadata:
            return None  # corrupt row: never crash, never echo
        # Copy: the stored metadata is the enforcement truth; a
        # caller mutating the returned object must not reclassify
        # an original or clear its hold ids.
        return meta.copy() if meta is not None else None

    # ----------------------------------------------------------------- evaluation
    def evaluate(self, record_id: str, now: Optional[float] = None) -> RetentionDecision:
        """Evaluate + apply the policy for one record (honouring holds)."""
        one = record_id_or_none(record_id)
        meta = self._records.get(one) if one and type(
            self._records) is dict else None
        if meta is None:
            raise KeyError(record_id)
        record_id = one
        self.metrics.evaluations += 1
        if type(meta) is not LifecycleMetadata:
            # Corrupt stored row (legalhold-check-c): a garbage
            # row crashed evaluation / could feed a purge.
            self.metrics.keeps += 1
            return RetentionDecision(
                "keep",
                "invalid_input: stored record shape invalid, "
                "failing closed as keep",
                LifecycleState.ACTIVE,
            )
        if now is not None and epoch_or_none(now) is None:
            decision = RetentionDecision(
                "keep",
                "invalid_input: evaluation clock shape invalid, "
                "failing closed as keep",
                meta.state if isinstance(meta.state, LifecycleState)
                else LifecycleState.ACTIVE,
            )
            self.metrics.keeps += 1
            return decision
        now = now if now is not None else time.time()

        if self.holds.is_held(record_id, now) or _meta_held(meta):
            decision = RetentionDecision(
                "blocked_by_hold", "active legal hold suspends action",
                LifecycleState.HELD,
            )
            self.metrics.blocked_by_hold += 1
            self._apply_decision(record_id, meta, decision, now)
            self._emit(
                "retention_evaluate",
                {"record_id": record_id, "outcome": "blocked_by_hold"},
            )
            return decision

        decision = self.policy.decide(meta, self.config, now)
        self._apply_decision(record_id, meta, decision, now)
        self._emit(
            "retention_evaluate",
            {
                "record_id": record_id,
                "outcome": decision.action,
                "mode": self.config.mode.value,
            },
        )
        return decision

    def _apply_decision(
        self, record_id: str, meta: LifecycleMetadata,
        decision: RetentionDecision, now: Optional[float] = None
    ) -> None:
        action = decision.action
        if action in ("archive", "delete_derivative") and (
                self.holds.is_held(record_id, now)
                or _meta_held(meta)):
            # Enforcement-point recheck (legalhold-e): the
            # evaluate gate ran before the policy, so a hold
            # placed (or metadata ids restored) during decide
            # previously still archived/purged the record.
            self.metrics.blocked_by_hold += 1
            decision.action = "blocked_by_hold"
            decision.rationale = "active legal hold suspends action"
            decision.next_state = LifecycleState.HELD
            decision.deletable_target = False
            meta.state = LifecycleState.HELD
            return
        if action == "archive":
            # Copy-only: store a cold copy; the original record stays retained.
            payload = self._records[record_id]
            try:
                _ = self._archiver.archive(
                    record_id, _meta_bytes(payload), payload)
            except Exception:
                # No fake archive: a failed cold write keeps the
                # record ACTIVE and rewrites the decision.
                self.metrics.errors += 1
                decision.action = "keep"
                decision.rationale = (
                    "archive_failed: cold copy not written, kept")
                decision.next_state = meta.state
                decision.deletable_target = False
                return
            if meta.state == LifecycleState.ACTIVE:
                meta.state = LifecycleState.ARCHIVED
                meta.archived_at = time.time()
            self.metrics.archives += 1
        elif action == "delete_derivative":
            # HARD GUARD: originals are never deletable, even if a policy asks for
            # it. Block, count, emit, and rewrite the decision so callers observe
            # the protected outcome (never a deletion of the original).
            # Only an exact DERIVATIVE may purge (legalhold-c):
            # a tampered class ("DERIVATIVE" string / None /
            # garbage on an original) previously fell past the
            # original-only guard and purged.
            if not (type(meta.record_class) is RecordClass
                    and meta.record_class is RecordClass.DERIVATIVE):
                self.metrics.immutable_protected += 1
                self._emit(
                    "immutable_protected",
                    {
                        "record_id": record_id,
                        "reason": "policy asked to delete an original; blocked by hard guard",
                    },
                )
                decision.action = "keep"
                decision.rationale = "IMMUTABLE_ORIGINAL: deletion blocked by hard guard"
                decision.next_state = LifecycleState.ACTIVE
                decision.deletable_target = False
                return
            if _meta_held(meta):
                # Hold guard at the enforcement point: metadata
                # hold ids (or garbage ids, fail closed) block
                # purge whatever a policy asks.
                self.metrics.blocked_by_hold += 1
                decision.action = "blocked_by_hold"
                decision.rationale = (
                    "active legal hold suspends action")
                decision.next_state = LifecycleState.HELD
                decision.deletable_target = False
                meta.state = LifecycleState.HELD
                return
            # Derivative purge: remove only the cold copy.
            try:
                self._archiver.backend().delete(record_id)
            except Exception:
                self.metrics.errors += 1
                decision.action = "keep"
                decision.rationale = (
                    "purge_failed: cold copy not removed, kept")
                decision.next_state = meta.state
                decision.deletable_target = False
                return
            meta.state = LifecycleState.PURGED
            self.metrics.deletes_derivative += 1
        elif action == "blocked_by_hold":
            meta.state = LifecycleState.HELD
        else:  # "keep" / unknown -> no state change, count as keep
            self.metrics.keeps += 1

    # ------------------------------------------------------------------ legal hold
    def place_legal_hold(
        self, reason: str, placed_by: str, scope: str = "global", ttl_days: Optional[float] = None
    ) -> LegalHold:
        return self.holds.place(reason, placed_by, scope=scope, ttl_days=ttl_days)

    def release_legal_hold(self, hold_id: str) -> bool:
        return self.holds.release(hold_id)

    # ------------------------------------------------------------------ reporting
    def summary(self) -> Dict[str, object]:
        by_state: Dict[str, int] = {}
        by_class: Dict[str, int] = {}
        records = self._records if type(self._records) is dict else {}
        for meta in records.values():
            # Tampered row (legalhold-e): count unknown, never
            # crash the summary on a garbage stored row.
            state = meta.state.value if type(meta) is \
                LifecycleMetadata and isinstance(
                    meta.state, LifecycleState) else "unknown"
            klass = meta.record_class.value if type(meta) is \
                LifecycleMetadata and isinstance(
                    meta.record_class, RecordClass) else "unknown"
            by_state[state] = by_state.get(state, 0) + 1
            by_class[klass] = by_class.get(klass, 0) + 1
        mode = getattr(self.config, "mode", None)
        return {
            "mode": mode.value if hasattr(mode, "value") else "unknown",
            "protect_immutable_originals": getattr(
                self.config, "protect_immutable_originals", None) is True,
            "record_count": len(records),
            "by_state": by_state,
            "by_class": by_class,
            "metrics": self.metrics.snapshot(),
            "active_holds": len(self.holds.active_holds()),
        }

    # -------------------------------------------------------------------- helpers
    def _emit(self, event: str, details: Dict[str, object]) -> None:
        try:
            self._sink(event, details)
        except Exception:
            self.metrics.errors += 1


def _meta_held(meta) -> bool:
    """Metadata-side hold: HELD state or judged hold ids.

    Garbage hold ids fail closed; a shadow HELD spelling is a
    hold.  The registry check alone missed metadata-only holds
    when a policy verdict asked to delete.
    """
    # HELD state alone is not the hold source of truth: after a
    # registry release the state stays HELD and re-evaluation
    # must be able to purge (existing manager contract).
    ids = getattr(meta, "legal_hold_ids", None)
    judged = hold_ids_or_none(ids) if ids is not None else None
    return judged is None or bool(judged)


def _meta_bytes(meta: LifecycleMetadata) -> bytes:
    """Best-effort byte payload for an original's cold copy.

    The manager stores metadata, not payloads, so the cold copy is the metadata
    envelope itself (which is what must be preserved for audit continuity). A real
    deployment would pass the original bytes at registration time; this keeps the
    copy faithful to the record without requiring payload storage here.
    """
    import json

    from .migration import serialize_lifecycle

    return json.dumps(serialize_lifecycle(meta), sort_keys=True).encode("utf-8")
