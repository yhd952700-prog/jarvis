"""OpenClaw 第二批四风险负测：群聊身份 / 无 id 去重 / 落盘降级 / 重启重放。

先红后绿（2026-12-19 预检 JOURNAL 分片 C 第二批）。不联网：
sink/decider 打桩，inbox/whitelist 用 tmp 文件。
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timedelta, timezone

import pytest

from src.ai import channels
from src.ai.channels import InboundMessage
from src.gateway import inbox_store
from src.integrations.openclaw.channel_envelope import ChannelRouter

OWNER = "4242"
GROUP = "-100999"
MEMBER = "7777"


@pytest.fixture(autouse=True)
def _clean(monkeypatch, tmp_path):
    monkeypatch.delenv("JARVIS_OPENCLAW_CHANNEL_ENABLED", raising=False)
    monkeypatch.delenv("JARVIS_TELEGRAM_OWNER_CHAT_ID", raising=False)
    monkeypatch.delenv("JARVIS_WHATSAPP_OWNER_NUMBER", raising=False)
    monkeypatch.setenv(
        "JARVIS_INBOX_EXTERNAL_FILE", str(tmp_path / "inbox_external.json"))
    monkeypatch.setattr(channels, "_openclaw_router", None)
    monkeypatch.setattr(
        channels, "_channel_envelope_session_id", lambda: "session-A")
    audits = []
    monkeypatch.setattr(
        channels, "_audit",
        lambda action, *, details, correlation_id="": audits.append(
            (action, details)))
    return audits


def _whitelist(tmp_path, members):
    path = tmp_path / "whitelist.json"
    path.write_text(json.dumps({"whitelist": {"telegram": members}}))
    return path


def _group_update(sender, text="hi", mid=100, chat=GROUP):
    return {"message": {
        "message_id": mid, "text": text,
        "chat": {"id": int(chat), "type": "supergroup"},
        "from": {"id": int(sender), "username": f"u{sender}"},
    }}


def _msg(message_id="100", sender=OWNER, conversation=OWNER, text="hi",
         approval_action=None, received_at=0.0, channel="telegram"):
    return InboundMessage(
        channel=channel, external_sender_id=sender,
        conversation_id=conversation, sender_label="tester", text=text,
        message_id=message_id, approval_action=approval_action,
        received_at=received_at)


# ── 风险 1：群聊身份唯一口径 ──────────────────────────────────────────

def test_group_sender_is_user_not_chat(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    owner_msg = channels.normalize_telegram_update(_group_update(OWNER))
    member_msg = channels.normalize_telegram_update(_group_update(MEMBER))
    assert owner_msg.external_sender_id == OWNER
    assert owner_msg.conversation_id == GROUP
    assert owner_msg.reply_target == GROUP
    assert channels.authorize_inbound(owner_msg, wl)["may_execute"] is True
    assert channels.authorize_inbound(member_msg, wl)["may_execute"] is False


def test_group_chat_id_in_whitelist_grants_nobody(tmp_path):
    # 旧绑定把群 chat_id 写进白名单：改后全群成员都不因此获权。
    wl = _whitelist(tmp_path, [GROUP])
    member_msg = channels.normalize_telegram_update(_group_update(MEMBER))
    owner_msg = channels.normalize_telegram_update(_group_update(OWNER))
    assert channels.authorize_inbound(member_msg, wl)["may_execute"] is False
    assert channels.authorize_inbound(owner_msg, wl)["may_execute"] is False


def test_group_member_callback_approval_refused(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    update = {"callback_query": {
        "id": "cb-1", "data": "approve:ap-1",
        "from": {"id": int(MEMBER), "username": "member"},
        "message": {"chat": {"id": int(GROUP), "type": "supergroup"}},
    }}
    msg = channels.normalize_telegram_update(update)
    assert msg.external_sender_id == MEMBER
    assert msg.conversation_id == GROUP
    decided = []
    result = channels.deliver_inbound(
        msg, whitelist_path=wl,
        approval_decider=lambda *a: decided.append(a) or {})
    assert result["kind"] == "approval_refused"
    assert decided == []


def test_private_chat_identity_unchanged(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    msg = channels.normalize_telegram_update(
        _group_update(OWNER, chat=OWNER))
    assert msg.external_sender_id == OWNER
    assert msg.conversation_id == OWNER
    assert channels.authorize_inbound(msg, wl)["may_execute"] is True


def test_same_message_id_different_conversation_both_deliver(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    seen = []
    for conv in (GROUP, "-100111"):
        result = channels.deliver_inbound(
            _msg(conversation=conv), whitelist_path=wl,
            chat_sink=lambda m: seen.append(m.conversation_id) or "ok")
        assert result["kind"] == "ok"
    assert seen == [GROUP, "-100111"]


def test_router_route_identity_mismatch_rejected():
    router = ChannelRouter()
    router.bind_route(
        channel_id="telegram", channel_account_id="default",
        external_sender_key=OWNER, conversation_id=GROUP,
        employee_id="jarvis", session_id="s1", space_id="space-A")
    with pytest.raises(ValueError):
        router.bind_route(
            channel_id="telegram", channel_account_id="default",
            external_sender_key=OWNER, conversation_id=GROUP,
            employee_id="other-bot", session_id="s1", space_id="space-B")
    normalized = router.normalize_inbound(
        channel_id="telegram", channel_account_id="default",
        external_message_id=f"{GROUP}:100", external_sender_key=OWNER,
        conversation_id=GROUP, text="hi")
    assert normalized.space_id == "space-A"
    assert normalized.conversation_id == GROUP


# ── 风险 2：无 message_id 指纹 + 时间窗 ───────────────────────────────

def test_no_id_duplicate_within_window_dropped(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    now = time.time()
    seen = []
    for _ in range(2):
        result = channels.deliver_inbound(
            _msg(message_id="", received_at=now), whitelist_path=wl,
            chat_sink=lambda m: seen.append(m.text) or "ok")
    assert seen == ["hi"]
    assert result["kind"] == "duplicate_dropped"


def test_no_id_legit_repeat_after_window_delivers(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    now = time.time()
    seen = []
    for at in (now, now + channels.NO_ID_DEDUPE_WINDOW_SECONDS + 1):
        result = channels.deliver_inbound(
            _msg(message_id="", received_at=at), whitelist_path=wl,
            chat_sink=lambda m: seen.append(m.text) or "ok")
        assert result["kind"] == "ok"
    assert seen == ["hi", "hi"]


def test_no_id_same_text_different_sender_both_deliver(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    now = time.time()
    seen = []
    for sender in (OWNER, MEMBER):
        channels.deliver_inbound(
            _msg(message_id="", sender=sender, conversation=GROUP,
                 received_at=now),
            whitelist_path=wl,
            chat_sink=lambda m: seen.append(m.external_sender_id) or "ok")
    assert seen == [OWNER, MEMBER]


def test_no_id_approval_duplicate_decides_once(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    now = time.time()
    decided = []
    for _ in range(2):
        channels.deliver_inbound(
            _msg(message_id="", text="",
                 approval_action=("approve", "ap-9"), received_at=now),
            whitelist_path=wl,
            approval_decider=lambda *a: decided.append(a) or {})
    assert len(decided) == 1


# ── 风险 3：落盘不可用降级 ────────────────────────────────────────────

def test_persist_unavailable_owner_fail_closed(tmp_path, monkeypatch):
    wl = _whitelist(tmp_path, [OWNER])
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: None)
    seen = []
    with pytest.raises(channels.ChannelPersistenceUnavailable):
        channels.deliver_inbound(
            _msg(), whitelist_path=wl,
            chat_sink=lambda m: seen.append(m.text) or "ok")
    assert seen == []
    # 恢复后渠道重试可达（claim 已释放）。
    monkeypatch.undo()
    monkeypatch.setattr(channels, "_openclaw_router", None)
    monkeypatch.setattr(
        channels, "_channel_envelope_session_id", lambda: "session-A")
    result = channels.deliver_inbound(
        _msg(), whitelist_path=wl,
        chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "ok"
    assert seen == ["hi"]


def test_persist_unavailable_owner_approval_not_decided(tmp_path, monkeypatch):
    wl = _whitelist(tmp_path, [OWNER])
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: None)
    decided = []
    with pytest.raises(channels.ChannelPersistenceUnavailable):
        channels.deliver_inbound(
            _msg(approval_action=("approve", "ap-2"), text=""),
            whitelist_path=wl,
            approval_decider=lambda *a: decided.append(a) or {})
    assert decided == []


def test_persist_unavailable_non_owner_degraded_marked(
        tmp_path, monkeypatch, _clean):
    wl = _whitelist(tmp_path, [OWNER])
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: None)
    seen = []
    result = channels.deliver_inbound(
        _msg(sender=MEMBER, conversation=GROUP), whitelist_path=wl,
        chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "ok"
    assert result["degraded"] == "persistence_unavailable"
    assert seen == ["hi"]
    assert any(a == "channel.persistence_degraded" for a, _ in _clean)


def test_persist_unavailable_flag_off_rolls_back(tmp_path, monkeypatch):
    wl = _whitelist(tmp_path, [OWNER])
    monkeypatch.setenv("JARVIS_OPENCLAW_CHANNEL_ENABLED", "0")
    monkeypatch.setattr(channels, "_persist_inbound_message", lambda m: None)
    seen = []
    result = channels.deliver_inbound(
        _msg(), whitelist_path=wl,
        chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "ok"
    assert seen == ["hi"]


# ── 风险 4：重启窗口 / 旧 id 迁移 ─────────────────────────────────────

def test_restart_redelivery_dropped_by_persistent_dedupe(tmp_path, monkeypatch):
    wl = _whitelist(tmp_path, [OWNER])
    seen = []
    sink = lambda m: seen.append(m.text) or "ok"  # noqa: E731
    assert channels.deliver_inbound(
        _msg(), whitelist_path=wl, chat_sink=sink)["kind"] == "ok"
    monkeypatch.setattr(channels, "_openclaw_router", None)  # 模拟重启
    result = channels.deliver_inbound(_msg(), whitelist_path=wl, chat_sink=sink)
    assert result["kind"] == "duplicate_dropped"
    assert seen == ["hi"]


def test_legacy_old_format_id_blocks_replay(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    # 升级前旧键 channel:message_id 的落盘条目。
    inbox_store.persist_external_message({
        "id": "telegram:100", "channel": "telegram", "source": "inbound",
        "kind": "message", "title": "t", "sender": "tester", "text": "hi",
        "created_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "read": False})
    seen = []
    result = channels.deliver_inbound(
        _msg(), whitelist_path=wl,
        chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "duplicate_dropped"
    assert seen == []


def test_legacy_d_format_id_blocks_replay(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    # D 批键 channel:sender(=chat):message_id，群聊 sender 旧口径=chat。
    inbox_store.persist_external_message({
        "id": f"telegram:{GROUP}:100", "channel": "telegram",
        "source": "inbound", "kind": "message", "title": "t",
        "sender": "tester", "text": "hi",
        "created_at": (datetime.now(timezone.utc) - timedelta(days=1)).isoformat(), "read": False})
    seen = []
    result = channels.deliver_inbound(
        _msg(conversation=GROUP), whitelist_path=wl,
        chat_sink=lambda m: seen.append(m.text) or "ok")
    assert result["kind"] == "duplicate_dropped"
    assert seen == []


def test_dedupe_table_stores_no_message_text(tmp_path):
    wl = _whitelist(tmp_path, [OWNER])
    channels.deliver_inbound(
        _msg(message_id="", text="secret-body-text",
             received_at=time.time()),
        whitelist_path=wl, chat_sink=lambda m: "ok")
    raw = (tmp_path / "inbox_external.json").read_text()
    payload = json.loads(raw)
    assert payload["dedupe"], "dedupe claim must persist"
    assert "secret-body-text" not in json.dumps(payload["dedupe"])


def test_stale_claim_reclaimable_committed_not(tmp_path):
    now = time.time()
    key = "telegram:-100999:555"
    assert inbox_store.claim_dedupe(key, ttl_seconds=3600, now=now) == "claimed"
    assert inbox_store.claim_dedupe(key, ttl_seconds=3600, now=now) == "duplicate"
    stale = now + inbox_store.DEDUPE_CLAIM_LEASE_SECONDS + 1
    assert inbox_store.claim_dedupe(key, ttl_seconds=3600, now=stale) == "claimed"
    assert inbox_store.commit_dedupe(key, now=stale) is True
    assert inbox_store.claim_dedupe(
        key, ttl_seconds=3600, now=stale + 10) == "duplicate"
    expired = stale + 3601
    assert inbox_store.claim_dedupe(key, ttl_seconds=3600, now=expired) == "claimed"
