"""Alerts-list judgement sole authority is the TS
core (dual274 A): gateway observability list_alerts /
list_alert_rules judge through
sidecar/src/alerts-list-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC (alert/rule content and exception text stay
local) and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.alerts_list_judgement as contract
from src.gateway import observability as mod


class _Alert:
    def __init__(self, fired_at, name):
        self.fired_at = fired_at
        self._name = name

    def to_dict(self):
        return {"name": self._name, "severity": "high",
                "state": "firing", "message": "cpu_usage = 91% > 80%"}


class _Store:
    def list_alerts(self):
        return [_Alert(10.5, "a"), _Alert(None, "b"),
                _Alert(20, "c")]

    def list_firing(self):
        return [_Alert(20, "c")]

    def list_rules(self):
        return [_Rule()]


class _Sev:
    name = "HIGH"


class _Type:
    value = "threshold"


class _Rule:
    id = "r1"
    name = "CPU"
    enabled = True
    severity = _Sev()
    alert_type = _Type()
    metric_name = "cpu_usage"
    description = "desc"


def test_alerts_list(monkeypatch):
    monkeypatch.setattr(mod, "AlertStore", _Store)
    out = mod.list_alerts()
    assert out["count"] == 3
    assert out["firing_count"] == 1
    assert [a["name"] for a in out["alerts"]] == ["c", "a", "b"]
    assert out["status_label"] == "正在告警"
    assert out["user_message"] == (
        "当前有 3 条告警记录，其中 1 条正在触发")
    assert out["alerts"][0]["severity_label"] == "严重"


def test_alert_rules(monkeypatch):
    monkeypatch.setattr(mod, "AlertStore", _Store)
    out = mod.list_alert_rules()
    assert out["count"] == 1
    rule = out["rules"][0]
    assert rule["severity"] == "HIGH"
    assert rule["alert_type"] == "threshold"
    assert rule["severity_label"] == "严重"
    assert rule["status_label"] == "已启用"
    assert rule["user_message"] == "CPU（严重）已启用"


def test_core_unavailable_fails_closed(monkeypatch):
    monkeypatch.setattr(mod, "AlertStore", _Store)

    def _down(*args, **kwargs):
        raise contract.AlertsListContractError("core down")

    monkeypatch.setattr(contract, "judge", _down)
    with pytest.raises(contract.AlertsListContractError):
        mod.list_alerts()


def test_payload_space_claim_refused():
    client = contract.resident_test_client()
    with pytest.raises(contract.AlertsListRefusalError):
        client.call("list", "global_legacy", {
            "phase": "alerts", "space_id": "other-space",
            "firing_count": "0", "rows": []})
