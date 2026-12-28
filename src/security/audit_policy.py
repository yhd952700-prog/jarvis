"""DEPRECATED — RETIRED 2026-11-12 (jarvis-0.4.6-big).

Audit Kernel — Full audit trail with hash chain integrity (VOLATILE / IN-MEMORY ONLY / NON-AUTHORITATIVE)

Do NOT use for new code: the only authoritative audit is ``src/kernels/audit``
(SQLite + hash chain). This module is kept ONLY because tests import its
``AuditKernel`` directly; its runtime callers have been rewired to the
mainline (see ``src/kernels/plugin/__init__.py::audit_log``).

WARNING — VOLATILE, IN-MEMORY ONLY, NON-AUTHORITATIVE:
    The Audit Kernel (HC-10) holds entries in ``self._entries`` ONLY. There is
    NO persistence layer: all entries are lost on process restart, and the chain
    is NOT backed by the authoritative AuditStore (src.kernels.audit, HC-01).
    This module is therefore NOT the authoritative source of audit evidence.
    Durable, tamper-evident audit lives in src.kernels.audit (HC-01), whose
    runtime chain-of-custody integrity is currently UNVERIFIED. Do NOT treat
    this kernel's output as audit-grade evidence. The ``dropped_count`` and
    ``high_water_mark`` counters are telemetry, not evidence.

The Audit Kernel provides complete audit logging for all security-relevant
events across every kernel in the system. Each entry is cryptographically
linked via a hash chain to ensure tamper evidence.

依据 Definition Lock §114: Audit Kernel 必须能够
- log(event_type, principal_id, permission, scope, result, reason)
- verify_integrity() → bool — verify complete hash chain
- query(filter_principal=None, filter_scope=None, filter_since=None)
- Export audit reports for compliance
- Correlation ID propagation across all kernel boundaries
"""
from __future__ import annotations

import collections
import json
import logging
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from enum import Enum
from dataclasses import dataclass, field
from src.common.audit_value import (
    MAX_ID,
    details_copy_or_none,
    enum_or_none,
    optional_token_or_none,
    text_or_none,
    token_or_none,
)
from src.common.hash_chain import HASH_ALGORITHMS as _CHAIN_HASH_ALGORITHMS
from src.security.hwm_counter import HwmSaveMixin
from src.security.persistence_health import (
    ALERTING_STATES,
    PersistenceHealthMixin,
    unaccounted_loss,
)

logger = logging.getLogger(__name__)


class AuditPolicyEventType(str, Enum):
    """Predefined audit event types matching kernel operations."""
    RBAC_CHECK = "rbac_check"
    ABAC_CHECK = "abac_check"
    ACCESS_DECISION = "access_decision"
    ROLE_GRANT = "role_grant"
    ROLE_REVOKE = "role_revoke"
    IDENTITY_CREATE = "identity_create"
    IDENTITY_GRANT = "identity_grant"
    IDENTITY_REVOKE = "identity_revoke"
    MEMORY_STORE = "memory_store"
    MEMORY_RECALL = "memory_recall"
    EXECUTION_PLAN = "execution_plan"
    EXECUTION_TRIGGER = "execution_trigger"
    RESOURCE_ALLOCATE = "resource_allocate"
    RESOURCE_RELEASE = "resource_release"
    POLICY_MANAGE = "policy_manage"
    EVALUATION_RUN = "evaluation_run"
    KERNEL_IMPLEMENT = "kernel_implement"
    KERNEL_STATUS_CHANGE = "kernel_status_change"
    SYSTEM_BOOT = "system_boot"
    SYSTEM_SHUTDOWN = "system_shutdown"


@dataclass
class AuditPolicyEntry:
    """Single audit log entry with hash chain linkage."""
    id: str
    timestamp: datetime
    event_type: AuditPolicyEventType
    principal_id: str
    permission: Optional[str]
    scope: str
    result: str
    reason: str
    correlation_id: str
    prev_hash: str = ""
    hash: str = ""
    #: P0-8c: which algorithm produced ``hash``, so the entry says how to
    #: verify itself instead of relying on a hard-coded sha256. NOTE: it is not
    #: part of ``chain_data``, so adding it changed no existing hash.
    hash_alg: str = "sha256"
    metadata: Dict[str, Any] = field(default_factory=dict)
    #: D21 / HC-10 — canon-version LABEL / contract selector. It IS part of the
    #: canonical form (so a future version change is detectable), but it confers
    #: NO durability or authority on the chain: this kernel is volatile and
    #: non-authoritative (see module docstring).
    canon_version: str = "CURRENT"

    def __post_init__(self) -> None:
        # Shape judgement (audit-check-b): list principal/scope
        # and string event_type rode into the chain; stats then
        # crashed on .value.  Exact value strings normalize.
        judged_type = enum_or_none(self.event_type, AuditPolicyEventType)
        judged_id = token_or_none(self.id, MAX_ID)
        judged_principal = token_or_none(self.principal_id, MAX_ID)
        judged_scope = token_or_none(self.scope)
        judged_result = token_or_none(self.result)
        judged_reason = text_or_none(self.reason, 1024)
        judged_corr = token_or_none(self.correlation_id, MAX_ID)
        judged_metadata = details_copy_or_none(self.metadata)
        ok_perm, judged_perm = optional_token_or_none(self.permission, 256)
        # Chain hashes are exact sha256 hex; the token secret-shape
        # gate intermittently refuses such digests, breaking the
        # chain at a random entry.  Exact digest shape passes as
        # itself; genesis/empty/other tokens keep token judgement.

        def _hash_field(value):
            if value == "":
                return True, ""
            if type(value) is str and len(value) == 64 and all(
                    ch in "0123456789abcdef" for ch in value):
                return True, value
            return optional_token_or_none(value, 256)
        ok_prev, judged_prev = _hash_field(self.prev_hash)
        ok_hash, judged_hash = _hash_field(self.hash)
        # hash_alg/canon_version judged too (policy-check-d): a
        # container alg crashed compute_hash unhashable, a
        # container/oversized canon rode the chain verbatim.
        judged_alg = token_or_none(self.hash_alg, 64)
        judged_canon = token_or_none(self.canon_version, 64)
        if judged_type is None or judged_id is None \
                or judged_principal is None or judged_scope is None \
                or judged_result is None or judged_reason is None \
                or judged_corr is None or judged_metadata is None \
                or not ok_perm or not ok_prev or not ok_hash \
                or judged_alg not in _CHAIN_HASH_ALGORITHMS \
                or judged_canon is None \
                or not isinstance(self.timestamp, datetime):
            raise ValueError("audit entry shape invalid")
        self.hash_alg, self.canon_version = judged_alg, judged_canon
        self.event_type, self.id = judged_type, judged_id
        self.principal_id, self.scope = judged_principal, judged_scope
        self.result, self.reason = judged_result, judged_reason
        self.correlation_id, self.metadata = judged_corr, judged_metadata
        self.permission = judged_perm
        self.prev_hash = judged_prev or ""
        self.hash = judged_hash or ""

    def compute_hash(self) -> str:
        """Compute the cryptographic hash for this entry, chaining to previous."""
        judged_type = enum_or_none(self.event_type, AuditPolicyEventType)
        metadata = details_copy_or_none(self.metadata)
        if judged_type is None or metadata is None \
                or not isinstance(self.timestamp, datetime):
            raise ValueError("audit entry shape invalid")
        et = judged_type.value

        chain_data = {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "event_type": et,
            "principal_id": self.principal_id,
            "permission": self.permission,
            "scope": self.scope,
            "result": self.result,
            "reason": self.reason,
            "correlation_id": self.correlation_id,
            "prev_hash": self.prev_hash,
            "metadata": metadata,
            "canon_version": self.canon_version,
        }
        chain_string = json.dumps(chain_data, sort_keys=True, separators=(",", ":"))
        # P0-8c: dispatch on the entry's DECLARED algorithm. An unknown
        # declaration fails closed (raises) -- never a silent sha256 fallback.
        fn = (_CHAIN_HASH_ALGORITHMS.get(self.hash_alg)
              if isinstance(self.hash_alg, str) else None)
        if fn is None:
            # Never echo the declared alg (policy-check-d): a
            # tampered container/secret value stays out of errors.
            raise ValueError("unknown hash algorithm")
        return fn(chain_string.encode("utf-8"))

    def set_hash(self) -> None:
        """Set this entry's hash after computing it."""
        self.hash = self.compute_hash()


class AuditKernel(HwmSaveMixin, PersistenceHealthMixin):
    """Audit kernel with hash-chain integrity and query capabilities.

    WARNING — VOLATILE / IN-MEMORY ONLY / NON-AUTHORITATIVE (HC-10):
        Entries live in ``self._entries`` only; there is NO persistence layer, so
        all entries are lost on restart and the chain is NOT backed by the
        authoritative AuditStore (src.kernels.audit, HC-01). This kernel is NOT
        the authoritative audit source. Durable, tamper-evident audit is
        src.kernels.audit (HC-01), whose runtime integrity is currently
        UNVERIFIED. Do not treat this kernel's output as audit-grade evidence.
        The ``dropped_count`` and ``high_water_mark`` counters are telemetry, not
        evidence.
    """

    _persistence_buffer_attr = "_entries"

    def __init__(self, hwm_path: Optional[str] = None):
        # D19: bounded ring buffer -> old entries evicted (telemetry, not evidence).
        self._entries: collections.deque = collections.deque(maxlen=10000)
        self._lock = threading.RLock()
        self._dropped_count = 0
        # HWM telemetry file. None => disabled (default for direct construction;
        # the production singleton may set a real path). Counter-only, never a
        # trust input.
        self._hwm_path = hwm_path if hwm_path is not None else os.environ.get("AUDIT_HWM_PATH")
        self._entries_ever_written = self._load_hwm()
        # D19-A+: baseline of the HWM as loaded at construction. Only entries
        # written from here on can be reconciled against this process's own
        # eviction counter; without it, every restart would re-report the
        # previous process's evictions as unexplained loss. See
        # :mod:`src.security.persistence_health`.
        self._hwm_at_epoch_start = self._entries_ever_written

    def log(
        self,
        event_type: AuditPolicyEventType,
        principal_id: str,
        permission: Optional[str] = None,
        scope: str = "L1",
        result: str = "unknown",
        reason: str = "",
        correlation_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditPolicyEntry:
        """Log an audit event with full chain linkage."""
        judged_type = enum_or_none(event_type, AuditPolicyEventType)
        if judged_type is None:
            raise ValueError("audit entry shape invalid")
        if reason is None or reason == "":
            reason = f"{judged_type.value} event processed"
        with self._lock:
            if correlation_id is None:
                correlation_id = str(uuid.uuid4())[:8]

            # Compute prev_hash: if this is the first entry, use genesis; otherwise chain
            if not self._entries:
                prev_hash = "genesis_hash_0"
            else:
                prev_hash = self._entries[-1].hash

            entry = AuditPolicyEntry(
                id=str(uuid.uuid4())[:16],
                timestamp=datetime.now(timezone.utc),
                event_type=judged_type,
                principal_id=principal_id,
                permission=permission,
                scope=scope,
                result=result,
                reason=reason,
                correlation_id=correlation_id,
                prev_hash=prev_hash,
                metadata=metadata,
            )

            entry.set_hash()

            # D19: ring eviction -> if full, the append drops the oldest entry.
            # Count it as dropped (telemetry) so loss is observable.
            if len(self._entries) == self._entries.maxlen:
                self._dropped_count += 1
            self._entries.append(entry)

            self._entries_ever_written += 1
            if self._hwm_path is not None:
                self._save_hwm()

            return entry

    # ------------------------------------------------------------------
    # D19: high-water-mark (HWM) telemetry (counter-only, fail-open).
    # ------------------------------------------------------------------

    @property
    def dropped_count(self) -> int:
        """Number of entries evicted from the ring buffer (telemetry, not evidence)."""
        return self._dropped_count

    @property
    def high_water_mark(self) -> int:
        """Monotonic count of entries ever written (survives restart via HWM file)."""
        return self._entries_ever_written

    # ------------------------------------------------------------------
    # D19-A+: persistence-health accounting (telemetry, NOT evidence)
    # ------------------------------------------------------------------
    def verify_integrity(self) -> Tuple[bool, Optional[str]]:
        """Verify complete hash chain integrity.

        Returns (is_valid, broken_entry_id) — if invalid, returns the first
        entry where the hash chain breaks.
        """
        with self._lock:
            if not self._entries:
                return True, None

            for i, entry in enumerate(self._entries):
                # Recompute hash and compare
                try:
                    recomputed = entry.compute_hash()
                except (ValueError, TypeError, AttributeError):
                    # P0-8c: an entry declaring an algorithm this build cannot
                    # perform is UNVERIFIABLE -- fail closed, never assume sha256.
                    return False, entry.id
                if entry.hash != recomputed:
                    return False, entry.id

                # Verify chain linkage: each entry's prev_hash must match
                # the previous entry's hash (except first entry)
                if i > 0:
                    expected_prev = self._entries[i - 1].hash
                    if entry.prev_hash != expected_prev:
                        return False, entry.id

            return True, None

    def query(
        self,
        filter_principal: Optional[str] = None,
        filter_scope: Optional[str] = None,
        filter_since: Optional[datetime] = None,
        filter_until: Optional[datetime] = None,
        event_types: Optional[List[AuditPolicyEventType]] = None,
    ) -> List[AuditPolicyEntry]:
        """Query audit entries with flexible filtering."""
        # Filter judgement (audit-check-b): None means no
        # filter; empty string / empty type list are real
        # filters matching nothing, never everything.
        if filter_principal is not None and not isinstance(filter_principal, str):
            raise ValueError("audit query shape invalid")
        if filter_scope is not None and not isinstance(filter_scope, str):
            raise ValueError("audit query shape invalid")
        for bound in (filter_since, filter_until):
            if bound is not None and not isinstance(bound, datetime):
                raise ValueError("audit query shape invalid")
        judged_types = None
        if event_types is not None:
            if isinstance(event_types, (str, AuditPolicyEventType)) or not isinstance(
                    event_types, (list, tuple)):
                raise ValueError("audit query shape invalid")
            judged_types = []
            for item in event_types:
                judged = enum_or_none(item, AuditPolicyEventType)
                if judged is None:
                    raise ValueError("audit query shape invalid")
                judged_types.append(judged)
        with self._lock:
            results = []
            for entry in self._entries:
                if filter_principal is not None \
                        and entry.principal_id != filter_principal:
                    continue
                if filter_scope is not None and entry.scope != filter_scope:
                    continue
                if filter_since is not None and entry.timestamp < filter_since:
                    continue
                if filter_until is not None and entry.timestamp > filter_until:
                    continue
                if judged_types is not None and entry.event_type not in judged_types:
                    continue
                results.append(entry)

            # Return sorted by timestamp descending (newest first)
            return sorted(results, key=lambda e: e.timestamp, reverse=True)

    def get_correlation_path(self, correlation_id: str) -> List[AuditPolicyEntry]:
        """Get all entries sharing a correlation ID (cross-kernel trace)."""
        judged = token_or_none(correlation_id, MAX_ID)
        if judged is None:
            return []
        with self._lock:
            return [
                e for e in self._entries
                if e.correlation_id == judged
            ]

    def stats(self) -> Dict[str, Any]:
        """Get audit kernel statistics."""
        with self._lock:
            total = len(self._entries)

            by_type: Dict[str, int] = {}
            by_result: Dict[str, int] = {}
            by_scope: Dict[str, int] = {}
            by_principal: Dict[str, int] = {}

            for entry in self._entries:
                judged = enum_or_none(entry.event_type, AuditPolicyEventType)
                et = judged.value if judged is not None else "unknown"
                by_type[et] = by_type.get(et, 0) + 1
                for table, value in ((by_result, entry.result),
                                     (by_scope, entry.scope),
                                     (by_principal, entry.principal_id)):
                    key = value if isinstance(value, str) else "unknown"
                    table[key] = table.get(key, 0) + 1

            # Chain integrity status
            is_valid, broken_id = self.verify_integrity()

            # Time range
            timestamps = [e.timestamp for e in self._entries]
            if timestamps:
                first_ts = min(timestamps)
                last_ts = max(timestamps)
            else:
                first_ts = last_ts = None

            # D19-A+: persistence-health accounting (telemetry, NOT evidence).
            health = self.persistence_health()
            dropped = self._dropped_count
            hwm = self._entries_ever_written

            return {
                "total_entries": total,
                "by_event_type": by_type,
                "by_result": by_result,
                "by_scope": by_scope,
                "by_principal": by_principal,
                "chain_integrity_valid": is_valid,
                "broken_chain_entry": broken_id,
                "persistence_health": health.value,
                "dropped_count": dropped,
                "unaccounted_loss": unaccounted_loss(
                    hwm, dropped, total,
                    high_water_mark_at_epoch_start=self._hwm_at_epoch_start,
                ),
                "evidence_destroyed": health in ALERTING_STATES,
                "first_entry_timestamp": first_ts.isoformat() if first_ts else None,
                "last_entry_timestamp": last_ts.isoformat() if last_ts else None,
                "date_range_days": (
                    (last_ts - first_ts).days
                    if first_ts and last_ts
                    else None
                ),
            }


# Global audit kernel instance
_global_audit_kernel: Optional[AuditKernel] = None


def get_audit_kernel() -> AuditKernel:
    """Get or create the global audit kernel instance.

    The production singleton is the ONLY construction that writes the HWM
    telemetry file: it resolves a real path from ``AUDIT_KERNEL_HWM_PATH`` or a
    default under the ``~/.jarvis`` data dir (distinct from the crypto logger's
    ``audit_hwm.json`` to avoid counter collision). Direct constructions keep
    ``hwm_path=None`` (file writing disabled) unless they opt in explicitly.
    """
    global _global_audit_kernel
    if _global_audit_kernel is None:
        from src.common.data_paths import resolve_store_path

        # AUDIT_KERNEL_HWM_PATH takes priority (same logic as resolve_store_path's
        # env_var branch); read it directly so the deployment-gate scanner can see
        # the literal env read and verify the ALLOWLIST classification.
        _hwm_override = (os.environ.get("AUDIT_KERNEL_HWM_PATH") or "").strip()
        if _hwm_override:
            hwm_path = str(Path(_hwm_override).expanduser())
        else:
            hwm_path = resolve_store_path(
                "audit_kernel_hwm.json",
                os.path.join(os.path.expanduser("~"), ".jarvis", "audit_kernel_hwm.json"),
            )
        try:
            os.makedirs(os.path.dirname(hwm_path), exist_ok=True)
        except OSError:
            hwm_path = None
        _global_audit_kernel = AuditKernel(hwm_path=hwm_path)
    return _global_audit_kernel


def audit_log(event_type, principal_id, permission=None, scope="L1", result="unknown",
              reason="", correlation_id=None, metadata=None):
    """Convenience function to log an audit event."""
    # Exact value strings normalize in the kernel; unknown
    # types are refused there, never passed through as strings.
    # Call kernel's log method
    return get_audit_kernel().log(
        event_type=event_type,
        principal_id=principal_id,
        permission=permission,
        scope=scope,
        result=result,
        reason=reason,
        correlation_id=correlation_id,
        metadata=metadata,
    )


def audit_query(
    filter_principal=None,
    filter_scope=None,
    filter_since=None,
    filter_until=None,
    event_types=None,
):
    """Convenience function to query audit entries."""
    return get_audit_kernel().query(
        filter_principal=filter_principal,
        filter_scope=filter_scope,
        filter_since=filter_since,
        filter_until=filter_until,
        event_types=event_types,
    )


def audit_verify() -> Tuple[bool, Optional[str]]:
    """Convenience function to verify audit chain integrity."""
    return get_audit_kernel().verify_integrity()


def audit_stats() -> Dict[str, Any]:
    """Get audit kernel statistics."""
    return get_audit_kernel().stats()


def export_report(format: str = "json") -> str:
    """Export audit report in the specified format.

    Args:
        format: Output format, one of "json" or "csv" (default: "json")

    Returns:
        String containing the exported audit report

    Raises:
        ValueError: If format is not "json" or "csv"
    """
    ak = get_audit_kernel()
    entries = ak.query()

    # export-check-d: metadata secret keys never ride the JSON
    # export (clean_export_value sole authority); CSV cells go
    # through csv_guard so =,+,-,@ text cannot execute as a
    # spreadsheet formula on open.
    from src.common.csv_guard import csv_safe_cell
    from src.common.export_value import clean_export_value

    if format == "json":
        report_data = []
        for entry in entries:
            report_data.append({
                "id": entry.id,
                "timestamp": entry.timestamp.isoformat() if entry.timestamp else None,
                "event_type": entry.event_type.value if hasattr(entry.event_type, 'value') else entry.event_type,
                "principal_id": entry.principal_id,
                "permission": entry.permission,
                "scope": entry.scope,
                "result": entry.result,
                "reason": entry.reason,
                "correlation_id": entry.correlation_id,
                "prev_hash": entry.prev_hash,
                "hash": entry.hash,
                "metadata": clean_export_value(entry.metadata),
            })
        return json.dumps(report_data, indent=2, ensure_ascii=False)

    elif format == "csv":
        import csv
        import io
        output = io.StringIO()
        writer = csv.writer(output)

        # Header row
        writer.writerow([
            "id", "timestamp", "event_type", "principal_id",
            "permission", "scope", "result", "reason",
            "correlation_id", "prev_hash", "hash"
        ])

        # Data rows
        for entry in entries:
            writer.writerow([csv_safe_cell(cell) for cell in [
                entry.id,
                entry.timestamp.isoformat() if entry.timestamp else "",
                entry.event_type.value if hasattr(entry.event_type, 'value') else entry.event_type,
                entry.principal_id,
                entry.permission or "",
                entry.scope,
                entry.result,
                entry.reason or "",
                entry.correlation_id,
                entry.prev_hash,
                entry.hash,
            ]])
        return output.getvalue()

    else:
        raise ValueError("Unsupported export format. Use 'json' or 'csv'.")
