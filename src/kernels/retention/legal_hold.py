"""HD-06 — legal-hold interface.

A legal hold suspends any destructive retention action for the records it covers.
Holds are either *global* (cover everything) or *scoped* (cover one record id).
A hold may carry an optional expiry; until it expires (or is released) the
manager treats the covered records as non-deletable.

VOLATILE — A HOLD DOES NOT SURVIVE A PROCESS RESTART
----------------------------------------------------
:class:`LegalHoldRegistry` holds its state in ``self._holds``, an in-process
dict. Nothing is persisted. The contract above ("until it expires or is
released") is therefore only true **for the lifetime of one process**: a
restart, redeploy, crash, or worker reschedule constructs an empty registry and
silently lifts every hold, with no error and no log line. Verified by probe
(2026-10-05): place a hold -> ``is_held(record)`` is True; construct a fresh
registry, as a restart does -> the hold is gone.

This is NOT yet an active exposure, and the difference matters: this subsystem
is unreachable from any HTTP route and no production code calls
``place_legal_hold`` (the only reference outside this package is the
``src/observability/production.py:118`` liveness probe), so no hold can be
placed and then lost today. It is a **latent** defect that becomes a real
evidence-preservation failure the moment retention is wired to an operator
surface.

Why it matters when that happens: a legal hold exists precisely to survive
ordinary operational events. Its whole purpose is to hold evidence through
litigation, incident response, and the deploys that happen *during* those. A
hold that a `docker restart` silently removes has preserved nothing — it has
merely postponed destruction to the next deploy, and it will do so without a
trace, so an operator has no way to learn that protection was lifted.

Scope note (HD-06 is an open HUMAN DECISION — see
``docs/autonomous/UNKNOWN-TO-OWNER.md`` U52 and the R7 retention decision):
the *final* retention policy is the owner's to set and is deliberately NOT
decided here. What this module must not do is let a reader believe a
durable-sounding guarantee that the implementation does not provide. Making the
registry durable is a code change for the retention owner, not a policy
decision — this docstring records the obligation so it cannot be lost.
"""

from __future__ import annotations

import re
import time
import uuid
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional

from src.common.retention_value import (
    MAX_HOLDS,
    epoch_or_none,
    hold_scope_or_none,
    nonempty_text_or_none,
    record_id_or_none,
    ttl_days_or_none,
)


@dataclass
class LegalHold:
    """A single legal hold placed on one or all records."""

    hold_id: str
    reason: str
    placed_by: str
    scope: str = "global"  # "global" or a specific record id
    placed_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None  # None => indefinite

    def __post_init__(self) -> None:
        # Shape judgement (retention-check): a list scope never
        # matched any record, so the hold silently protected
        # nothing; garbage reason/placed_by rode into snapshots.
        hold_id = record_id_or_none(self.hold_id)
        # Empty reason/placed_by: an unattributable hold is not a
        # hold anyone can audit or release with confidence.
        reason = nonempty_text_or_none(self.reason)
        placed_by = nonempty_text_or_none(self.placed_by)
        scope = hold_scope_or_none(self.scope)
        placed_at = epoch_or_none(self.placed_at)
        expires_at = None if self.expires_at is None else epoch_or_none(
            self.expires_at)
        if hold_id is None or reason is None or placed_by is None \
                or scope is None or placed_at is None \
                or (self.expires_at is not None and expires_at is None) \
                or (expires_at is not None and placed_at is not None
                    and expires_at <= placed_at):
            # expires_at <= placed_at: already inactive at
            # placement -- protection that silently never existed.
            raise ValueError("legal hold shape invalid")
        self.hold_id, self.reason = hold_id, reason
        self.placed_by, self.scope = placed_by, scope
        self.placed_at, self.expires_at = placed_at, expires_at

    def is_active(self, now: Optional[float] = None) -> bool:
        if self.expires_at is None:
            return True
        moment = epoch_or_none(now) if now is not None else time.time()
        if moment is None:
            return True  # garbage clock: hold stays (fail-closed)
        return moment < self.expires_at


class LegalHoldRegistry:
    """In-memory registry of active legal holds — VOLATILE, not durable.

    State lives in ``self._holds`` only. A restart/redeploy/crash/worker
    reschedule empties it and every hold is silently lifted (see the module
    docstring for the probe that demonstrates this). Callers must not treat a
    hold as durable evidence preservation until that changes.
    """

    def __init__(self) -> None:
        self._holds: Dict[str, LegalHold] = {}

    # -- judged rows (legalhold-check-b) ---------------------------
    # Stored rows are re-judged on every read: a garbage/evil-
    # subclass row crashed is_held, a mutated past expiry or
    # secret reason silently lifted/echoed the hold, and a
    # duplicate row double-counted.  An unjudgeable row is a hold
    # whose shape is corrupt -- fail closed as a global hold
    # (synthetic marker, no stored text echoed) until an operator
    # releases the marker, which drops only the corrupt rows.
    _CORRUPT_ID = "hold-corrupt-registry"

    def _judged_rows(self):
        if type(self._holds) is not dict:
            return [], True
        out, seen, corrupt = [], set(), len(self._holds) > MAX_HOLDS
        for key, hold in list(self._holds.items())[:MAX_HOLDS]:
            if type(hold) is not LegalHold:
                corrupt = True
                continue
            try:
                judged = LegalHold(
                    hold_id=hold.hold_id, reason=hold.reason,
                    placed_by=hold.placed_by, scope=hold.scope,
                    placed_at=hold.placed_at,
                    expires_at=hold.expires_at)
            except Exception:
                corrupt = True
                continue
            if record_id_or_none(key) != judged.hold_id \
                    or judged.hold_id in seen:
                corrupt = True
                continue
            seen.add(judged.hold_id)
            out.append(judged)
        return out, corrupt

    @classmethod
    def _corrupt_hold(cls) -> LegalHold:
        return LegalHold(
            hold_id=cls._CORRUPT_ID,
            reason="corrupt legal hold registry row",
            placed_by="system", scope="global")

    def place(
        self,
        reason: str,
        placed_by: str,
        scope: str = "global",
        ttl_days: Optional[float] = None,
    ) -> LegalHold:
        if type(self._holds) is not dict \
                or len(self._holds) >= MAX_HOLDS:
            raise ValueError("legal hold registry full")
        expires_at = None
        if ttl_days is not None:
            ttl = ttl_days_or_none(ttl_days)
            if ttl is None:
                raise ValueError("legal hold ttl_days shape invalid")
            expires_at = time.time() + ttl * 86400.0
        # Generated-id retry (legalhold-e): a hold-<hex> with a
        # long digit run reads as a phone/secret identity and
        # the registry's own judgement refused it, so place()
        # failed at random.  Regenerate until judged clean.
        hold_id = None
        for _ in range(100):
            candidate = f"hold-{uuid.uuid4().hex[:12]}"
            # A long digit run reads phone/secret-shaped to
            # identity judgement even though record_id keeps
            # it; regenerate instead of placing such an id.
            if record_id_or_none(candidate) == candidate \
                    and not re.search(r"\d{7,}", candidate) \
                    and candidate not in self._holds:
                hold_id = candidate
                break
        if hold_id is None:
            raise ValueError("legal hold id generation failed")
        hold = LegalHold(
            hold_id=hold_id,
            reason=reason, placed_by=placed_by,
            scope=scope, expires_at=expires_at,
        )
        self._holds[hold.hold_id] = hold
        return replace(hold)

    def release(self, hold_id: str) -> bool:
        one = record_id_or_none(hold_id)
        if one is None or type(self._holds) is not dict:
            return False
        if one == self._CORRUPT_ID:
            # Never delete valid holds to clear the marker (e):
            # an evil-subclass registry or an over-cap registry
            # reads corrupt, but its rows may be real holds --
            # marker release refuses, the global marker stays.
            if type(self._holds) is not dict \
                    or len(self._holds) > MAX_HOLDS:
                return False
            judged, corrupt = self._judged_rows()
            if not corrupt:
                return False
            keep = {h.hold_id for h in judged}
            for key in list(self._holds):
                if record_id_or_none(key) not in keep:
                    del self._holds[key]
            return True
        return self._holds.pop(one, None) is not None

    def active_holds(self, now: Optional[float] = None) -> List[LegalHold]:
        # Copies: mutating a returned hold must not lift the
        # registry's own hold (expiry/scope aliasing).  Judged
        # rows only; a corrupt row reads as the global marker.
        rows, corrupt = self._judged_rows()
        out = [h for h in rows if h.is_active(now)]
        if corrupt:
            out.append(self._corrupt_hold())
        return out

    def holds_for(self, record_id: str, now: Optional[float] = None) -> List[LegalHold]:
        one = record_id_or_none(record_id)
        if one is None:
            # Garbage/shadow record identity (legalhold-e): a
            # global hold covers it whatever its spelling, and
            # a shadow spelling could be any scoped record --
            # fail closed with every active hold, never read
            # not-held.  No active holds still reads empty.
            return self.active_holds(now)
        return [
            h for h in self.active_holds(now)
            if h.scope == "global" or h.scope == one
        ]

    def is_held(self, record_id: str, now: Optional[float] = None) -> bool:
        return bool(self.holds_for(record_id, now))

    def snapshot(self) -> List[dict]:
        rows, corrupt = self._judged_rows()
        out = [dict(h.__dict__) for h in rows]
        if corrupt:
            out.append(dict(self._corrupt_hold().__dict__))
        return out
