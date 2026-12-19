"""OpenClaw 默认开预检负测（2026-12-19 Hughes 追加令）。

覆盖：三 flag 默认开/显式关回滚、渠道重复投递（并发 claim、表满
LRU、重启落盘去重、失败重试）、Space/会话锁、审批不绕过、审批卡
截断保 id、planner 示例 JSON 不抢占、WhatsApp 草稿不重复、旧状态。
不联网：sender/sink/decider/store 全部打桩或 tmp 文件。
"""

from __future__ import annotations

import json
import time

import pytest

from src.ai import channels
from src.ai.channels import InboundMessage
from src.ai.planner.parser import PlanParser
from src.integrations.openclaw.balanced_json import balanced_json_enabled
from src.integrations.openclaw.channel_envelope import (
    ChannelRouter,
    channel_enabled,
)
from src.integrations.openclaw.utf16_slice import utf16_slice_enabled

ENVS = (
    "JARVIS_OPENCLAW_BALANCED_JSON_ENABLED",
    "JARVIS_OPENCLAW_UTF16_SLICE_ENABLED",
    "JARVIS_OPENCLAW_CHANNEL_ENABLED",
)


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.setenv(
        "JARVIS_INBOX_EXTERNAL_FILE", str(tmp_path / "inbox.json"))
    for env in ENVS:
        monkeypatch.delenv(env, raising=False)
    monkeypatch.setattr(channels, "_openclaw_router", None)
    monkeypatch.setattr(
        channels, "_channel_envelope_session_id", lambda: "session-A"
    )
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: True)
    monkeypatch.setattr(channels, "_audit", lambda *a, **k: None)


def _msg(message_id="100", sender="4242", text="hi", approval_action=None,
         channel="telegram"):
    return InboundMessage(
        channel=channel,
        external_sender_id=sender,
        sender_label="tester",
        text=text,
        message_id=message_id,
        approval_action=approval_action,
    )


def _units(text):
    return len(text.encode("utf-16-le")) // 2


# ── flag 矩阵：默认开，显式关回滚 ─────────────────────────────────────


@pytest.mark.parametrize(
    "value,expected",
    [(None, True), ("", True), ("1", True), ("true", True),
     ("0", False), ("false", False), ("no", False), ("off", False),
     (" OFF ", False)],
)
def test_flag_matrix_default_on_explicit_off(monkeypatch, value, expected):
    for env in ENVS:
        if value is None:
            monkeypatch.delenv(env, raising=False)
        else:
            monkeypatch.setenv(env, value)
    assert balanced_json_enabled() is expected
    assert utf16_slice_enabled() is expected
    assert channel_enabled() is expected


def test_default_on_truncates_and_dedupes_without_env(monkeypatch):
    monkeypatch.setenv("JARVIS_TELEGRAM_BOT_TOKEN", "fake")
    sender = channels.TelegramBotSender()
    sent = {}
    monkeypatch.setattr(
        sender, "_post",
        lambda method, payload: sent.update(payload) or {"ok": True},
    )
    sender.send_message("4242", "x" * 5000)
    assert _units(sent["text"]) <= 4096

    seen = []
    sink = lambda m: seen.append(m.text) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(), chat_sink=sink)
    result = channels.deliver_inbound(_msg(), chat_sink=sink)
    assert result["kind"] == "duplicate_dropped"
    assert seen == ["hi"]


def test_explicit_off_rolls_back_all_three(monkeypatch):
    for env in ENVS:
        monkeypatch.setenv(env, "0")
    assert channels._truncate_for_channel("x" * 5000, 4096) == "x" * 5000
    seen = []
    sink = lambda m: seen.append(m.text) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(), chat_sink=sink)
    channels.deliver_inbound(_msg(), chat_sink=sink)
    assert seen == ["hi", "hi"]
    # balanced 关：贪婪 regex 被尾随 } 吞坏，解析失败（旧行为）。
    plan = PlanParser().parse(
        '{"tasks": [{"id": "a", "name": "A", "capability_id": "c"}]} '
        "note } here"
    )
    assert not plan.parse_success


# ── planner：示例 JSON 不抢占真实计划 ─────────────────────────────────


def test_planner_example_dict_does_not_win_over_plan():
    plan = PlanParser().parse(
        'Example shape: {"example": true}\n'
        'Plan: {"tasks": [{"id": "a", "name": "A", '
        '"capability_id": "cap"}], "plan_summary": "real"}'
    )
    assert plan.parse_success
    assert [t.id for t in plan.tasks] == ["a"]
    assert plan.plan_summary == "real"


def test_planner_fenced_example_does_not_win_over_fenced_plan():
    plan = PlanParser().parse(
        '```json\n{"example": true}\n```\n'
        '```json\n{"tasks": [{"id": "b", "name": "B", '
        '"capability_id": "cap"}]}\n```'
    )
    assert plan.parse_success
    assert [t.id for t in plan.tasks] == ["b"]


def test_planner_large_prose_stays_fast():
    text = ("prose {curly} " * 2000) + (
        '{"tasks": [{"id": "a", "name": "A", "capability_id": "c"}]}'
    )
    start = time.monotonic()
    plan = PlanParser().parse(text)
    assert plan.parse_success
    assert time.monotonic() - start < 5.0


# ── 审批卡截断保 id ───────────────────────────────────────────────────


def test_whatsapp_approval_card_keeps_id_and_instruction(monkeypatch):
    monkeypatch.setenv("JARVIS_TWILIO_ACCOUNT_SID", "AC-fake")
    monkeypatch.setenv("JARVIS_TWILIO_AUTH_TOKEN", "fake")
    monkeypatch.setenv(
        "JARVIS_TWILIO_WHATSAPP_NUMBER", "whatsapp:+14155238886")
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
    sender.send_approval_card(
        "whatsapp:+8613800000000",
        {"approval_id": "ap-keep-me", "title": "t" * 5000,
         "action_text": "a" * 5000, "risk_note": "r" * 5000},
    )
    body = captured["Body"]
    assert _units(body) <= 1600
    assert "允许 ap-keep-me" in body
    assert "拒绝 ap-keep-me" in body


def test_telegram_approval_card_keeps_id(monkeypatch):
    monkeypatch.setenv("JARVIS_TELEGRAM_BOT_TOKEN", "fake")
    sender = channels.TelegramBotSender()
    sent = {}
    monkeypatch.setattr(
        sender, "_post",
        lambda method, payload: sent.update(payload) or {"ok": True},
    )
    sender.send_approval_card(
        "4242",
        {"approval_id": "ap-keep-me", "title": "t" * 9000,
         "action_text": "a" * 9000, "risk_note": "r" * 9000},
    )
    assert _units(sent["text"]) <= 4096
    assert "ap-keep-me" in sent["text"]


# ── 去重完整化：LRU / claim / 落盘 ────────────────────────────────────


def _router_with_route(cap):
    router = ChannelRouter(max_seen=cap)
    router.bind_route(
        channel_id="telegram", channel_account_id="default",
        external_sender_key="4242", employee_id="jarvis",
        session_id="session-A",
    )
    return router


def _normalize(router, message_id):
    return router.normalize_inbound(
        channel_id="telegram", channel_account_id="default",
        external_message_id=message_id, external_sender_key="4242",
        text="hi",
    )


def test_router_lru_evicts_oldest_completed_not_whole_table():
    router = _router_with_route(3)
    for mid in ("1", "2", "3"):
        _normalize(router, mid)
        router.complete_inbound("telegram", "default", mid)
    _normalize(router, "4")
    router.complete_inbound("telegram", "default", "4")
    # 最旧的 1 被淘汰，2/3/4 仍去重（旧整表重置会全忘）。
    assert _normalize(router, "4").duplicate is True
    assert _normalize(router, "2").duplicate is True
    assert _normalize(router, "1").duplicate is False


def test_router_claimed_entries_never_evicted():
    router = _router_with_route(2)
    _normalize(router, "1")  # claimed, 未 complete
    _normalize(router, "2")
    router.complete_inbound("telegram", "default", "2")
    _normalize(router, "3")
    router.complete_inbound("telegram", "default", "3")
    assert _normalize(router, "1").duplicate is True


def test_router_release_only_claimed():
    router = _router_with_route(10)
    _normalize(router, "1")
    assert router.release_inbound("telegram", "default", "1") is True
    assert _normalize(router, "1").duplicate is False
    router.complete_inbound("telegram", "default", "1")
    assert router.release_inbound("telegram", "default", "1") is False
    assert _normalize(router, "1").duplicate is True


def test_router_routes_bounded():
    router = ChannelRouter(max_seen=2)
    for i in range(5):
        router.bind_route(
            channel_id="telegram", channel_account_id="default",
            external_sender_key=f"s{i}", employee_id="jarvis",
            session_id="session-A",
        )
    assert len(router._routes) <= 2


def test_restart_durable_dedupe_drops_redelivery(monkeypatch):
    # 落盘已存在（重启后内存空）：persist 返回 False=已知重复，丢弃。
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: False)
    seen = []
    result = channels.deliver_inbound(
        _msg(), chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "duplicate_dropped"
    assert seen == []


def test_persist_unavailable_fail_open_delivers(monkeypatch):
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: None)
    seen = []
    result = channels.deliver_inbound(
        _msg(), chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "ok"
    assert seen == ["hi"]


def test_sink_failure_releases_claim_and_durable(monkeypatch):
    removed = []
    monkeypatch.setattr(
        channels, "_remove_persisted_inbound",
        lambda m: removed.append(m.message_id) or True,
    )
    calls = []

    def flaky(message):
        calls.append(message.text)
        if len(calls) == 1:
            raise RuntimeError("sink down")
        return "ok"

    with pytest.raises(RuntimeError):
        channels.deliver_inbound(_msg(), chat_sink=flaky)
    assert removed == ["100"]
    assert channels.deliver_inbound(_msg(), chat_sink=flaky)["kind"] == "ok"


def test_approval_failure_releases_for_retry(monkeypatch):
    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: True)
    removed = []
    monkeypatch.setattr(
        channels, "_remove_persisted_inbound",
        lambda m: removed.append(m.message_id) or True,
    )
    attempts = []

    def decider(aid, decision, by):
        attempts.append(aid)
        if len(attempts) == 1:
            raise RuntimeError("workflow down")
        return {}

    msg = lambda: _msg(  # noqa: E731
        message_id="cb-1", text="", approval_action=("approve", "ap-9"))
    assert channels.deliver_inbound(
        msg(), approval_decider=decider)["kind"] == "approval_failed"
    assert removed == ["cb-1"]
    assert channels.deliver_inbound(
        msg(), approval_decider=decider)["kind"] == "approval_decided"
    assert attempts == ["ap-9", "ap-9"]


# ── Space/会话锁与授权负测 ────────────────────────────────────────────


def test_same_id_different_sender_and_channel_both_delivered():
    seen = []
    sink = lambda m: seen.append((m.channel, m.external_sender_id)) or "ok"  # noqa: E731
    channels.deliver_inbound(_msg(sender="111"), chat_sink=sink)
    channels.deliver_inbound(_msg(sender="222"), chat_sink=sink)
    channels.deliver_inbound(
        _msg(sender="111", channel="whatsapp"), chat_sink=sink)
    assert seen == [
        ("telegram", "111"), ("telegram", "222"), ("whatsapp", "111")]


def test_session_lock_stamped_on_message():
    captured = {}

    def sink(message):
        captured["session_id"] = message.session_id
        return "ok"

    channels.deliver_inbound(_msg(), chat_sink=sink)
    assert captured["session_id"] == "session-A"


def test_non_owner_approval_refused_and_retry_still_refused(monkeypatch):
    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: False)
    decided = []
    msg = lambda: _msg(  # noqa: E731
        message_id="cb-2", text="", approval_action=("approve", "ap-10"))
    first = channels.deliver_inbound(
        msg(), approval_decider=lambda *a: decided.append(a) or {})
    second = channels.deliver_inbound(
        msg(), approval_decider=lambda *a: decided.append(a) or {})
    assert first["kind"] == "approval_refused"
    assert second["kind"] == "duplicate_dropped"
    assert decided == []


def test_same_id_approval_after_normal_message_dropped(monkeypatch):
    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: True)
    decided = []
    channels.deliver_inbound(_msg(), chat_sink=lambda m: "ok")
    result = channels.deliver_inbound(
        _msg(text="", approval_action=("approve", "ap-11")),
        approval_decider=lambda *a: decided.append(a) or {},
    )
    assert result["kind"] == "duplicate_dropped"
    assert decided == []


def test_envelope_metadata_secret_rejected():
    router = _router_with_route(10)
    with pytest.raises(ValueError):
        router.normalize_inbound(
            channel_id="telegram", channel_account_id="default",
            external_message_id="9", external_sender_key="4242",
            text="hi", metadata={"api_key": "should-not-carry"},
        )


# ── WhatsApp 草稿不重复 ───────────────────────────────────────────────


def test_whatsapp_task_draft_not_duplicated_on_redelivery(monkeypatch):
    from src.integrations import whatsapp_business

    monkeypatch.setattr(channels, "is_whitelisted", lambda *a, **k: True)
    drafts = []

    class FakeStore:
        def create(self, **kwargs):
            drafts.append(kwargs)
            return {"draft_id": f"d{len(drafts)}"}

    def make():
        message = _msg(
            message_id="SM1", sender="whatsapp:+8613800000000",
            text="任务：买牛奶", channel="whatsapp")
        message.is_owner = True
        return message

    first = whatsapp_business.handle_owner_task_message(
        make(), store=FakeStore(), chat_sink=lambda m: "ok")
    second = whatsapp_business.handle_owner_task_message(
        make(), store=FakeStore(), chat_sink=lambda m: "ok")
    assert first["kind"] == "task_draft_created"
    assert second["kind"] == "duplicate_dropped"
    assert len(drafts) == 1


# ── 旧状态实测 ────────────────────────────────────────────────────────


def test_old_state_files_start_and_deliver(monkeypatch, tmp_path):
    channels_file = tmp_path / "channels.json"
    channels_file.write_text(
        json.dumps({"enabled": {"telegram": True}}), encoding="utf-8")
    whitelist_file = tmp_path / "channels_whitelist.json"
    whitelist_file.write_text(
        json.dumps({"whitelist": {"telegram": ["4242"]}}),
        encoding="utf-8")
    monkeypatch.setenv("JARVIS_CHANNELS_FILE", str(channels_file))
    monkeypatch.setenv(
        "JARVIS_CHANNELS_WHITELIST_FILE", str(whitelist_file))
    monkeypatch.setenv("JARVIS_TELEGRAM_BOT_TOKEN", "fake")
    monkeypatch.delenv("JARVIS_TELEGRAM_OWNER_CHAT_ID", raising=False)
    assert channels.is_enabled("telegram") is True
    statuses = {s["name"]: s for s in channels.channel_statuses()}
    assert statuses["telegram"]["status"] == "ready"
    assert set(statuses["telegram"]) >= {
        "name", "wired", "configured", "enabled", "status", "whitelist"}
    seen = []
    result = channels.deliver_inbound(
        _msg(), chat_sink=lambda m: seen.append(m.text) or "ok",
        whitelist_path=whitelist_file)
    assert result["kind"] == "ok"
    assert seen == ["hi"]


def test_old_inbox_format_readable_and_composite_id(monkeypatch, tmp_path):
    from src.gateway import inbox_store

    store = tmp_path / "inbox_external.json"
    store.write_text(json.dumps({"messages": [{
        "id": "telegram:100", "channel": "telegram", "source": "inbound",
        "kind": "message", "title": "old", "sender": "old",
        "text": "old text", "created_at": "2026-12-01T00:00:00+00:00",
        "read": True,
    }]}), encoding="utf-8")
    monkeypatch.setenv("JARVIS_INBOX_EXTERNAL_FILE", str(store))
    assert inbox_store.load_external_messages()[0]["id"] == "telegram:100"
    # 同 message_id 不同 chat：复合 id 不误吞。
    assert inbox_store.persist_external_message({
        "id": "telegram:111:100", "channel": "telegram",
        "text": "a"}) is True
    assert inbox_store.persist_external_message({
        "id": "telegram:222:100", "channel": "telegram",
        "text": "b"}) is True
    assert inbox_store.persist_external_message({
        "id": "telegram:111:100", "channel": "telegram",
        "text": "a again"}) is False
    assert inbox_store.remove_external_message("telegram:111:100") is True
    assert inbox_store.persist_external_message({
        "id": "telegram:111:100", "channel": "telegram",
        "text": "retry"}) is True
