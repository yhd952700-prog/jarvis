"""
Advanced Alert Store for Jarvis AI OS

Provides:
- Alert persistence with JSON storage
- Alert rule management
- Alert state tracking and history
- Integrity verification
"""

from pathlib import Path
import json
import logging
import os
import threading
import time
from typing import Dict, List, Optional, Any
from src.common.atomic_write import (
    atomic_write_text, exclusive_file_lock, load_json_file)
from src.common.data_paths import resolve_store_path
from src.common.hash_chain import compute_hash, verify_declared_hash, DEFAULT_HASH_ALG
from .models import Alert, AlertRule, AlertThreshold, AlertSeverity, AlertState, AlertType
from .sinks import dispatch_alert
from src.common.bulk_value import rules_container_or_raise
from src.common.warning_value import alert_id_or_none
from src.common.alert_value import (
    alert_chain_or_none, alert_filters_or_none, alert_flag,
    alert_hash_alg_or_none, alert_store_path_or_none)

logger = logging.getLogger(__name__)

# Tests redirect the alert store to a temp dir via this env var (REDIR). The
# production default is unchanged; this only makes the path overridable.
ALERTS_STORE_PATH_ENV = "JARVIS_ALERTS_STORE_PATH"
DEFAULT_ALERTS_STORE_PATH = "data/observability/alerts.json"

# 多个 AlertStore 实例（网关守护线程 / 读取面 / install_production_rules）
# 会写同一个 JSON 文件。`open('w')` 先截断再分多次写入，两次保存交错时
# 读者可能读到空文件或半截 JSON —— `_load` 于是整库重置，规则凭空消失
# （CI 3.11 实测：/v1/alerts/rules 返回 count=0，并打印
# "Failed to load alert store: Expecting value: line 1 column 1"）。
# 串行化保存 + 临时文件原子替换：读者要么看到旧的完整文件，要么看到新的。
_SAVE_LOCK = threading.RLock()


def _rule_content_hash(rule: AlertRule) -> str:
    """Stable content hash of one rule (its persisted dict form)."""
    import hashlib

    payload = json.dumps(rule.to_dict(), sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


class AlertStore:
    """
    Alert storage with integrity verification.

    Features:
    - JSON-based persistent storage
    - Hash chain for tamper evidence
    - Alert rule management
    - Alert state tracking
    - History and resolution tracking
    """

    def __init__(self, storage_path: str = None):
        if storage_path is None:
            storage_path = resolve_store_path(
                os.path.join("observability", "alerts.json"),
                DEFAULT_ALERTS_STORE_PATH,
                env_var=ALERTS_STORE_PATH_ENV,
            )
        judged = alert_store_path_or_none(storage_path)
        if judged is None:
            raise ValueError("alert store path invalid")
        self.storage_path = Path(judged)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        # 实例级锁：同一实例被多线程共用（网关守护线程评估规则 + 请求线程
        # 发告警）。此前只有文件写入被 _SAVE_LOCK 串行化，_save 构建快照时
        # 在锁外迭代 self._alerts，另一线程同时 emit 就会
        # RuntimeError: dictionary changed size during iteration，告警落盘
        # 失败（完善第二轮 A3 压测实测复现，/tmp 网关日志 2026-11-17）。
        # 所有「改字典 + _save」与读快照都必须持这把锁（RLock：_save 会
        # 回调 _build_hash_chain，后者又调 _save）。
        self._lock = threading.RLock()
        self._alerts: Dict[str, Alert] = {}
        self._rules: Dict[str, AlertRule] = {}
        self._hash_chain: Optional[List[str]] = None
        self._hash_alg: str = DEFAULT_HASH_ALG
        self._file_stamp = None
        self._load()
        self._file_stamp = self._stamp()

    def _stamp(self):
        try:
            st = self.storage_path.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    def _reload_if_changed(self, force: bool = False) -> None:
        """另一进程写过同一文件时重载合并，防整份覆盖丢告警。

        2026-12-31 v20 实测：4 进程各 emit 25 条只剩 25 条——每进程
        持启动时快照整份覆盖。写事务在跨进程文件锁内先重载再改；
        读路径按 mtime/size 变更检测重载（evaluate_all 靠
        list_firing 去重， stale 读会跨进程重复派发）。
        文件损坏/消失时保留内存快照，不整库清零。
        """
        stamp = self._stamp()
        if not force and stamp == self._file_stamp:
            return
        if stamp is None:
            return
        try:
            data = load_json_file(self.storage_path)
            if not isinstance(data, dict):
                return
        except Exception:  # noqa: BLE001 - keep memory snapshot
            return
        self._load()
        self._file_stamp = self._stamp()

    def _write_txn(self):
        """跨进程写事务：实例锁 + OS 文件锁 + 写前重载合并。"""
        from contextlib import contextmanager

        @contextmanager
        def txn():
            # 60s:首写含判定核心冷启动(实测6s+),15s默认会在
            # 多进程同时首写时误超时丢告警。
            with self._lock, exclusive_file_lock(
                    str(self.storage_path) + ".lock",
                    timeout=60.0,
                    description="告警库"):
                self._reload_if_changed(force=True)
                yield

        return txn()

    def _load(self) -> None:
        """Load existing alerts and rules from storage."""
        if self.storage_path.exists():
            try:
                data = load_json_file(self.storage_path)
                if not isinstance(data, dict):
                    raise ValueError("alert store root must be an object")
                # 存量坏行逐行跳过：一条坏告警/规则不整库清零，
                # 好行与规则保留（warning-check）。
                self._alerts = {}
                raw_alerts = data.get("alerts", {})
                if isinstance(raw_alerts, dict):
                    for k, v in raw_alerts.items():
                        try:
                            alert = Alert.from_dict(v)
                        except Exception:
                            logger.warning(
                                "skipping invalid stored alert row")
                            continue
                        self._alerts[alert.id] = alert
                self._rules = {}
                raw_rules = data.get("rules", {})
                if isinstance(raw_rules, dict):
                    for k, v in raw_rules.items():
                        try:
                            rule = AlertRule.from_dict(v)
                        except Exception:
                            logger.warning(
                                "skipping invalid stored alert rule")
                            continue
                        self._rules[rule.id] = rule
                self._hash_chain = alert_chain_or_none(
                    data.get("hash_chain"))
                # P0-8c: NO default fallback. An envelope that declares
                # no algorithm is UNVERIFIED, never silently read as sha256.
                self._hash_alg = alert_hash_alg_or_none(
                    data.get("hash_alg"))
                # Rebuild hash chain if missing or inconsistent
                if self._hash_alg and (
                    not self._hash_chain
                    or len(self._hash_chain) != len(self._alerts) + len(self._rules)
                ):
                    self._hash_chain = None
                    self._build_hash_chain()

            except Exception as e:
                print("Warning: Failed to load alert store: "
                      f"{type(e).__name__}")
                self._alerts = {}
                self._rules = {}
                self._hash_chain = None
        else:
            self._alerts = {}
            self._rules = {}
            self._hash_chain = None

    def _build_hash_chain(self) -> None:
        """Build or rebuild the hash chain from current alerts and rules."""
        # P0-8c: refuse to (re)build a chain without a declared algorithm.
        # Defaulting to sha256 is exactly what the containment forbids;
        # the operator must stamp legacy data via the migration script.
        if not self._hash_alg:
            raise ValueError(
                "cannot build a hash chain without a declared hash_alg; "
                "run scripts/migrate_p08_hash_alg.py to stamp legacy data"
            )
        chain: List[str] = []
        # Combine and sort by ID for consistent ordering
        all_items: List[tuple[str, Any]] = []

        for eid, alert in self._alerts.items():
            all_items.append((eid, alert))
        for rid, rule in self._rules.items():
            all_items.append((rid, rule))

        all_items.sort(key=lambda x: x[0])

        prev_hash = "genesis"
        for eid, item in all_items:
            if isinstance(item, Alert):
                item_dict = item.to_dict()
                item_dict["prev_hash"] = prev_hash
                item_data = json.dumps(item_dict, sort_keys=True, separators=(",", ":"))
                item_hash = compute_hash(self._hash_alg, item_data.encode())
                chain.append(item_hash)
            elif isinstance(item, AlertRule):
                item_dict = item.to_dict()
                item_dict["prev_hash"] = prev_hash
                item_data = json.dumps(item_dict, sort_keys=True, separators=(",", ":"))
                item_hash = compute_hash(self._hash_alg, item_data.encode())
                chain.append(item_hash)
            prev_hash = chain[-1] if chain else "genesis"

        self._hash_chain = chain
        self._save()

    def _save(self) -> None:
        """Persist alerts and rules to storage with hash chain."""
        # 快照构建必须在实例锁内：锁外迭代字典时并发 emit/resolve 改字典
        # 会抛 dictionary changed size during iteration（A3 压测复现）。
        with self._lock:
            if (
                self._hash_alg
                and self._hash_chain is not None
                and len(self._hash_chain) != len(self._alerts) + len(self._rules)
            ):
                # R2 cold-start fix #5 (cont.): a chain built mid-registration
                # (length of a partial item set) made the NEXT boot's _load
                # rebuild + rewrite the file once. Keep the chain length
                # consistent with the items being saved so a no-change boot
                # performs zero writes.
                self._hash_chain = None
            if self._hash_alg and self._hash_chain is None:
                self._build_hash_chain()

            data = {
                "version": 1,
                "saved_at": time.time(),
                "hash_alg": self._hash_alg,
                "hash_chain": self._hash_chain,
                "alerts": {k: v.to_dict() for k, v in self._alerts.items()},
                "rules": {k: v.to_dict() for k, v in self._rules.items()},
            }
            payload = json.dumps(data, indent=2, ensure_ascii=False)
            # Serialise + atomic replace. See _SAVE_LOCK: interleaved writers used to
            # leave a truncated/empty file, which _load then silently reset.
            # 统一走 atomic_write_text：只读卷上先快速失败（不阻塞），磁盘满/无权限
            # 也统一翻译成中文可行动提示。
            with _SAVE_LOCK:
                atomic_write_text(str(self.storage_path), payload)
            self._file_stamp = self._stamp()

    # ==================== Alert Operations ====================

    def emit_alert(self, alert: Alert, dispatch: bool = True) -> str:
        """
        Emit (store + deliver) an alert.

        The alert is first persisted to the JSON store (the fail-closed
        guarantee: the record always survives). It is then dispatched to the
        configured notification sink(s) — console log, and Apprise
        multi-channel notify when ``JARVIS_NOTIFY_URLS`` (or legacy
        ``JARVIS_ALERT_WEBHOOK``, auto-migrated) is set. A sink failure
        is logged and swallowed;
        it can never lose the persisted record or break the caller.

        Args:
            alert: The alert to store.
            dispatch: When ``True`` (default) the alert is delivered to the
                configured sink(s). When ``False`` the alert is persisted but
                NOT re-dispatched — used to refresh an alert that is already
                firing so a sustained breach cannot storm the sink.

        Returns:
            The alert ID
        """
        alert.validate()
        eid = alert_id_or_none(alert.id)
        alert.id = eid
        with self._write_txn():
            self._alerts[eid] = alert
            self._save()
        # Real delivery: dispatch to the configured sink(s). File persistence
        # above is the fail-closed guarantee — even if dispatch fails, the alert
        # record is already on disk.
        if alert_flag(dispatch):
            try:
                dispatch_alert(alert)
            except Exception as exc:  # noqa: BLE001 - emit_alert must never raise
                logger.warning("alert dispatch failed (alert already persisted): %s", exc)
        return eid

    def get_alert(self, alert_id: str) -> Optional[Alert]:
        """Get a single alert by ID."""
        clean = alert_id_or_none(alert_id)
        with self._lock:
            self._reload_if_changed()
            return self._alerts.get(clean) if clean else None

    def list_alerts(self, filters: Optional[Dict[str, Any]] = None) -> List[Alert]:
        """
        List alerts with optional filters.

        Supported filter keys:
        - severity
        - state
        - source
        - alert_type
        - metric_name
        """
        alerts = [a for a in self._alerts_snapshot()
                  if isinstance(a, Alert)]
        judged = alert_filters_or_none(filters)
        if judged is None:
            return []
        filters = judged
        if not filters:
            return alerts

        result = []
        for alert in alerts:
            match = True
            for key, value in filters.items():
                alert_value = getattr(alert, key, None)
                if alert_value != value:
                    match = False
                    break
            if match:
                result.append(alert)
        return result

    def _alerts_snapshot(self) -> List[Alert]:
        """锁内取快照：读路径不在活字典上迭代（并发 emit 会改字典）。"""
        with self._lock:
            self._reload_if_changed()
            return [a for a in self._alerts.values()
                    if isinstance(a, Alert)]

    def list_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """List alerts by severity."""
        return [a for a in self._alerts_snapshot() if a.severity == severity]

    def list_by_state(self, state: AlertState) -> List[Alert]:
        """List alerts by state."""
        return [a for a in self._alerts_snapshot() if a.state == state]

    def list_firing(self) -> List[Alert]:
        """List currently firing alerts."""
        return [a for a in self._alerts_snapshot() if a.state == AlertState.FIRING]

    def list_resolved(self) -> List[Alert]:
        """List resolved alerts."""
        return [a for a in self._alerts_snapshot() if a.state == AlertState.RESOLVED]

    def resolve_alert(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        alert_id = alert_id_or_none(alert_id)
        if not alert_id:
            return False
        with self._write_txn():
            if alert_id in self._alerts:
                self._alerts[alert_id].state = AlertState.RESOLVED
                self._alerts[alert_id].resolved_at = time.time()
                self._save()
                return True
        return False

    # ==================== Rule Operations ====================

    def add_rule(self, rule: AlertRule) -> str:
        """Add an alert rule.

        R2 cold-start fix #5: if the stored rule is already identical
        (content-hash equal), skip the write entirely -- re-registering
        the production rules at every boot used to rewrite the whole
        store file once per rule for no change.
        """
        rule.validate()
        eid = alert_id_or_none(rule.id)
        rule.id = eid
        with self._write_txn():
            existing = self._rules.get(eid)
            if existing is not None and _rule_content_hash(existing) == _rule_content_hash(rule):
                return eid
            self._rules[eid] = rule
            self._save()
        return eid

    def add_rules(self, rules: List[AlertRule]) -> int:
        """Bulk-add rules, writing the store at most once.

        Returns how many rules actually changed. Identical rules
        (content-hash equal) are skipped, so re-registering an unchanged
        rule set performs zero writes (R2 cold-start fix #5).
        """
        rules = rules_container_or_raise(rules)
        for rule in rules:
            if not isinstance(rule, AlertRule):
                raise ValueError("rules must be AlertRule")
            rule.validate()
            rule.id = alert_id_or_none(rule.id)
        if len({rule.id for rule in rules}) != len(rules):
            raise ValueError("duplicate rule id in bulk add")
        changed = 0
        with self._write_txn():
            for rule in rules:
                existing = self._rules.get(rule.id)
                if existing is not None and _rule_content_hash(existing) == _rule_content_hash(rule):
                    continue
                self._rules[rule.id] = rule
                changed += 1
            if changed:
                self._save()
        return changed

    def get_rule(self, rule_id: str) -> Optional[AlertRule]:
        """Get a rule by ID."""
        clean = alert_id_or_none(rule_id)
        with self._lock:
            self._reload_if_changed()
            return self._rules.get(clean) if clean else None

    def list_rules(self) -> List[AlertRule]:
        """List all alert rules."""
        with self._lock:
            self._reload_if_changed()
            return list(self._rules.values())

    def remove_rule(self, rule_id: str) -> bool:
        """Remove a rule."""
        rule_id = alert_id_or_none(rule_id)
        if not rule_id:
            return False
        with self._write_txn():
            if rule_id in self._rules:
                del self._rules[rule_id]
                self._save()
                return True
        return False

    # ==================== Integrity ====================

    def verify_integrity(self) -> bool:
        """Verify the hash chain integrity using the declared hash algorithm.

        Fail-closed: an unknown declared algorithm (or any hash mismatch)
        returns ``False`` — never raises, never silently falls back.
        """
        if not self._alerts and not self._rules:
            return True
        # P0-8c: data that declares no algorithm (or carries no chain) is
        # UNVERIFIED -- fail closed, never a silent pass and never a
        # silent fallback to sha256.
        if not self._hash_alg:
            return False

        if alert_hash_alg_or_none(self._hash_alg) is None:
            return False
        chain = alert_chain_or_none(self._hash_chain)
        if chain is None:
            return False

        with self._lock:
            all_items: List[tuple[str, Any]] = []
            for eid, alert in self._alerts.items():
                all_items.append((eid, alert))
            for rid, rule in self._rules.items():
                all_items.append((rid, rule))

        if len(chain) != len(all_items):
            return False

        all_items.sort(key=lambda x: x[0])

        prev_hash = "genesis"
        for i, (eid, item) in enumerate(all_items):
            if isinstance(item, Alert):
                item_dict = item.to_dict()
            elif isinstance(item, AlertRule):
                item_dict = item.to_dict()
            else:
                return False
            item_dict["prev_hash"] = prev_hash
            item_data = json.dumps(item_dict, sort_keys=True, separators=(",", ":"))
            ok, _reason = verify_declared_hash(self._hash_alg, item_data.encode(), chain[i])
            if not ok:
                return False
            prev_hash = chain[i]

        return True

    # ==================== Statistics ====================

    def get_stats(self) -> Dict[str, Any]:
        """Get alert statistics."""
        total = len(self._alerts_snapshot())
        firing = len(self.list_firing())
        resolved = len(self.list_resolved())

        severity_counts: Dict[str, int] = {}
        for alert in self._alerts_snapshot():
            name = getattr(alert.severity, "name", None)
            if isinstance(name, str) and name:
                severity_counts[name] = severity_counts.get(name, 0) + 1

        return {
            "total_alerts": total,
            "firing_alerts": firing,
            "resolved_alerts": resolved,
            "by_severity": severity_counts,
        }


# Module-level convenience functions
_default_store: Optional[AlertStore] = None


def get_alert_store() -> AlertStore:
    """Get the default alert store instance."""
    global _default_store
    if _default_store is None:
        _default_store = AlertStore()
    return _default_store


def emit_alert(alert: Alert, dispatch: bool = True) -> str:
    """Emit (store) an alert using the default store."""
    return get_alert_store().emit_alert(alert, dispatch=dispatch)


def get_alert(alert_id: str) -> Optional[Alert]:
    """Get a alert by ID using the default store."""
    return get_alert_store().get_alert(alert_id)


def list_alerts(filters: Optional[Dict[str, Any]] = None) -> List[Alert]:
    """List alerts using the default store."""
    return get_alert_store().list_alerts(filters)


def list_by_severity(severity: AlertSeverity) -> List[Alert]:
    """List alerts by severity using the default store."""
    return get_alert_store().list_by_severity(severity)


def list_firing() -> List[Alert]:
    """List firing alerts using the default store."""
    return get_alert_store().list_firing()


def resolve_alert(alert_id: str) -> bool:
    """Resolve an alert using the default store."""
    return get_alert_store().resolve_alert(alert_id)


__all__ = [
    "Alert",
    "AlertRule",
    "AlertThreshold",
    "AlertSeverity",
    "AlertState",
    "AlertType",
    "AlertStore",
    "get_alert_store",
    "emit_alert",
    "get_alert",
    "list_alerts",
    "list_by_severity",
    "list_firing",
    "resolve_alert",
]
