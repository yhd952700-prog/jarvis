"""投递核查（delivery-check 20261226）。

登记：docs/DELIVERY-CHECK-20261226.md
范围：系统告警 Apprise 投递 + WhatsApp 外发回执判定。
出站 webhook 投递归 callback-check，不重做。
"""
from __future__ import annotations

import logging

import pytest

from src.common.delivery_value import (
    alert_body_or_empty,
    alert_title,
    delivery_timeout_or_default,
    provider_receipt_ok,
    severity_name,
)
from src.integrations import whatsapp_business
from src.observability.alerts import notify_channels as nc
from src.observability.alerts.models import Alert, AlertSeverity, AlertType


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("JARVIS_NOTIFY_URLS", "JARVIS_ALERT_WEBHOOK",
              "JARVIS_NOTIFY_TIMEOUT", "JARVIS_ALERT_WEBHOOK_TIMEOUT"):
        monkeypatch.delenv(k, raising=False)
    nc.reset_delivery_state()
    yield
    nc.reset_delivery_state()


def _alert(**kw):
    base = dict(id="a1", alert_type=AlertType.CUSTOM, name="Disk",
                severity=AlertSeverity.HIGH, message="full", source="t")
    base.update(kw)
    return Alert(**base)


def test_timeout_judgement_bounded():
    assert delivery_timeout_or_default("2.5") == 2.5
    assert delivery_timeout_or_default(1e308) == 60.0
    assert delivery_timeout_or_default(True) == 5.0
    assert delivery_timeout_or_default("junk") == 5.0
    assert delivery_timeout_or_default(None) == 5.0
    assert nc.AppriseSink(timeout="3").timeout == 3.0
    assert nc.AppriseSink(timeout=1e308).timeout == 60.0


def test_duplicate_channels_delivered_once(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_NOTIFY_URLS", "tgram://1:TOK@-1 tgram://1:TOK@-1")
    urls, rejected, _ = nc.configured_channels()
    assert urls == ["tgram://1:TOK@-1"] and rejected == 0
    assert nc.notify_status()["channel_count"] == 1


def test_add_rejected_channels_not_success(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "unknownscheme://host/x")

    class RejectAll:
        def add(self, url):
            return False

        def notify(self, **kw):  # pragma: no cover - must not be called
            raise AssertionError("notify with zero accepted channels")

    nc.AppriseSink(factory=lambda: RejectAll()).send(_alert())
    st = nc.notify_status()
    assert st["last_delivery_status"] == "failed"
    assert st["delivery_successes"] == 0 and st["delivery_failures"] == 1


def test_partial_add_rejection_not_full_success(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_NOTIFY_URLS", "tgram://1:TOK@-1 unknownscheme://host/x")

    class Partial:
        def add(self, url):
            return url.startswith("tgram://")

        def notify(self, **kw):
            return True

    nc.AppriseSink(factory=lambda: Partial()).send(_alert())
    assert nc.notify_status()["last_delivery_status"] == "failed"


def test_bad_severity_and_text_shape_fail_closed(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "tgram://1:TOK@-1")
    seen = {}

    class Fake:
        def add(self, url):
            return True

        def notify(self, **kw):
            seen.update(kw)
            return True

    nc.AppriseSink(factory=lambda: Fake()).send(_alert(
        severity="critical", name="Disk\nFAKE-LINE", message="m" * 100000))
    assert seen["title"] == "[JARVIS][CRITICAL] Disk FAKE-LINE"
    assert len(seen["body"]) <= 8100 and "truncated" in seen["body"]
    assert nc.notify_status()["last_delivery_status"] == "success"
    assert severity_name(object()) == "UNKNOWN"
    assert alert_title("HIGH", None) == "[JARVIS][HIGH] alert"
    assert alert_body_or_empty(None) == ""


def test_typeerror_notify_not_retried(monkeypatch):
    monkeypatch.setenv("JARVIS_NOTIFY_URLS", "tgram://1:TOK@-1")
    calls = []

    class Flaky:
        def add(self, url):
            return True

        def notify(self, **kw):
            calls.append(kw)
            raise TypeError("partial send exploded")

    nc.AppriseSink(factory=lambda: Flaky()).send(_alert())
    assert len(calls) == 1
    assert nc.notify_status()["last_delivery_status"] == "failed"


def test_redaction_covers_legacy_original_and_secret_parts(monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ALERT_WEBHOOK", "https://hooks.example.com/a?k=SECRETVAL")

    class Fake:
        def add(self, url):
            return True

        def notify(self, **kw):
            log = logging.getLogger("apprise")
            log.error("post https://hooks.example.com/a?k=SECRETVAL "
                      "host hooks.example.com key SECRETVAL failed")
            return True

    records = []

    class Capture(logging.Handler):
        def emit(self, record):
            records.append(record.getMessage())

    log = logging.getLogger("apprise")
    handler = Capture()
    log.addHandler(handler)
    log.setLevel(logging.DEBUG)
    try:
        nc.AppriseSink(factory=lambda: Fake()).send(_alert())
    finally:
        log.removeHandler(handler)
    blob = "\n".join(records)
    assert "SECRETVAL" not in blob and "hooks.example.com" not in blob


def test_whatsapp_receipt_must_confirm(monkeypatch):
    assert provider_receipt_ok({"sid": "SM1", "status": "queued"})
    assert not provider_receipt_ok({"sid": "", "status": "queued"})
    assert not provider_receipt_ok({"sid": "SM1", "status": "failed"})
    assert not provider_receipt_ok({"sid": "SM1", "status": "undelivered"})
    assert not provider_receipt_ok(None)
    assert not provider_receipt_ok({"sid": 123})

    class Sender:
        def send_message(self, to, text):
            return {"sid": "", "status": "failed"}

    monkeypatch.setattr(
        "src.ai.channels.TwilioWhatsAppSender", lambda: Sender())
    out = whatsapp_business.send_whatsapp_message("+100", "hi")
    assert out["sent"] is False and out["reason"] == "delivery_unconfirmed"
