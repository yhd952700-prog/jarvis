"""
Audit Event Store for Jarvis AI OS

Provides:
- Persistent storage of audit events using JSON
- Event querying and retrieval
- Hash chain integrity verification
"""

from pathlib import Path
import json
import time
from src.common.atomic_write import atomic_write_text
from src.common.hash_chain import (
    DEFAULT_HASH_ALG, HASH_ALGORITHMS, HashChainStoreMixin)
import uuid
from typing import Dict, List, Optional, Any

from src.common.audit_value import (
    epoch_filter_or_none, event_kwargs_or_none, hash_chain_or_none,
    token_or_none, vocab_or_none)
from src.common.retention_value import epoch_or_none

from .models import AuditLogEvent
from ..ai.observability import observe


class LegacyJsonAuditStore(HashChainStoreMixin):
    """
    Audit event storage with integrity verification.

    Features:
    - JSON-based persistent storage
    - Hash chain for tamper evidence
    - Query and filter support
    - Automatic integrity verification
    """

    _hash_chain_records_attr = "_events"

    def __init__(self, storage_path: str = "data/audit/events.json"):
        if type(storage_path) is not str and not (
                type(storage_path).__name__ in
                ("PosixPath", "WindowsPath")
                and type(storage_path).__module__ == "pathlib") \
                or not str(storage_path) or "\x00" in str(storage_path):
            raise ValueError("audit store shape invalid: storage path")
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self._events: Dict[str, AuditLogEvent] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._load()

    def _load(self) -> None:
        """Load existing events from storage.

        A corrupt/unreadable existing file fails closed
        (audit-check-b): previously it read as an empty store
        and the next emit overwrote the prior audit file,
        destroying the history it could not parse.
        """
        if not self.storage_path.exists():
            return
        try:
            if self.storage_path.stat().st_size > 64 * 1024 * 1024:
                raise ValueError("audit store shape invalid: too large")

            def _no_dup(pairs):
                out = {}
                for key, value in pairs:
                    if key in out:
                        raise ValueError(
                            "audit store shape invalid: duplicate key")
                    out[key] = value
                return out

            with open(self.storage_path, 'r', encoding='utf-8') as f:
                data = json.load(f, object_pairs_hook=_no_dup)
            if type(data) is not dict or set(data) - {
                    "version", "saved_at", "hash_alg", "hash_chain",
                    "events"} or type(data.get("events", {})) is not dict \
                    or len(data.get("events", {})) > 1_000_000:
                raise ValueError("audit store shape invalid")
            if "version" in data and (
                    type(data["version"]) is not int
                    or data["version"] != 1):
                raise ValueError("audit store shape invalid: version")
            if "saved_at" in data and epoch_or_none(
                    data["saved_at"]) is None:
                raise ValueError("audit store shape invalid: saved_at")
            events = {}
            for key, value in data.get("events", {}).items():
                event = AuditLogEvent.from_dict(value)
                if token_or_none(key, 256) != event.event_id \
                        or event.event_id in events:
                    raise ValueError("audit store shape invalid: event id")
                events[event.event_id] = event
            hash_chain = data.get("hash_chain")
            if hash_chain is not None:
                hash_chain = hash_chain_or_none(hash_chain)
                if hash_chain is None:
                    raise ValueError(
                        "audit store shape invalid: hash chain")
            hash_alg = data.get("hash_alg")
            if hash_alg is not None and token_or_none(
                    hash_alg, 64) is None:
                raise ValueError("audit store shape invalid: hash alg")
            # An unknown declared algorithm is not a shape
            # error: like every other HC store it loads and
            # verify_integrity() fails closed False (P0-8c),
            # never a sha256 fallback and never a load crash
            # that hides the tamper verdict.
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(
                "audit store unreadable, refusing to overwrite: "
                + type(exc).__name__) from None
        self._events = events
        self._hash_chain = hash_chain
        # P0-8c: NO default fallback. An envelope that declares
        # no algorithm is UNVERIFIED, never silently read as sha256.
        self._hash_alg = hash_alg
        # Rebuild hash chain if missing or inconsistent
        if self._hash_alg in HASH_ALGORITHMS and (
            not self._hash_chain or len(self._hash_chain) != len(self._events)
        ):
            self._hash_chain = None
            self._build_hash_chain()

    def _save(self) -> None:
        """Persist events to storage with hash chain."""
        # Ensure hash chain is built/updated. 只在缺失时重建是不够的：每次新增
        # 事件后链长度都会落后，`verify_integrity()` 会立刻返回 False，直到进程
        # 重启重载才自愈。长度不一致就重建（重建本身幂等，且只依赖事件内容）。
        if self._hash_alg in HASH_ALGORITHMS and (
            self._hash_chain is None or len(self._hash_chain) != len(self._events)
        ):
            # 重建内部会调用 _save() 落盘，这里直接返回，避免同一内容写两遍。
            self._build_hash_chain()
            return

        data = {
            "version": 1,
            "saved_at": time.time(),
            "hash_alg": self._hash_alg,
            "hash_chain": self._hash_chain,
            "events": {k: v.to_dict() for k, v in self._events.items()},
        }
        # 原子替换：磁盘满/中途异常时宁可保留上一版完整文件，也不能把已经
        # 成功落盘的审计链截断成半个 JSON（那会让整库永久不可读）。
        atomic_write_text(str(self.storage_path), json.dumps(data, indent=2))

    # ==================== Event Operations ====================

    @observe("audit.store.emit")
    def emit(self, event: AuditLogEvent) -> str:
        """
        Emit (store) an audit event.

        Args:
            event: The audit event to store

        Returns:
            The event ID
        """
        if type(event) is not AuditLogEvent:
            raise ValueError("audit event shape invalid")
        # Re-judge/copy: a mutated event never rides into history.
        event = AuditLogEvent.from_dict(event.to_dict())
        eid = event.event_id
        if eid in self._events:
            # Duplicate ids previously rewrote stored history.
            raise ValueError("audit event id already exists")
        self._events[eid] = event
        try:
            self._save()
        except Exception:
            # fail-closed：落盘失败就把内存里的这条事件撤回，并重新计算链，
            # 避免"调用方收到失败、但下次成功写入时却把这条带进去了"。
            self._events.pop(eid, None)
            if self._hash_alg:
                self._hash_chain = None
            raise
        return eid

    def emit_simple(self, event_type: str, source: str, **kwargs) -> str:
        """
        Simple event emission with automatic model construction.

        Args:
            event_type: Type of event
            source: Event source
            **kwargs: Additional fields for AuditLogEvent
                - user_id: Optional user ID
                - severity: Severity level (default: "medium")
                - status: Event status (default: "success")
                - message: Event message
                - details: Additional details dict
                - request_id: Request ID
                - trace_id: Trace ID

        Returns:
            The event ID
        """
        kwargs = event_kwargs_or_none(kwargs, (
            'event_id', 'user_id', 'session_id', 'severity',
            'status', 'message', 'details', 'request_id',
            'trace_id', 'extra'))
        if kwargs is None:
            raise ValueError("audit event shape invalid: unknown kwarg")
        event_id = kwargs.pop('event_id', str(uuid.uuid4()))
        user_id = kwargs.get('user_id')
        severity = kwargs.get('severity', 'medium')
        status = kwargs.get('status', 'success')
        message = kwargs.get('message', '')
        details = kwargs.get('details', {})
        request_id = kwargs.get('request_id')
        trace_id = kwargs.get('trace_id')

        event = AuditLogEvent(
            event_id=event_id,
            event_type=event_type,
            timestamp=time.time(),
            source=source,
            user_id=user_id,
            session_id=kwargs.get('session_id'),
            severity=severity,
            status=status,
            message=message,
            details=details,
            request_id=request_id,
            trace_id=trace_id,
            extra=kwargs.get('extra', {}),
        )
        return self.emit(event)

    def get(self, event_id: str) -> Optional[AuditLogEvent]:
        """Get a single event by ID; garbage id reads None."""
        judged = token_or_none(event_id, 256)
        return self._events.get(judged) if judged is not None else None

    def list(self, filters: Optional[Dict[str, Any]] = None) -> List[AuditLogEvent]:
        """
        List events with optional filters.

        Supported filter keys:
        - event_type / severity / status / source / user_id
          (exact match; a present empty/garbage value matches
          nothing, never everything)
        - start_time / end_time (inclusive timestamp range)

        Unknown keys and garbage shapes raise ValueError
        (audit-check-b): previously ``start_time``/``end_time``
        were compared by equality against a missing attribute
        (range filters matched nothing) and an unknown key with
        value None matched every event.
        """
        events = list(self._events.values())
        if filters is None:
            return events
        if type(filters) is not dict or any(
                type(k) is not str for k in filters):
            raise ValueError("audit filter shape invalid")
        exact_keys = {"event_type", "severity", "status", "source", "user_id"}
        unknown = set(filters) - exact_keys - {"start_time", "end_time"}
        if unknown:
            raise ValueError("audit filter shape invalid: unknown key")
        ok_start, start = epoch_filter_or_none(filters.get("start_time"))
        ok_end, end = epoch_filter_or_none(filters.get("end_time"))
        if not ok_start or not ok_end:
            raise ValueError("audit filter shape invalid: time range")
        result = []
        for event in events:
            if start is not None and event.timestamp < start:
                continue
            if end is not None and event.timestamp > end:
                continue
            if any(key in filters and (type(filters[key]) is not str
                   or getattr(event, key) != filters[key])
                   for key in exact_keys):
                continue
            result.append(event)
        return result

    def filter_by_type(self, event_type: str) -> List[AuditLogEvent]:
        """Filter events by type; garbage raises, never widens."""
        judged = token_or_none(event_type)
        if judged is None:
            return []
        return [e for e in self._events.values()
                if e.event_type == judged]

    def filter_by_severity(self, severity: str) -> List[AuditLogEvent]:
        judged = vocab_or_none(
            severity, ("low", "medium", "high", "critical"))
        if judged is None:
            return []
        return [e for e in self._events.values()
                if e.severity == judged]

    def filter_by_status(self, status: str) -> List[AuditLogEvent]:
        judged = vocab_or_none(
            status, ("success", "failure", "blocked"))
        if judged is None:
            return []
        return [e for e in self._events.values()
                if e.status == judged]

    def filter_by_user(self, user_id: str) -> List[AuditLogEvent]:
        judged = token_or_none(user_id, 256)
        if judged is None:
            return []
        return [e for e in self._events.values()
                if e.user_id == judged]

    def filter_by_time_range(self, start_time: float, end_time: float) -> List[AuditLogEvent]:
        """Filter events by timestamp range; garbage raises."""
        start = epoch_or_none(start_time)
        end = epoch_or_none(end_time)
        if start is None or end is None:
            raise ValueError("audit filter shape invalid: time range")
        return [e for e in self._events.values() if start <= e.timestamp <= end]

    # ==================== Integrity ====================

    @observe("audit.store.verify_integrity")
    def verify_integrity(self) -> bool:
        """Verify the hash chain integrity of stored events.

        判定唯一权威 HashChainStoreMixin（backend-five19）；本处只保留
        observe 装饰面。
        """
        return super().verify_integrity()

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get audit event statistics."""
        events = list(self._events.values())
        if not events:
            return {"total": 0, "by_type": {}, "by_severity": {}, "by_status": {}}

        by_type: Dict[str, int] = {}
        by_severity: Dict[str, int] = {}
        by_status: Dict[str, int] = {}

        for event in events:
            etype = token_or_none(event.event_type)
            sev = vocab_or_none(
                event.severity, ("low", "medium", "high", "critical"))
            stat = vocab_or_none(
                event.status, ("success", "failure", "blocked"))
            if etype is None or sev is None or stat is None:
                raise ValueError("audit event shape invalid")
            by_type[etype] = by_type.get(etype, 0) + 1
            by_severity[sev] = by_severity.get(sev, 0) + 1
            by_status[stat] = by_status.get(stat, 0) + 1

        return {
            "total": len(events),
            "by_type": by_type,
            "by_severity": by_severity,
            "by_status": by_status,
        }


# Module-level convenience functions
_default_store: Optional[LegacyJsonAuditStore] = None


@observe("audit.store.get_legacy_json_audit_store")
def get_legacy_json_audit_store() -> LegacyJsonAuditStore:
    """Get the default audit store instance."""
    global _default_store
    if _default_store is None:
        _default_store = LegacyJsonAuditStore()
    return _default_store


def emit(event: AuditLogEvent) -> str:
    """Emit (store) an audit event using the default store."""
    return get_legacy_json_audit_store().emit(event)


def emit_simple(event_type: str, source: str, **kwargs) -> str:
    """Simple event emission using the default store."""
    return get_legacy_json_audit_store().emit_simple(event_type, source, **kwargs)
