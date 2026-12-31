"""Task atomic claim + wake anti-duplicate dispatch (Paperclip port).

Provenance
----------
Upstream project : Paperclip (paperclipai/paperclip)
Upstream commit  : 76e93e69032b5e95ea6023fbfba7c8f02b5ffb77
Upstream paths   : packages/db/src/schema/agent_wakeup_requests.ts
                   (wake row, coalesced_count, per-company partial
                   unique idempotency indexes),
                   packages/db/src/schema/execution_admissions.ts
                   (one live admission per run, attempt, settlement),
                   server/src/services/heartbeat/queue.ts
                   (claimQueuedRun: issue execution claim lock,
                   predecessor_still_executing deferral, execution
                   owner bound inside the claim transaction, run
                   admission re-checked inside the claim transaction
                   with rollback on close),
                   server/src/services/heartbeat/run-admission.ts
                   (process run-admission close gate),
                   server/src/services/task-admission.ts (drain gate)
License          : MIT, Copyright (c) 2025 Paperclip AI
                   (full text in THIRD_PARTY_NOTICES.md beside this
                   package; behaviour re-implemented for Jarvis, no
                   upstream code copied verbatim or executed)

What Jarvis already had, and the gap this closes
------------------------------------------------
Task *assignment* was already atomic (task_ledger.claim_task /
claim_next_task, conditional UPDATE, Space-converged, human_hold
refused). What was missing is everything after assignment: no wake
queue, no idempotent wake, no execution claim, so two concurrent
retries / wakeups of the same task both observed the failed step
and both started execution. This module is the single authority
for that dispatch layer; it does not replace the task ledger
(task entity/status truth) or the local scheduler (timed jobs).

Mechanism
---------
* Wake requests: queued -> claimed -> completed/failed/skipped,
  plus coalesced. A repeat wake for the same (space, agent, task)
  while one is active coalesces into it (coalesced_count += 1)
  instead of queueing a second run -- unless the caller asks for a
  fresh boundary (force_fresh, the upstream comment/fresh-session
  follow-up rule). An idempotency key is unique per Space while
  active (task-retry keys stay unique after settlement too, so a
  replayed retry receipt can never dispatch twice; a genuinely new
  retry carries a new attempt in its key).
* Execution claim: claiming a wake and binding the task's single
  live execution owner happen in one BEGIN IMMEDIATE transaction.
  A partial unique index allows at most one live claim per
  (space, task) and per run. If a predecessor run is still live,
  the wake stays queued (deferred, reason
  predecessor_still_executing) -- it is not dropped and does not
  start a second execution.
* Admission: each claim is an admission attempt (attempt = prior
  claims for the task + 1); settlement records outcome and frees
  the slot. The process admission gate (shutdown drain) is
  re-checked inside the claim transaction; closing it mid-claim
  rolls the whole claim back, so no run starts during drain.
* Watchdog: live claims carry a lease + heartbeat. The scan only
  reclaims claims whose lease expired with no heartbeat (settles
  them expired and requeues their wake); a fresh, heartbeating run
  is never stolen. It never kills work itself.
* Space: every row carries space_id ('' = explicitly unbound,
  global_legacy envelope). Wake/claim/settle/heartbeat from a
  different Space observe the neutral not-found shape; idempotency
  and coalescing never cross Spaces.
* Approval: dispatch never bypasses approval. A claim presented
  with approval_state pending/human_hold is refused and the wake
  stays queued; only an approved claim binds an execution owner.

JARVIS_PAPERCLIP_DISPATCH_ENABLED defaults ON; explicit
0/false/off/no is the rollback switch (wiring becomes pass-through
and direct calls raise PaperclipDispatchDisabled).
"""

from __future__ import annotations

import os
import sqlite3
import threading
import uuid
from typing import Any, Dict, List, Optional

from src.common.sqlite_connection import connect_sqlite
from src.common.transaction_value import rollback_quietly
from src.common.dispatch_value import (
    judged_approval_state, judged_dispatch_flag)

ENABLED_ENV = "JARVIS_PAPERCLIP_DISPATCH_ENABLED"
DB_ENV = "JARVIS_TASK_DISPATCH_DB"
DB_FILENAME = "jarvis_task_dispatch.db"
DEFAULT_LEASE_SECONDS = 900.0


def _lease_seconds(value) -> float:
    """Claim lease clamped [1s, 1d]; invalid -> default.

    max(1.0, nan) used to return 1.0 (instant expiry, double-claim
    race) and inf pinned a claim forever (duration-sweep).
    """
    from src.common.duration_value import clamped_duration
    return clamped_duration(
        value if value else DEFAULT_LEASE_SECONDS,
        default=DEFAULT_LEASE_SECONDS, low=1.0, high=86400.0)


WAKE_ACTIVE = ("queued", "claimed")
APPROVAL_OK = ("", "approved", "not_required")


def dispatch_enabled() -> bool:
    from src.common.env_parse import env_flag
    return env_flag(ENABLED_ENV)


class PaperclipDispatchDisabled(RuntimeError):
    """Raised when dispatch is attempted while the flag is off."""


class DispatchError(Exception):
    """Stable dispatch error (API layer translates to HTTP)."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        from src.common.dispatch_value import (
            judged_dispatch_status_code, judged_dispatch_text)
        self.status_code = judged_dispatch_status_code(status_code)
        self.code = judged_dispatch_text(code, 128) or "dispatch_error"
        self.message = judged_dispatch_text(message) or "dispatch error"
        super().__init__(self.message)

    def detail(self) -> Dict[str, str]:
        return {"code": self.code, "message": self.message}


# Process run-admission gate (upstream run-admission.ts): closed
# during shutdown drain; re-checked inside the claim transaction.
_admission_closed = threading.Event()


def close_process_run_admission() -> None:
    _admission_closed.set()


def open_process_run_admission() -> None:
    _admission_closed.clear()


def is_process_run_admission_closed() -> bool:
    return _admission_closed.is_set()


_SCHEMA = """
CREATE TABLE IF NOT EXISTS wake_requests (
    wake_id         TEXT PRIMARY KEY,
    space_id        TEXT NOT NULL DEFAULT '',
    agent_id        TEXT NOT NULL DEFAULT '',
    task_id         TEXT NOT NULL,
    source          TEXT NOT NULL DEFAULT '',
    reason          TEXT NOT NULL DEFAULT '',
    idempotency_key TEXT,
    status          TEXT NOT NULL DEFAULT 'queued',
    coalesced_count INTEGER NOT NULL DEFAULT 0,
    run_id          TEXT,
    actor           TEXT NOT NULL DEFAULT '',
    error           TEXT,
    requested_at    REAL NOT NULL,
    claimed_at      REAL,
    finished_at     REAL,
    updated_at      REAL NOT NULL
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_wake_idempotency_active
    ON wake_requests(space_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL
      AND status IN ('queued', 'claimed', 'coalesced', 'completed');
CREATE UNIQUE INDEX IF NOT EXISTS uq_wake_task_retry_idempotency
    ON wake_requests(space_id, idempotency_key)
    WHERE idempotency_key LIKE 'task-retry:%';
CREATE INDEX IF NOT EXISTS idx_wake_active_task
    ON wake_requests(space_id, agent_id, task_id, status);
CREATE TABLE IF NOT EXISTS execution_claims (
    claim_id        TEXT PRIMARY KEY,
    space_id        TEXT NOT NULL DEFAULT '',
    task_id         TEXT NOT NULL,
    wake_id         TEXT,
    run_id          TEXT NOT NULL,
    agent_id        TEXT NOT NULL DEFAULT '',
    attempt         INTEGER NOT NULL,
    claimed_at      REAL NOT NULL,
    heartbeat_at    REAL NOT NULL,
    lease_expires_at REAL NOT NULL,
    settled_at      REAL,
    outcome         TEXT,
    error           TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS uq_claim_live_task
    ON execution_claims(space_id, task_id) WHERE settled_at IS NULL;
CREATE UNIQUE INDEX IF NOT EXISTS uq_claim_live_run
    ON execution_claims(run_id) WHERE settled_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_claim_task
    ON execution_claims(space_id, task_id, claimed_at);
"""


def _s(value: Any) -> str:
    from src.common.dispatch_value import judged_dispatch_text
    return judged_dispatch_text(value)


def _now(value: Any) -> float:
    from src.common.dispatch_value import judged_now
    return judged_now(value)


class TaskDispatchStore:
    """SQLite wake queue + execution claim authority (thread-safe).

    One connection per store instance guarded by a lock; separate
    instances/processes serialise on BEGIN IMMEDIATE + the partial
    unique indexes, which is what makes the claim atomic across
    processes, not the in-process lock.
    """

    def __init__(self, db_path: Optional[str] = None) -> None:
        self._db_path = _s(db_path) or default_dispatch_path()
        self._lock = threading.RLock()
        self._conn: Optional[sqlite3.Connection] = None
        self._ensure_schema()

    @property
    def path(self) -> str:
        return self._db_path

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            directory = os.path.dirname(os.path.abspath(self._db_path))
            if directory:
                os.makedirs(directory, exist_ok=True)
            conn = connect_sqlite(str(self._db_path), timeout=10.0, check_same_thread=False, isolation_level=None)
            conn.row_factory = sqlite3.Row
            from ...common.sqlite_no_mmap import apply_no_mmap
            apply_no_mmap(conn)  # charter: never WAL (-shm mmap)
            conn.execute("PRAGMA foreign_keys=ON")
            self._conn = conn
        return self._conn

    def _ensure_schema(self) -> None:
        with self._lock:
            self._connection().executescript(_SCHEMA)

    # ── row views ─────────────────────────────────────────────

    @staticmethod
    def _wake_view(row: sqlite3.Row) -> Dict[str, Any]:
        # Tampered stock rows: judged text/count, repr rows never echo.
        from src.common.dispatch_value import (
            judged_dispatch_count, judged_view_text)
        return {
            "wake_id": judged_view_text(row["wake_id"], 128) or "",
            "space_id": judged_view_text(row["space_id"], 128) or "",
            "agent_id": judged_view_text(row["agent_id"], 128) or "",
            "task_id": judged_view_text(row["task_id"], 128) or "",
            "source": judged_view_text(row["source"]) or "",
            "reason": judged_view_text(row["reason"]) or "",
            "idempotency_key": judged_view_text(
                row["idempotency_key"], 512),
            "status": judged_view_text(row["status"], 64) or "",
            "coalesced_count": judged_dispatch_count(
                row["coalesced_count"]),
            "run_id": judged_view_text(row["run_id"], 128),
            "actor": judged_view_text(row["actor"]) or "",
            "error": judged_view_text(row["error"]),
            "requested_at": row["requested_at"],
            "claimed_at": row["claimed_at"],
            "finished_at": row["finished_at"],
        }

    @staticmethod
    def _claim_view(row: sqlite3.Row) -> Dict[str, Any]:
        from src.common.dispatch_value import (
            judged_dispatch_count, judged_view_text)
        return {
            "claim_id": judged_view_text(row["claim_id"], 128) or "",
            "space_id": judged_view_text(row["space_id"], 128) or "",
            "task_id": judged_view_text(row["task_id"], 128) or "",
            "wake_id": judged_view_text(row["wake_id"], 128),
            "run_id": judged_view_text(row["run_id"], 128) or "",
            "agent_id": judged_view_text(row["agent_id"], 128) or "",
            "attempt": judged_dispatch_count(row["attempt"]),
            "claimed_at": row["claimed_at"],
            "heartbeat_at": row["heartbeat_at"],
            "lease_expires_at": row["lease_expires_at"],
            "settled_at": row["settled_at"],
            "outcome": judged_view_text(row["outcome"], 64),
            "error": judged_view_text(row["error"]),
            "live": row["settled_at"] is None,
        }

    # ── wake queue ────────────────────────────────────────────

    def request_wake(
        self, *, task_id: str, space_id: str = "", agent_id: str = "",
        source: str = "", reason: str = "",
        idempotency_key: Optional[str] = None, actor: str = "",
        force_fresh: bool = False, now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Enqueue a wake, coalescing duplicates (upstream rule).

        Returns the wake view plus ``coalesced``/``duplicate``
        flags: a repeat wake for an active (space, agent, task)
        merges into the existing wake; a replayed idempotency key
        returns the original wake. Neither creates a second run.
        """
        if not dispatch_enabled():
            raise PaperclipDispatchDisabled(
                f"{ENABLED_ENV} is off; wake dispatch disabled")
        task_id = _s(task_id)
        if not task_id:
            raise DispatchError(422, "task_id_required", "task_id 必填")
        space_id, agent_id = _s(space_id), _s(agent_id)
        key = _s(idempotency_key) or None
        ts = _now(now)
        with self._lock:
            conn = self._connection()
            conn.execute("BEGIN IMMEDIATE")
            try:
                if key:
                    row = conn.execute(
                        "SELECT * FROM wake_requests WHERE space_id=? "
                        "AND idempotency_key=?", (space_id, key),
                    ).fetchone()
                    if row is not None and (
                            key.startswith("task-retry:")
                            or row["status"] in WAKE_ACTIVE + ("completed",)):
                        conn.execute(
                            "UPDATE wake_requests SET "
                            "coalesced_count=coalesced_count+1, "
                            "updated_at=? WHERE wake_id=?",
                            (ts, row["wake_id"]))
                        conn.execute("COMMIT")
                        view = self._wake_view(conn.execute(
                            "SELECT * FROM wake_requests WHERE wake_id=?",
                            (row["wake_id"],)).fetchone())
                        view.update(coalesced=True, duplicate=True)
                        return view
                if not judged_dispatch_flag(force_fresh):
                    row = conn.execute(
                        "SELECT * FROM wake_requests WHERE space_id=? "
                        "AND agent_id=? AND task_id=? AND status IN "
                        "('queued','claimed') ORDER BY requested_at "
                        "LIMIT 1", (space_id, agent_id, task_id),
                    ).fetchone()
                    if row is not None:
                        conn.execute(
                            "UPDATE wake_requests SET "
                            "coalesced_count=coalesced_count+1, "
                            "updated_at=? WHERE wake_id=?",
                            (ts, row["wake_id"]))
                        conn.execute("COMMIT")
                        view = self._wake_view(conn.execute(
                            "SELECT * FROM wake_requests WHERE wake_id=?",
                            (row["wake_id"],)).fetchone())
                        view.update(coalesced=True, duplicate=False)
                        return view
                wake_id = uuid.uuid4().hex
                conn.execute(
                    "INSERT INTO wake_requests (wake_id, space_id, "
                    "agent_id, task_id, source, reason, "
                    "idempotency_key, status, actor, requested_at, "
                    "updated_at) VALUES (?,?,?,?,?,?,?,'queued',?,?,?)",
                    (wake_id, space_id, agent_id, task_id, _s(source),
                     _s(reason), key, _s(actor), ts, ts))
                conn.execute("COMMIT")
            except BaseException:
                rollback_quietly(conn)
                raise
            view = self._wake_view(conn.execute(
                "SELECT * FROM wake_requests WHERE wake_id=?",
                (wake_id,)).fetchone())
            view.update(coalesced=False, duplicate=False)
            return view

    # ── execution claim / admission ───────────────────────────

    def settled_claim_count(
        self, *, task_id: str, space_id: str = "",
    ) -> int:
        """已结算 claim 数 = 重试世代：幂等键编入它，结算后下一次
        重试是新世代新键；同世代并发同键 coalesce 不双跑。"""
        with self._lock:
            conn = self._connection()
            row = conn.execute(
                "SELECT COUNT(*) FROM execution_claims WHERE "
                "space_id=? AND task_id=? AND settled_at IS NOT NULL",
                (_s(space_id), _s(task_id))).fetchone()
            return int(row[0] or 0)

    def claim_dispatch(
        self, *, task_id: str, space_id: str = "", agent_id: str = "",
        wake_id: Optional[str] = None, run_id: Optional[str] = None,
        approval_state: str = "approved",
        lease_seconds: float = DEFAULT_LEASE_SECONDS,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Atomically claim the right to execute one task once.

        One transaction: approval gate, process-admission re-check,
        predecessor check, wake queued->claimed CAS and the live
        execution claim insert. Outcomes: claimed=True with the
        claim; or claimed=False with a stable reason
        (predecessor_still_executing / approval_pending /
        human_hold / admission_closed / wake_not_queued) and the
        wake left queued for a later dispatch pass.
        """
        if not dispatch_enabled():
            raise PaperclipDispatchDisabled(
                f"{ENABLED_ENV} is off; wake dispatch disabled")
        task_id, space_id, agent_id = _s(task_id), _s(space_id), _s(agent_id)
        if not task_id:
            raise DispatchError(422, "task_id_required", "task_id 必填")
        run_id = _s(run_id) or uuid.uuid4().hex
        ts = _now(now)
        lease = _lease_seconds(lease_seconds)
        with self._lock:
            conn = self._connection()
            conn.execute("BEGIN IMMEDIATE")
            try:
                wake = None
                if wake_id:
                    wake = conn.execute(
                        "SELECT * FROM wake_requests WHERE wake_id=? "
                        "AND space_id=? AND task_id=?",
                        (_s(wake_id), space_id, task_id)).fetchone()
                    if wake is None:
                        raise DispatchError(
                            404, "wake_not_found", "唤醒不存在")
                else:
                    wake = conn.execute(
                        "SELECT * FROM wake_requests WHERE space_id=? "
                        "AND task_id=? AND status='queued' "
                        "ORDER BY requested_at LIMIT 1",
                        (space_id, task_id)).fetchone()
                live = conn.execute(
                    "SELECT * FROM execution_claims WHERE space_id=? "
                    "AND task_id=? AND settled_at IS NULL",
                    (space_id, task_id)).fetchone()
                if live is not None and live["run_id"] == run_id:
                    conn.execute("COMMIT")
                    return {"claimed": True, "reason": "already_claimed",
                            "wake": self._wake_view(wake) if wake else None,
                            "claim": self._claim_view(live)}
                from src.common.expiry import epoch_expired as _epoch_expired

                if live is not None and _epoch_expired(
                        live["lease_expires_at"] or 0, now=ts):
                    # 过期 lease 残留 claim 同事务回收：执行者已死/
                    # 消失，旧 claim 结算 expired 后本次可重新认领，
                    # 不得永久挡重试（watchdog 是兜底，不是唯一回收）。
                    conn.execute(
                        "UPDATE execution_claims SET settled_at=?, "
                        "outcome='expired' WHERE claim_id=? AND "
                        "settled_at IS NULL", (ts, live["claim_id"]))
                    old_wake_id = live["wake_id"]
                    if old_wake_id:
                        if wake is not None and \
                                wake["wake_id"] == old_wake_id:
                            # 同一 wake 重新入队，本次接着认领它。
                            conn.execute(
                                "UPDATE wake_requests SET "
                                "status='queued', run_id=NULL, "
                                "claimed_at=NULL, updated_at=? WHERE "
                                "wake_id=? AND status='claimed'",
                                (ts, old_wake_id))
                            wake = conn.execute(
                                "SELECT * FROM wake_requests WHERE "
                                "wake_id=?", (old_wake_id,)).fetchone()
                        else:
                            # 旧 wake 作废，防日后被重复派发。
                            conn.execute(
                                "UPDATE wake_requests SET "
                                "status='skipped', updated_at=? WHERE "
                                "wake_id=? AND status='claimed'",
                                (ts, old_wake_id))
                    live = None
                approval = judged_approval_state(approval_state)
                if approval not in APPROVAL_OK:
                    conn.execute("COMMIT")
                    return {"claimed": False,
                            "reason": approval or "approval_pending",
                            "wake": self._wake_view(wake) if wake else None,
                            "claim": None}
                if is_process_run_admission_closed():
                    conn.execute("COMMIT")
                    return {"claimed": False, "reason": "admission_closed",
                            "wake": self._wake_view(wake) if wake else None,
                            "claim": None}
                if live is not None:
                    conn.execute("COMMIT")
                    return {"claimed": False,
                            "reason": "predecessor_still_executing",
                            "predecessor_run_id": live["run_id"],
                            "wake": self._wake_view(wake) if wake else None,
                            "claim": None}
                if wake is not None and wake["status"] != "queued":
                    conn.execute("COMMIT")
                    return {"claimed": False, "reason": "wake_not_queued",
                            "wake": self._wake_view(wake), "claim": None}
                attempt = int(conn.execute(
                    "SELECT COUNT(*) FROM execution_claims WHERE "
                    "space_id=? AND task_id=?",
                    (space_id, task_id)).fetchone()[0]) + 1
                claim_id = uuid.uuid4().hex
                try:
                    conn.execute(
                        "INSERT INTO execution_claims (claim_id, "
                        "space_id, task_id, wake_id, run_id, agent_id, "
                        "attempt, claimed_at, heartbeat_at, "
                        "lease_expires_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (claim_id, space_id, task_id,
                         wake["wake_id"] if wake else None, run_id,
                         agent_id or (wake["agent_id"] if wake else ""),
                         attempt, ts, ts, ts + lease))
                except sqlite3.IntegrityError:
                    # Lost the race to another process between the
                    # predecessor check and the insert: the partial
                    # unique index is the authority, defer like
                    # upstream instead of double-running.
                    rollback_quietly(conn)
                    return {"claimed": False,
                            "reason": "predecessor_still_executing",
                            "wake": None, "claim": None}
                if wake is not None:
                    cur = conn.execute(
                        "UPDATE wake_requests SET status='claimed', "
                        "run_id=?, claimed_at=?, updated_at=? WHERE "
                        "wake_id=? AND status='queued'",
                        (run_id, ts, ts, wake["wake_id"]))
                    if int(cur.rowcount or 0) != 1:
                        rollback_quietly(conn)
                        return {"claimed": False,
                                "reason": "wake_not_queued",
                                "wake": None, "claim": None}
                # Admission re-checked after the writes, still inside
                # the transaction (upstream): closing mid-claim
                # rolls everything back, no run starts during drain.
                if is_process_run_admission_closed():
                    rollback_quietly(conn)
                    return {"claimed": False, "reason": "admission_closed",
                            "wake": None, "claim": None}
                conn.execute("COMMIT")
            except BaseException:
                try:
                    rollback_quietly(conn)
                except sqlite3.Error:
                    pass
                raise
            claim = conn.execute(
                "SELECT * FROM execution_claims WHERE claim_id=?",
                (claim_id,)).fetchone()
            wake_after = conn.execute(
                "SELECT * FROM wake_requests WHERE wake_id=?",
                (wake["wake_id"],)).fetchone() if wake else None
            return {"claimed": True, "reason": "claimed",
                    "wake": self._wake_view(wake_after) if wake_after else None,
                    "claim": self._claim_view(claim)}

    def heartbeat(
        self, *, run_id: str, space_id: str = "",
        lease_seconds: float = DEFAULT_LEASE_SECONDS,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Renew a live claim's lease (only its own Space/run)."""
        ts = _now(now)
        lease = _lease_seconds(lease_seconds)
        with self._lock:
            conn = self._connection()
            cur = conn.execute(
                "UPDATE execution_claims SET heartbeat_at=?, "
                "lease_expires_at=? WHERE run_id=? AND space_id=? "
                "AND settled_at IS NULL",
                (ts, ts + lease, _s(run_id), _s(space_id)))
            if int(cur.rowcount or 0) != 1:
                raise DispatchError(404, "claim_not_found", "执行认领不存在")
            return self._claim_view(conn.execute(
                "SELECT * FROM execution_claims WHERE run_id=? "
                "AND settled_at IS NULL", (_s(run_id),)).fetchone())

    def settle(
        self, *, run_id: str, space_id: str = "", outcome: str,
        error: str = "", now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Settle a live claim and finish its wake (frees the slot)."""
        outcome = _s(outcome).lower()
        if outcome not in ("completed", "failed", "cancelled", "expired"):
            raise DispatchError(422, "outcome_invalid",
                                f"未知结算结果：{outcome}")
        ts = _now(now)
        with self._lock:
            conn = self._connection()
            conn.execute("BEGIN IMMEDIATE")
            try:
                row = conn.execute(
                    "SELECT * FROM execution_claims WHERE run_id=? "
                    "AND space_id=? AND settled_at IS NULL",
                    (_s(run_id), _s(space_id))).fetchone()
                if row is None:
                    raise DispatchError(404, "claim_not_found",
                                        "执行认领不存在")
                conn.execute(
                    "UPDATE execution_claims SET settled_at=?, "
                    "outcome=?, error=? WHERE claim_id=?",
                    (ts, outcome, _s(error) or None, row["claim_id"]))
                if row["wake_id"]:
                    wake_status = ("completed" if outcome == "completed"
                                   else "failed" if outcome == "failed"
                                   else "skipped")
                    conn.execute(
                        "UPDATE wake_requests SET status=?, error=?, "
                        "finished_at=?, updated_at=? WHERE wake_id=? "
                        "AND status='claimed'",
                        (wake_status, _s(error) or None, ts, ts,
                         row["wake_id"]))
                conn.execute("COMMIT")
            except BaseException:
                try:
                    rollback_quietly(conn)
                except sqlite3.Error:
                    pass
                raise
            return self._claim_view(conn.execute(
                "SELECT * FROM execution_claims WHERE claim_id=?",
                (row["claim_id"],)).fetchone())

    # ── watchdog / status ─────────────────────────────────────

    def watchdog_scan(
        self, *, space_id: Optional[str] = None,
        now: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Reclaim expired, silent live claims; requeue their wakes.

        A claim is stale only when its lease expired *and* no
        heartbeat arrived inside the lease window. Fresh runs are
        reported untouched; nothing is killed, the slot is freed
        and one wake is requeued so the task can dispatch again.
        """
        from src.common.dispatch_value import (
            judged_dispatch_count, judged_view_text)
        from src.common.watch_value import WATCHDOG_LEASE_MAX_EPOCH
        ts = _now(now)
        expired: List[Dict[str, Any]] = []
        with self._lock:
            conn = self._connection()
            conn.execute("BEGIN IMMEDIATE")
            try:
                # Tampered lease rows (text/blob/inf/astronomical)
                # never match a plain ``< now`` in SQLite type
                # ordering and would pin the live slot forever;
                # a real lease is heartbeat + at most one day.
                sql = ("SELECT * FROM execution_claims WHERE "
                       "settled_at IS NULL AND ("
                       "typeof(lease_expires_at) NOT IN "
                       "('integer','real') OR lease_expires_at < ? "
                       "OR lease_expires_at > ?)")
                params: List[Any] = [ts, WATCHDOG_LEASE_MAX_EPOCH]
                if space_id is not None:
                    sql += " AND space_id=?"
                    params.append(_s(space_id))
                rows = conn.execute(sql, params).fetchall()
                for row in rows:
                    conn.execute(
                        "UPDATE execution_claims SET settled_at=?, "
                        "outcome='expired', error=? WHERE claim_id=? "
                        "AND settled_at IS NULL",
                        (ts, "watchdog: lease expired without heartbeat",
                         row["claim_id"]))
                    requeued = False
                    if row["wake_id"]:
                        cur = conn.execute(
                            "UPDATE wake_requests SET status='queued', "
                            "run_id=NULL, claimed_at=NULL, updated_at=? "
                            "WHERE wake_id=? AND status='claimed'",
                            (ts, row["wake_id"]))
                        requeued = int(cur.rowcount or 0) == 1
                    expired.append({
                        "claim_id": judged_view_text(
                            row["claim_id"], 128) or "",
                        "space_id": judged_view_text(
                            row["space_id"], 128) or "",
                        "task_id": judged_view_text(
                            row["task_id"], 128) or "",
                        "run_id": judged_view_text(
                            row["run_id"], 128) or "",
                        "agent_id": judged_view_text(
                            row["agent_id"], 128) or "",
                        "attempt": judged_dispatch_count(row["attempt"]),
                        "wake_requeued": requeued})
                conn.execute("COMMIT")
            except BaseException:
                try:
                    rollback_quietly(conn)
                except sqlite3.Error:
                    pass
                raise
        return {"expired": expired, "expired_count": len(expired),
                "scanned_at": ts}

    def status(self, *, task_id: str,
               space_id: str = "") -> Dict[str, Any]:
        """Live claim + active wakes for one task in one Space."""
        with self._lock:
            conn = self._connection()
            live = conn.execute(
                "SELECT * FROM execution_claims WHERE space_id=? AND "
                "task_id=? AND settled_at IS NULL",
                (_s(space_id), _s(task_id))).fetchone()
            wakes = conn.execute(
                "SELECT * FROM wake_requests WHERE space_id=? AND "
                "task_id=? AND status IN ('queued','claimed') "
                "ORDER BY requested_at",
                (_s(space_id), _s(task_id))).fetchall()
            return {
                "task_id": _s(task_id), "space_id": _s(space_id),
                "live_claim": self._claim_view(live) if live else None,
                "active_wakes": [self._wake_view(w) for w in wakes],
            }


def default_dispatch_path() -> str:
    from ...common.data_paths import workspace_store_path
    return workspace_store_path(DB_FILENAME, env_var=DB_ENV)


_store: Optional[TaskDispatchStore] = None
_store_lock = threading.Lock()


def get_dispatch_store() -> TaskDispatchStore:
    global _store
    with _store_lock:
        if _store is None:
            _store = TaskDispatchStore()
        return _store


def _reset_dispatch_store_for_tests() -> None:
    global _store
    with _store_lock:
        _store = None
