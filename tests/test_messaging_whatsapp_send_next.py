"""WhatsApp 外发下一片负测：关闭态 client 不许 post、窗口外走模板面。

真 httpx 在 ``with`` 退出后 post 抛 RuntimeError；旧 FakeClient 不查
关闭态，缩进错位（post 在 with 外）被测绿掩盖。这里 FakeClient
忠实模拟关闭态。
"""

from __future__ import annotations

import json

import httpx
import pytest

from src.ai import channels
from src.integrations import whatsapp_business


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("JARVIS_TWILIO_ACCOUNT_SID", "AC-fake")
    monkeypatch.setenv("JARVIS_TWILIO_AUTH_TOKEN", "fake-auth-token")
    monkeypatch.setenv("JARVIS_TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
    monkeypatch.delenv("JARVIS_TWILIO_WHATSAPP_TEMPLATE_SID", raising=False)
    monkeypatch.setattr(channels, "_audit", lambda *a, **k: None)


def _install_fake_client(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"sid": "SM-fake"}

    class FakeClient:
        def __init__(self, *a, **k):
            self.closed = False

        def __enter__(self):
            return self

        def __exit__(self, *a):
            self.closed = True
            return False

        def post(self, url, data=None):
            if self.closed:
                raise RuntimeError(
                    "Cannot send a request, as the client has been closed.")
            captured["url"] = url
            captured.update(data or {})
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    return captured


def test_whatsapp_send_posts_inside_client_lifetime(monkeypatch):
    captured = _install_fake_client(monkeypatch)
    sender = channels.TwilioWhatsAppSender()
    result = sender.send_message("whatsapp:+8613800000000", "你好")
    assert result["sid"] == "SM-fake"
    assert captured["Body"] == "你好"
    assert captured["To"] == "whatsapp:+8613800000000"


def test_whatsapp_outside_window_with_template_uses_content_sid(monkeypatch):
    monkeypatch.setenv("JARVIS_TWILIO_WHATSAPP_TEMPLATE_SID", "HX-fake-template")
    captured = _install_fake_client(monkeypatch)
    out = whatsapp_business.send_whatsapp_message(
        "whatsapp:+8613800000000", "窗口外通知", within_24h_window=False)
    assert out["sent"] is True
    assert out["sid"] == "SM-fake"
    # 窗口外只许模板面：ContentSid 在、自由文本 Body 不在。
    assert captured["ContentSid"] == "HX-fake-template"
    assert "Body" not in captured
    assert json.loads(captured["ContentVariables"]) == {"1": "窗口外通知"}


def test_whatsapp_outside_window_without_template_still_refused(monkeypatch):
    captured = _install_fake_client(monkeypatch)
    out = whatsapp_business.send_whatsapp_message(
        "whatsapp:+8613800000000", "hi", within_24h_window=False)
    assert out["sent"] is False
    assert out["reason"] == "template_required"
    assert captured == {}


def test_whatsapp_within_window_still_freeform(monkeypatch):
    monkeypatch.setenv("JARVIS_TWILIO_WHATSAPP_TEMPLATE_SID", "HX-fake-template")
    captured = _install_fake_client(monkeypatch)
    out = whatsapp_business.send_whatsapp_message(
        "whatsapp:+8613800000000", "窗口内", within_24h_window=True)
    assert out["sent"] is True
    assert captured["Body"] == "窗口内"
    assert "ContentSid" not in captured
