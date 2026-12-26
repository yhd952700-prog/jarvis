"""警告核查（warning-check 20261226）。

登记：docs/WARNING-CHECK-20261226.md
范围：系统告警产生/分级/落盘/查询/确认/抑制与存量坏行。
投递面归 delivery-check，不重做。
"""
from __future__ import annotations

import json

import pytest

from src.common.warning_value import (
    alert_id_or_none,
    epoch_or_none,
    severity_or_none,
    state_or_none,
)
from src.observability.alerts.models import (
    Alert,
    AlertRule,
    AlertSeverity,
    AlertState,
    AlertType,
)
from src.observability.alerts.store import AlertStore


def _alert(**kw):
    base = dict(id="a1", alert_type=AlertType.CUSTOM, name="Disk",
                severity=AlertSeverity.HIGH, message="full", source="t")
    base.update(kw)
    return Alert(**base)


def test_warning_value_judgement():
    assert severity_or_none(" high ") is AlertSeverity.HIGH
    assert severity_or_none(AlertSeverity.LOW) is AlertSeverity.LOW
    assert severity_or_none("bogus") is None
    assert severity_or_none(True) is None
    assert state_or_none("resolved") is AlertState.RESOLVED
    assert state_or_none("ACKED") is None
    assert alert_id_or_none(" a-1 ") == "a-1"
    assert alert_id_or_none(["x"]) is None
    assert alert_id_or_none("a\nb") is None
    assert epoch_or_none(12) == 12.0
    assert epoch_or_none(float("inf")) is None
    assert epoch_or_none(True) is None
    assert epoch_or_none("12") is None


def test_from_dict_normalizes_and_rejects_garbage():
    a = Alert.from_dict({"id": " a ", "severity": "high",
                         "state": "resolved", "alert_type": "CUSTOM",
                         "name": "Disk", "message": "full",
                         "source": "t", "tags": {"k": "v"}})
    assert a.id == "a" and a.severity is AlertSeverity.HIGH
    assert a.state is AlertState.RESOLVED
    for bad in ({"id": "a", "severity": "bogus"},
                {"id": "a", "state": "ACKED"},
                {"id": "a", "alert_type": "nope"},
                {"id": ["a"]},
                {"id": "a", "tags": ["x"]},
                {"id": "a", "tags": {"k": 1}},
                {"id": "a", "fired_at": "yesterday"},
                {"id": "a", "threshold": "junk"},
                {"id": "a", "threshold": {"value": "abc"}},
                "junk"):
        with pytest.raises(ValueError):
            Alert.from_dict(bad)
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r", "evaluation_count": float("inf")})
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r", "evaluation_count": True})
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r"})  # metric_name 缺失
    with pytest.raises(ValueError):
        AlertRule.from_dict({"id": "r", "metric_name": "m",
                             "threshold": "junk"})


def test_store_bad_row_does_not_wipe_good(tmp_path):
    p = tmp_path / "a.json"
    good = _alert(id="good").to_dict()
    rule = {"id": "r1", "name": "R", "description": "",
            "alert_type": "custom", "metric_name": "m",
            "threshold": {"operator": "gt", "value": 1},
            "severity": "LOW"}
    p.write_text(json.dumps({
        "hash_alg": "sha256", "hash_chain": [],
        "alerts": {"good": good,
                   "bad": {"id": "bad", "severity": "bogus"},
                   "junk": "x"},
        "rules": {"r1": rule, "bad": {"id": "bad"}},
    }), encoding="utf-8")
    s = AlertStore(str(p))
    assert list(s._alerts) == ["good"]
    assert list(s._rules) == ["r1"]


def test_store_top_level_shape_tolerated(tmp_path):
    p = tmp_path / "a.json"
    p.write_text(json.dumps({"alerts": [], "rules": "x",
                             "hash_chain": "x"}), encoding="utf-8")
    s = AlertStore(str(p))
    assert s.list_alerts() == [] and s.list_rules() == []


def test_emit_invalid_leaves_no_poison(tmp_path):
    s = AlertStore(str(tmp_path / "a.json"))
    bad = _alert(id="x")
    bad.severity = "HIGH"
    with pytest.raises(ValueError):
        s.emit_alert(bad, dispatch=False)
    assert s.list_alerts() == []
    bad2 = _alert(id="y")
    bad2.id = ["list"]
    with pytest.raises(ValueError):
        s.emit_alert(bad2, dispatch=False)
    assert s.list_alerts() == []
    # 合法仍可发
    assert s.emit_alert(_alert(), dispatch=False) == "a1"
    assert s.get_alert(["a1"]) is None
    assert s.resolve_alert(["a1"]) is False
    assert s.resolve_alert("a1") is True
    assert s.get_alert("a1").state is AlertState.RESOLVED


def test_add_rules_atomic_and_bad_id_safe(tmp_path):
    s = AlertStore(str(tmp_path / "a.json"))
    good = AlertRule.from_dict({"id": "r1", "name": "R",
                                "description": "", "alert_type": "custom",
                                "metric_name": "m",
                                "threshold": {"operator": "gt", "value": 1}})
    bad = AlertRule.from_dict({"id": "r2", "name": "R",
                               "description": "", "alert_type": "custom",
                               "metric_name": "m",
                               "threshold": {"operator": "gt", "value": 1}})
    bad.severity = "LOW"
    with pytest.raises(ValueError):
        s.add_rules([good, bad])
    assert s.list_rules() == []
    assert s.get_rule(["r1"]) is None
    assert s.remove_rule(["r1"]) is False
