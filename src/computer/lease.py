"""ComputerLease registry: persistence + calling surface only.

Single-authority split (Hughes dual-engine ruling, 2026-12-19): every
lease DECISION — fence, expiry, claim, renewal, heldBy, acquire/action/
transition/wake/idle verdicts, lifecycle graph, local-desktop gate —
lives only in the TypeScript core ``sidecar/src/computer-lease.ts``
(adapted from Rakazo computer-execution-lease.ts, Apache-2.0 @ 1cf4ae3;
see root NOTICE.md and compliance/DUAL-ENGINE-SBOM.json).  The former
Python decision rules in this file were deleted, not kept as a fallback:
if the TS core is unreachable every guarded operation fails closed with
``LeaseError("sidecar_unavailable")``.

Python owns registration and persistence: the SQLite lease rows and the
per-Space desktop switch table (the only computer/session registry;
desktop_control and automation sessions are execution handles that must
check against it), snapshot marshalling, and applying the TS verdict
verbatim.  Space isolation is enforced by the TS verdicts (missing
space / cross-Space rows are refused there); the switch row read here is
a stored fact passed into the verdict, not a decision made here.
"""
from __future__ import annotations

import os
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass
from enum import Enum
from typing import Callable, List, Optional

from src.dual_engine.computer import (
    ComputerContractError,
    ComputerRecoveryClient,
    MissingSpaceError,
    SidecarUnavailableError,
    default_client,
    sidecar_transport,
)


class ComputerState(str, Enum):
    STOPPED = "stopped"
    BOOTING = "booting"
    RUNNING = "running"
    SUSPENDING = "suspending"
    SUSPENDED = "suspended"
    ERROR = "error"
    QUARANTINED = "quarantined"
    REPLACED = "replaced"


class LeaseError(RuntimeError):
    """Lease/switch denial with a machine-readable ``reason``."""

    def __init__(self, reason: str, message: str = ""):
        self.reason = reason
        super().__init__(message or reason)


@dataclass(frozen=True)
class ComputerLease:
    computer_id: str
    company_id: str
    space_id: str
    bot_id: str
    backend_kind: str
    state: ComputerState
    lease_expires_at: float
    workspace_path: str = ""
    browser_profile_id: str = ""
    terminal_scope_id: str = ""
    fence: int = 0
    created_at: float = 0.0
    updated_at: float = 0.0
    last_activity_at: float = 0.0

    def to_dict(self) -> dict:
        return {
            "computer_id": self.computer_id,
            "company_id": self.company_id,
            "space_id": self.space_id,
            "bot_id": self.bot_id,
            "backend_kind": self.backend_kind,
            "state": self.state.value,
            "lease_expires_at": self.lease_expires_at,
            "workspace_path": self.workspace_path,
            "browser_profile_id": self.browser_profile_id,
            "terminal_scope_id": self.terminal_scope_id,
            "fence": self.fence,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_activity_at": self.last_activity_at,
        }

    def _snapshot(self) -> dict:
        """Row snapshot for the TS core (epoch ms on the wire)."""
        return {
            "computer_id": self.computer_id,
            "company_id": self.company_id,
            "space_id": self.space_id,
            "bot_id": self.bot_id,
            "backend_kind": self.backend_kind,
            "state": self.state.value,
            "lease_expires_at_ms": int(round(self.lease_expires_at * 1000)),
            "fence": self.fence,
            "updated_at_ms": int(round(self.updated_at * 1000)),
            "last_activity_at_ms": int(round(self.last_activity_at * 1000)),
        }


_SCHEMA = """
CREATE TABLE IF NOT EXISTS computer_leases (
    computer_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL,
    space_id TEXT NOT NULL,
    bot_id TEXT NOT NULL,
    backend_kind TEXT NOT NULL,
    state TEXT NOT NULL,
    lease_expires_at REAL NOT NULL,
    workspace_path TEXT NOT NULL DEFAULT '',
    browser_profile_id TEXT NOT NULL DEFAULT '',
    terminal_scope_id TEXT NOT NULL DEFAULT '',
    fence INTEGER NOT NULL DEFAULT 0,
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL,
    last_activity_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_computer_leases_space_bot
    ON computer_leases(space_id, bot_id, lease_expires_at);
CREATE TABLE IF NOT EXISTS computer_space_switches (
    space_id TEXT PRIMARY KEY,
    company_id TEXT NOT NULL DEFAULT '',
    desktop_enabled INTEGER NOT NULL DEFAULT 0,
    updated_at REAL NOT NULL
);
"""


def _decide(client: ComputerRecoveryClient, method: str, space_id: str,
            params: dict) -> dict:
    """Ask the TS core; translate its verdict/absence, never decide here."""
    try:
        verdict = client.lease_decide(method, space_id, params)
    except MissingSpaceError:
        raise LeaseError("space_missing",
                         "a Space is required (fail closed)") from None
    except (SidecarUnavailableError, ComputerContractError) as exc:
        raise LeaseError("sidecar_unavailable",
                         f"lease decision core unavailable: {exc}") from None
    if not verdict.get("allowed"):
        raise LeaseError(str(verdict.get("reason") or "lease_denied"),
                         str(verdict.get("message") or ""))
    return verdict


def damage_recovery(*, healthy_save_after_recovery: bool,
                    already_auto_recovered: bool, fresh: bool,
                    client: Optional[ComputerRecoveryClient] = None) -> str:
    """TS-core verdict (Rakazo damageRecovery); no Python copy remains."""
    verdict = _decide(client or default_client(), "lease_damage_recovery", "", {
        "healthy_save_after_recovery": healthy_save_after_recovery,
        "already_auto_recovered": already_auto_recovered,
        "fresh": fresh,
    })
    return str(verdict["decision"])


def is_abandoned_claim(updated_at: Optional[float], now: float,
                       client: Optional[ComputerRecoveryClient] = None) -> bool:
    """TS-core verdict (Rakazo isAbandonedLifecycleClaim, fail-closed)."""
    verdict = _decide(client or default_client(), "lease_abandoned_claim", "", {
        "updated_at_ms": None if updated_at is None
        else int(round(updated_at * 1000)),
        "now_ms": int(round(now * 1000)),
    })
    return bool(verdict["abandoned"])


class ComputerLeaseRegistry:
    """SQLite-backed single registry for leases + per-Space switch.

    ``client``/``sidecar`` inject the TS decision core: a
    ComputerRecoveryClient, or a running sidecar supervisor/client for
    IPC.  Default auto-wires the single process-wide sidecar supervisor
    (src.dual_engine.computer.default_client, lazy start).
    Unreachable core = fail closed.
    """

    def __init__(self, db_path: str, *,
                 clock: Callable[[], float] = time.time,
                 client: Optional[ComputerRecoveryClient] = None,
                 sidecar=None) -> None:
        self._db_path = db_path
        self._clock = clock
        self._client = client or (
            ComputerRecoveryClient(sidecar_transport(sidecar))
            if sidecar is not None else default_client())
        self._lock = threading.RLock()
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._conn = sqlite3.connect(db_path, timeout=30.0,
                                     check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.executescript(_SCHEMA)

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    def _now_ms(self) -> int:
        return int(round(self._clock() * 1000))

    # ------------------------------------------------ per-Space switch
    def set_space_desktop_enabled(self, space_id: str, enabled: bool,
                                  *, company_id: str = "") -> bool:
        """Explicit per-Space opt-in.  Default (no row) is OFF."""
        space = str(space_id or "").strip()
        if not space:
            raise LeaseError("space_missing")
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO computer_space_switches"
                " (space_id, company_id, desktop_enabled, updated_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(space_id) DO UPDATE SET"
                " company_id=excluded.company_id,"
                " desktop_enabled=excluded.desktop_enabled,"
                " updated_at=excluded.updated_at",
                (space, str(company_id or ""), 1 if enabled else 0,
                 self._clock()),
            )
        return bool(enabled)

    def is_space_desktop_enabled(self, space_id: str) -> bool:
        """Stored switch fact (no row, incl. empty Space, reads OFF)."""
        with self._lock:
            row = self._conn.execute(
                "SELECT desktop_enabled FROM computer_space_switches"
                " WHERE space_id = ?",
                (str(space_id or "").strip(),)).fetchone()
        return bool(row and row["desktop_enabled"])

    def require_space_desktop(self, space_id: str) -> None:
        _decide(self._client, "lease_desktop_gate", str(space_id or ""), {
            "desktop_enabled": self.is_space_desktop_enabled(space_id)})

    # ------------------------------------------------------------ read
    def _row_to_lease(self, row: sqlite3.Row) -> ComputerLease:
        return ComputerLease(
            computer_id=row["computer_id"], company_id=row["company_id"],
            space_id=row["space_id"], bot_id=row["bot_id"],
            backend_kind=row["backend_kind"],
            state=ComputerState(row["state"]),
            lease_expires_at=float(row["lease_expires_at"]),
            workspace_path=row["workspace_path"],
            browser_profile_id=row["browser_profile_id"],
            terminal_scope_id=row["terminal_scope_id"],
            fence=int(row["fence"]), created_at=float(row["created_at"]),
            updated_at=float(row["updated_at"]),
            last_activity_at=float(row["last_activity_at"]),
        )

    def get(self, computer_id: str) -> Optional[ComputerLease]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM computer_leases WHERE computer_id = ?",
                (str(computer_id or ""),)).fetchone()
        return self._row_to_lease(row) if row else None

    def list_for_space(self, space_id: str) -> List[ComputerLease]:
        space = str(space_id or "").strip()
        if not space:
            raise LeaseError("space_missing")
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases WHERE space_id = ?"
                " ORDER BY created_at", (space,)).fetchall()
        return [self._row_to_lease(r) for r in rows]

    def live_lease_for_bot(self, space_id: str,
                           bot_id: str) -> Optional[ComputerLease]:
        leases = self.list_for_space(space_id)
        verdict = _decide(self._client, "lease_live", space_id, {
            "bot_id": bot_id, "now_ms": self._now_ms(),
            "leases": [lease._snapshot() for lease in leases]})
        cid = verdict.get("computer_id")
        return self.get(cid) if cid else None

    # --------------------------------------------------------- acquire
    def acquire(self, *, company_id: str, space_id: str, bot_id: str,
                backend_kind: str, computer_id: str = "",
                workspace_path: str = "", browser_profile_id: str = "",
                terminal_scope_id: str = "",
                ttl_seconds: Optional[float] = None,
                switch: bool = False) -> ComputerLease:
        """Acquire (or re-acquire); the TS core decides, Python persists."""
        cid = str(computer_id or "").strip() or ("cmp_" + uuid.uuid4().hex[:16])
        now = self._clock()
        # Lock across snapshot -> verdict -> write so the verdict cannot
        # go stale between decision and persistence.
        with self._lock:
            existing = self.get(cid)
            space_leases = []
            if str(space_id or "").strip():
                space_leases = self.list_for_space(space_id)
            verdict = _decide(self._client, "lease_acquire",
                              str(space_id or ""), {
                "company_id": company_id, "bot_id": bot_id,
                "backend_kind": backend_kind, "computer_id": cid,
                "switch": bool(switch), "now_ms": int(round(now * 1000)),
                "ttl_ms": None if ttl_seconds is None
                else int(round(float(ttl_seconds) * 1000)),
                "desktop_enabled": self.is_space_desktop_enabled(space_id),
                "existing": existing._snapshot() if existing else None,
                "space_leases": [l._snapshot() for l in space_leases],
            })
            created = existing.created_at if existing else now
            with self._conn:
                for release_id in verdict["release_ids"]:
                    self._conn.execute(
                        "UPDATE computer_leases SET state = ?,"
                        " lease_expires_at = ?, updated_at = ?"
                        " WHERE computer_id = ?",
                        (verdict["release_state"],
                         verdict["release_expires_at_ms"] / 1000.0, now,
                         release_id))
                self._conn.execute(
                    "INSERT INTO computer_leases (computer_id, company_id,"
                    " space_id, bot_id, backend_kind, state,"
                    " lease_expires_at, workspace_path, browser_profile_id,"
                    " terminal_scope_id, fence, created_at, updated_at,"
                    " last_activity_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
                    " ON CONFLICT(computer_id) DO UPDATE SET"
                    " bot_id=excluded.bot_id,"
                    " backend_kind=excluded.backend_kind,"
                    " state=excluded.state,"
                    " lease_expires_at=excluded.lease_expires_at,"
                    " workspace_path=excluded.workspace_path,"
                    " browser_profile_id=excluded.browser_profile_id,"
                    " terminal_scope_id=excluded.terminal_scope_id,"
                    " fence=excluded.fence, updated_at=excluded.updated_at,"
                    " last_activity_at=excluded.last_activity_at",
                    (cid, str(company_id).strip(), str(space_id).strip(),
                     str(bot_id).strip(), verdict["backend_kind"],
                     verdict["state"],
                     verdict["lease_expires_at_ms"] / 1000.0,
                     str(workspace_path or ""),
                     str(browser_profile_id or ""),
                     str(terminal_scope_id or ""), int(verdict["fence"]),
                     created, now, now),
                )
        lease = self.get(cid)
        assert lease is not None
        return lease

    def _verdict_for(self, method: str, computer_id: str, space_id: str,
                     bot_id: str, extra: Optional[dict] = None) -> dict:
        lease = self.get(computer_id)
        params = {"bot_id": bot_id, "now_ms": self._now_ms(),
                  "lease": lease._snapshot() if lease else None}
        params.update(extra or {})
        return _decide(self._client, method, str(space_id or ""), params)

    def renew(self, computer_id: str, *, space_id: str, bot_id: str,
              ttl_seconds: Optional[float] = None,
              fence: Optional[int] = None) -> ComputerLease:
        """Heartbeat; TS refuses expired/stale-fence renewal."""
        with self._lock:
            verdict = self._verdict_for(
                "lease_renew_decision", computer_id, space_id, bot_id, {
                    "fence": fence,
                    "ttl_ms": None if ttl_seconds is None
                    else int(round(float(ttl_seconds) * 1000))})
            now = self._clock()
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET lease_expires_at = ?,"
                    " updated_at = ?, last_activity_at = ?"
                    " WHERE computer_id = ? AND fence = ?",
                    (verdict["lease_expires_at_ms"] / 1000.0, now, now,
                     computer_id, int(verdict["fence"])))
        renewed = self.get(computer_id)
        assert renewed is not None
        return renewed

    def release(self, computer_id: str, *, space_id: str,
                bot_id: str,
                fence: Optional[int] = None) -> ComputerLease:
        with self._lock:
            verdict = self._verdict_for(
                "lease_release_decision", computer_id, space_id, bot_id,
                {"fence": fence})
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (verdict["state"],
                     verdict["lease_expires_at_ms"] / 1000.0,
                     self._clock(), computer_id))
        released = self.get(computer_id)
        assert released is not None
        return released

    # ------------------------------------------------------ action gate
    def assert_action_allowed(self, computer_id: str, *, space_id: str,
                              bot_id: str,
                              fence: Optional[int] = None) -> ComputerLease:
        """Gate every Computer/Terminal/Browser/Sandbox action must pass;
        the TS core decides, success touches last_activity_at."""
        with self._lock:
            self._verdict_for("lease_action", computer_id, space_id, bot_id, {
                "fence": fence,
                "desktop_enabled": self.is_space_desktop_enabled(space_id)})
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET last_activity_at = ?"
                    " WHERE computer_id = ?", (self._clock(), computer_id))
        touched = self.get(computer_id)
        assert touched is not None
        return touched

    # ------------------------------------------------------- lifecycle
    def transition(self, computer_id: str, to_state: ComputerState, *,
                   space_id: str, bot_id: str) -> ComputerLease:
        with self._lock:
            verdict = self._verdict_for(
                "lease_transition", computer_id, space_id, bot_id,
                {"to_state": ComputerState(to_state).value})
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (verdict["state"], self._clock(), computer_id))
        moved = self.get(computer_id)
        assert moved is not None
        return moved

    def idle_sweep(self, *, idle_seconds: Optional[float] = None
                   ) -> List[str]:
        """TS decides which running computers are idle past threshold."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases").fetchall()
            verdict = _decide(self._client, "lease_idle_sweep", "", {
                "now_ms": self._now_ms(),
                "idle_ms": None if idle_seconds is None
                else int(round(float(idle_seconds) * 1000)),
                "leases": [self._row_to_lease(r)._snapshot() for r in rows]})
            now = self._clock()
            with self._conn:
                for cid in verdict["sweep_ids"]:
                    self._conn.execute(
                        "UPDATE computer_leases SET state = ?,"
                        " lease_expires_at = ?, updated_at = ?"
                        " WHERE computer_id = ?",
                        (verdict["state"],
                         verdict["lease_expires_at_ms"] / 1000.0, now, cid))
        return list(verdict["sweep_ids"])

    def wake(self, computer_id: str, *, space_id: str, bot_id: str,
             ttl_seconds: Optional[float] = None) -> ComputerLease:
        """Suspended/stopped/error -> running with a fresh lease (TS path)."""
        with self._lock:
            verdict = self._verdict_for(
                "lease_wake", computer_id, space_id, bot_id, {
                    "ttl_ms": None if ttl_seconds is None
                    else int(round(float(ttl_seconds) * 1000)),
                    "desktop_enabled":
                        self.is_space_desktop_enabled(space_id)})
            now = self._clock()
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, fence = ?, updated_at = ?,"
                    " last_activity_at = ? WHERE computer_id = ?",
                    (verdict["state"],
                     verdict["lease_expires_at_ms"] / 1000.0,
                     int(verdict["fence"]), now, now, computer_id))
        woken = self.get(computer_id)
        assert woken is not None
        return woken

    def replace(self, old_computer_id: str, *, space_id: str, bot_id: str,
                backend_kind: str = "", workspace_path: str = "",
                browser_profile_id: str = "", terminal_scope_id: str = "",
                ttl_seconds: Optional[float] = None) -> ComputerLease:
        """Old machine marked replaced (TS verdict), fresh lease acquired
        through the same TS acquire decision."""
        with self._lock:
            old = self.get(old_computer_id)
            verdict = self._verdict_for(
                "lease_replace", old_computer_id, space_id, bot_id)
            assert old is not None  # TS denied above when missing
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (verdict["state"],
                     verdict["lease_expires_at_ms"] / 1000.0,
                     self._clock(), old.computer_id))
            return self.acquire(
                company_id=old.company_id, space_id=old.space_id,
                bot_id=old.bot_id,
                backend_kind=backend_kind or old.backend_kind,
                workspace_path=workspace_path or old.workspace_path,
                browser_profile_id=browser_profile_id
                or old.browser_profile_id,
                terminal_scope_id=terminal_scope_id
                or old.terminal_scope_id,
                ttl_seconds=ttl_seconds)


_default_registry: Optional[ComputerLeaseRegistry] = None
_default_lock = threading.Lock()


def get_default_registry() -> ComputerLeaseRegistry:
    """Process-wide registry.  DB path: JARVIS_COMPUTER_LEASE_DB env,
    else the unified data root, else ./data/computer_leases.db.  Switch
    defaults stay OFF in a fresh DB -- nothing is auto-enabled."""
    global _default_registry
    if _default_registry is None:
        with _default_lock:
            if _default_registry is None:
                explicit = (os.environ.get("JARVIS_COMPUTER_LEASE_DB")
                            or "").strip()
                if explicit:
                    path = explicit
                else:
                    try:
                        from src.tasks._queue_paths import resolve_sqlite_store

                        path = resolve_sqlite_store(
                            "computer_leases.db",
                            os.path.join(os.getcwd(), "data",
                                         "computer_leases.db"),
                            env_var="JARVIS_COMPUTER_LEASE_DB",
                            label="电脑租约登记")
                    except Exception:  # noqa: BLE001 - fall back, stay closed
                        path = os.path.join(os.getcwd(), "data",
                                            "computer_leases.db")
                _default_registry = ComputerLeaseRegistry(path)
    return _default_registry


def reset_default_registry() -> None:
    global _default_registry
    with _default_lock:
        if _default_registry is not None:
            try:
                _default_registry.close()
            except Exception:  # noqa: BLE001
                pass
        _default_registry = None


__all__ = [
    "ComputerLease", "ComputerLeaseRegistry", "ComputerState",
    "LeaseError", "damage_recovery", "get_default_registry",
    "is_abandoned_claim", "reset_default_registry",
]
