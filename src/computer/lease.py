"""ComputerLease: the single Computer registry for JARVIS 2.0.

Dual-engine authority split (Hughes ruling 2026-12-19, "要带双引擎";
supersedes the earlier no-sidecar model-only port):

* State truth (1): this SQLite registry is the ONLY persistent lease
  truth -- leases plus the per-Space desktop switch in one database.
  The Node sidecar is stateless and keeps no second ledger.
* Transition authority (1): the Rakazo lifecycle/recovery/idle/wake/
  replacement core running in the Node sidecar
  (src/computer/sidecar/src/rakazo/, ported from elie222/rakazo @
  1cf4ae3, Apache-2.0 -- see src/integrations/rakazo/{LICENSE.txt,
  NOTICE.txt,THIRD_PARTY_NOTICES.md} and SBOM-rakazo.json).  Python
  carries NO duplicate transition table: transition()/wake()/
  idle_sweep()/replace() ask the sidecar and persist its verdict.
  Acquire/release/renew are lease persistence operations (fence, TTL),
  not lifecycle transitions.
* Approval face: OpenMausBot computer-asks/permission-command/
  safety-floor in the sidecar (milind-soni/OpenMausBot @ a6a2b8b,
  Apache-2.0, enterprise/ excluded).  Space/approval are guarded by
  BOTH engines: Python validates company/space/bot, the per-Space
  switch (default off) and always-ask kinds first; the sidecar
  independently re-validates the same fields.  Either refusing means
  refusal.  Sidecar unavailable = fail closed, never a Python
  fallback copy of the transition logic.

Jarvis invariants (REPORT-computer-driver-audit section 3): every
lease row carries company_id + space_id + bot_id; missing space fails
closed; cross-Space access is always denied; one Bot holds one live
lease by default and taking another Bot's computer (or a second
computer) requires explicit ``switch=True`` inside the same Space;
local desktop control is OFF per Space by default.  desktop_control
sessions and automation sessions are execution handles; this table
is the only lease authority they must check against.

No cloud/cua backend is enabled here: backend_kind is a recorded
label, execution backends stay where they are (cua-driver / cloud
terminal enablement still awaits Hughes).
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

#: Rakazo EXECUTION_LEASE_MS.
EXECUTION_LEASE_SECONDS = 5 * 60.0
#: A booting/suspending claim older than one lease TTL is abandoned.
BOOT_CLAIM_STALE_SECONDS = EXECUTION_LEASE_SECONDS
DEFAULT_IDLE_SECONDS = 15 * 60.0

#: Backend kinds that drive the owner's local desktop.  These are
#: gated by the per-Space desktop switch (default OFF).  Sandboxed /
#: browser-only kinds are not local-desktop control.
LOCAL_DESKTOP_BACKEND_KINDS = frozenset(
    {"local", "desktop", "host", "native", "windows", "macos", "linux-desktop"}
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


#: Lifecycle transitions are decided ONLY by the Node sidecar engine
#: (src/computer/sidecar/src/rakazo/computer-lifecycle.ts).  There is
#: deliberately no Python copy of the transition table.

#: States in which a live lease may execute actions.
ACTIONABLE_STATES = frozenset({ComputerState.RUNNING, ComputerState.BOOTING})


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

    def is_live(self, now: float) -> bool:
        return self.lease_expires_at > now and self.state in ACTIONABLE_STATES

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


def _sidecar_call(client, method: str, params: dict) -> dict:
    """Call the transition/approval engine; map its refusals and its
    absence onto LeaseError so callers fail closed uniformly."""
    from .sidecar_client import SidecarRefused, SidecarUnavailable

    try:
        return client.call(method, params)
    except SidecarRefused as exc:
        raise LeaseError(exc.reason) from exc
    except SidecarUnavailable as exc:
        raise LeaseError(exc.reason, str(exc)) from exc


def is_abandoned_claim(updated_at: Optional[float], now: float,
                       *, client=None) -> bool:
    """Rakazo isAbandonedLifecycleClaim, decided by the sidecar:
    missing stamp fails closed (treated as live), stamp at least one
    TTL old is abandoned."""
    from .sidecar_client import get_default_client

    result = _sidecar_call(
        client or get_default_client(), "computer.isAbandonedClaim",
        {"updatedAtMs": None if updated_at is None else updated_at * 1000.0,
         "nowMs": now * 1000.0})
    return bool(result["abandoned"])


def damage_recovery(*, healthy_save_after_recovery: bool,
                    already_auto_recovered: bool, fresh: bool,
                    client=None) -> str:
    """Rakazo damageRecovery, decided by the sidecar: only a later
    healthy save earns another automatic recovery; otherwise
    quarantine.  A fresh damaged machine is destroyed, a reused one
    is stopped."""
    from .sidecar_client import get_default_client

    auto_ms = 1_000_000.0 if already_auto_recovered else None
    home_ms = (2_000_000.0 if healthy_save_after_recovery
               else (500_000.0 if already_auto_recovered else None))
    result = _sidecar_call(
        client or get_default_client(), "computer.damageRecovery",
        {"homeRevisionAtMs": home_ms, "autoRecoveredAtMs": auto_ms,
         "fresh": fresh})
    return str(result["action"])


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


def _require(value: str, reason: str) -> str:
    text = str(value or "").strip()
    if not text:
        raise LeaseError(reason)
    return text


class ComputerLeaseRegistry:
    """SQLite-backed single registry for leases + per-Space switch."""

    def __init__(self, db_path: str, *,
                 clock: Callable[[], float] = time.time,
                 sidecar_client=None) -> None:
        self._db_path = db_path
        self._clock = clock
        self._sidecar_client = sidecar_client
        self._lock = threading.RLock()
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._conn = sqlite3.connect(db_path, timeout=30.0,
                                     check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.executescript(_SCHEMA)

    def _engine(self):
        if self._sidecar_client is None:
            from .sidecar_client import get_default_client

            self._sidecar_client = get_default_client()
        return self._sidecar_client

    def _engine_params(self, lease: "ComputerLease", *,
                       space_id: str, bot_id: str,
                       kind: str = "") -> dict:
        """Fields both engines validate (Space/approval dual guard)."""
        return {
            "companyId": lease.company_id, "spaceId": space_id,
            "botId": bot_id, "leaseSpaceId": lease.space_id,
            "leaseCompanyId": lease.company_id,
            "leaseBotId": lease.bot_id,
            "backendKind": lease.backend_kind,
            "spaceDesktopEnabled":
                self.is_space_desktop_enabled(space_id),
            "kind": kind,
        }

    def close(self) -> None:
        with self._lock:
            self._conn.close()

    # ------------------------------------------------ per-Space switch
    def set_space_desktop_enabled(self, space_id: str, enabled: bool,
                                  *, company_id: str = "") -> bool:
        """Explicit per-Space opt-in.  Default (no row) is OFF."""
        space = _require(space_id, "space_missing")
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
        space = str(space_id or "").strip()
        if not space:
            return False  # missing Space fails closed
        with self._lock:
            row = self._conn.execute(
                "SELECT desktop_enabled FROM computer_space_switches"
                " WHERE space_id = ?", (space,)).fetchone()
        return bool(row and row["desktop_enabled"])

    def require_space_desktop(self, space_id: str) -> None:
        if not str(space_id or "").strip():
            raise LeaseError("space_missing",
                             "local desktop control requires a Space")
        if not self.is_space_desktop_enabled(space_id):
            raise LeaseError(
                "space_desktop_disabled",
                "local desktop control is off for this Space "
                "(default off; enable it per Space explicitly)")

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
        space = _require(space_id, "space_missing")
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases WHERE space_id = ?"
                " ORDER BY created_at", (space,)).fetchall()
        return [self._row_to_lease(r) for r in rows]

    def live_lease_for_bot(self, space_id: str,
                           bot_id: str) -> Optional[ComputerLease]:
        now = self._clock()
        for lease in self.list_for_space(space_id):
            if lease.bot_id == bot_id and lease.is_live(now):
                return lease
        return None

    # --------------------------------------------------------- acquire
    def acquire(self, *, company_id: str, space_id: str, bot_id: str,
                backend_kind: str, computer_id: str = "",
                workspace_path: str = "", browser_profile_id: str = "",
                terminal_scope_id: str = "",
                ttl_seconds: float = EXECUTION_LEASE_SECONDS,
                switch: bool = False) -> ComputerLease:
        """Acquire (or re-acquire) a lease.

        Denials: missing company/space/bot, local-desktop Space
        switch off, cross-Space computer, foreign live holder, and
        a second live computer for the same Bot -- the last two only
        yield to explicit ``switch=True`` within the same Space.
        """
        space = _require(space_id, "space_missing")
        company = _require(company_id, "company_missing")
        bot = _require(bot_id, "bot_missing")
        kind = _require(backend_kind, "backend_kind_missing").lower()
        if kind in LOCAL_DESKTOP_BACKEND_KINDS:
            self.require_space_desktop(space)
        ttl = max(1.0, float(ttl_seconds))
        now = self._clock()
        cid = str(computer_id or "").strip() or ("cmp_" + uuid.uuid4().hex[:16])
        with self._lock, self._conn:
            existing = self.get(cid)
            if existing is not None:
                if existing.space_id != space or existing.company_id != company:
                    raise LeaseError("cross_space",
                                     "computer belongs to another Space")
                if existing.state is ComputerState.QUARANTINED:
                    raise LeaseError("quarantined",
                                     "quarantined computer must be replaced")
                if existing.state is ComputerState.REPLACED:
                    raise LeaseError("replaced", "computer was replaced")
                if (existing.is_live(now) and existing.bot_id != bot
                        and not switch):
                    raise LeaseError(
                        "computer_busy",
                        "another Bot holds a live lease; explicit "
                        "switch=True is required to take over")
            # One Bot, one live lease by default.
            for other in self.list_for_space(space):
                if other.computer_id == cid or other.bot_id != bot:
                    continue
                if other.is_live(now):
                    if not switch:
                        raise LeaseError(
                            "bot_already_leased",
                            "Bot already holds a live lease; explicit "
                            "switch=True is required for a second computer")
                    self._release_locked(other.computer_id, now)
            fence = (existing.fence + 1) if existing else 1
            created = existing.created_at if existing else now
            self._conn.execute(
                "INSERT INTO computer_leases (computer_id, company_id,"
                " space_id, bot_id, backend_kind, state,"
                " lease_expires_at, workspace_path, browser_profile_id,"
                " terminal_scope_id, fence, created_at, updated_at,"
                " last_activity_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)"
                " ON CONFLICT(computer_id) DO UPDATE SET"
                " bot_id=excluded.bot_id, backend_kind=excluded.backend_kind,"
                " state=excluded.state,"
                " lease_expires_at=excluded.lease_expires_at,"
                " workspace_path=excluded.workspace_path,"
                " browser_profile_id=excluded.browser_profile_id,"
                " terminal_scope_id=excluded.terminal_scope_id,"
                " fence=excluded.fence, updated_at=excluded.updated_at,"
                " last_activity_at=excluded.last_activity_at",
                (cid, company, space, bot, kind,
                 ComputerState.RUNNING.value, now + ttl,
                 str(workspace_path or ""), str(browser_profile_id or ""),
                 str(terminal_scope_id or ""), fence, created, now, now),
            )
        lease = self.get(cid)
        assert lease is not None
        return lease

    def renew(self, computer_id: str, *, space_id: str, bot_id: str,
              ttl_seconds: float = EXECUTION_LEASE_SECONDS) -> ComputerLease:
        """Heartbeat.  Expired leases cannot be renewed back to life;
        the holder must re-acquire (fence increments)."""
        lease = self._checked(computer_id, space_id, bot_id)
        now = self._clock()
        if lease.lease_expires_at <= now:
            raise LeaseError("lease_expired", "expired lease cannot renew")
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE computer_leases SET lease_expires_at = ?,"
                " updated_at = ?, last_activity_at = ?"
                " WHERE computer_id = ? AND fence = ?",
                (now + max(1.0, float(ttl_seconds)), now, now,
                 lease.computer_id, lease.fence))
        renewed = self.get(lease.computer_id)
        assert renewed is not None
        return renewed

    def release(self, computer_id: str, *, space_id: str,
                bot_id: str) -> ComputerLease:
        lease = self._checked(computer_id, space_id, bot_id)
        with self._lock, self._conn:
            self._release_locked(lease.computer_id, self._clock())
        released = self.get(lease.computer_id)
        assert released is not None
        return released

    def _release_locked(self, computer_id: str, now: float) -> None:
        self._conn.execute(
            "UPDATE computer_leases SET state = ?, lease_expires_at = ?,"
            " updated_at = ? WHERE computer_id = ?",
            (ComputerState.STOPPED.value, now, now, computer_id))

    # ------------------------------------------------------ action gate
    def _checked(self, computer_id: str, space_id: str,
                 bot_id: str) -> ComputerLease:
        space = _require(space_id, "space_missing")
        bot = _require(bot_id, "bot_missing")
        lease = self.get(computer_id)
        if lease is None:
            raise LeaseError("computer_not_found", str(computer_id))
        if lease.space_id != space:
            raise LeaseError("cross_space",
                             "computer belongs to another Space")
        if lease.bot_id != bot:
            raise LeaseError("not_lease_holder",
                             "lease is held by another Bot")
        return lease

    def assert_action_allowed(self, computer_id: str, *, space_id: str,
                              bot_id: str) -> ComputerLease:
        """Gate every Computer/Terminal/Browser/Sandbox action must
        pass: same Space, same Bot, live (unexpired) lease, actionable
        state, and -- for local desktop kinds -- the Space switch
        still on.  Touches last_activity_at on success."""
        lease = self._checked(computer_id, space_id, bot_id)
        now = self._clock()
        if lease.lease_expires_at <= now:
            raise LeaseError("lease_expired",
                             "expired lease: action refused")
        if lease.state not in ACTIONABLE_STATES:
            raise LeaseError("computer_not_running",
                             f"computer state is {lease.state.value}")
        if lease.backend_kind in LOCAL_DESKTOP_BACKEND_KINDS:
            self.require_space_desktop(space_id)
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE computer_leases SET last_activity_at = ?"
                " WHERE computer_id = ?", (now, lease.computer_id))
        touched = self.get(lease.computer_id)
        assert touched is not None
        return touched

    # ------------------------------------------------------- lifecycle
    def transition(self, computer_id: str, to_state: ComputerState, *,
                   space_id: str, bot_id: str) -> ComputerLease:
        """Lifecycle transition: Python validates Space/holder first,
        the sidecar engine re-validates and decides legality, Python
        persists the verdict.  Sidecar down = LeaseError, no write."""
        lease = self._checked(computer_id, space_id, bot_id)
        target = ComputerState(to_state)
        params = self._engine_params(lease, space_id=space_id,
                                     bot_id=bot_id)
        params.update({"from": lease.state.value, "to": target.value})
        verdict = _sidecar_call(self._engine(), "computer.transition",
                                params)
        if not verdict.get("allowed"):
            raise LeaseError(
                "illegal_transition",
                f"{lease.state.value} -> {target.value} is not allowed")
        now = self._clock()
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE computer_leases SET state = ?, updated_at = ?"
                " WHERE computer_id = ? AND state = ?",
                (target.value, now, lease.computer_id, lease.state.value))
        moved = self.get(lease.computer_id)
        assert moved is not None
        return moved

    def idle_sweep(self, *, idle_seconds: float = DEFAULT_IDLE_SECONDS
                   ) -> List[str]:
        """Running computers idle past the threshold suspend and
        their lease expires immediately (actions refused until wake).
        The sweep set is decided by the sidecar idle engine; Python
        persists it.  Returns the suspended computer ids."""
        now = self._clock()
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases WHERE state = ?",
                (ComputerState.RUNNING.value,)).fetchall()
        leases = [self._row_to_lease(r) for r in rows]
        verdict = _sidecar_call(self._engine(), "computer.idleSweep", {
            "computers": [
                {"computerId": lease.computer_id,
                 "state": lease.state.value,
                 "lastActivityAtMs": lease.last_activity_at * 1000.0}
                for lease in leases],
            "idleMs": float(idle_seconds) * 1000.0,
            "nowMs": now * 1000.0,
        })
        swept = [str(cid) for cid in verdict.get("computerIds") or []]
        with self._lock, self._conn:
            for cid in swept:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, updated_at = ?"
                    " WHERE computer_id = ? AND state = ?",
                    (ComputerState.SUSPENDED.value, now, now, cid,
                     ComputerState.RUNNING.value))
        return swept

    def wake(self, computer_id: str, *, space_id: str, bot_id: str,
             ttl_seconds: float = EXECUTION_LEASE_SECONDS) -> ComputerLease:
        """Suspended/stopped/error -> booting -> running with a fresh
        lease.  The wake path is decided by the sidecar engine;
        quarantined/replaced machines cannot wake."""
        lease = self._checked(computer_id, space_id, bot_id)
        if lease.backend_kind in LOCAL_DESKTOP_BACKEND_KINDS:
            self.require_space_desktop(space_id)
        params = self._engine_params(lease, space_id=space_id,
                                     bot_id=bot_id)
        params.update({"from": lease.state.value})
        verdict = _sidecar_call(self._engine(), "computer.wake", params)
        if not verdict.get("allowed"):
            raise LeaseError(
                str(verdict.get("reason") or "cannot_wake"),
                f"{lease.state.value} computer must be replaced")
        for step in verdict.get("path") or []:
            self.transition(computer_id, ComputerState(step),
                            space_id=space_id, bot_id=bot_id)
        now = self._clock()
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE computer_leases SET lease_expires_at = ?,"
                " fence = fence + 1, updated_at = ?,"
                " last_activity_at = ? WHERE computer_id = ?",
                (now + max(1.0, float(ttl_seconds)), now, now,
                 lease.computer_id))
        woken = self.get(lease.computer_id)
        assert woken is not None
        return woken

    def replace(self, old_computer_id: str, *, space_id: str, bot_id: str,
                backend_kind: str = "", workspace_path: str = "",
                browser_profile_id: str = "", terminal_scope_id: str = "",
                ttl_seconds: float = EXECUTION_LEASE_SECONDS
                ) -> ComputerLease:
        """Replacement: old machine is marked replaced (terminal),
        a fresh computer is leased to the same Bot in the same Space."""
        old = self._checked(old_computer_id, space_id, bot_id)
        params = self._engine_params(old, space_id=space_id,
                                     bot_id=bot_id)
        params.update({"from": old.state.value,
                       "to": ComputerState.REPLACED.value})
        verdict = _sidecar_call(self._engine(), "computer.transition",
                                params)
        if not verdict.get("allowed"):
            raise LeaseError(
                "illegal_transition",
                f"{old.state.value} -> replaced is not allowed "
                "(mid-transition machine; let it settle first)")
        now = self._clock()
        with self._lock, self._conn:
            self._conn.execute(
                "UPDATE computer_leases SET state = ?,"
                " lease_expires_at = ?, updated_at = ?"
                " WHERE computer_id = ?",
                (ComputerState.REPLACED.value, now, now, old.computer_id))
        return self.acquire(
            company_id=old.company_id, space_id=old.space_id,
            bot_id=old.bot_id,
            backend_kind=backend_kind or old.backend_kind,
            workspace_path=workspace_path or old.workspace_path,
            browser_profile_id=browser_profile_id or old.browser_profile_id,
            terminal_scope_id=terminal_scope_id or old.terminal_scope_id,
            ttl_seconds=ttl_seconds)


_default_registry: Optional[ComputerLeaseRegistry] = None
_default_lock = threading.Lock()


def get_default_registry() -> ComputerLeaseRegistry:
    """Process-wide registry.  DB path: JARVIS_COMPUTER_LEASE_DB env,
    else the unified data root (same resolver as automation tickets),
    else ./data/computer_leases.db.  Switch defaults stay OFF in a
    fresh DB -- nothing is auto-enabled."""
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
    "ACTIONABLE_STATES", "BOOT_CLAIM_STALE_SECONDS",
    "ComputerLease", "ComputerLeaseRegistry", "ComputerState",
    "DEFAULT_IDLE_SECONDS", "EXECUTION_LEASE_SECONDS",
    "LOCAL_DESKTOP_BACKEND_KINDS", "LeaseError",
    "damage_recovery", "get_default_registry", "is_abandoned_claim",
    "reset_default_registry",
]
