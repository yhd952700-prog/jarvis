"""
Advanced Alert Models for Jarvis AI OS

Defines the data model for alert events, thresholds, and notification channels.
Provides standardized alert types, severity levels, and alert state management.

判定唯一权威是 TS 核心 ``sidecar/src/alert-rule.ts``（双引擎 83 批 A，
Python 旧判定已删）：阈值算子真值表、enabled 门、批量转移判定
（缺指标跳过不恢复、新触发派发+入历史、持续触发只刷新、恢复/禁用/
未知算子在 store 在位且曾 firing 时自动恢复）只在 TS。本模块只做
适配：抽类型化事实过 IPC（算子枚举串/数值事实/布尔标志，规则 id、
名称、指标名、消息文案、tags、receiver 绝不过 IPC），按裁定做本地
副作用（告警构造/store 派发与恢复/历史登记）。核心不可用
fail-closed：不编造告警、不编造恢复（批量返回空、firing 状态不动）。
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum, auto
from datetime import datetime
import logging

from src.common.alert_value import (
    alert_flag,
    alert_metrics_or_empty,
    alert_operator_fact,
)
from src.common.duration_value import duration_or_default
from src.common.bool_value import parse_bool
from src.common.warning_value import (
    alert_id_or_none,
    alert_type_or_none,
    count_or_none,
    epoch_or_none,
    extra_or_none,
    finite_or_none,
    label_or_none,
    message_or_none,
    severity_or_none,
    state_or_none,
    tags_or_none,
)

logger = logging.getLogger(__name__)


def _num_fact(value: Any) -> dict[str, Any]:
    """数值事实编码（不判定）：有限值直传，nan/inf 用标记保 Python
    比较语义过 JSON；非数值抛 TypeError（与旧比较抛错同面）。"""
    import math
    from numbers import Real

    if isinstance(value, Real):  # bool 是 Real 子类，同旧比较语义
        number = float(value)
    else:
        try:
            number = float(value)  # Decimal 等可转数值
        except (TypeError, ValueError):
            raise TypeError(
                f"alert metric value must be numeric, got {type(value).__name__}"
            ) from None
        if isinstance(value, str):
            raise TypeError("alert metric value must be numeric, got str")
    if math.isnan(number):
        return {"special": "nan"}
    if math.isinf(number):
        return {"special": "inf" if number > 0 else "-inf"}
    return {"value": number}


def _alert_core_call(method: str, facts: dict[str, Any]) -> Any:
    from src.dual_engine.alert_rule import GLOBAL_SPACE, default_client

    return default_client().call(method, GLOBAL_SPACE, facts)


class AlertSeverity(Enum):
    """Alert severity levels."""
    LOW = auto()
    MEDIUM = auto()
    HIGH = auto()
    CRITICAL = auto()


class AlertState(Enum):
    """Alert lifecycle states."""
    FIRING = auto()    # 正在触发
    RESOLVED = auto()  # 已解决
    SUPPRESSED = auto()  # 已抑制


class AlertType(Enum):
    """Types of alerts supported."""
    METRIC_THRESHOLD = "metric_threshold"      # 指标阈值告警
    LOG_PATTERN = "log_pattern"               # 日志模式告警
    SERVICE_DOWN = "service_down"             # 服务 down 告警
    ERROR_RATE = "error_rate"                 # 错误率告警
    LATENCY = "latency"                       # 延迟告警
    CUSTOM = "custom"                         # 自定义告警


@dataclass
class AlertThreshold:
    """Threshold configuration for metric alerts.

    本模块只定义一次：此前同名类定义两遍、后者遮蔽前者，且两份都没有
    ``from_dict``/``to_dict``——``Alert.from_dict`` 带 threshold 时直接
    AttributeError，``Alert.to_dict`` 又不写 threshold，往返即丢。
    """
    operator: str          # "gt", "gte", "lt", "lte", "eq", "ne"
    value: float           # 阈值
    duration: float = 0.0  # 持续时长(秒)，阈值必须连续触发多长时间才报警
    timeout: float = 0.0  # 超时时间(秒)，若长时间未恢复则触发持续告警

    def check(self, current_value: float) -> Optional[bool]:
        """
        Check if current value triggers the threshold.

        Returns:
            None: unknown operator (never fires) or core unavailable
            True: value exceeds threshold
            False: value below threshold

        判定唯一权威 TS 核心（alert-rule.ts check）；核心不可用
        fail-closed 返回 None，绝不编造触发。
        """
        try:
            verdict = _alert_core_call("check", {
                "operator": alert_operator_fact(self.operator),
                "threshold": _num_fact(self.value),
                "current": _num_fact(current_value),
            })
        except TypeError:
            raise
        except Exception as exc:  # 核心不可用：fail-closed
            logger.error("alert threshold check core unavailable: %s", exc)
            return None
        triggered = verdict.get("triggered") if isinstance(verdict, dict) else None
        return triggered if isinstance(triggered, bool) else None

    def to_dict(self) -> Dict[str, Any]:
        operator = label_or_none(self.operator)
        value = finite_or_none(self.value)
        if operator is None or value is None:
            raise ValueError("alert threshold shape invalid")
        return {
            "operator": operator,
            "value": value,
            "duration": duration_or_default(
                self.duration, 0.0, low=0.0, high=86400.0),
            "timeout": duration_or_default(
                self.timeout, 0.0, low=0.0, high=86400.0),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AlertThreshold":
        if data is None:
            data = {}
        if not isinstance(data, dict):
            raise ValueError("alert threshold must be an object")
        operator = label_or_none(data.get("operator", "gte"))
        value = finite_or_none(data.get("value", 0.0))
        if operator is None or value is None:
            raise ValueError("alert threshold operator/value invalid")
        return cls(
            operator=operator,
            value=value,
            duration=duration_or_default(
                data.get("duration", 0.0), 0.0, low=0.0, high=86400.0),
            timeout=duration_or_default(
                data.get("timeout", 0.0), 0.0, low=0.0, high=86400.0),
        )


@dataclass
class Alert:
    """Core alert data model."""
    id: str
    alert_type: AlertType
    name: str
    severity: AlertSeverity
    message: str
    source: str          # 触发源 (service, component, metric)
    metric_name: Optional[str] = None  # 关联的指标名
    threshold: Optional[AlertThreshold] = None  # 关联的阈值配置
    state: AlertState = AlertState.FIRING
    fired_at: float = field(default_factory=datetime.now().timestamp)
    resolved_at: Optional[float] = None
    tags: Dict[str, str] = field(default_factory=dict)
    extra: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization. 篡改形状拒绝，
        容器 secret 不骑行、枚举串不崩。"""
        self.validate()
        return {
            "id": self.id,
            "alert_type": self.alert_type.value,
            "name": self.name,
            "severity": self.severity.name,
            "message": self.message,
            "source": self.source,
            "metric_name": self.metric_name,
            "threshold": self.threshold.to_dict() if self.threshold else None,
            "state": self.state.name,
            "fired_at": self.fired_at,
            "resolved_at": self.resolved_at,
            "tags": self.tags,
            "extra": self.extra,
        }

    def validate(self) -> None:
        """落盘前形状判定（warning_value 唯一权威）：坏形状拒绝，
        不让半成品进 store 毒化内存与后续保存。"""
        if alert_id_or_none(self.id) is None \
                or not isinstance(self.alert_type, AlertType) \
                or not isinstance(self.severity, AlertSeverity) \
                or not isinstance(self.state, AlertState) \
                or label_or_none(self.name, allow_empty=True) is None \
                or message_or_none(self.message) is None \
                or label_or_none(self.source, allow_empty=True) is None \
                or epoch_or_none(self.fired_at) is None \
                or tags_or_none(self.tags) is None \
                or extra_or_none(self.extra) is None:
            raise ValueError("alert shape invalid")
        if self.metric_name is not None \
                and label_or_none(self.metric_name) is None:
            raise ValueError("alert metric_name invalid")
        if self.resolved_at is not None \
                and epoch_or_none(self.resolved_at) is None:
            raise ValueError("alert resolved_at invalid")
        if self.threshold is not None:
            if not isinstance(self.threshold, AlertThreshold):
                raise ValueError("alert threshold invalid")
            AlertThreshold.from_dict(self.threshold.to_dict())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Alert":
        """Create Alert from dictionary. 坏形状抛 ValueError，
        存量坏行由 store 逐行跳过，不整库清零。"""
        if not isinstance(data, dict):
            raise ValueError("alert must be an object")
        import uuid
        alert_id = alert_id_or_none(data.get("id")) \
            if data.get("id") is not None else uuid.uuid4().hex
        alert_type = alert_type_or_none(
            data.get("alert_type", "metric_threshold"))
        severity = severity_or_none(data.get("severity", "LOW"))
        state = state_or_none(data.get("state", "FIRING"))
        name = label_or_none(data.get("name", ""), allow_empty=True)
        message = message_or_none(data.get("message", ""))
        source = label_or_none(data.get("source", ""), allow_empty=True)
        fired_at = epoch_or_none(
            data.get("fired_at", datetime.now().timestamp()))
        resolved_at = data.get("resolved_at")
        if resolved_at is not None:
            resolved_at = epoch_or_none(resolved_at)
            if resolved_at is None:
                raise ValueError("alert resolved_at invalid")
        metric_name = data.get("metric_name")
        if metric_name is not None:
            metric_name = label_or_none(metric_name)
            if metric_name is None:
                raise ValueError("alert metric_name invalid")
        tags = tags_or_none(data.get("tags", {}))
        extra = extra_or_none(data.get("extra", {}))
        if None in (alert_id, alert_type, severity, state, name,
                    message, source, fired_at, tags, extra):
            raise ValueError("alert shape invalid")
        threshold = data.get("threshold")
        return cls(
            id=alert_id,
            alert_type=alert_type,
            name=name,
            severity=severity,
            message=message,
            source=source,
            metric_name=metric_name,
            threshold=AlertThreshold.from_dict(threshold)
            if threshold else None,
            state=state,
            fired_at=fired_at,
            resolved_at=resolved_at,
            tags=tags,
            extra=extra,
        )


@dataclass
class AlertRule:
    """Alert rule definition for automated monitoring."""
    id: str
    name: str
    description: str
    alert_type: AlertType
    metric_name: str
    threshold: AlertThreshold
    severity: AlertSeverity = AlertSeverity.MEDIUM
    evaluation_interval: float = 60.0  # 评估间隔(秒)
    evaluation_count: int = 1  # 需连续多少次评估才触发
    tags: Dict[str, str] = field(default_factory=dict)
    receiver: str = "console"  # 告警接收渠道
    enabled: bool = True

    def _build_alert(self, current_metric: float) -> Alert:
        """本地构造告警（文案/身份留 Python，不判定）。alert id
        确定性等于 rule id：一规则一活跃告警，持续越界刷新同一条，
        不每 tick 造新 id 冲 store 与通知出口。"""
        return Alert(
            id=self.id,
            alert_type=self.alert_type,
            name=self.name,
            severity=self.severity,
            message=f"{self.name}: {self.metric_name} = {current_metric} exceeds threshold {self.threshold.value} ({self.threshold.operator})",
            source="observability.alerting",
            metric_name=self.metric_name,
            threshold=self.threshold,
            state=AlertState.FIRING,
            tags=self.tags,
        )

    def evaluate(self, current_metric: float, history: List[float] = None) -> Optional[Alert]:
        """
        Evaluate alert rule against current metric value.

        Returns:
            Alert if threshold crossed, None otherwise

        判定唯一权威 TS 核心（alert-rule.ts evaluate：enabled 门 +
        算子真值表）；核心不可用 fail-closed 返回 None。
        """
        if not isinstance(self.threshold, AlertThreshold):
            logger.error("alert rule threshold shape invalid")
            return None
        try:
            self.validate()
        except ValueError:
            logger.error("alert rule shape invalid")
            return None
        try:
            enabled = alert_flag(self.enabled)
            verdict = _alert_core_call("evaluate", {
                "enabled": enabled,
                "operator": alert_operator_fact(self.threshold.operator),
                # 禁用时旧判定不读数值：哑事实保非数值不抛错语义，
                # TS enabled 门在读数值事实前短路。
                "threshold": _num_fact(self.threshold.value) if enabled else {"value": 0},
                "current": _num_fact(current_metric) if enabled else {"value": 0},
            })
        except TypeError:
            raise
        except Exception as exc:  # 核心不可用：fail-closed，不编告警
            logger.error("alert rule evaluate core unavailable: %s", exc)
            return None
        if isinstance(verdict, dict) and verdict.get("triggered") is True:
            return self._build_alert(current_metric)
        return None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization (store persistence).
        篡改形状拒绝，容器 secret 不骑行。"""
        self.validate()
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "alert_type": self.alert_type.value,
            "metric_name": self.metric_name,
            "threshold": self.threshold.to_dict(),
            "severity": self.severity.name,
            "evaluation_interval": self.evaluation_interval,
            "evaluation_count": self.evaluation_count,
            "tags": self.tags,
            "receiver": self.receiver,
            "enabled": self.enabled,
        }

    def validate(self) -> None:
        if alert_id_or_none(self.id) is None \
                or not isinstance(self.alert_type, AlertType) \
                or not isinstance(self.severity, AlertSeverity) \
                or label_or_none(self.name, allow_empty=True) is None \
                or message_or_none(self.description) is None \
                or label_or_none(self.metric_name) is None \
                or label_or_none(self.receiver) is None \
                or count_or_none(self.evaluation_count) is None \
                or finite_or_none(self.evaluation_interval) is None \
                or not 1.0 <= float(self.evaluation_interval) <= 86400.0 \
                or tags_or_none(self.tags) is None \
                or not isinstance(self.enabled, bool):
            raise ValueError("alert rule shape invalid")
        if not isinstance(self.threshold, AlertThreshold):
            raise ValueError("alert rule threshold invalid")
        AlertThreshold.from_dict(self.threshold.to_dict())

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AlertRule":
        """Create AlertRule from dictionary (store load)."""
        if not isinstance(data, dict):
            raise ValueError("alert rule must be an object")
        rule_id = alert_id_or_none(data.get("id"))
        name = label_or_none(data.get("name", ""), allow_empty=True)
        description = message_or_none(data.get("description", ""))
        alert_type = alert_type_or_none(
            data.get("alert_type", "metric_threshold"))
        metric_name = label_or_none(data.get("metric_name"))
        severity = severity_or_none(data.get("severity", "MEDIUM"))
        evaluation_count = count_or_none(data.get("evaluation_count", 1))
        tags = tags_or_none(data.get("tags", {}))
        receiver = label_or_none(data.get("receiver", "console"))
        if None in (rule_id, name, description, alert_type, metric_name,
                    severity, evaluation_count, tags, receiver):
            raise ValueError("alert rule shape invalid")
        return cls(
            id=rule_id,
            name=name,
            description=description,
            alert_type=alert_type,
            metric_name=metric_name,
            threshold=AlertThreshold.from_dict(
                data["threshold"] if data.get("threshold") is not None
                else {}),
            severity=severity,
            evaluation_interval=duration_or_default(
                data.get("evaluation_interval", 60.0), 60.0,
                low=1.0, high=86400.0),
            evaluation_count=evaluation_count,
            tags=tags,
            receiver=receiver,
            enabled=parse_bool(data.get("enabled", True), True),
        )


@dataclass
class AlertManager:
    """
    Central alert management system.

    Features:
    - Alert rule management
    - Automatic evaluation against metrics
    - Alert state tracking (firing/resolved/suppressed)
    - Notification routing
    - Alert deduplication
    """

    def __init__(self):
        self.rules: Dict[str, AlertRule] = {}
        self.alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self._evaluation_count = 0

    def add_rule(self, rule: AlertRule) -> None:
        """Add an alert rule. 垃圾/篡改形状拒绝，不毒化注册表。"""
        if not isinstance(rule, AlertRule):
            raise ValueError("rule must be AlertRule")
        rule.validate()
        self.rules[alert_id_or_none(rule.id)] = rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove an alert rule."""
        judged = alert_id_or_none(rule_id)
        if judged is not None and judged in self.rules:
            del self.rules[judged]
            return True
        return False

    def get_rule(self, rule_id: str) -> Optional[AlertRule]:
        """Get an alert rule by ID."""
        judged = alert_id_or_none(rule_id)
        rule = self.rules.get(judged) if judged is not None else None
        return rule if isinstance(rule, AlertRule) else None

    def list_rules(self) -> List[AlertRule]:
        """List all alert rules（篡改行跳过）。"""
        return [r for r in self.rules.values()
                if isinstance(r, AlertRule)]

    def evaluate_all(self, metrics: Dict[str, float]) -> List[Alert]:
        """
        Evaluate all rules against current metrics.

        转移判定唯一权威 TS 核心（alert-rule.ts evaluate_batch）：
        缺指标跳过（不自动恢复）；新触发派发+入历史；持续触发只
        刷新不重派；恢复/禁用/未知算子在 store 在位且曾 firing
        时自动恢复。本模块只抽事实、按裁定做本地副作用（告警
        构造、store 派发/恢复、历史登记）。核心不可用
        fail-closed：返回空、不派发不恢复，firing 状态不动。

        Args:
            metrics: Dict of metric_name -> current_value

        Returns:
            List of NEWLY triggered alerts (transitions into firing only).
        """
        metrics = alert_metrics_or_empty(metrics)
        rules = []
        for rule in self.rules.values():
            if not isinstance(rule, AlertRule) \
                    or not isinstance(rule.threshold, AlertThreshold):
                continue
            try:
                rule.validate()
            except ValueError:
                continue
            rules.append(rule)
        # Read the currently-firing set ONCE so we can tell a new episode
        # from an already-firing one within this pass.
        try:
            from .store import get_alert_store
            store = get_alert_store()
            firing_ids = {a.id for a in store.list_firing()}
        except Exception:  # noqa: BLE001 - never break evaluation on store hiccup
            store = None
            firing_ids = set()

        facts = []
        for rule in rules:
            present = rule.metric_name in metrics
            readable = present and alert_flag(rule.enabled)
            try:
                threshold_fact = _num_fact(rule.threshold.value) \
                    if readable else {"value": 0}
                current_fact = _num_fact(metrics[rule.metric_name]) \
                    if readable else None
            except TypeError:
                # 单条坏指标不整批崩：读缺指标跳过（不触发不恢复）。
                present = False
                readable = False
                threshold_fact = {"value": 0}
                current_fact = None
            facts.append({
                "enabled": alert_flag(rule.enabled),
                "operator": alert_operator_fact(rule.threshold.operator),
                # 缺指标/禁用时旧判定不读数值：哑事实保不抛错语义。
                "threshold": threshold_fact,
                "current": current_fact,
                "metric_present": present,
                "already_firing": rule.id in firing_ids,
                "store_present": store is not None,
            })
        try:
            verdict = _alert_core_call("evaluate_batch", {"rules": facts})
            verdicts = verdict.get("verdicts") if isinstance(verdict, dict) else None
            if not isinstance(verdicts, list) or len(verdicts) != len(rules):
                raise ValueError("alert rule core returned malformed verdicts")
        except TypeError:
            raise
        except Exception as exc:  # 核心不可用：fail-closed，不编造转移
            logger.error("alert evaluate_all core unavailable: %s", exc)
            return []

        new_alerts = []
        for rule, item in zip(rules, verdicts, strict=True):
            outcome = item.get("outcome") if isinstance(item, dict) else None
            if outcome in ("new_firing", "refresh_firing"):
                alert = rule._build_alert(metrics[rule.metric_name])
                # Manager registry: keep the latest view in memory.
                self.alerts[alert.id] = alert
                try:
                    from .store import emit_alert

                    emit_alert(alert, dispatch=item.get("dispatch") is True)
                except Exception as _emit_exc:  # noqa: BLE001 - never mask alert
                    from src.common.atomic_write import is_storage_failure

                    logger.error(
                        "告警未能保存 %s (%s)：%s",
                        alert.id, alert.metric_name, _emit_exc,
                        exc_info=not is_storage_failure(_emit_exc),
                    )
                if item.get("history") is True:
                    self.alert_history.append(alert)
                    new_alerts.append(alert)
            elif outcome == "auto_resolve" and store is not None:
                try:
                    store.resolve_alert(rule.id)
                    if rule.id in self.alerts:
                        self.alerts[rule.id].state = AlertState.RESOLVED
                except Exception:  # noqa: BLE001 - resolve must never raise
                    pass
            # skip_missing / idle: no local effect (judged in TS core).
        return new_alerts

    def resolve_alert(self, alert_id: str) -> bool:
        """Mark an alert as resolved."""
        judged = alert_id_or_none(alert_id)
        alert = self.alerts.get(judged) if judged is not None else None
        if isinstance(alert, Alert):
            alert.state = AlertState.RESOLVED
            alert.resolved_at = datetime.now().timestamp()
            return True
        return False

    def get_active_alerts(self) -> List[Alert]:
        """Get all currently firing alerts（篡改行跳过）。"""
        return [a for a in self.alerts.values()
                if isinstance(a, Alert) and a.state == AlertState.FIRING]

    def get_alerts_by_severity(self, severity: AlertSeverity) -> List[Alert]:
        """Get alerts by severity level（篡改行跳过）。"""
        return [a for a in self.alerts.values()
                if isinstance(a, Alert) and a.severity == severity]


# Module-level convenience functions
_default_manager: Optional[AlertManager] = None


def get_alert_manager() -> AlertManager:
    """Get the default alert manager instance."""
    global _default_manager
    if _default_manager is None:
        _default_manager = AlertManager()
    return _default_manager


def add_alert_rule(rule: AlertRule) -> None:
    """Add an alert rule to the default manager."""
    get_alert_manager().add_rule(rule)


def evaluate_alerts(metrics: Dict[str, float]) -> List[Alert]:
    """Evaluate all alert rules against current metrics."""
    return get_alert_manager().evaluate_all(metrics)


def resolve_alert(alert_id: str) -> bool:
    """Resolve an alert by ID."""
    return get_alert_manager().resolve_alert(alert_id)


def get_active_alerts() -> List[Alert]:
    """Get all currently firing alerts."""
    return get_alert_manager().get_active_alerts()
