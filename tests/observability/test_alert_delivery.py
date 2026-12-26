"""Prove alert delivery reaches a REAL sink (Apprise) and degrades safely.

2026-12-20 be-add 分片B：手写 WebhookSink 已删，多渠道投递唯一权威
为 Apprise（src/observability/alerts/notify_channels.py）。旧
``JARVIS_ALERT_WEBHOOK`` 自动迁移为 json(s):// 渠道。

Proves (honestly, with a mock Apprise factory — sandbox cannot reach
a real channel):
  (a) A configured channel actually attempts delivery with the alert
      title/body via Apprise.
  (b) With no channel configured, ``emit_alert`` falls back to console
      logging WITHOUT error and WITHOUT attempting delivery.
  (c) A delivery failure is swallowed (logged), never raised into the
      alert path — the alert is still persisted (fail-closed).
  (d) A real execution-failure event reaches the configured channel.
  (e) Legacy ``JARVIS_ALERT_WEBHOOK`` migrates to a json:// channel.

REDIRs ``AUDIT_DB_PATH``, ``JARVIS_WORKSPACE_ROOT`` and
``JARVIS_ALERTS_STORE_PATH`` to temp. No frozen HC-01 evidence store
is touched.
"""
from __future__ import annotations

import pytest

from src.observability.alerts.models import (
    Alert,
    AlertSeverity,
    AlertState,
    AlertType,
)
from src.observability.alerts.store import get_alert_store
from src.observability.alerts import notify_channels as nc
from src.observability.alerts import execution_binding as eb


class FakeApprise:
    instances = []
    fail = False

    def __init__(self):
        self.added = []
        self.notified = []
        FakeApprise.instances.append(self)

    def add(self, url):
        self.added.append(url)
        return True

    def notify(self, title=None, body=None, notify_type=None, **kw):
        if FakeApprise.fail:
            raise RuntimeError("network down")
        self.notified.append(
            {"title": title, "body": body, "notify_type": notify_type})
        return True

    def __len__(self):
        return len(self.added)


@pytest.fixture
def isolated_env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_ALERTS_STORE_PATH", str(tmp_path / "alerts.json"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit_store.db"))
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path / "ws"))
    monkeypatch.delenv("JARVIS_ALERT_WEBHOOK", raising=False)
    monkeypatch.delenv("JARVIS_NOTIFY_URLS", raising=False)
    FakeApprise.instances.clear()
    FakeApprise.fail = False
    nc.reset_delivery_state()

    import src.observability.alerts.store as store_mod

    monkeypatch.setattr(store_mod, "_default_store", None)
    # AppriseSink 缺省真 import apprise；测试注入 fake factory，
    # 经 build_sinks 构造的 sink 同样走 fake（单通道）。
    real_init = nc.AppriseSink.__init__

    def fake_init(self, *, factory=None, timeout=None):
        real_init(self, factory=factory or FakeApprise, timeout=timeout)

    monkeypatch.setattr(nc.AppriseSink, "__init__", fake_init)

    yield tmp_path

    eb.uninstall_execution_alert_binding()
    monkeypatch.setattr(store_mod, "_default_store", None)
    nc.reset_delivery_state()


def _make_alert() -> Alert:
    return Alert(
        id="alert-deliv-1",
        alert_type=AlertType.CUSTOM,
        name="Test Delivery Alert",
        severity=AlertSeverity.HIGH,
        message="delivery test",
        source="test",
        state=AlertState.FIRING,
        tags={"k": "v"},
    )


def test_apprise_sink_delivers_title_body(isolated_env):
    sink = nc.AppriseSink(factory=FakeApprise)
    import os
    os.environ["JARVIS_NOTIFY_URLS"] = "json://hook.test/alerts"
    try:
        sink.send(_make_alert())
    finally:
        del os.environ["JARVIS_NOTIFY_URLS"]
    fake = FakeApprise.instances[-1]
    assert fake.added == ["json://hook.test/alerts?cto=5&rto=5"]
    assert "Test Delivery Alert" in fake.notified[0]["title"]
    assert fake.notified[0]["body"] == "delivery test"


def test_dispatch_delivers_to_configured_channel(isolated_env, monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "json://hook.test/x")
    store = get_alert_store()
    before = len(store.list_alerts())
    store.emit_alert(_make_alert())
    after = len(store.list_alerts())
    assert after == before + 1, "alert must still be persisted"
    fake = FakeApprise.instances[-1]
    assert len(fake.notified) == 1
    assert "Test Delivery Alert" in fake.notified[0]["title"]


def test_no_channel_falls_back_without_error(isolated_env, monkeypatch):
    store = get_alert_store()
    store.emit_alert(_make_alert())
    assert FakeApprise.instances == [], "no channel -> no delivery attempt"
    assert len(store.list_alerts()) == 1, "alert still persisted via file sink"


def test_delivery_failure_is_swallowed_not_raised(isolated_env, monkeypatch):
    FakeApprise.fail = True
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "json://hook.test/y")
    store = get_alert_store()
    store.emit_alert(_make_alert())  # must not raise
    assert len(store.list_alerts()) == 1
    assert nc.notify_status()["last_delivery_status"] == "failed"


def test_legacy_webhook_env_still_delivers(isolated_env, monkeypatch):
    monkeypatch.setenv("JARVIS_ALERT_WEBHOOK", "http://hook.test/legacy")
    store = get_alert_store()
    store.emit_alert(_make_alert())
    fake = FakeApprise.instances[-1]
    assert fake.added == ["json://hook.test/legacy?cto=5&rto=5"]
    assert len(fake.notified) == 1


def test_execution_failure_reaches_channel(isolated_env, monkeypatch):
    from src.kernels.event import EventScope, EventPriority, publish_event

    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "json://hook.test/exec")
    eb.install_execution_alert_binding()
    store = get_alert_store()
    before = len(store.list_alerts())

    publish_event(
        type="action_failed",
        source="execution_kernel",
        data={"action_id": "a-deliv", "task_id": "t-deliv", "error": "boom"},
        correlation_id="cid-deliv",
        scope=EventScope.L7,
        priority=EventPriority.HIGH,
    )

    after = len(store.list_alerts())
    assert after == before + 1, "execution failure must emit one alert"
    fake = FakeApprise.instances[-1]
    assert len(fake.notified) == 1
    assert "a-deliv" in fake.notified[0]["body"]
    assert "HIGH" in fake.notified[0]["title"]
