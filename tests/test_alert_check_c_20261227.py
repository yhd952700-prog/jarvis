"""alert-check-c 守卫：提醒规则模型层篡改面 fail-closed。"""
import pytest

import src.observability.alerts.models as M
from src.observability.alerts.models import (
    Alert, AlertManager, AlertRule, AlertSeverity, AlertThreshold, AlertType,
)

SECRET = "s3cr3t-value"


def _rule(**kw):
    base = dict(id="r1", name="cpu-high", description="d",
                alert_type=AlertType.CUSTOM, metric_name="cpu",
                threshold=AlertThreshold("gt", 90.0))
    base.update(kw)
    return AlertRule(**base)


def test_manager_registry_garbage_fail_closed():
    m = AlertManager()
    with pytest.raises(ValueError):
        m.add_rule({"x": 1})
    with pytest.raises(ValueError):
        m.add_rule(_rule(id=["secret"]))
    with pytest.raises(ValueError):
        m.add_rule(_rule(name={"secret": SECRET}))
    m.add_rule(_rule())
    assert m.get_rule("r1") is not None
    assert m.get_rule(["x"]) is None
    assert m.remove_rule({"x": 1}) is False
    assert m.resolve_alert(["x"]) is False
    m.alerts["bad"] = {"bad": 1}
    m.rules["bad"] = {"bad": 1}
    assert m.get_active_alerts() == []
    assert m.get_alerts_by_severity(AlertSeverity.LOW) == []
    assert [r.id for r in m.list_rules()] == ["r1"]


def test_evaluate_enabled_flag_and_operator_judged(monkeypatch):
    facts = {}
    monkeypatch.setattr(M, "_alert_core_call",
                        lambda method, f: (facts.update(f),
                                           {"triggered": True})[1])
    # enabled="false" 不得假启用
    assert _rule(enabled="false").evaluate(99.0) is None
    assert facts.get("enabled") is not True
    # operator 容器不骑行 IPC/文案，读未知算子不触发
    alert = _rule(threshold=AlertThreshold(["secret-op"], 90.0)).evaluate(99.0)
    assert alert is None
    assert "secret-op" not in str(facts)
    # threshold 篡改 None fail-closed 不崩
    rule = _rule()
    rule.threshold = None
    assert rule.evaluate(99.0) is None
    # name 容器 secret 不进告警文案
    assert _rule(name={"secret": SECRET}).evaluate(99.0) is None


def test_evaluate_all_metrics_garbage_no_batch_crash(monkeypatch):
    m = AlertManager()
    m.add_rule(_rule())
    m.rules["bad"] = {"bad": 1}
    for metrics in ("cpu", None, ["cpu"], {"cpu": {"secret": SECRET}},
                    {"cpu": "99"}):
        assert m.evaluate_all(metrics) == []


def test_to_dict_tampered_no_secret_ride():
    rule = _rule(name={"secret": SECRET})
    with pytest.raises(ValueError):
        rule.to_dict()
    rule = _rule(evaluation_interval="garbage")
    with pytest.raises(ValueError):
        rule.validate()
    with pytest.raises(ValueError):
        AlertThreshold("gt", float("nan")).to_dict()
    with pytest.raises(ValueError):
        AlertThreshold(["secret-op"], 1.0).to_dict()
    alert = Alert(id="a1", alert_type="custom", name="n",
                  severity=AlertSeverity.LOW, message="m", source="s",
                  tags={"k": {"secret": SECRET}})
    with pytest.raises(ValueError):
        alert.to_dict()
    alert.alert_type = AlertType.CUSTOM
    with pytest.raises(ValueError):
        alert.to_dict()


def test_from_dict_threshold_garbage_not_silent_default():
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r9", "metric_name": "cpu",
                             "threshold": []})
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r9", "metric_name": "cpu",
                             "threshold": "gt"})
    rule = AlertRule.from_dict({"id": "r9", "metric_name": "cpu",
                                "threshold": {"operator": "gt", "value": 5}})
    assert rule.threshold.value == 5.0
    # 缺 threshold 仍默认（存量兼容）
    assert AlertRule.from_dict({"id": "r9", "metric_name": "cpu"}).threshold
