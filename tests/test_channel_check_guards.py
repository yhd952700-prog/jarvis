"""channel-check guards (2026-12-26): residual channel shapes fail-closed."""
import json
import uuid

import pytest

from src.ai import channels as C
from src.integrations.chat_adapters import send as chat_send


def test_channel_name_garbage_never_crashes():
    with pytest.raises(KeyError):
        C.get_channel(["telegram"])
    assert C.setup_steps({"x": 1})
    assert C.is_configured(["telegram"]) is False
    assert C.is_enabled(["telegram"]) is False
    assert C.effective_whitelist(["telegram"]) == []
    with pytest.raises(C.ChannelNotReadyError):
        C.make_sender(["telegram"])
    with pytest.raises(KeyError):
        C.enable_channel(["telegram"])


def test_enabled_and_whitelist_save_clean_garbage(tmp_path):
    p = tmp_path / "c.json"
    C._save_enabled({"telegram": "false", "token": "sk-secret",
                     "whatsapp": True, "x": {"a": 1}}, p)
    assert json.loads(p.read_text()) == {
        "enabled": {"telegram": False, "whatsapp": True}}
    C._save_stored_whitelist(
        {"telegram": "12345", "token": ["sk"],
         "whatsapp": ["whatsapp:+8613800000000", {"bad": 1}]}, p)
    saved = json.loads(p.read_text())["whitelist"]
    assert saved == {"telegram": ["12345"],
                     "whatsapp": ["whatsapp:+8613800000000"]}
    p.write_text(json.dumps({"whitelist": {"telegram": "12345"}}))
    assert C._load_stored_whitelist(p) == {"telegram": ["12345"]}
    assert C._load_enabled(["/tmp/x"]) == {}
    with pytest.raises(ValueError):
        C._save_enabled({}, ["x"])


def test_inbound_direct_garbage_judged():
    m = C.InboundMessage(
        channel=["telegram"], external_sender_id={"id": 1},
        sender_label=["x"], text={"t": 1}, is_owner="false",
        approval_action="approve:abc", received_at=float("nan"))
    assert m.channel == "" and m.external_sender_id == ""
    assert m.text == "" and m.is_owner is False
    assert m.approval_action is None and m.received_at == 0.0
    assert m.to_audit()["approval_action"] is None
    m2 = C.InboundMessage(channel="telegram",
                          external_sender_id=uuid.uuid4().hex[:12],
                          sender_label="x", text=f"hi-{uuid.uuid4().hex}",
                          approval_action=("banana", "id1"))
    assert m2.approval_action is None
    # mutation after construction is re-judged at delivery
    m2.approval_action = ("banana", "id1")
    m2.is_owner = "false"
    out = C.deliver_inbound(m2, chat_sink=lambda msg: "sink",
                            approval_decider=lambda *a: {"ok": True})
    assert out["kind"] == "sink"
    with pytest.raises(ValueError):
        C.deliver_inbound(None)


def test_fetch_and_sender_shapes(monkeypatch):
    with pytest.raises(C.ChannelNotConfiguredError):
        C.fetch_telegram_updates(token=["x"])
    with pytest.raises(ValueError):
        C.fetch_telegram_updates(token="tok", timeout=float("nan"))
    with pytest.raises(ValueError):
        C.fetch_telegram_updates(token="tok", allowed_updates="message")
    with pytest.raises(C.ChannelNotConfiguredError):
        C.TelegramBotSender(token=["x"])
    with pytest.raises(C.ChannelNotConfiguredError):
        C.TelegramBotSender(token="  ")
    s = C.TelegramBotSender(token="tok")
    s._post = lambda method, payload: {"method": method, "payload": payload}
    with pytest.raises(ValueError):
        s.send_message(["1"], "hi")
    with pytest.raises(ValueError):
        s.send_message("1", {"t": 1})
    with pytest.raises(ValueError):
        s.send_approval_card("1", ["x"])
    out = s.send_approval_card("1", {"approval_id": {"token": "sk"},
                                     "title": ["t"]})
    assert "sk" not in json.dumps(out)
    with pytest.raises(C.ChannelNotConfiguredError):
        C.TwilioWhatsAppSender(account_sid=["a"], auth_token="t",
                               from_number="whatsapp:+1")
    t = C.TwilioWhatsAppSender(account_sid="sid", auth_token="tok",
                               from_number="whatsapp:+14155238886")
    t._post_message = lambda data: data
    with pytest.raises(ValueError):
        t.send_message(["+1"], "hi")
    with pytest.raises(C.ChannelNotConfiguredError):
        t.send_template_message("whatsapp:+8613800000000", "hi",
                                content_sid={"x": 1})


def test_chat_adapter_send_normalizes_and_rejects_surrogate():
    assert chat_send(" Telegram ", "hi", "a1")["reason"] != "unknown_platform"
    assert chat_send("telegram", "\ud800hi", "a1") == {
        "ok": False, "reason": "bad_text"}
