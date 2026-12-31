"""U1 — approval interface (human-sovereign escalation).

A command whose capability requires approval is escalated to a human via
:class:`ApprovalInterface`. By default nothing is granted; a human (or an
authorized approval channel) must explicitly grant. This mirrors the C-4 audited
grant pattern: the agent cannot self-approve a command that needs human
sovereignty. Granted approvals are one-shot (``consume``) so a single grant cannot
be replayed across commands.

What a grant is *for* (alignment: 授权时看到的目标 = 执行时的目标)
----------------------------------------------------------------
One-shot alone does not make a grant specific. A grant answers "may this
command run once", not "may THIS command, in THIS directory, with THESE
capabilities, run once". If the approval's identity omits a field that changes
what the command *does*, then one human decision silently covers a family of
different actions.

``HostCommandRequest`` carries seven fields. This module originally fingerprinted
only four of them -- command / adapter / use_shell / actor -- and left out
``cwd`` and ``capabilities_required``. Measured on the real broker path
(``HostCommandBroker`` calls :meth:`ApprovalInterface.granted_id_for` on the DEFER
branch), with a grant issued for ``rm report.txt`` in
``cwd=/home/alice/workspace`` requiring ``['fs.delete']``:

  ==========================  ===================================  ======
  re-submitted command        differs from what the human saw        verdict
  ==========================  ===================================  ======
  identical                                              (control)  allow
  same command, cwd=/etc/jarvis                       different dir  ALLOW
  same command, cwd=/                                          root      ALLOW
  same command, cwd=None                                     no dir      ALLOW
  + requires ['fs.delete','net.admin']                 MORE power    ALLOW
  requires ['net.admin'] only                           different cap  ALLOW
  ==========================  ===================================  ======

The last two are the sharp end: the human authorised deleting one file, and
the system ran a command carrying an administrative capability it never
approved. One-shot consumption did not help -- each row is a freshly issued
grant, and the escape is available for every one of them.

So the fingerprint now covers all seven fields, and capabilities are compared as
a **subset relation** rather than for equality: a command asking for more
capability than the grant covers is refused, because "the human approved
``fs.delete``" must not silently become "the human approved ``fs.delete`` and
``net.admin``". Equality would also pass here in the safe direction but would
wrongly refuse a *narrower* re-submission, which is the legitimate retry this
method exists to serve.

Durability (P0 F2)
------------------
Approvals used to be pure in-memory: a restart silently dropped both
pending requests and granted-but-unconsumed approvals, with no audit
evidence. ``ApprovalInterface(persist_path=...)`` (or
:meth:`ApprovalInterface.persistent`, the production default wired in
the broker / WorldInterface) stores every request in the unified
approval ledger -- the same SQLite file as the workflow store, in the
single ``workflow_approvals`` table (kind='host_command', B21
remainder convergence; the legacy ``host_command_approvals`` table is
migrated into it and dropped on first open, never dual-written).
Pending and granted-unconsumed approvals survive restart; grants are
consumed exactly once by a compare-and-swap UPDATE, so replay across
processes/restarts is refused by the database, not by memory.
Approvals expire (default 24h); an expired pending request cannot be
granted and an expired grant cannot be consumed. Every transition
(request / grant / deny / revoke / consume / expire / refused
self-approval) fires the audit hook; if the hook or the ledger write
fails, the transition does not take effect (fail-closed).
"""

from __future__ import annotations

import json
import logging
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, FrozenSet, Optional

from src.common.sqlite_connection import connect_sqlite
from src.common.approval_value import body_or_empty, host_summary_clean
from src.common.clock_value import wall_reading_or_none
from src.common.ttl_value import judged_ttl
from src.common.callback_value import hook_or_none, hook_or_raise
from src.common.owner_value import decider_allowed
from src.common.principal_names import principal_or_none
from src.common.shell_value import (
    actor_or_none, capabilities_or_none, command_or_none, id_or_none,
    max_seconds_or_none, optional_id_or_none, secret_names_judged,
    shell_flag, token_or_none)

from .models import HostCommandRequest

logger = logging.getLogger("jarvis.ai.host_command.approval")

DEFAULT_TTL_SECONDS = 24 * 3600.0

#: workflow_approvals.kind for host-command rows (single ledger).
HOST_COMMAND_KIND = "host_command"


class HostApprovalPersistError(RuntimeError):
    """Ledger/audit failure: the transition did not take effect (503)."""

    status_code = 503
    code = "host_approval_ledger_unavailable"

    def __init__(self, message: str = "host-command approval ledger unavailable") -> None:
        super().__init__(message)
        self.message = message


@dataclass
class HostCommandApprovalRequest:
    """A pending human-approval request for one host command."""

    approval_id: str
    reason: str
    request_summary: Dict[str, object]
    created_at: float = field(default_factory=time.time)
    # pending | granted | denied | revoked | consumed | expired
    status: str = "pending"
    expires_at: Optional[float] = None
    decided_by: Optional[str] = None
    decided_at: Optional[float] = None
    consumed_at: Optional[float] = None


def _capabilities(req: HostCommandRequest) -> FrozenSet[str]:
    """The capability set a request declares, as a comparable frozenset.

    A bare string is ONE capability, never its characters; garbage
    reads as an unmatchable sentinel so it can never be a subset
    of a real grant (shell-check 2026-12-26).
    """
    caps = capabilities_or_none(req.capabilities_required)
    if caps is None:
        return frozenset({"\x00invalid-capability"})
    return frozenset(caps)


def _effective_id(req: HostCommandRequest, field_name: str) -> str:
    """Space/Bot identity the executor will actually use.

    ``local_executor`` falls back to ``metadata`` when the field
    is empty, so the fingerprint must cover the effective value,
    not only the field (shell-check 2026-12-26).
    """
    value = getattr(req, field_name, "")
    if not value and isinstance(req.metadata, dict):
        value = req.metadata.get(field_name, "")
    judged = optional_id_or_none(value)
    return judged if judged is not None else "\x00invalid"


def _fingerprint(req: HostCommandRequest) -> Dict[str, object]:
    """Every field that changes what the command does.

    Beyond command/adapter/use_shell/actor/cwd/capabilities this
    covers source, effective Space/Bot, secret names and timeout:
    a grant for one Space/Bot/secret set must not run the same
    command string in another (shell-check 2026-12-26).
    """
    secrets = secret_names_judged(req.secret_names)
    if req.timeout_seconds is None:
        timeout: object = None
    else:
        judged_timeout = max_seconds_or_none(req.timeout_seconds)
        timeout = judged_timeout if judged_timeout is not None \
            else "\x00invalid"
    return {
        "command": req.command,
        "adapter": req.adapter,
        "use_shell": shell_flag(req.use_shell),
        "actor": req.actor,
        "cwd": req.cwd,
        "capabilities_required": sorted(_capabilities(req)),
        "source": req.source if token_or_none(req.source, 64) else "other",
        "space_id": _effective_id(req, "space_id"),
        "bot_key": _effective_id(req, "bot_key"),
        "secret_names": sorted(secrets) if secrets is not None
        else ["\x00invalid"],
        "timeout_seconds": timeout,
    }


def _same_request(summary: Dict[str, object], req: HostCommandRequest) -> bool:
    """True iff ``req`` is the *same* request the human was shown.

    Every field that can change what the command does participates. Omitting one
    is not a narrower check, it is a wider grant: see the module docstring for
    the measured rows that passed before ``cwd`` and ``capabilities_required``
    were included.

    ``capabilities_required`` is compared as "requested ⊆ granted", not for
    equality, so an escalation to *more* capability is refused while a narrower
    retry of the same command is still allowed.
    """
    fingerprint = _fingerprint(req)
    # Legacy summaries missing the newer fields read as the empty
    # identity: an old grant can still match the same no-Space /
    # no-secret request, but never a request that adds a Space,
    # Bot, secret or timeout the human never saw.
    defaults: Dict[str, object] = {
        "source": "owner_direct", "space_id": "", "bot_key": "",
        "secret_names": [], "timeout_seconds": None,
    }
    for key, value in fingerprint.items():
        if key == "capabilities_required":
            continue
        stored = summary.get(key, defaults.get(key))
        if key == "use_shell":
            stored = shell_flag(stored)
        if key == "secret_names":
            judged = secret_names_judged(stored)
            stored = sorted(judged) if judged is not None else ["\x00invalid"]
        if stored != value:
            return False
    # Authority: a command needing more capability than was approved is not
    # the command that was approved.
    granted_caps = capabilities_or_none(
        summary.get("capabilities_required"))
    granted_set = frozenset(granted_caps) if granted_caps is not None \
        else frozenset()
    if not _capabilities(req).issubset(granted_set):
        return False
    return True


def _default_audit_hook(event: Dict[str, Any]) -> None:
    """Production audit hook: audit kernel, principal = decider."""
    from src.kernels.audit import AuditEventType, AuditScope, get_audit_store

    get_audit_store().log_event(
        event_type=AuditEventType.HUMAN_SOVEREIGNTY_OVERRIDE,
        principal_id=str(event.get("by") or "system"),
        scope=AuditScope.L0,
        outcome=str(event.get("outcome") or "deny"),
        details={
            "action": f"host_command_approval.{event.get('event')}",
            "approval_id": event.get("approval_id"),
            "status": event.get("status"),
            "actor": event.get("actor"),
            "command": event.get("command"),
            "cwd": event.get("cwd"),
            "capabilities_required": event.get("capabilities_required"),
        },
    )


class ApprovalInterface:
    """Human-sovereign approval registry. Default: nothing granted.

    Bare ``ApprovalInterface()`` is in-memory (unit tests / hermetic
    harness). Production wiring uses :meth:`persistent` so pending
    requests and unconsumed grants survive restart in the unified
    SQLite approval ledger. ``audit_hook`` receives one dict per
    transition; persistent instances default to the audit kernel.
    """

    def __init__(
        self,
        persist_path: Any = None,
        *,
        ttl_seconds: float = DEFAULT_TTL_SECONDS,
        audit_hook: Optional[Callable[[Dict[str, Any]], None]] = None,
        now_fn: Optional[Callable[[], float]] = None,
    ) -> None:
        self._pending: Dict[str, HostCommandApprovalRequest] = {}
        self._granted: set = set()
        self._lock = threading.RLock()
        ttl = judged_ttl(ttl_seconds, high=30 * 86400.0)
        if ttl is None or ttl < 1.0:
            raise ValueError(
                'ttl_seconds must be finite, > 0 and <= 30 days')
        self._ttl = ttl
        self._now = now_fn if now_fn is not None else time.time
        if persist_path is not None and not isinstance(
                persist_path, (str, Path)):
            raise ValueError("persist_path must be a path")
        if persist_path is not None and not str(persist_path).strip():
            # approval-check-d: an empty path silently degraded to
            # in-memory (no durability, no audit) -- refuse instead.
            raise ValueError("persist_path must not be empty")
        self._persist_path: Optional[str] = (
            str(persist_path) if persist_path is not None else None
        )
        # hook-check: garbage audit hook refused at construction,
        # never silently stored to crash / skip audit later
        audit_hook = hook_or_raise(audit_hook, "audit_hook")
        if audit_hook is not None:
            self._audit_hook: Optional[Callable[[Dict[str, Any]], None]] = audit_hook
        elif self._persist_path:
            self._audit_hook = _default_audit_hook
        else:
            self._audit_hook = None
        if self._persist_path:
            self._load_persisted()

    @classmethod
    def persistent(cls, **kwargs: Any) -> "ApprovalInterface":
        """Production instance: unified ledger (workflow DB file)."""
        from src.workflow.store import default_workflow_path

        return cls(persist_path=default_workflow_path(), **kwargs)

    # -- ledger ----------------------------------------------------

    def _conn(self) -> sqlite3.Connection:
        # Ensure the single-ledger schema via WorkflowStore (its
        # migrations own workflow_approvals), then use a short-lived
        # connection for CAS writes, as the ai-gate ledger does.
        from src.workflow.store import WorkflowStore

        path = Path(self._persist_path or "")
        path.parent.mkdir(parents=True, exist_ok=True)
        if getattr(self, "_ledger_store", None) is None:
            self._ledger_store = WorkflowStore(str(path))
        conn = connect_sqlite(str(path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        self._migrate_legacy_host_table(conn)
        return conn

    @staticmethod
    def _migrate_legacy_host_table(conn: sqlite3.Connection) -> None:
        """Move legacy host_command_approvals rows into
        workflow_approvals (kind='host_command') and drop the old
        table, in one transaction. INSERT OR IGNORE: a row already
        migrated (same approval_id) wins; status vocabulary
        (pending/granted/denied/revoked/consumed/expired) is kept
        verbatim -- it is this authority's state machine, and the
        workflow engine/store refuse to decide these rows directly.
        """
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table'"
            " AND name='host_command_approvals'").fetchone()
        if not exists:
            return
        rows = conn.execute(
            "SELECT approval_id, reason, summary_json, status,"
            " created_at, expires_at, decided_by, decided_at, consumed_at"
            " FROM host_command_approvals").fetchall()
        skipped = 0
        for row in rows:
            # approval-check-d: one bad legacy row never bricks the
            # ledger and container fields never str()-repr into
            # title/submitted_by; summary is whitelist-cleaned.
            if id_or_none(row[0]) is None:
                skipped += 1
                continue
            raw_summary = row[2] if isinstance(row[2], str) else ""
            try:
                summary = json.loads(raw_summary[:524288] or "{}")
            except ValueError:
                summary = {}
            summary = host_summary_clean(summary)
            actor = summary["actor"]
            command = summary["command"]

            def _num(v):
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    return None
                f = float(v)
                return f if f == f and abs(f) != float("inf") else None
            created = _num(row[4]) or 0.0
            decided = _num(row[7])
            conn.execute(
                "INSERT OR IGNORE INTO workflow_approvals"
                " (approval_id, run_id, step_id, node_id, def_id, title,"
                "  operation, reason, approvers_json, status, submitted_by,"
                "  owner_account_id, decided_by, comment, created_at,"
                "  expires_at, decided_at, updated_at, kind, proposer,"
                "  action_text, source, ref_id, space_id, agent_id,"
                "  summary_json, consumed_at)"
                " VALUES (?,'','','','host-command',?,?,?,'[]',?,?, '',?,"
                "         '',?,?,?,?, 'host_command',?,?, 'host_command',"
                "         '','',?,?,?)",
                (row[0], command, summary["adapter"],
                 body_or_empty(row[1]) if isinstance(row[1], str) else "",
                 row[3] if row[3] in ("pending", "granted", "denied",
                                      "revoked", "consumed", "expired")
                 else "pending", actor,
                 principal_or_none(row[6]) or "", created, _num(row[5]),
                 decided, decided or created, actor, command, actor,
                 json.dumps(summary, ensure_ascii=False), _num(row[8])),
            )
        # Stock bad rows are not deleted here (Hughes-approved
        # deletion needs backup+list+CI-green round): keep the
        # legacy table while any row could not migrate.
        if not skipped:
            conn.execute("DROP TABLE host_command_approvals")
        conn.commit()

    def _load_persisted(self) -> None:
        with self._lock:
            try:
                with self._conn() as conn:
                    rows = conn.execute(
                        "SELECT * FROM workflow_approvals WHERE kind=?",
                        (HOST_COMMAND_KIND,),
                    ).fetchall()
            except Exception as exc:  # noqa: BLE001
                # Fail-closed: a ledger we cannot read must not look
                # like "nothing pending, nothing granted" while a
                # grant may exist. Refuse to start deciding.
                raise HostApprovalPersistError(
                    "host-command approval ledger unreadable"
                ) from exc
            self._pending = {}
            self._granted = set()
            for row in rows:
                # Stored garbage never mints a decidable/granted
                # approval and never crashes the ledger load
                # (shell-check 2026-12-26).
                if id_or_none(row["approval_id"]) is None:
                    continue
                if row["status"] not in (
                        "pending", "granted", "denied", "revoked",
                        "consumed", "expired"):
                    continue
                raw_summary = row["summary_json"]
                if not isinstance(raw_summary, str) \
                        or len(raw_summary) > 524288:
                    raw_summary = "{}"
                try:
                    summary = json.loads(raw_summary or "{}")
                except ValueError:
                    summary = {}
                summary = host_summary_clean(summary)

                def _epoch(value):
                    if isinstance(value, bool) or not isinstance(
                            value, (int, float)):
                        return None
                    number = float(value)
                    return number if number == number and abs(
                        number) != float("inf") else None
                expires = _epoch(row["expires_at"])
                ar = HostCommandApprovalRequest(
                    approval_id=row["approval_id"],
                    reason=body_or_empty(row["reason"])
                    if isinstance(row["reason"], str) else "",
                    request_summary=summary,
                    created_at=_epoch(row["created_at"]) or 0.0,
                    status=row["status"],
                    # Garbage expiry on a live row reads expired.
                    expires_at=expires if expires is not None else (
                        0.0 if row["expires_at"] is not None else None),
                    decided_by=principal_or_none(row["decided_by"]),
                    decided_at=_epoch(row["decided_at"]),
                    consumed_at=_epoch(row["consumed_at"]),
                )
                self._pending[ar.approval_id] = ar
                if ar.status == "granted":
                    self._granted.add(ar.approval_id)
            self._expire_overdue_locked()

    def _refresh_locked(self) -> None:
        """Re-read the ledger (DB is truth across processes/sessions).

        This is what makes revocation effective for an already-running
        session: a grant revoked elsewhere disappears here before the
        next ``granted_id_for`` / ``consume`` check.
        """
        if self._persist_path:
            self._load_persisted()

    def _audit(self, event: str, ar: HostCommandApprovalRequest, by: str, outcome: str) -> None:
        if self._audit_hook is None:
            return
        hook = hook_or_none(self._audit_hook)
        if hook is None:
            # tampered hook: audit must fail closed, never skip
            raise HostApprovalPersistError(
                f"host-command approval audit failed for {ar.approval_id}"
            )
        clean = host_summary_clean(ar.request_summary)
        payload = {
            "event": event,
            "approval_id": ar.approval_id,
            "status": ar.status,
            "by": principal_or_none(by) or "system",
            "outcome": outcome,
            "actor": clean["actor"],
            "command": clean["command"],
            "cwd": clean["cwd"],
            "capabilities_required": clean["capabilities_required"],
        }
        try:
            hook(payload)
        except Exception:  # noqa: BLE001
            raise HostApprovalPersistError(
                f"host-command approval audit failed for {ar.approval_id}"
            ) from None

    def _now_or_none(self) -> Optional[float]:
        # Security surface: garbage injected clock fails closed
        # (clock-check-b; confirm.py precedent), never issues or
        # grants on a NaN/negative/bool wall clock.
        return wall_reading_or_none(self._now)

    def _is_expired(self, ar: HostCommandApprovalRequest) -> bool:
        from src.common.expiry import epoch_expired

        now = self._now_or_none()
        if now is None:
            return True
        return epoch_expired(ar.expires_at, now=now)

    def _expire_overdue_locked(self) -> None:
        for ar in list(self._pending.values()):
            if ar.status in ("pending", "granted") and self._is_expired(ar):
                if self._persist_path:
                    try:
                        with self._conn() as conn:
                            conn.execute(
                                "UPDATE workflow_approvals SET status='expired',"
                                " updated_at=?"
                                " WHERE approval_id=? AND kind=?"
                                " AND status IN ('pending','granted')",
                                (self._now_or_none() or ar.expires_at,
                                 ar.approval_id,
                                 HOST_COMMAND_KIND),
                            )
                            conn.commit()
                    except Exception:  # noqa: BLE001 - expiry still enforced in memory
                        logger.warning(
                            "host approval expire persist failed: %s",
                            ar.approval_id,
                        )
                ar.status = "expired"
                self._granted.discard(ar.approval_id)
                # Expiry audit is best-effort: the safe direction
                # (refusing) must not depend on the audit sink.
                try:
                    self._audit("expired", ar, "system", "deny")
                except HostApprovalPersistError:
                    logger.warning("host approval expire audit failed: %s", ar.approval_id)

    def _transition_locked(
        self,
        ar: HostCommandApprovalRequest,
        *,
        from_statuses: tuple,
        to_status: str,
        by: str,
        outcome: str,
        event: str,
    ) -> bool:
        """CAS transition: audit first, ledger CAS, then memory.

        Returns False when the current status does not allow the
        transition (already decided / consumed / expired / revoked).
        Raises HostApprovalPersistError when audit or ledger fails --
        in that case memory is not advanced (fail-closed).
        """
        if ar.status not in from_statuses:
            return False
        if to_status in ("granted",) and self._is_expired(ar):
            self._expire_overdue_locked()
            return False
        now = self._now_or_none()
        if now is None:
            return False
        # Audit evidence before state (same order as ai gate).
        probe = HostCommandApprovalRequest(
            approval_id=ar.approval_id, reason=ar.reason,
            request_summary=ar.request_summary, created_at=ar.created_at,
            status=to_status, expires_at=ar.expires_at,
        )
        self._audit(event, probe, by, outcome)
        if self._persist_path:
            placeholders = ",".join("?" for _ in from_statuses)
            try:
                with self._conn() as conn:
                    cursor = conn.execute(
                        "UPDATE workflow_approvals SET status=?,"
                        " decided_by=?, decided_at=?, updated_at=?"
                        + (", consumed_at=?" if to_status == "consumed" else "")
                        + f" WHERE approval_id=? AND kind=?"
                        f" AND status IN ({placeholders})"
                        + (" AND (expires_at IS NULL OR expires_at>?)"
                           if to_status in ("granted", "consumed") else ""),
                        (
                            (to_status, by, now, now, now, ar.approval_id)
                            if to_status == "consumed"
                            else (to_status, by, now, now, ar.approval_id)
                        )
                        + (HOST_COMMAND_KIND,)
                        + tuple(from_statuses)
                        + ((now,) if to_status in ("granted", "consumed") else ()),
                    )
                    if cursor.rowcount != 1:
                        conn.rollback()
                        self._refresh_locked()
                        return False
                    conn.commit()
            except HostApprovalPersistError:
                raise
            except Exception as exc:  # noqa: BLE001
                raise HostApprovalPersistError(
                    f"host-command approval {ar.approval_id} persist failed"
                ) from exc
        ar.status = to_status
        ar.decided_by = by
        ar.decided_at = now
        if to_status == "consumed":
            ar.consumed_at = now
        if to_status == "granted":
            self._granted.add(ar.approval_id)
        else:
            self._granted.discard(ar.approval_id)
        return True

    def _decider_allowed(self, ar: HostCommandApprovalRequest, by: str) -> bool:
        """No self-approval: the requesting actor cannot decide its own
        sensitive command; only a human principal (or a decider
        distinct from the requester) may grant/deny/revoke."""
        return decider_allowed(ar.request_summary.get("actor"), by)

    # -- public API --------------------------------------------------

    def request(self, req: HostCommandRequest, reason: str) -> HostCommandApprovalRequest:
        # Shape judgement before any audit/ledger write: garbage
        # capabilities/secrets/identity never become an approval
        # a human could grant (shell-check 2026-12-26).
        if command_or_none(req.command) is None or not req.command.strip() \
                or actor_or_none(req.actor) is None \
                or token_or_none(req.adapter, 64) is None \
                or capabilities_or_none(req.capabilities_required) is None \
                or secret_names_judged(req.secret_names) is None \
                or _effective_id(req, "space_id") == "\x00invalid" \
                or _effective_id(req, "bot_key") == "\x00invalid" \
                or (req.timeout_seconds is not None
                    and max_seconds_or_none(req.timeout_seconds) is None) \
                or not isinstance(reason, str) or len(reason) > 2000:
            raise ValueError("host-command approval request shape invalid")
        with self._lock:
            now = self._now_or_none()
            if now is None:
                raise ValueError("clock_invalid")
            ar = HostCommandApprovalRequest(
                approval_id=f"approval-{uuid.uuid4().hex[:12]}",
                reason=reason,
                # Fingerprint ALL of the request: a summary that omits a
                # behavioural field is a wider grant than the human gave.
                request_summary=_fingerprint(req),
                created_at=now,
                expires_at=now + self._ttl,
            )
            # Ledger first, memory second: a request that could not be
            # persisted does not exist (fail-closed, 503 semantics).
            self._audit("requested", ar, str(req.actor or "system"), "deny")
            if self._persist_path:
                try:
                    with self._conn() as conn:
                        actor = str(ar.request_summary.get("actor") or "")
                        command = str(ar.request_summary.get("command") or "")
                        conn.execute(
                            "INSERT INTO workflow_approvals"
                            " (approval_id, run_id, step_id, node_id, def_id,"
                            "  title, operation, reason, approvers_json,"
                            "  status, submitted_by, owner_account_id,"
                            "  decided_by, comment, created_at, expires_at,"
                            "  decided_at, updated_at, kind, proposer,"
                            "  action_text, source, ref_id, space_id,"
                            "  agent_id, summary_json, consumed_at)"
                            " VALUES (?,'','','','host-command',?,?,?,'[]',"
                            "         ?,?,'','','',?,?,NULL,?,"
                            "         'host_command',?,?,'host_command','','',"
                            "         ?,?,NULL)",
                            (
                                ar.approval_id, command,
                                str(ar.request_summary.get("adapter") or ""),
                                ar.reason, ar.status, actor,
                                ar.created_at, ar.expires_at, ar.created_at,
                                actor, command, actor,
                                json.dumps(ar.request_summary,
                                           ensure_ascii=False),
                            ),
                        )
                        conn.commit()
                except Exception as exc:  # noqa: BLE001
                    raise HostApprovalPersistError(
                        "host-command approval request persist failed"
                    ) from exc
            self._pending[ar.approval_id] = ar
            return self._copy(ar)

    def grant(self, approval_id: str, by: str = "human") -> bool:
        # principal-check-b: canonical decider only; garbage by
        # never transitions and never lands in decided_by/audit.
        judged_by = principal_or_none(by)
        if judged_by is None:
            return False
        by = judged_by
        with self._lock:
            self._refresh_locked()
            if id_or_none(approval_id) is None:
                return False
            ar = self._pending.get(approval_id)
            if ar is None:
                return False
            if not self._decider_allowed(ar, by):
                try:
                    self._audit("self_approval_refused", ar, by, "deny")
                except HostApprovalPersistError:
                    pass
                return False
            return self._transition_locked(
                ar, from_statuses=("pending",), to_status="granted",
                by=by, outcome="allow", event="granted",
            )

    def deny(self, approval_id: str, by: str = "human") -> bool:
        # principal-check-b: canonical decider only; garbage by
        # never transitions and never lands in decided_by/audit.
        judged_by = principal_or_none(by)
        if judged_by is None:
            return False
        by = judged_by
        with self._lock:
            self._refresh_locked()
            if id_or_none(approval_id) is None:
                return False
            ar = self._pending.get(approval_id)
            if ar is None:
                return False
            if not self._decider_allowed(ar, by):
                return False
            return self._transition_locked(
                ar, from_statuses=("pending", "granted"), to_status="denied",
                by=by, outcome="deny", event="denied",
            )

    def revoke(self, approval_id: str, by: str = "human") -> bool:
        """Revoke a pending/granted approval; old sessions re-read the
        ledger before matching, so a revoked grant stops working
        immediately (no stale in-memory grant)."""
        # approval-check-c: same canonical decider as grant/deny;
        # garbage by never transitions or lands in decided_by.
        judged_by = principal_or_none(by)
        if judged_by is None:
            return False
        by = judged_by
        with self._lock:
            self._refresh_locked()
            if id_or_none(approval_id) is None:
                return False
            ar = self._pending.get(approval_id)
            if ar is None:
                return False
            if not self._decider_allowed(ar, by):
                return False
            return self._transition_locked(
                ar, from_statuses=("pending", "granted"), to_status="revoked",
                by=by, outcome="deny", event="revoked",
            )

    def is_granted(self, approval_id: str) -> bool:
        with self._lock:
            self._refresh_locked()
            if id_or_none(approval_id) is None:
                return False
            ar = self._pending.get(approval_id)
            return bool(
                ar is not None
                and ar.status == "granted"
                and not self._is_expired(ar)
                and approval_id in self._granted
            )

    def granted_id_for(self, req: HostCommandRequest) -> Optional[str]:
        """Return the id of a *granted* approval matching ``req``, else ``None``.

        Matching is by the full request fingerprint captured at request
        time -- command / adapter / use_shell / actor / cwd, plus
        ``capabilities_required`` as a subset check. Anything that
        differs in what the command *does* is a new command and needs
        a new approval; see :func:`_same_request` and the module
        docstring for the measured rows that this excludes. Expired,
        revoked, denied or already-consumed grants never match, and
        the ledger is re-read first so revocation by another session
        takes effect here.
        """
        with self._lock:
            self._refresh_locked()
            for approval_id in list(self._granted):
                if id_or_none(approval_id) is None:
                    continue
                ar = self._pending.get(approval_id)
                if ar is None or ar.status != "granted" or self._is_expired(ar):
                    continue
                if _same_request(ar.request_summary, req):
                    return approval_id
            return None

    def consume(self, approval_id: str) -> bool:
        """One-shot use: returns True once, then invalidates the grant.

        The ledger CAS (granted -> consumed) is the guarantee: a
        second consume -- same process, another session, or after
        restart -- finds status != granted and is refused.
        """
        with self._lock:
            self._refresh_locked()
            if id_or_none(approval_id) is None:
                return False
            ar = self._pending.get(approval_id)
            if ar is None:
                return False
            return self._transition_locked(
                ar, from_statuses=("granted",), to_status="consumed",
                by=principal_or_none(ar.decided_by) or "human", outcome="allow",
                event="consumed",
            )

    @staticmethod
    def _copy(ar: HostCommandApprovalRequest) -> HostCommandApprovalRequest:
        # approval-check-d: callers get a copy -- mutating the
        # returned object/summary must never mint a grant or rewrite
        # the fingerprint the human approved.
        import copy as _copy_mod
        return _copy_mod.deepcopy(ar)

    def pending(self) -> Dict[str, HostCommandApprovalRequest]:
        with self._lock:
            self._refresh_locked()
            return {k: self._copy(v) for k, v in self._pending.items()}
