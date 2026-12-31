"""S3-4 异常与熔断通报信源：去重、best-effort、人话文案、熔断挂钩。

通道（webpush）在 S3-2 已齐，本线只验信源：事件进来 → 文案成形 →
去重记账 → best-effort 发送；以及两个既有熔断器的监听挂钩真被触发。
真推送发不出去（无真实订阅）时以捕获发送函数验证，不假装真发过。
"""

from __future__ import annotations

import time

import pytest

from src.tasks import alert_push


@pytest.fixture(autouse=True)
def _reset_attempted():
    alert_push._ATTEMPTED.clear()
    yield
    alert_push._ATTEMPTED.clear()


def _ok_sender(captured):
    def send(payload, account=None):
        captured.append(payload)
        return {"sent": 1, "failed": 0}

    return send


def test_notify_event_sends_once_and_dedupes():
    captured = []
    payload = alert_push.bot_anomaly_payload("bot-a", "一件活没做成")
    first = alert_push.notify_event(
        kind=alert_push.KIND_BOT_ANOMALY, event_id="e1",
        payload=payload, account="root", sender=_ok_sender(captured),
    )
    second = alert_push.notify_event(
        kind=alert_push.KIND_BOT_ANOMALY, event_id="e1",
        payload=payload, account="root", sender=_ok_sender(captured),
    )
    assert first["status"] == "sent"
    assert second["status"] == "duplicate_skipped"
    assert len(captured) == 1
    ledger = alert_push.alert_ledger()
    assert ledger["entries"]["bot_anomaly:e1"]["status"] == "sent"


def test_notify_event_dedupe_key_includes_kind():
    captured = []
    payload = alert_push.patrol_payload("t", "b")
    alert_push.notify_event(kind="patrol", event_id="x", payload=payload,
                            account="root", sender=_ok_sender(captured))
    alert_push.notify_event(kind="circuit", event_id="x", payload=payload,
                            account="root", sender=_ok_sender(captured))
    assert len(captured) == 2  # (kind, id) 才是去重键


def test_sender_failure_is_best_effort_and_recorded():
    def boom(payload, account=None):
        raise RuntimeError("push service down")

    result = alert_push.notify_event(
        kind="patrol", event_id="e-fail",
        payload=alert_push.patrol_payload("t", "b"), account="root", sender=boom,
    )
    assert result["status"] == "failed"  # 不抛给调用方
    entry = alert_push.alert_ledger()["entries"]["patrol:e-fail"]
    assert entry["status"] == "failed"
    assert "RuntimeError" in entry["reason"]


def test_disabled_and_no_subscription_statuses_are_honest():
    payload = alert_push.patrol_payload("t", "b")
    r1 = alert_push.notify_event(
        kind="patrol", event_id="e-dis", payload=payload, account="root",
        sender=lambda p, account=None: {"sent": 0, "failed": 0, "reason": "disabled"},
    )
    r2 = alert_push.notify_event(
        kind="patrol", event_id="e-nosub", payload=payload, account="root",
        sender=lambda p, account=None: {"sent": 0, "failed": 0, "reason": "no_subscriptions"},
    )
    assert r1["status"] == "skipped_disabled"
    assert r2["status"] == "skipped_no_subscriptions"


def test_payloads_are_human_worded():
    bot = alert_push.bot_anomaly_payload("巡检 Bot", "任务连续失败")
    assert "巡检 Bot" in bot["title"] and "巡检 Bot" in bot["body"]
    opened = alert_push.circuit_payload("deepseek 通道", "连续失败 3 次")
    assert "熔断" in opened["title"]
    recovered = alert_push.circuit_payload("deepseek 通道", "", recovered=True)
    assert "恢复" in recovered["title"]


def test_provider_health_registry_fires_trip_once_and_recovery():
    from src.ai import providers

    events = []
    providers._circuit_listeners.clear()
    providers.register_circuit_listener(events.append)
    try:
        registry = providers.ProviderHealthRegistry(
            failure_threshold=3, base_cooldown_seconds=60.0
        )
        registry.record_failure("model-x")
        registry.record_failure("model-x")
        assert events == []  # 未达阈值不发
        registry.record_failure("model-x")
        assert len(events) == 1
        assert events[0]["recovered"] is False
        assert events[0]["opens"] == 1
        registry.record_failure("model-x")  # 已打开期间不重复发
        assert len(events) == 1
        registry.record_success("model-x")
        assert len(events) == 2
        assert events[1]["recovered"] is True
    finally:
        providers._circuit_listeners.clear()


def test_resilience_breaker_fires_on_open():
    from src.resilience import circuit_breaker as cb_module

    events = []
    cb_module._state_listeners.clear()
    cb_module.register_state_listener(events.append)
    try:
        breaker = cb_module.CircuitBreaker(failure_threshold=2, name="svc-y")

        def fail():
            raise RuntimeError("down")

        for _ in range(2):
            with pytest.raises(RuntimeError):
                breaker.call(fail)
        assert breaker.state == cb_module.CircuitState.OPEN
        assert len(events) == 1
        assert events[0]["name"] == "svc-y"
    finally:
        cb_module._state_listeners.clear()


def test_wire_circuit_events_end_to_end(monkeypatch):
    """接线后 ProviderHealthRegistry 跳闸 → alert 台账出现一条 circuit。"""
    from src.ai import providers

    providers._circuit_listeners.clear()
    alert_push._ATTEMPTED.clear()
    monkeypatch.setattr(alert_push, "_WIRED", False)
    captured = []
    try:
        assert alert_push.wire_circuit_events(account="root", sender=_ok_sender(captured)) is True
        # 幂等：再接一次不重复注册
        assert alert_push.wire_circuit_events(account="root", sender=_ok_sender(captured)) is True
        registry = providers.ProviderHealthRegistry(
            failure_threshold=1, base_cooldown_seconds=30.0
        )
        registry.record_failure("model-wire")
        deadline = time.time() + 5.0
        entry = None
        while time.time() < deadline:
            entry = alert_push.alert_ledger()["entries"].get(
                "circuit:model-wire:open:1"
            )
            # 台账先落 attempting、守护线程发送后才转 sent：
            # 等到终态 sent 才停（见条目即 break 是竞态，CI 实测）。
            if entry and entry["status"] == "sent":
                break
            time.sleep(0.05)
        assert entry is not None and entry["status"] == "sent"
        assert len(captured) == 1  # 只发一次（双保险：监听只注册一份）
    finally:
        providers._circuit_listeners.clear()
        monkeypatch.setattr(alert_push, "_WIRED", False)
