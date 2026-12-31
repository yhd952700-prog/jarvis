"""Dual-engine alert rule core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.alert_rule import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.alert_rule as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _rule(**kw):
    from src.observability.alerts.models import AlertRule, AlertThreshold

    base = dict(
        id="r1", name="CPU high", description="", alert_type="metric_threshold",
        metric_name="cpu", threshold=AlertThreshold(operator="gt", value=80.0),
    )
    base.update(kw)
    from src.observability.alerts.models import AlertType

    base["alert_type"] = AlertType(base["alert_type"])
    return AlertRule(**base)


def test_check_and_evaluate_through_ts_core(ts_core):
    from src.observability.alerts.models import AlertThreshold

    assert AlertThreshold("gt", 80.0).check(81.0) is True
    assert AlertThreshold("gt", 80.0).check(80.0) is False
    assert AlertThreshold("bogus", 80.0).check(999.0) is None
    assert _rule().evaluate(90.0) is not None
    assert _rule().evaluate(10.0) is None
    assert _rule(enabled=False).evaluate(999.0) is None


def test_evaluate_all_transitions_through_ts_core(ts_core, monkeypatch):
    from src.observability.alerts import models

    manager = models.AlertManager()
    manager.add_rule(_rule())
    emitted = []
    resolved = []

    class _Store:
        def __init__(self):
            self.firing = set()

        def list_firing(self):
            return [type("A", (), {"id": i})() for i in self.firing]

        def resolve_alert(self, alert_id):
            resolved.append(alert_id)
            self.firing.discard(alert_id)
            return True

    store = _Store()
    import src.observability.alerts.store as store_mod

    monkeypatch.setattr(store_mod, "get_alert_store", lambda: store)
    monkeypatch.setattr(
        store_mod, "emit_alert",
        lambda alert, dispatch=True: (emitted.append((alert.id, dispatch)),
                                      store.firing.add(alert.id)))
    # models imports these lazily from .store inside evaluate_all
    new = manager.evaluate_all({"cpu": 90.0})
    assert [a.id for a in new] == ["r1"]
    assert emitted == [("r1", True)]
    # sustained breach: refresh, no re-dispatch, not new
    assert manager.evaluate_all({"cpu": 95.0}) == []
    assert emitted[-1] == ("r1", False)
    # missing metric: skip, no auto-resolve
    assert manager.evaluate_all({}) == []
    assert resolved == []
    # recovered: auto-resolve
    assert manager.evaluate_all({"cpu": 10.0}) == []
    assert resolved == ["r1"]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.alert_rule as contract
    from src.dual_engine.computer import SidecarUnavailableError
    from src.observability.alerts import models

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    assert models.AlertThreshold("gt", 1.0).check(99.0) is None
    assert _rule().evaluate(99.0) is None
    manager = models.AlertManager()
    manager.add_rule(_rule())
    assert manager.evaluate_all({"cpu": 99.0}) == []


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.alert_rule import GLOBAL_SPACE, AlertRuleRefusalError

    with pytest.raises(AlertRuleRefusalError) as caught:
        ts_core.call("check", GLOBAL_SPACE, {
            "alert_rule_space_id": "other-space",
            "operator": "gt", "threshold": {"value": 1}, "current": {"value": 2},
        })
    assert caught.value.reason == "space_mismatch"
