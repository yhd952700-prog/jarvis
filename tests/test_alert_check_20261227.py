"""alert-check 20261227 guards: residual alert shapes fail-closed."""
import pytest

from src.gateway.config_consumption import check_budget_alert
from src.tasks.alert_push import (
    _circuit_event_id,
    bot_anomaly_payload,
    circuit_payload,
)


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
