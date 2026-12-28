"""
Crypto Audit Logger for Jarvis AI OS

Provides tamper-evident logging of all cryptographic operations:
- encrypt/decrypt invocations
- sign/verify operations
- key generation, rotation, export

Audit events are recorded IN-MEMORY in `self._events` as a hash chain
(event_hash / prev_event_hash, SHA256). They are NOT written to any store and
are NOT backed by the authoritative AuditStore (src.kernels.audit), so there is
NO durable / authoritative chain of custody — all events are lost on process
restart. Do NOT treat this logger as audit-grade evidence. For durable,
tamper-evident audit (HC-01 runtime integrity currently UNVERIFIED), use
src.kernels.audit.
"""

from src.common.audit_value import (
    MAX_ID,
    duration_ms_or_none,
    enum_or_none,
    limit_or_none,
    optional_token_or_none,
    token_or_none,
)
from src.common.hash_chain import HASH_ALGORITHMS as _CHAIN_HASH_ALGORITHMS
from src.common.retention_value import epoch_or_none
from src.security.hwm_counter import HwmSaveMixin
from src.security.persistence_health import (
    ALERTING_STATES,
    PersistenceHealthMixin,
    resolve_persistence_health,
    unaccounted_loss,
)
import collections
import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional, Dict, Any, List, ClassVar

logger = logging.getLogger(__name__)


class CryptoOperation(Enum):
    """Cryptographic operation types for audit logging."""
    ENCRYPT = "encrypt"
    DECRYPT = "decrypt"
    SIGN = "sign"
    VERIFY = "verify"
    KEY_GENERATE = "key_generate"
    KEY_ROTATE = "key_rotate"
    KEY_EXPORT = "key_export"
    KEY_IMPORT = "key_import"
    HMAC_COMPUTE = "hmac_compute"
    HMAC_VERIFY = "hmac_verify"
    TOKEN_ISSUE = "token_issue"
    TOKEN_VALIDATE = "token_validate"
    TOKEN_REVOKE = "token_revoke"


@dataclass
class CryptoAuditEvent:
    """Audit event for a cryptographic operation."""
    event_id: str
    operation: CryptoOperation
    component: str           # e.g., "jwt_handler", "api_key_manager", "vault_crypto"
    key_name: Optional[str]  # e.g., "jwt-signing-key", "api-key-hash-pepper", None if N/A
    key_id: Optional[str]    # UUID or identifier of the key
    success: bool
    timestamp: float
    duration_ms: Optional[float] = None
    details: Dict[str, Any] = field(default_factory=dict)
    # Cryptographic hash of this event's canonical form (set after creation)
    event_hash: Optional[str] = None
    # Hash of the previous event (links into audit chain)
    prev_event_hash: Optional[str] = None
    #: P0-8c: which algorithm produced ``event_hash``. The chain now says how
    #: to verify itself instead of relying on a hard-coded sha256. It is
    #: EXCLUDED from the canonical form, so adding it changed no existing hash.
    hash_alg: str = "sha256"
    #: D21 / HC-09 — envelope-only version LABEL / contract selector. It is a
    #: class constant (NOT a dataclass field), so it is excluded from the
    #: canonical form: the chain's hashing is unchanged. It confers NO durability
    #: or authority on the chain; it only labels which canonical contract produced
    #: the event.
    canon_version: ClassVar[str] = "CURRENT"

    def __post_init__(self) -> None:
        # Shape judgement (audit-check-b): success="false" rode
        # as truthy, string operation crashed after append path,
        # garbage duration/details entered the hash.
        judged_id = token_or_none(self.event_id, MAX_ID)
        judged_op = self.operation if isinstance(
            self.operation, CryptoOperation) else None
        judged_component = token_or_none(self.component)
        ok_key, judged_key = optional_token_or_none(self.key_name, MAX_ID)
        ok_kid, judged_kid = optional_token_or_none(self.key_id, MAX_ID)
        judged_ts = epoch_or_none(self.timestamp)
        ok_dur, judged_dur = duration_ms_or_none(self.duration_ms)
        if judged_id is None or judged_op is None \
                or judged_component is None or not ok_key or not ok_kid \
                or not isinstance(self.success, bool) or judged_ts is None \
                or not ok_dur or not isinstance(self.details, dict):
            raise ValueError("crypto audit event shape invalid")
        self.event_id, self.operation = judged_id, judged_op
        self.component, self.key_name, self.key_id = (
            judged_component, judged_key, judged_kid)
        self.timestamp, self.duration_ms = judged_ts, judged_dur

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        judged = enum_or_none(self.operation, CryptoOperation)
        data["operation"] = judged.value if judged is not None else "unknown"
        return data

    def compute_hash(self) -> str:
        """Compute this event's hash using its DECLARED algorithm.

        P0-8c: the algorithm is dispatched from the shared registry on the
        event's own ``hash_alg`` declaration. An unknown declaration fails
        closed (raises) -- it is never silently recomputed with sha256.
        """
        # Canonicalize: sort keys, remove event_hash and prev_event_hash
        if not isinstance(self.details, dict):
            raise ValueError("crypto audit event shape invalid")
        canonical = self.to_dict()
        canonical.pop("event_hash", None)
        canonical.pop("prev_event_hash", None)
        # The declaration is metadata about the hash, not part of its input.
        canonical.pop("hash_alg", None)
        raw = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
        fn = _CHAIN_HASH_ALGORITHMS.get(self.hash_alg)
        if fn is None:
            raise ValueError(
                f"unknown hash algorithm {self.hash_alg!r}; this build can "
                f"verify {sorted(_CHAIN_HASH_ALGORITHMS)}"
            )
        return fn(raw.encode())


# redact_secrets 唯一权威在 src.common.redaction（通用 dict 脱敏）；
# 此处再导出保既有导入面（tests / 调用方不变），不留第二份实现。
from src.common.redaction import redact_secrets  # noqa: E402,F401


class CryptoAuditLogger(HwmSaveMixin, PersistenceHealthMixin):
    """
    Tamper-evident logger for cryptographic operations.

    Every crypto operation that touches keys or secrets is logged here.
    Events form a hash chain so any tampering is detectable.

    Integration:
        - Called from EncryptionManager, JWTHandler, APIKeyManager
        - IN-MEMORY ONLY: events are held in ``self._events`` and are NOT
          persisted to any store (this is NOT backed by AuditStore and there is
          no durable/authoritative historical evidence). They are lost on
          process restart, so do not treat this logger as audit-grade evidence.
        - Also logs to standard logging for real-time monitoring
    """

    _persistence_buffer_attr = "_events"

    def __init__(self, component_name: str = "crypto", hwm_path: Optional[str] = None):
        judged_component = token_or_none(component_name)
        if judged_component is None or (
                hwm_path is not None and not isinstance(hwm_path, str)):
            raise ValueError("crypto audit logger shape invalid")
        self._component = judged_component
        # D19: bounded ring buffer -> old events are evicted (telemetry, not
        # evidence). See ``dropped_count`` / ``high_water_mark``.
        self._events: collections.deque = collections.deque(maxlen=10000)
        self._last_hash: Optional[str] = None
        self._event_counter = 0
        self._dropped_count = 0
        # HWM (high-water-mark) telemetry file. None => file writing DISABLED
        # (the default for direct construction; the production singleton sets a
        # real path). The file holds ONLY a monotonic counter and must NEVER
        # influence any trust decision.
        self._hwm_path = hwm_path if hwm_path is not None else os.environ.get("AUDIT_HWM_PATH")
        self._lock = threading.RLock()
        self._entries_ever_written = self._load_hwm()
        # D19-A+: baseline of the HWM as loaded at construction. Only entries
        # written from here on can be reconciled against this process's own
        # eviction counter; without it, every restart would re-report the
        # previous process's evictions as unexplained loss. See
        # :mod:`src.security.persistence_health`.
        self._hwm_at_epoch_start = self._entries_ever_written

    def _generate_event_id(self) -> str:
        """Generate a unique event ID using timestamp + counter + random."""
        import secrets
        self._event_counter += 1
        ts = int(time.time() * 1000000)
        rand = secrets.token_hex(4)
        return f"crypto-{ts}-{self._event_counter}-{rand}"

    def log(
        self,
        operation: CryptoOperation,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        duration_ms: Optional[float] = None,
        details: Optional[Dict[str, Any]] = None,
        component: Optional[str] = None,
    ) -> CryptoAuditEvent:
        """
        Log a cryptographic operation.

        Args:
            operation: Type of crypto operation
            key_name: Logical key name (e.g., "jwt-signing-key")
            key_id: Key identifier/UUID
            success: Whether the operation succeeded
            duration_ms: Operation duration in milliseconds
            details: Additional context (algorithm, key_size, etc.)
            component: Component that performed the operation

        Returns:
            The CryptoAuditEvent that was logged

        Thread-safety: the hash-chain linkage (prev_event_hash / event_hash /
        _last_hash), the ring buffer, and the HWM counter are all mutated under
        ``self._lock`` so concurrent callers from a thread pool cannot corrupt
        the chain or silently drop the eviction counter.
        """
        if not isinstance(operation, CryptoOperation) \
                or not isinstance(success, bool) \
                or (details is not None and not isinstance(details, dict)):
            # success="false" previously logged as truthy;
            # list details silently read as {}.
            raise ValueError("crypto audit event shape invalid")
        ok_dur, judged_dur = duration_ms_or_none(duration_ms)
        if not ok_dur:
            raise ValueError("crypto audit event shape invalid")
        duration_ms = judged_dur
        # Sanitize: never log secrets, keys, or full tokens
        safe_details = redact_secrets(details) if details else {}

        with self._lock:
            event = CryptoAuditEvent(
                event_id=self._generate_event_id(),
                operation=operation,
                component=component or self._component,
                key_name=key_name,
                key_id=key_id,
                success=success,
                timestamp=time.time(),
                duration_ms=duration_ms,
                details=safe_details,
            )
            event.prev_event_hash = self._last_hash
            event.event_hash = event.compute_hash()
            self._last_hash = event.event_hash

            # D19: ring eviction -> if the buffer is already full, the append
            # below will silently drop the OLDEST event. Count it as dropped
            # (telemetry) so callers can detect the loss.
            if len(self._events) == self._events.maxlen:
                self._dropped_count += 1
            self._events.append(event)

            self._entries_ever_written += 1
            if self._hwm_path is not None:
                self._save_hwm()

        # Log to standard logging (info for operations, warning for failures)
        level = logging.INFO if success else logging.WARNING
        logger.log(
            level,
            f"[CRYPTO-AUDIT] op={operation.value} key={key_name or 'N/A'} "
            f"comp={event.component} success={success}"
            + (f" duration={duration_ms}ms" if duration_ms else ""),
        )

        return event

    def _log_crypto(
        self,
        operation: CryptoOperation,
        algorithm: str,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CryptoAuditEvent:
        """crypto 操作留痕唯一判定（backend-five24）。"""
        if details is not None and not isinstance(details, dict):
            raise ValueError("crypto audit event shape invalid")
        if token_or_none(algorithm) is None:
            raise ValueError("crypto audit event shape invalid")
        details = dict(details or {})
        details.setdefault("algorithm", algorithm)
        return self.log(
            operation,
            key_name=key_name,
            key_id=key_id,
            success=success,
            details=details,
            component=kwargs.get("component"),
        )

    def log_encryption(
        self,
        algorithm: str,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CryptoAuditEvent:
        """Log an encryption operation."""
        return self._log_crypto(
            CryptoOperation.ENCRYPT, algorithm, key_name=key_name,
            key_id=key_id, success=success, details=details, **kwargs)

    def log_decryption(
        self,
        algorithm: str,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CryptoAuditEvent:
        """Log a decryption operation."""
        return self._log_crypto(
            CryptoOperation.DECRYPT, algorithm, key_name=key_name,
            key_id=key_id, success=success, details=details, **kwargs)

    def log_signing(
        self,
        algorithm: str,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CryptoAuditEvent:
        """Log a signing operation."""
        return self._log_crypto(
            CryptoOperation.SIGN, algorithm, key_name=key_name,
            key_id=key_id, success=success, details=details, **kwargs)

    def log_key_generation(
        self,
        algorithm: str,
        key_name: Optional[str] = None,
        key_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CryptoAuditEvent:
        """Log a key generation operation."""
        return self._log_crypto(
            CryptoOperation.KEY_GENERATE, algorithm, key_name=key_name,
            key_id=key_id, success=success, details=details, **kwargs)

    def get_events(self, limit: Optional[int] = None) -> List[CryptoAuditEvent]:
        """Get recent audit events (newest first).

        Limit 0 means none (previously falsy read as all);
        garbage limits raise instead of int()-coercing.
        """
        events = list(reversed(self._events))
        if limit is None:
            return events
        judged = limit_or_none(limit, 10000)
        if judged is None:
            raise ValueError("crypto audit query shape invalid")
        return events[:judged]

    def verify_chain(self) -> bool:
        """
        Verify the integrity of the audit event chain.

        Returns True if the hash chain is intact, False otherwise.
        """
        if not self._events:
            return True
        for i, event in enumerate(self._events):
            expected_prev = self._events[i - 1].event_hash if i > 0 else None
            if event.prev_event_hash != expected_prev:
                logger.error(
                    f"Audit chain broken at event {event.event_id}: "
                    f"expected prev_hash={expected_prev}, got={event.prev_event_hash}"
                )
                return False
            try:
                expected_hash = event.compute_hash()
            except (ValueError, TypeError, AttributeError) as exc:
                # P0-8c: an event declaring an algorithm this build cannot
                # perform is UNVERIFIABLE -- fail closed, never assume sha256.
                logger.error("audit event %s is unverifiable: %s", event.event_id, exc)
                return False
            if event.event_hash != expected_hash:
                logger.error(
                    f"Audit event hash mismatch at {event.event_id}: "
                    f"expected={expected_hash}, got={event.event_hash}"
                )
                return False
        return True

    # ------------------------------------------------------------------
    # D19: high-water-mark (HWM) telemetry
    # ------------------------------------------------------------------

    @property
    def dropped_count(self) -> int:
        """Number of events evicted from the ring buffer (telemetry, not evidence)."""
        return self._dropped_count

    @property
    def high_water_mark(self) -> int:
        """Monotonic count of events ever written (survives restart via HWM file)."""
        return self._entries_ever_written

    # ------------------------------------------------------------------
    # D19-A+: persistence-health accounting (telemetry, NOT evidence)
    # ------------------------------------------------------------------
    def stats(self) -> Dict[str, Any]:
        """Telemetry snapshot (NOT audit evidence) including persistence health."""
        # One snapshot under one lock (volatility-check): health
        # computed before the numbers could contradict them.
        with self._lock:
            buffered = len(self._events)
            hwm = self._entries_ever_written
            dropped = self._dropped_count
            health = resolve_persistence_health(
                hwm, dropped, buffered,
                high_water_mark_at_epoch_start=self._hwm_at_epoch_start,
            )
        return {
            "persistence_health": health.value,
            "buffered_entries": buffered,
            "high_water_mark": hwm,
            "dropped_count": dropped,
            "unaccounted_loss": unaccounted_loss(
                hwm, dropped, buffered,
                high_water_mark_at_epoch_start=self._hwm_at_epoch_start,
            ),
            "evidence_destroyed": health in ALERTING_STATES,
        }

    def clear(self) -> None:
        """Clear the in-memory event buffer.

        This logger is memory-only (no persistence layer exists), so clearing
        the buffer discards all recorded crypto events permanently.

        NOTE: clear() does NOT reset ``high_water_mark`` (the monotonic
        ``entries_ever_written`` counter) — it is intentionally durable across
        clears so the telemetry survives. The HWM file is telemetry, NOT audit
        evidence, and must never be treated as authoritative.
        """
        with self._lock:
            self._events.clear()
            self._last_hash = None
            self._event_counter = 0
        # Intentionally NOT resetting ``self._entries_ever_written`` and NOT
        # incrementing ``self._dropped_count``.


# Module-level default instance
_default_logger: Optional[CryptoAuditLogger] = None


def get_crypto_audit_logger() -> CryptoAuditLogger:
    """Get singleton crypto audit logger.

    The production singleton is the ONLY construction that writes the HWM
    telemetry file: it resolves a real path from ``AUDIT_HWM_PATH`` or a default
    under the ``~/.jarvis`` data dir. Direct constructions keep ``hwm_path=None``
    (file writing disabled) unless they opt in explicitly.
    """
    global _default_logger
    if _default_logger is None:
        from src.common.data_paths import resolve_store_path

        hwm_path = resolve_store_path(
            "audit_hwm.json",
            os.path.join(os.path.expanduser("~"), ".jarvis", "audit_hwm.json"),
            env_var="AUDIT_HWM_PATH",
        )
        try:
            os.makedirs(os.path.dirname(hwm_path), exist_ok=True)
        except OSError:
            hwm_path = None
        _default_logger = CryptoAuditLogger(hwm_path=hwm_path)
    return _default_logger
