"""whatsapp-check guards (2026-12-28).

Probe-proven: real Twilio From spellings read None (callback id
judgement refuses phone shapes) while group JID / variant
spellings rode as sender; labelled text rode outbound/template;
evil str crashed signature verify; Twilio error payloads
returned as success with labelled message riding.
"""
from __future__ import annotations

import base64
import hashlib
import hmac

import httpx
import pytest

from src.ai import channels


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("JARVIS_WHATSAPP_OWNER_NUMBER",
                       "whatsapp:+8613800000000")
    monkeypatch.setenv("JARVIS_TWILIO_ACCOUNT_SID", "AC-fake")
    monkeypatch.setenv("JARVIS_TWILIO_AUTH_TOKEN", "fake-auth-token")
    monkeypatch.setenv("JARVIS_TWILIO_WHATSAPP_NUMBER",
                       "whatsapp:+14155238886")
    monkeypatch.setattr(channels, "_audit", lambda *a, **k: None)


def test_inbound_canonical_identity():
    for frm in ("WhatsApp:+8613800000000", "+8613800000000",
                "008613800000000", "whatsapp:+86 138-0000-0000",
                "wa.me/8613800000000", "8613800000000@c.us",
                "8613800000000@s.whatsapp.net",
                "8613800000000:5@c.us"):
        msg = channels.normalize_twilio_whatsapp(
            {"From": frm, "Body": "hi", "MessageSid": "SM-1",
             "ProfileName": "Alice Smith"})
        assert msg is not None, frm
        assert msg.external_sender_id == "whatsapp:+8613800000000"
        assert msg.conversation_id == "whatsapp:+8613800000000"
        assert msg.sender_label == "Alice Smith"
        assert msg.is_owner is True
        assert msg.message_id == "SM-1"
    for frm in ("12345@g.us", "alice\u2022bob", "\u3010alice\u3011",
                "nu11", "whatsapp:+0123456789"):
        assert channels.normalize_twilio_whatsapp(
            {"From": frm, "Body": "hi"}) is None, frm
    # Group conversation: group JID keeps, variant spelling
    # falls back to the sender conversation, never rides.
    msg = channels.normalize_twilio_whatsapp(
        {"From": "whatsapp:+8613800000000", "Body": "hi",
         "GroupId": "120363012345678901@g.us"})
    assert msg is not None
    assert msg.conversation_id == "120363012345678901@g.us"
    assert msg.is_owner is True
    for gid in ("alice\u2022bob", "\u3010group\u3011", "nu11"):
        msg = channels.normalize_twilio_whatsapp(
            {"From": "whatsapp:+8613800000000", "Body": "hi",
             "GroupId": gid})
        assert msg is not None
        assert msg.conversation_id == "whatsapp:+8613800000000"
    # Variant message id is a second identity, reads empty.
    msg = channels.normalize_twilio_whatsapp(
        {"From": "whatsapp:+8613800000000", "Body": "hi",
         "MessageSid": "alice\u2022bob"})
    assert msg is not None and msg.message_id == ""


class _EvilDict(dict):
    def get(self, *a, **k):
        raise RuntimeError("boom")

    def items(self):
        raise RuntimeError("boom")


class _EvilStr(str):
    def strip(self, *a, **k):
        raise RuntimeError("boom")

    def encode(self, *a, **k):
        raise RuntimeError("boom")


def test_evil_containers_and_signature():
    assert channels.normalize_twilio_whatsapp(_EvilDict(
        From="whatsapp:+8613800000000", Body="hi")) is None
    url = "https://example.com/v1/channels/webhook/whatsapp"
    params = {"From": "whatsapp:+1", "Body": "hi"}
    token = "auth-token-1"
    data = url + "".join(k + params[k] for k in sorted(params))
    good = base64.b64encode(hmac.new(
        token.encode(), data.encode(), hashlib.sha1).digest()).decode()
    assert channels.verify_twilio_signature(
        url, params, good, auth_token=token) is True
    assert channels.verify_twilio_signature(
        url, _EvilDict(params), good, auth_token=token) is False
    assert channels.verify_twilio_signature(
        url, {"From": _EvilStr("whatsapp:+1"), "Body": "hi"},
        good, auth_token=token) is False
    assert channels.verify_twilio_signature(
        url, params, _EvilStr(good), auth_token=token) is False
    assert channels.verify_twilio_signature(
        _EvilStr(url), params, good, auth_token=token) is False
    assert channels.verify_twilio_signature(
        url, params, good, auth_token=_EvilStr(token)) is False


def test_outbound_labelled_refused_prose_keeps():
    sender = channels.TwilioWhatsAppSender()
    sent = []
    sender._post_message = lambda data: sent.append(data) or {
        "sid": "SM1", "status": "queued"}
    for text in ("my pin is 1234", "magiclink abc123xyz",
                 "credit score 750"):
        with pytest.raises(ValueError):
            sender.send_message("whatsapp:+8613800000000", text)
        with pytest.raises(ValueError):
            sender.send_template_message(
                "whatsapp:+8613800000000", text, content_sid="HX1")
    assert sent == []
    sender.send_message("whatsapp:+8613800000000", "token count 5")
    sender.send_message(
        "whatsapp:+8613800000000", "bank account explained")
    assert [d["Body"] for d in sent] == [
        "token count 5", "bank account explained"]


def test_error_payload_not_success(monkeypatch):
    payloads = [
        {"code": 21211, "message": "my pin is 1234", "status": 400},
        {"sid": "SM1", "status": "failed", "error_code": 63016,
         "error_message": "my pin is 1234"},
        _EvilDict(sid="SM1"),
    ]
    for payload in payloads:
        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return payload

        class FakeClient:
            def __init__(self, *a, **k):
                pass

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def post(self, url, data=None):
                return FakeResponse()

        monkeypatch.setattr(httpx, "Client", FakeClient)
        sender = channels.TwilioWhatsAppSender()
        with pytest.raises(RuntimeError) as exc:
            sender.send_message("whatsapp:+8613800000000", "hello")
        assert "1234" not in str(exc.value)
