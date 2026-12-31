"""Apprise 多渠道系统告警通知契约（be-add 分片B）。

单一权威 ``src/observability/alerts/notify_channels.py``：
* env ``JARVIS_NOTIFY_URLS`` 多渠道 Apprise URL；旧
  ``JARVIS_ALERT_WEBHOOK`` http(s) 自动迁移为 json(s):// 渠道，
  手写 WebhookSink 删除（单一权威，不双写）。
* URL 含凭证 = 秘密：状态面/日志只报渠道计数与类型（scheme），
  绝不出现 URL、主机、令牌。
* 未配置诚实不启用；发送失败 fail-closed，不拖垮告警落盘。
* 系统告警通道与 Bot 对外发送区分：配置只 owner/env，无 Bot 工具面、
  无 API 写面，不绕审批。
"""
from __future__ import annotations

import json
import logging

import pytest

from src.observability.alerts import notify_channels as nc
from src.observability.alerts import sinks
from src.observability.alerts.models import (
    Alert, AlertSeverity, AlertState, AlertType,
)

SECRET_URL = "tgram://123456:SECRETTOKEN-xyz@-100123456"
SECRET2 = "mailto://user:MAILPASS-secret@smtp.example.com"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    monkeypatch.delenv("JARVIS_NOTIFY_URLS", raising=False)
    monkeypatch.delenv("JARVIS_ALERT_WEBHOOK", raising=False)
    monkeypatch.delenv("JARVIS_NOTIFY_TIMEOUT", raising=False)
    nc.reset_delivery_state()
    yield
    nc.reset_delivery_state()


def _alert() -> Alert:
    return Alert(
        id="alert-notify-1", alert_type=AlertType.CUSTOM,
        name="Notify Test", severity=AlertSeverity.CRITICAL,
        message="disk almost full", source="test",
        state=AlertState.FIRING, tags={},
    )


class FakeApprise:
    instances = []

    def __init__(self):
        self.added = []
        self.notified = []
        FakeApprise.instances.append(self)

    def add(self, url):
        self.added.append(url)
        return True

    def notify(self, title=None, body=None, notify_type=None, **kw):
        self.notified.append(
            {"title": title, "body": body, "notify_type": notify_type})
        return True

    def __len__(self):
        return len(self.added)


def test_unconfigured_honest_off(monkeypatch):
    status = nc.notify_status()
    assert status["configured"] is False
    assert status["channel_count"] == 0
    assert status["channel_types"] == []
    assert status["last_delivery_status"] == "never"
    built = sinks.build_sinks()
    assert [type(s).__name__ for s in built] == ["ConsoleLogSink"]


def test_multi_channel_send_via_apprise(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", f"{SECRET_URL}, {SECRET2}")
    FakeApprise.instances.clear()
    sink = nc.AppriseSink(factory=FakeApprise)
    sink.send(_alert())
    fake = FakeApprise.instances[-1]
    assert fake.added == [f"{SECRET_URL}?cto=5&rto=5",
                          f"{SECRET2}?cto=5&rto=5"]
    assert len(fake.notified) == 1
    assert "Notify Test" in fake.notified[0]["title"]
    assert "disk almost full" in fake.notified[0]["body"]
    status = nc.notify_status()
    assert status["configured"] is True
    assert status["channel_count"] == 2
    assert status["channel_types"] == ["mailto", "tgram"]
    assert status["last_delivery_status"] == "success"
    assert status["delivery_successes"] == 1


def test_status_never_leaks_secrets(monkeypatch, caplog):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", f"{SECRET_URL} {SECRET2}")
    with caplog.at_level(logging.DEBUG):
        sink = nc.AppriseSink(factory=FakeApprise)
        sink.send(_alert())
        status = nc.notify_status()
    blob = json.dumps(status) + caplog.text
    for secret in ("SECRETTOKEN", "MAILPASS", "smtp.example.com",
                   "-100123456", SECRET_URL, SECRET2):
        assert secret not in blob, secret


def test_legacy_webhook_migrates_to_json_channel(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ALERT_WEBHOOK", "https://hooks.example.com/alerts?k=v")
    FakeApprise.instances.clear()
    sink = nc.AppriseSink(factory=FakeApprise)
    sink.send(_alert())
    fake = FakeApprise.instances[-1]
    assert fake.added == [
        "jsons://hooks.example.com/alerts?k=v&cto=5&rto=5"]
    status = nc.notify_status()
    assert status["channel_types"] == ["jsons"]
    assert status["legacy_webhook_migrated"] is True
    assert "hooks.example.com" not in json.dumps(status)


def test_send_failure_fail_closed_and_counted(monkeypatch, caplog):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", SECRET_URL)

    class BoomApprise(FakeApprise):
        def notify(self, **kw):
            raise RuntimeError(f"post to {SECRET_URL} failed")

    with caplog.at_level(logging.DEBUG):
        sink = nc.AppriseSink(factory=BoomApprise)
        sink.send(_alert())  # must not raise
    assert "SECRETTOKEN" not in caplog.text
    status = nc.notify_status()
    assert status["last_delivery_status"] == "failed"
    assert status["delivery_failures"] == 1


def test_notify_false_result_counted_failed(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", SECRET_URL)

    class FalseApprise(FakeApprise):
        def notify(self, **kw):
            return False

    nc.AppriseSink(factory=FalseApprise).send(_alert())
    assert nc.notify_status()["last_delivery_status"] == "failed"


def test_invalid_entries_rejected_count_only(monkeypatch, caplog):
    monkeypatch.setenv(
        "JARVIS_NOTIFY_URLS", f"not-a-url {SECRET_URL} ://broken")
    with caplog.at_level(logging.DEBUG):
        status = nc.notify_status()
    assert status["channel_count"] == 1
    assert status["rejected_count"] == 2
    assert "SECRETTOKEN" not in caplog.text


def test_webhook_sink_deleted_single_authority():
    assert not hasattr(sinks, "WebhookSink")
    built_types = [type(s).__name__ for s in sinks.build_sinks()]
    assert "WebhookSink" not in built_types


def test_build_sinks_includes_apprise_when_configured(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", SECRET_URL)
    names = [type(s).__name__ for s in sinks.build_sinks()]
    assert names == ["ConsoleLogSink", "AppriseSink"]


def test_real_apprise_parses_channels_without_network():
    """真 apprise 库在位时能解析渠道（不真发网）。缺失则如实 skip。"""
    apprise = pytest.importorskip("apprise")
    obj = apprise.Apprise()
    assert obj.add("json://127.0.0.1:9/alerts")
    assert len(obj) == 1


def test_timeout_applied_as_cto_rto(monkeypatch):
    """JARVIS_NOTIFY_TIMEOUT 必须真落到渠道 URL 的 cto/rto（上游全局参数），
    旧实现只解析存储从不使用，挂死渠道拖住告警投递。"""
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", SECRET_URL)
    monkeypatch.setenv("JARVIS_NOTIFY_TIMEOUT", "2.5")
    FakeApprise.instances.clear()
    nc.AppriseSink(factory=FakeApprise).send(_alert())
    added = FakeApprise.instances[-1].added
    assert added == [f"{SECRET_URL}?cto=2.5&rto=2.5"]


def test_timeout_respects_per_url_cto_rto(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_NOTIFY_URLS", f"{SECRET_URL}?cto=9&x=1")
    monkeypatch.setenv("JARVIS_NOTIFY_TIMEOUT", "2.5")
    FakeApprise.instances.clear()
    nc.AppriseSink(factory=FakeApprise).send(_alert())
    added = FakeApprise.instances[-1].added
    assert added == [f"{SECRET_URL}?cto=9&x=1&rto=2.5"]


@pytest.mark.parametrize("raw", ["0", "-3", "nan", "inf", "abc"])
def test_timeout_invalid_falls_back_default(monkeypatch, raw):
    monkeypatch.setenv("JARVIS_NOTIFY_TIMEOUT", raw)
    assert nc.AppriseSink(factory=FakeApprise).timeout == 5.0
