"""alert-check 20261227 guards: residual alert shapes fail-closed."""
import pytest

from src.cost.cost_tracker import AlertLevel, CostAlert, CostTracker
from src.gateway.config_consumption import check_budget_alert
from src.tasks.alert_push import (
    _circuit_event_id,
    bot_anomaly_payload,
    circuit_payload,
)


def test_cost_alert_garbage_refused_no_echo():
    with pytest.raises(ValueError) as exc:
        CostAlert(budget_name={"secret": "sk-x"}, level=AlertLevel.CRITICAL,
                  threshold_pct=50, current_spend=1, budget_limit=2,
                  message="m")
    assert "sk-x" not in str(exc.value)
    for kwargs in (
        dict(level="critical"), dict(level={"x": 1}),
        dict(threshold_pct=float("nan")), dict(threshold_pct=-1),
        dict(threshold_pct=10000), dict(current_spend=float("inf")),
        dict(current_spend=-1), dict(budget_limit=None),
        dict(budget_limit=0), dict(message={"k": "v"}),
        dict(message="x" * 5000), dict(timestamp="bad"),
        dict(timestamp=float("inf")), dict(timestamp=-1),
        dict(budget_name=""), dict(budget_name="a\nb"),
        dict(current_spend=True),
    ):
        base = dict(budget_name="b", level=AlertLevel.INFO,
                    threshold_pct=50, current_spend=1, budget_limit=2,
                    message="m", timestamp=1.0)
        base.update(kwargs)
        with pytest.raises(ValueError):
            CostAlert(**base)
    ok = CostAlert("b", AlertLevel.WARNING, 80, 8, 10, "near", 2.0)
    assert ok.to_dict()["level"] == "warning"


def test_recent_alerts_tampered_rows_skipped():
    tracker = CostTracker()
    good = CostAlert("b", AlertLevel.INFO, 50, 1, 2, "m", 1.0)
    bad = CostAlert("b", AlertLevel.INFO, 50, 1, 2, "m", 2.0)
    bad.timestamp = "bad"
    bad2 = CostAlert("b", AlertLevel.INFO, 50, 1, 2, "m", 3.0)
    bad2.level = "info"
    tracker.alerts = [None, "x", bad, bad2, good]
    assert tracker.recent_alerts() == [good]
    assert tracker.recent_alerts(level="info") == [good]
    assert tracker.recent_alerts(level={"x": 1}) == []
    tracker.alerts = "garbage"
    assert tracker.recent_alerts() == []


def test_alert_push_payload_no_container_repr_bounded_tag():
    payload = bot_anomaly_payload({"secret": "sk-y"}, {"secret": "sk-z"})
    assert "sk-y" not in str(payload)
    assert "sk-z" not in str(payload)
    assert len(payload["tag"]) <= 128
    payload = circuit_payload("s" * 500, "d", recovered="false")
    assert "已恢复" not in payload["title"]
    assert "熔断" in payload["title"]
    assert len(payload["tag"]) <= 128
    payload = bot_anomaly_payload("bot\nname", "x")
    assert "\n" not in payload["tag"]
    assert circuit_payload("chan", "d", recovered=True)["title"].startswith(
        "通道已恢复")


def test_circuit_event_id_garbage_no_crash_no_repr():
    assert _circuit_event_id({"secret": "sk-q"}, "garbage").endswith(":open:0")
    assert "sk-q" not in _circuit_event_id({"secret": "sk-q"}, 1)
    assert _circuit_event_id("x", float("nan")).endswith(":open:0")
    assert _circuit_event_id("x", -5).endswith(":open:0")
    assert _circuit_event_id("x", 3) == "x:open:3"


def test_budget_alert_garbage_inputs_no_crash():
    for owner, bot in (("o", ["x"]), ("o", "bot"), ({"s": 1}, {"id": "b"}),
                       ("o", {"id": {"s": 1}}), (None, None)):
        result = check_budget_alert(owner, bot, month={"m": 1},
                                    usage="garbage")
        assert result["alert_pushed"] is False
        assert result["bot_id"] in ("", "b")
