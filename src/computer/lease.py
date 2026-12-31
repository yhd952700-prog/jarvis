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
Upstream sources (Rakazo Apache-2.0 1cf4ae3):
* packages/adapters/src/computers/computer-execution-lease.ts
  (5-minute execution-lease TTL, fence increments on re-acquire,
  foreign live lease = busy, abandoned lifecycle claim fails closed
  when the claim stamp is missing)
* computer-lifecycle.ts (state set stopped/booting/running/
  suspending/suspended/error/quarantined, claim-stamp fencing)
* computer-recovery.ts (damage without a later healthy save ->
  quarantine; fresh damaged machine -> destroy, otherwise stop)
* computer-replacement.ts / bot-computer-switch.ts (replacement,
  explicit switch semantics; read as model only)
* computer-idle.ts / computer-wake.ts / computer-state.ts: decision
  logic ported to the Node sidecar (sidecar/src/computer-idle.ts,
  dual-engine ruling 2026-12-19); idle_sweep/wake here only persist
  the TS core's decision — no Python copy of the rules remains.

Jarvis invariants layered on top (REPORT-computer-driver-audit
section 3): every lease row carries company_id + space_id + bot_id;
missing space fails closed; cross-Space access is always denied;
one Bot holds one live lease by default and taking another Bot's
computer (or a second computer) requires explicit ``switch=True``
inside the same Space; local desktop control is OFF per Space by
default and only an explicit per-Space switch opens it.  The switch
table lives in the same SQLite registry -- there is no second
computer/session registry.  desktop_control sessions and automation
sessions are execution handles; this table is the only lease
authority they must check against.

Converged 2026-12-19 (shard E): the backend-five3 sidecar
(src/computer/sidecar/ + sidecar_client.py) merged into the single
top-level sidecar/ + src/dual_engine/ supervisor; its lifecycle /
approval / asks / safety-floor surface now routes through
computer.lifecycle / approval.face on the same process. No second
sidecar, supervisor or IPC remains. No cloud/cua backend is enabled
here: backend_kind is a recorded label, execution backends stay
where they are.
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

from src.common.sqlite_connection import connect_sqlite
from src.common.clock_value import wall_reading
from src.common.lease_value import (
    bool_or_none, decision_or_none, epoch_ms_or_none,
    epoch_seconds_or_none, fence_or_none, id_list_or_none, id_or_none,
    optional_text_or_none, stored_switch_on, true_flag,
    ttl_seconds_or_none)
from src.dual_engine.computer import (
    ComputerContractError,
    ComputerIdleClient,
    ComputerRecoveryClient,
    MissingSpaceError,
    SidecarUnavailableError,
    default_client,
    default_idle_client,
    sidecar_idle_transport,
    sidecar_transport,
)

#: Rakazo EXECUTION_LEASE_MS.
EXECUTION_LEASE_SECONDS = 5 * 60.0
#: A booting/suspending claim older than one lease TTL is abandoned.
BOOT_CLAIM_STALE_SECONDS = EXECUTION_LEASE_SECONDS

#: Backend kinds that drive the owner's local desktop (per-Space switch
#: gated, default OFF). Sandboxed/browser-only kinds are not local.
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

    def __post_init__(self) -> None:
        # Direct construction is judged like a stored row: garbage
        # identities/states/times refuse instead of riding into the
        # TS snapshot (lease-check 20261226).
        for field in ("computer_id", "space_id", "bot_id",
                      "backend_kind"):
            judged = id_or_none(getattr(self, field))
            if judged is None:
                raise ValueError(f"invalid lease {field}")
            object.__setattr__(self, field, judged)
        try:
            state = ComputerState(getattr(self.state, "value", self.state))
        except ValueError:
            raise ValueError("invalid lease state") from None
        company = optional_text_or_none(self.company_id)
        if company is None or (company and id_or_none(company) is None):
            raise ValueError("invalid lease company_id")
        object.__setattr__(self, "company_id", company)
        object.__setattr__(self, "state", state)
        for field in ("lease_expires_at", "created_at", "updated_at",
                      "last_activity_at"):
            judged_t = epoch_seconds_or_none(getattr(self, field))
            if judged_t is None:
                raise ValueError(f"invalid lease {field}")
            object.__setattr__(self, field, judged_t)
        for field in ("workspace_path", "browser_profile_id",
                      "terminal_scope_id"):
            judged_p = optional_text_or_none(getattr(self, field))
            if judged_p is None:
                raise ValueError(f"invalid lease {field}")
            object.__setattr__(self, field, judged_p)
        fence = fence_or_none(self.fence)
        if fence is None:
            raise ValueError("invalid lease fence")
        object.__setattr__(self, "fence", fence)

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
        reason = ("sidecar_emergency_stopped"
                  if "sidecar_emergency_stopped" in str(exc)
                  or getattr(exc, "reason", "") == "sidecar_emergency_stopped"
                  else "sidecar_unavailable")
        raise LeaseError(reason,
                         f"lease decision core unavailable: {exc}") from None
    except Exception as exc:  # converged facade refusal surface
        if getattr(exc, "reason", "") in (
                "sidecar_emergency_stopped", "sidecar_unavailable"):
            raise LeaseError(str(exc.reason), str(exc)) from None
        raise
    if not isinstance(verdict, dict) or verdict.get("allowed") is not True:
        reason = verdict.get("reason") if isinstance(verdict, dict) else None
        message = verdict.get("message") if isinstance(verdict, dict) else None
        raise LeaseError(id_or_none(reason) or "lease_denied",
                         message if isinstance(message, str) else "")
    return verdict


def damage_recovery(*, healthy_save_after_recovery: bool,
                    already_auto_recovered: bool, fresh: bool,
                    client: Optional[ComputerRecoveryClient] = None) -> str:
    """TS-core verdict (Rakazo damageRecovery); no Python copy remains.

    ``client`` may be a ComputerRecoveryClient or the converged
    facade (backend-five3 calling surface)."""
    # lease-check-c: only real bools; a truthy "false" invented a
    # healthy save. Garbage verdicts refuse, never repr-ride back.
    healthy = bool_or_none(healthy_save_after_recovery)
    recovered = bool_or_none(already_auto_recovered)
    judged_fresh = bool_or_none(fresh)
    if healthy is None or recovered is None or judged_fresh is None:
        raise LeaseError("lease_shape_invalid")
    if client is not None and not hasattr(client, "lease_decide"):
        auto_ms = 1_000_000.0 if recovered else None
        home_ms = (2_000_000.0 if healthy
                   else (500_000.0 if recovered else None))
        try:
            result = client.call("computer.damageRecovery", {
                "homeRevisionAtMs": home_ms,
                "autoRecoveredAtMs": auto_ms, "fresh": judged_fresh})
        except Exception as exc:
            raise LeaseError(
                id_or_none(getattr(exc, "reason", None))
                or "sidecar_unavailable",
                type(exc).__name__) from exc
        action = decision_or_none(
            result.get("action") if isinstance(result, dict) else None)
        if action is None:
            raise LeaseError("verdict_invalid")
        return action
    verdict = _decide(client or default_client(), "lease_damage_recovery", "", {
        "healthy_save_after_recovery": healthy,
        "already_auto_recovered": recovered,
        "fresh": judged_fresh,
    })
    decision = decision_or_none(verdict.get("decision"))
    if decision is None:
        raise LeaseError("verdict_invalid")
    return decision


def is_abandoned_claim(updated_at: Optional[float], now: float,
                       client: Optional[ComputerRecoveryClient] = None) -> bool:
    """TS-core verdict (Rakazo isAbandonedLifecycleClaim, fail-closed)."""
    # lease-check-c: judged times; only a real True verdict reads
    # abandoned (bool("false") stole claims).
    updated_ms = None if updated_at is None else epoch_ms_or_none(updated_at)
    now_ms = epoch_ms_or_none(now)
    if now_ms is None or (updated_at is not None and updated_ms is None):
        raise LeaseError("lease_shape_invalid")
    if client is not None and not hasattr(client, "lease_decide"):
        try:
            result = client.call("computer.isAbandonedClaim", {
                "updatedAtMs": updated_ms,
                "nowMs": now_ms})
        except Exception as exc:
            raise LeaseError(
                id_or_none(getattr(exc, "reason", None))
                or "sidecar_unavailable",
                type(exc).__name__) from exc
        abandoned = bool_or_none(
            result.get("abandoned") if isinstance(result, dict) else None)
        if abandoned is None:
            raise LeaseError("verdict_invalid")
        return abandoned
    verdict = _decide(client or default_client(), "lease_abandoned_claim", "", {
        "updated_at_ms": updated_ms,
        "now_ms": now_ms,
    })
    abandoned = bool_or_none(verdict.get("abandoned"))
    if abandoned is None:
        raise LeaseError("verdict_invalid")
    return abandoned


def _require_id(value, reason: str) -> str:
    judged = id_or_none(value)
    if judged is None:
        raise LeaseError(reason)
    return judged


def _ttl_ms(ttl_seconds) -> Optional[int]:
    if ttl_seconds is None:
        return None
    judged = ttl_seconds_or_none(ttl_seconds)
    if judged is None:
        raise LeaseError("ttl_invalid")
    return int(round(judged * 1000))


def _verdict_ms(verdict: dict, key: str) -> float:
    """Verdict epoch-ms -> seconds, judged before any persistence."""
    raw = verdict.get(key)
    if type(raw) not in (int, float):
        raise LeaseError("verdict_invalid")
    judged = epoch_seconds_or_none(raw / 1000.0)
    if judged is None:
        raise LeaseError("verdict_invalid")
    return judged


def _verdict_state(verdict: dict, key: str = "state") -> str:
    raw = verdict.get(key)
    if raw not in {state.value for state in ComputerState}:
        raise LeaseError("verdict_invalid")
    return raw


def _verdict_fence(verdict: dict) -> int:
    judged = fence_or_none(verdict.get("fence"))
    if judged is None:
        raise LeaseError("verdict_invalid")
    return judged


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
                 sidecar=None, sidecar_client=None) -> None:
        self._db_path = db_path
        self._clock = clock
        if sidecar is None:
            sidecar = sidecar_client
        self._sidecar = sidecar
        self._client = client or (
            ComputerRecoveryClient(sidecar_transport(sidecar))
            if sidecar is not None else default_client())
        self._lock = threading.RLock()
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._conn = connect_sqlite(str(db_path), timeout=30.0, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._conn:
            self._conn.executescript(_SCHEMA)

    def close(self) -> None:
        # close-check: garbage lock/conn crashed close.
        from ..common.close_value import close_quietly, lock_or_new
        self._lock = lock_or_new(getattr(self, "_lock", None))
        with self._lock:
            conn, self._conn = getattr(self, "_conn", None), None
            close_quietly(conn)

    def _idle_client(self, idle_client=None) -> ComputerIdleClient:
        """Idle/wake decision client: injected, else derived from the
        injected sidecar, else the real Node one-shot idle core."""
        if idle_client is not None:
            return idle_client
        if self._sidecar is not None:
            return ComputerIdleClient(sidecar_idle_transport(self._sidecar))
        return default_idle_client()

    def _now(self) -> float:
        # Garbage injected clock falls back to real wall time:
        # lease stamps/expiry can neither crash nor go NaN/negative.
        return wall_reading(self._clock)

    def _now_ms(self) -> int:
        return int(round(self._now() * 1000))

    # ------------------------------------------------ per-Space switch
    def set_space_desktop_enabled(self, space_id: str, enabled: bool,
                                  *, company_id: str = "") -> bool:
        """Explicit per-Space opt-in.  Default (no row) is OFF."""
        space = id_or_none(space_id)
        if not space:
            raise LeaseError("space_missing")
        company = optional_text_or_none(company_id)
        if company is None:
            raise LeaseError("company_invalid")
        on = true_flag(enabled)
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO computer_space_switches"
                " (space_id, company_id, desktop_enabled, updated_at)"
                " VALUES (?, ?, ?, ?)"
                " ON CONFLICT(space_id) DO UPDATE SET"
                " company_id=excluded.company_id,"
                " desktop_enabled=excluded.desktop_enabled,"
                " updated_at=excluded.updated_at",
                (space, company, 1 if on else 0, self._now()),
            )
        return on

    def is_space_desktop_enabled(self, space_id: str) -> bool:
        """Stored switch fact (no row, incl. empty Space, reads OFF)."""
        with self._lock:
            row = self._conn.execute(
                "SELECT desktop_enabled FROM computer_space_switches"
                " WHERE space_id = ?",
                (id_or_none(space_id) or "",)).fetchone()
        return bool(row and stored_switch_on(row["desktop_enabled"]))

    def require_space_desktop(self, space_id: str) -> None:
        _decide(
            self._client,
            "lease_desktop_gate",
            id_or_none(space_id) or "",
            {"desktop_enabled": self.is_space_desktop_enabled(space_id)},
        )

    # ------------------------------------------------------------ read
    def _row_to_lease(self, row: sqlite3.Row) -> ComputerLease:
        try:
            return self._row_to_lease_judged(row)
        except (ValueError, TypeError, KeyError) as exc:
            raise LeaseError("lease_corrupt",
                             "stored lease row is malformed") from exc

    def _row_to_lease_judged(self, row: sqlite3.Row) -> ComputerLease:
        return ComputerLease(
            computer_id=row["computer_id"], company_id=row["company_id"],
            space_id=row["space_id"], bot_id=row["bot_id"],
            backend_kind=row["backend_kind"],
            state=row["state"],
            lease_expires_at=row["lease_expires_at"],
            workspace_path=row["workspace_path"],
            browser_profile_id=row["browser_profile_id"],
            terminal_scope_id=row["terminal_scope_id"],
            fence=row["fence"], created_at=row["created_at"],
            updated_at=row["updated_at"],
            last_activity_at=row["last_activity_at"],
        )

    def get(self, computer_id: str) -> Optional[ComputerLease]:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM computer_leases WHERE computer_id = ?",
                (id_or_none(computer_id) or "",)).fetchone()
        return self._row_to_lease(row) if row else None

    def list_for_space(self, space_id: str) -> List[ComputerLease]:
        space = id_or_none(space_id)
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
        if computer_id:
            cid = _require_id(computer_id, "computer_invalid")
        else:
            cid = "cmp_" + uuid.uuid4().hex[:16]
        space_id = _require_id(space_id, "space_missing")
        if company_id:
            company_id = _require_id(company_id, "company_invalid")
        else:
            company_id = ""
        bot_id = _require_id(bot_id, "bot_invalid")
        backend_kind = _require_id(backend_kind, "backend_invalid")
        for _name, _val in (("workspace_path", workspace_path),
                            ("browser_profile_id", browser_profile_id),
                            ("terminal_scope_id", terminal_scope_id)):
            if optional_text_or_none(_val) is None:
                raise LeaseError(f"{_name}_invalid")
        ttl_ms = _ttl_ms(ttl_seconds)
        now = self._now()
        # Lock across snapshot -> verdict -> write so the verdict cannot
        # go stale between decision and persistence.
        with self._lock:
            existing = self.get(cid)
            space_leases = self.list_for_space(space_id)
            verdict = _decide(self._client, "lease_acquire",
                              space_id, {
                                  "company_id": company_id, "bot_id": bot_id,
                                  "backend_kind": backend_kind, "computer_id": cid,
                                  "switch": true_flag(switch),
                                  "now_ms": int(round(now * 1000)),
                                  "ttl_ms": ttl_ms,
                                  "desktop_enabled": self.is_space_desktop_enabled(space_id),
                                  "existing": existing._snapshot() if existing else None,
                                  "space_leases": [lease._snapshot() for lease in space_leases],
                              })
            release_ids = id_list_or_none(verdict.get("release_ids"))
            release_state = _verdict_state(verdict, "release_state")
            release_expires = _verdict_ms(verdict, "release_expires_at_ms")
            state = _verdict_state(verdict)
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            fence = _verdict_fence(verdict)
            kind = id_or_none(verdict.get("backend_kind"))
            if release_ids is None or kind is None:
                raise LeaseError("verdict_invalid")
            created = existing.created_at if existing else now
            with self._conn:
                for release_id in release_ids:
                    self._conn.execute(
                        "UPDATE computer_leases SET state = ?,"
                        " lease_expires_at = ?, updated_at = ?"
                        " WHERE computer_id = ?",
                        (release_state, release_expires, now, release_id))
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
                    (cid, company_id, space_id, bot_id, kind, state,
                     expires, workspace_path or "",
                     browser_profile_id or "", terminal_scope_id or "",
                     fence, created, now, now),
                )
        lease = self.get(cid)
        assert lease is not None
        return lease

    def _verdict_for(self, method: str, computer_id: str, space_id: str,
                     bot_id: str, extra: Optional[dict] = None) -> dict:
        computer_id = _require_id(computer_id, "computer_invalid")
        space_id = _require_id(space_id, "space_missing")
        bot_id = _require_id(bot_id, "bot_invalid")
        extra = dict(extra or {})
        if extra.get("fence") is not None:
            judged_fence = fence_or_none(extra["fence"])
            if judged_fence is None:
                raise LeaseError("fence_invalid")
            extra["fence"] = judged_fence
        lease = self.get(computer_id)
        params = {"bot_id": bot_id, "now_ms": self._now_ms(),
                  "lease": lease._snapshot() if lease else None}
        params.update(extra)
        return _decide(self._client, method, space_id, params)

    def renew(self, computer_id: str, *, space_id: str, bot_id: str,
              ttl_seconds: Optional[float] = None,
              fence: Optional[int] = None) -> ComputerLease:
        """Heartbeat; TS refuses expired/stale-fence renewal."""
        with self._lock:
            verdict = self._verdict_for(
                "lease_renew_decision", computer_id, space_id, bot_id, {
                    "fence": fence,
                    "ttl_ms": _ttl_ms(ttl_seconds)})
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            fence = _verdict_fence(verdict)
            now = self._now()
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET lease_expires_at = ?,"
                    " updated_at = ?, last_activity_at = ?"
                    " WHERE computer_id = ? AND fence = ?",
                    (expires, now, now, computer_id, fence))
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
            state = _verdict_state(verdict)
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (state, expires, self._now(), computer_id))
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
                    " WHERE computer_id = ?", (self._now(), computer_id))
        touched = self.get(computer_id)
        assert touched is not None
        return touched

    # ------------------------------------------------------- lifecycle
    def transition(self, computer_id: str, to_state: ComputerState, *,
                   space_id: str, bot_id: str) -> ComputerLease:
        with self._lock:
            verdict = self._verdict_for(
                "lease_transition", computer_id, space_id, bot_id,
                {"to_state": _verdict_state(
                    {"state": getattr(to_state, "value", to_state)})})
            state = _verdict_state(verdict)
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (state, self._now(), computer_id))
        moved = self.get(computer_id)
        assert moved is not None
        return moved

    def idle_sweep(self, *, idle_client=None, env=None,
                   idle_seconds: Optional[float] = None) -> List[str]:
        """TS decides which running computers are idle past threshold.

        Default: the lease core's system idle-sweep op (delegating to
        computer-idle.ts). An explicitly injected ``idle_client``
        (converged surface) decides per-lease via sleep_decision on
        the same TS idle core; ``idle_seconds`` maps onto
        SANDBOX_IDLE_MS there. Python only persists either verdict.
        """
        if idle_client is not None or env is not None:
            idle_client = self._idle_client(idle_client)
            if idle_seconds is not None:
                env = {**(env or {}),
                       "SANDBOX_IDLE_MS": str(_ttl_ms(idle_seconds))}
            now = self._now()
            now_ms = int(now * 1000)
            with self._lock:
                rows = self._conn.execute(
                    "SELECT * FROM computer_leases WHERE state = ?",
                    (ComputerState.RUNNING.value,)).fetchall()
                leases = [self._row_to_lease(row) for row in rows]
            swept: List[str] = []
            for lease in leases:
                decision = idle_client.sleep_decision(
                    lease.space_id,
                    {
                        "state": lease.state.value,
                        "providerRef": lease.computer_id,
                        "kind": lease.backend_kind,
                        "space_id": lease.space_id,
                        "updatedAtMs": int(lease.updated_at * 1000),
                        "runningSinceMs": None,
                        "runsOnUserMachine":
                            lease.backend_kind in LOCAL_DESKTOP_BACKEND_KINDS,
                        "billsWhileRunning": False,
                        "activeControl": False,
                        "allowanceUsed": False,
                        "holdingRunStatus": None,
                        "takeoverGraceEndsAtMs": None,
                        "backgroundWork": "idle",
                        "codingAgentActive": False,
                        "lastActivityAtMs": int(lease.last_activity_at * 1000),
                    },
                    env=env,
                    now_ms=now_ms,
                )
                if decision.get("action") != "sleep":
                    continue
                with self._lock, self._conn:
                    self._conn.execute(
                        "UPDATE computer_leases SET state = ?,"
                        " lease_expires_at = ?, updated_at = ?"
                        " WHERE computer_id = ? AND state = ?",
                        (ComputerState.SUSPENDED.value, now, now,
                         lease.computer_id, ComputerState.RUNNING.value))
                swept.append(lease.computer_id)
            return swept
        with self._lock:
            rows = self._conn.execute(
                "SELECT * FROM computer_leases").fetchall()
            verdict = _decide(self._client, "lease_idle_sweep", "", {
                "now_ms": self._now_ms(),
                "idle_ms": _ttl_ms(idle_seconds),
                "leases": [self._row_to_lease(r)._snapshot() for r in rows]})
            sweep_ids = id_list_or_none(verdict.get("sweep_ids"))
            state = _verdict_state(verdict)
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            if sweep_ids is None:
                raise LeaseError("verdict_invalid")
            now = self._now()
            with self._conn:
                for cid in sweep_ids:
                    self._conn.execute(
                        "UPDATE computer_leases SET state = ?,"
                        " lease_expires_at = ?, updated_at = ?"
                        " WHERE computer_id = ?",
                        (state, expires, now, cid))
        return sweep_ids

    def wake(self, computer_id: str, *, space_id: str, bot_id: str,
             idle_client=None,
             ttl_seconds: Optional[float] = None) -> ComputerLease:
        """Suspended/stopped/error -> running with a fresh lease (TS path).

        Default verdict is the lease core's lease_wake; an explicitly
        injected ``idle_client`` decides eligibility via the TS idle
        core's wake_decision (converged surface), then the registry
        transitions through the same TS lease core.
        """
        if idle_client is not None:
            lease = self.get(computer_id)
            if lease is None:
                raise LeaseError("not_found",
                                 f"no computer lease {computer_id}")
            if lease.space_id != space_id or lease.bot_id != bot_id:
                raise LeaseError("cross_space",
                                 "lease belongs to another Space/Bot")
            if lease.backend_kind in LOCAL_DESKTOP_BACKEND_KINDS:
                self.require_space_desktop(space_id)
            try:
                decision = idle_client.wake_decision(
                    space_id, lease.state.value,
                    computer_space_id=lease.space_id)
            except Exception as exc:
                if type(exc).__name__ == "IllegalTransitionError":
                    raise LeaseError(
                        "cannot_wake",
                        f"{lease.state.value} computer cannot wake") from exc
                raise
            if decision.get("action") == "boot":
                self.transition(computer_id, ComputerState.BOOTING,
                                space_id=space_id, bot_id=bot_id)
                self.transition(computer_id, ComputerState.RUNNING,
                                space_id=space_id, bot_id=bot_id)
            now = self._now()
            ttl = EXECUTION_LEASE_SECONDS if ttl_seconds is None \
                else ttl_seconds_or_none(ttl_seconds)
            if ttl is None:
                raise LeaseError("ttl_invalid")
            with self._lock, self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET lease_expires_at = ?,"
                    " fence = fence + 1, updated_at = ?,"
                    " last_activity_at = ? WHERE computer_id = ?",
                    (now + ttl, now, now, lease.computer_id))
            woken = self.get(lease.computer_id)
            assert woken is not None
            return woken
        with self._lock:
            verdict = self._verdict_for(
                "lease_wake", computer_id, space_id, bot_id, {
                    "ttl_ms": _ttl_ms(ttl_seconds),
                    "desktop_enabled":
                        self.is_space_desktop_enabled(space_id)})
            state = _verdict_state(verdict)
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            fence = _verdict_fence(verdict)
            now = self._now()
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, fence = ?, updated_at = ?,"
                    " last_activity_at = ? WHERE computer_id = ?",
                    (state, expires, fence, now, now, computer_id))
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
            state = _verdict_state(verdict)
            expires = _verdict_ms(verdict, "lease_expires_at_ms")
            with self._conn:
                self._conn.execute(
                    "UPDATE computer_leases SET state = ?,"
                    " lease_expires_at = ?, updated_at = ?"
                    " WHERE computer_id = ?",
                    (state, expires,
                     self._now(), old.computer_id))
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
    "EXECUTION_LEASE_SECONDS", "BOOT_CLAIM_STALE_SECONDS",
    "LOCAL_DESKTOP_BACKEND_KINDS",
    "is_abandoned_claim", "reset_default_registry",
]
