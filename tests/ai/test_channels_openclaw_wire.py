"""OpenClaw 融合接线测试（F 线 A：utf16_slice + channel_envelope）。

消费者是真实生产路径 src/ai/channels.py：
* utf16_slice -> Telegram/WhatsApp 外发截断（4096/1600 UTF-16 单位）；
* channel_envelope -> deliver_inbound 入站去重（webhook 重投幂等）。

两 flag 默认开（2026-12-19 核心融合）：显式 0 回滚到接线前行为
（原文直发、重复投递照常进 sink）；移植出错 fail-open。不联网：外发器
_post 与 httpx 均打桩，sink/decider 注入假实现。
"""

from __future__ import annotations

import pytest

from src.ai import channels
from src.ai.channels import InboundMessage

_UTF16_ENV = "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED"
_CHANNEL_ENV = "JARVIS_OPENCLAW_CHANNEL_ENABLED"


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_INBOX_EXTERNAL_FILE", str(tmp_path / "inbox.json"))
    # 默认开；本文件 flag_off 用例靠显式 0 回滚，flag_on 用例再设 1。
    monkeypatch.setenv(_UTF16_ENV, "0")
    monkeypatch.setenv(_CHANNEL_ENV, "0")
    monkeypatch.setattr(channels, "_openclaw_router", None)
    monkeypatch.setattr(
        channels, "_channel_envelope_session_id", lambda: "jarvis-test-default"
    )
    # 落盘收件箱与审计在单测里不碰真实存储。
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda message: True)
    monkeypatch.setattr(channels, "_audit", lambda *a, **k: None)


def _units(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _telegram_sender(monkeypatch):
    monkeypatch.setenv("JARVIS_TELEGRAM_BOT_TOKEN", "fake-bot-token")
    sender = channels.TelegramBotSender()
    sent = {}

    def fake_post(method, payload):
        sent["method"] = method
        sent["payload"] = payload
        return {"ok": True}

    monkeypatch.setattr(sender, "_post", fake_post)
    return sender, sent


# ── utf16_slice：外发截断 ─────────────────────────────────────────────


def test_telegram_flag_off_sends_original_untruncated(monkeypatch):
    sender, sent = _telegram_sender(monkeypatch)
    long_text = "x" * 5000
    sender.send_message("4242", long_text)
    assert sent["payload"]["text"] == long_text


def test_telegram_flag_on_truncates_to_4096_units(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")
    sender, sent = _telegram_sender(monkeypatch)
    sender.send_message("4242", "x" * 5000)
    text = sent["payload"]["text"]
    assert _units(text) <= 4096
    assert text.endswith("…")


def test_telegram_flag_on_never_splits_surrogate_pair(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")
    sender, sent = _telegram_sender(monkeypatch)
    # 4095 个 ASCII + emoji（2 单位）正好压在 4096 边界上。
    sender.send_message("4242", "a" * 4095 + "\U0001F600" * 10)
    text = sent["payload"]["text"]
    assert _units(text) <= 4096
    # 能干净编码回 UTF-16 即没有劈开的代理对。
    text.encode("utf-16-le").decode("utf-16-le")
    assert "\ud800" not in text and "\udc00" not in text


def test_telegram_flag_on_short_text_unchanged(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")
    sender, sent = _telegram_sender(monkeypatch)
    sender.send_message("4242", "hello 世界")
    assert sent["payload"]["text"] == "hello 世界"


def test_telegram_approval_card_flag_on_truncated(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")
    sender, sent = _telegram_sender(monkeypatch)
    sender.send_approval_card(
        "4242",
        {"approval_id": "ap-1", "title": "t" * 5000, "action_text": "go"},
    )
    assert _units(sent["payload"]["text"]) <= 4096
    assert sent["payload"]["reply_markup"]["inline_keyboard"]


def test_whatsapp_flag_on_truncates_to_1600_units(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")
    monkeypatch.setenv("JARVIS_TWILIO_ACCOUNT_SID", "AC-fake")
    monkeypatch.setenv("JARVIS_TWILIO_AUTH_TOKEN", "fake-auth-token")
    monkeypatch.setenv("JARVIS_TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
    sender = channels.TwilioWhatsAppSender()
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {"sid": "SM-fake"}

    class FakeClient:
        def __init__(self, *a, **k):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def post(self, url, data=None):
            captured.update(data or {})
            return FakeResponse()

    import httpx

    monkeypatch.setattr(httpx, "Client", FakeClient)
    sender.send_message("whatsapp:+8613800000000", "y" * 3000)
    assert _units(captured["Body"]) <= 1600
    assert captured["Body"].endswith("…")


def test_truncate_fail_open_on_port_error(monkeypatch):
    monkeypatch.setenv(_UTF16_ENV, "1")

    def boom(*a, **k):
        raise RuntimeError("port broken")

    import src.integrations.openclaw.utf16_slice as utf16_slice

    monkeypatch.setattr(utf16_slice, "truncate_with_marker", boom)
    assert channels._truncate_for_channel("z" * 5000, 4096) == "z" * 5000


# ── channel_envelope：入站去重 ────────────────────────────────────────


def _msg(message_id="100", sender="4242", text="hi", approval_action=None):
    return InboundMessage(
        channel="telegram",
        external_sender_id=sender,
        sender_label="tester",
        text=text,
        message_id=message_id,
        approval_action=approval_action,
    )


def test_dedupe_flag_off_duplicate_delivered_twice(monkeypatch):
    seen = []
    sink = lambda m: seen.append(m.text) or "owner_message_appended"  # noqa: E731
    first = channels.deliver_inbound(_msg(), chat_sink=sink)
    second = channels.deliver_inbound(_msg(), chat_sink=sink)
    assert first["kind"] == second["kind"] == "owner_message_appended"
    assert seen == ["hi", "hi"]


def test_dedupe_flag_on_duplicate_dropped(monkeypatch):
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    seen = []
    sink = lambda m: seen.append(m.text) or "owner_message_appended"  # noqa: E731
    first = channels.deliver_inbound(_msg(), chat_sink=sink)
    second = channels.deliver_inbound(_msg(), chat_sink=sink)
    assert first["kind"] == "owner_message_appended"
    assert second == {"handled": True, "kind": "duplicate_dropped"}
    assert seen == ["hi"]


def test_dedupe_flag_on_same_message_id_other_chat_not_duplicate(monkeypatch):
    # Telegram message_id 只在单个 chat 内唯一：不同 chat 同 id 不是重复。
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    seen = []
    sink = lambda m: seen.append(m.external_sender_id) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(sender="111"), chat_sink=sink)
    result = channels.deliver_inbound(_msg(sender="222"), chat_sink=sink)
    assert result["kind"] == "ok"
    assert seen == ["111", "222"]


def test_dedupe_flag_on_no_message_id_window_dropped(monkeypatch):
    # fusion2: no-id messages dedupe by content fingerprint inside
    # the retry window (legit repeats after the window deliver;
    # covered in test_openclaw_risk_fusion2.py).
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    seen = []
    sink = lambda m: seen.append(m.text) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(message_id=""), chat_sink=sink)
    result = channels.deliver_inbound(_msg(message_id=""), chat_sink=sink)
    assert seen == ["hi"]
    assert result["kind"] == "duplicate_dropped"


def test_dedupe_flag_on_approval_callback_decided_once(monkeypatch):
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: True)
    decided = []
    decider = lambda aid, decision, by: decided.append((aid, decision)) or {}  # noqa: E731
    msg = lambda: _msg(  # noqa: E731
        message_id="cb-1", text="", approval_action=("approve", "ap-9")
    )
    first = channels.deliver_inbound(msg(), approval_decider=decider)
    second = channels.deliver_inbound(msg(), approval_decider=decider)
    assert first["kind"] == "approval_decided"
    assert second["kind"] == "duplicate_dropped"
    assert decided == [("ap-9", "approve")]


def test_dedupe_rollback_when_sink_raises(monkeypatch):
    # sink 抛错时撤销去重标记：渠道重试同一条还能真正投递。
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    calls = []

    def flaky(message):
        calls.append(message.text)
        if len(calls) == 1:
            raise RuntimeError("sink down")
        return "ok"

    with pytest.raises(RuntimeError):
        channels.deliver_inbound(_msg(), chat_sink=flaky)
    result = channels.deliver_inbound(_msg(), chat_sink=flaky)
    assert result["kind"] == "ok"
    assert calls == ["hi", "hi"]


def test_dedupe_fail_open_when_session_lookup_fails(monkeypatch):
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    monkeypatch.setattr(channels, "_channel_envelope_session_id", lambda: None)
    seen = []
    sink = lambda m: seen.append(m.text) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(), chat_sink=sink)
    channels.deliver_inbound(_msg(), chat_sink=sink)
    assert seen == ["hi", "hi"]


def test_dedupe_does_not_widen_authorization(monkeypatch):
    # 去重绑定不授权：非白名单审批照样被拒，且不碰 decider。
    monkeypatch.setenv(_CHANNEL_ENV, "1")
    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: False)
    decided = []
    result = channels.deliver_inbound(
        _msg(message_id="cb-2", text="", approval_action=("approve", "ap-10")),
        approval_decider=lambda *a: decided.append(a) or {},
    )
    assert result["kind"] == "approval_refused"
    assert decided == []
