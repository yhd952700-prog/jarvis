"""B14（G6）：统一收件箱外部来源。

覆盖：Telegram / WhatsApp 入站经 deliver_inbound 落盘 → 收件箱 feed
带真实 channel/source 标签；重复投递去重；Gmail 未接通时同步静默
no-op；Gmail 已接通时同步进同一存储并去重；空来源返回空列表、不编条目；
外部消息标已读只翻 read 位。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.channels import InboundMessage, deliver_inbound
from src.gateway import inbox as inbox_mod
from src.gateway import inbox_store
from src.gateway.gmail_inbox_sync import sync_gmail_inbox


@pytest.fixture(autouse=True)
def _isolated_data(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setenv("JARVIS_INBOX_EXTERNAL_FILE", str(tmp_path / "inbox_external.json"))
    monkeypatch.delenv("JARVIS_GOOGLE_ACCESS_TOKEN", raising=False)
    yield


def _stub_sink(message):
    return "stubbed"


def _deliver(channel, message_id, sender, text):
    return deliver_inbound(
        InboundMessage(
            channel=channel,
            external_sender_id=sender,
            sender_label=sender,
            text=text,
            message_id=message_id,
        ),
        chat_sink=_stub_sink,
    )


def _app():
    app = FastAPI()
    app.include_router(inbox_mod.build_router())
    return TestClient(app)


def test_telegram_and_whatsapp_persist_and_appear_with_tags():
    assert _deliver("telegram", "1001", "alice", "你好，在吗？")["handled"] is True
    assert _deliver("whatsapp", "SMabcdef", "+8613800000000", "请确认报价")["handled"] is True

    items = inbox_mod._collect_messages()
    assert len(items) == 2
    by_channel = {item["channel"]: item for item in items}
    tg = by_channel["telegram"]
    assert tg["id"] == "telegram:alice:1001"
    assert tg["source"] == "inbound"
    assert tg["sender"] == "alice"
    assert tg["snippet"] == "你好，在吗？"
    assert tg["read"] is False
    wa = by_channel["whatsapp"]
    assert wa["id"] == "whatsapp:+8613800000000:SMabcdef"
    assert wa["source"] == "inbound"
    assert wa["sender"] == "+8613800000000"
    assert wa["snippet"] == "请确认报价"

    resp = _app().get("/v1/inbox/messages")
    assert resp.status_code == 200
    assert resp.json()["total"] == 2
    resp = _app().get("/v1/inbox/messages?channel=telegram")
    assert resp.status_code == 200
    assert [m["channel"] for m in resp.json()["messages"]] == ["telegram"]


def test_redelivery_dedupes():
    # 内存去重表进程级共享：本例用独立 message_id，避免与上一例
    # 同键在落盘前就被内存 duplicate 挡下（隔离文件为空误报）。
    _deliver("telegram", "2002", "alice", "你好，在吗？")
    _deliver("telegram", "2002", "alice", "你好，在吗？")
    stored = inbox_store.load_external_messages()
    assert len(stored) == 1
    assert stored[0]["id"] == "telegram:alice:2002"
    assert inbox_store.persist_external_message(
        {"id": "telegram:alice:2002", "channel": "telegram",
         "text": "你好，在吗？"}
    ) is False


def test_empty_sources_return_empty_lists():
    assert inbox_mod._collect_messages() == []
    resp = _app().get("/v1/inbox/messages")
    assert resp.status_code == 200
    assert resp.json() == {"messages": [], "total": 0, "limit": 50, "offset": 0}
    summary = _app().get("/v1/inbox/summary")
    assert summary.status_code == 200
    assert summary.json()["total"] == 0
    assert summary.json()["unread"] == 0


def _real_center(tmp_path, monkeypatch, connected: bool):
    """真 ConnectionCenter（账号面）：假 get() 形状已被账号面取代，
    is_google_configured 只认 connected 账号。"""
    from src.integrations.connection_center import (
        ConnectionCenter, InMemoryCredentialVault)

    center = ConnectionCenter(
        path=str(tmp_path / "cc.db"), vault=InMemoryCredentialVault())
    if connected:
        monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_ID", "stub-g")
        monkeypatch.setenv("JARVIS_GOOGLE_OAUTH_CLIENT_SECRET", "stub-s")
        start = center.begin_oauth(
            "gmail", redirect_uri="http://127.0.0.1/cb")
        center.handle_oauth_callback(
            "gmail", code="stub-code", state=start["state"],
            token_exchange=lambda p: {
                "access_token": "gmail-access-1",
                "refresh_token": "gmail-refresh-1", "expires_in": 3600,
                "scope": "https://www.googleapis.com/auth/gmail.readonly"})
    return center


class _FakeGmailClient:
    def __init__(self, messages):
        self._messages = messages

    def list_recent_unread(self, max_results=10):
        return list(self._messages)[:max_results]


def test_gmail_sync_noop_when_unconnected(tmp_path, monkeypatch):
    result = sync_gmail_inbox(
        center=_real_center(tmp_path, monkeypatch, False))
    assert result == {"status": "not_connected", "synced": 0, "total": 0}
    assert inbox_store.load_external_messages() == []
    # HTTP 面同样静默 no-op（未接通、无假条目）。
    resp = _app().post("/v1/inbox/sync/gmail")
    assert resp.status_code == 200
    assert resp.json()["status"] == "not_connected"
    assert inbox_store.load_external_messages() == []


def test_gmail_sync_persists_email_and_dedupes(tmp_path, monkeypatch):
    messages = [
        {
            "id": "18c123",
            "from": "Buyer <buyer@example.com>",
            "subject": "RFQ: hand cream 20g",
            "date": "Mon, 01 Dec 2026 10:00:00 +0800",
            "snippet": "Please quote 5000 pcs…",
        }
    ]
    client = _FakeGmailClient(messages)
    center = _real_center(tmp_path, monkeypatch, True)
    first = sync_gmail_inbox(client=client, center=center)
    assert first == {"status": "ok", "synced": 1, "total": 1}
    second = sync_gmail_inbox(client=client, center=center)
    assert second == {"status": "ok", "synced": 0, "total": 1}

    items = inbox_mod._collect_messages()
    assert len(items) == 1
    mail = items[0]
    assert mail["channel"] == "email"
    assert mail["source"] == "gmail"
    assert mail["id"] == "gmail:18c123"
    assert mail["title"] == "RFQ: hand cream 20g"
    assert mail["sender"] == "Buyer <buyer@example.com>"
    assert mail["snippet"] == "Please quote 5000 pcs…"
    assert mail["created_at"] == "2026-12-01T10:00:00+08:00"
    assert mail["read"] is False


def test_external_mark_read_flips_only_read_flag():
    _deliver("telegram", "3003", "alice", "你好，在吗？")
    client = _app()
    resp = client.post("/v1/inbox/messages/telegram:alice:3003/read")
    assert resp.status_code == 200
    assert resp.json()["message"]["read"] is True
    stored = inbox_store.load_external_messages()
    assert len(stored) == 1
    assert stored[0]["read"] is True
    assert stored[0]["text"] == "你好，在吗？"
    # 不存在的消息 404。
    assert client.post("/v1/inbox/messages/telegram:alice:nope/read").status_code == 404
