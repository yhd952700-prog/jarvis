"""统一收件箱端点回归（/v1/inbox）。

夹具模式沿用 a2a 现有测试的做法：monkeypatch ``src.gateway.a2a`` 的
``load_state`` / ``save_state``，用一份内存 dict 当 ``a2a_state.json``，
不碰真实状态文件、不起整机（只挂 inbox 路由的裸 FastAPI）。

覆盖：多来源合并列表与来源标注、渠道过滤、来源过滤、标已读（通知走
ack、待确认只记 inbox_read 不改 status）、汇总计数、空列表、404、
limit/offset 分页。
"""

from __future__ import annotations

import copy

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import a2a
from src.gateway.inbox import build_router


def _seed_state() -> dict:
    return {
        "notifications": [
            {
                "id": "notice-1",
                "kind": "done",
                "title": "搞定了：导出",
                "body": "结果在 /tmp/out.zip。",
                "owner": "boss",
                "created_at": "2026-12-03T10:00:00+00:00",
                "acked": False,
            },
            {
                "id": "notice-2",
                "kind": "needs_decision",
                "title": "要你拍板",
                "body": "是否继续？",
                "owner": "",
                "created_at": "2026-12-03T11:00:00+00:00",
                "acked": True,
            },
        ],
        "pending_confirmations": [
            {
                "id": "confirm-1",
                "source_account_id": "sub-1",
                "source_account_name": "sub-1",
                "bot_name": "helper",
                "kind": "confirm",
                "title": "请确认删除",
                "detail": "要删 3 条记录。",
                "status": "pending",
                "created_at": "2026-12-03T10:30:00+00:00",
            },
        ],
        "inbox_read": [],
    }


@pytest.fixture()
def state(monkeypatch):
    """内存态 a2a_state：load 返回同一份 dict，save 原地更新。"""
    current = _seed_state()

    def _load():
        return current

    def _save(new_state):
        snapshot = copy.deepcopy(new_state)
        current.clear()
        current.update(snapshot)

    monkeypatch.setattr(a2a, "load_state", _load)
    monkeypatch.setattr(a2a, "save_state", _save)
    return current


@pytest.fixture()
def client(state):
    app = FastAPI()
    app.include_router(build_router())
    with TestClient(app) as test_client:
        yield test_client


def test_list_merges_sources_with_labels(client):
    resp = client.get("/v1/inbox/messages")
    assert resp.status_code == 200
    payload = resp.json()
    assert payload["total"] == 3
    assert [m["id"] for m in payload["messages"]] == [
        "notice-2",
        "confirm-1",
        "notice-1",
    ]  # created_at 倒序
    by_id = {m["id"]: m for m in payload["messages"]}
    notice = by_id["notice-1"]
    assert notice["channel"] == "a2a"
    assert notice["source"] == "notification"
    assert notice["kind"] == "done"
    assert notice["sender"] == "boss"
    assert notice["snippet"] == "结果在 /tmp/out.zip。"
    assert notice["created_at"] == "2026-12-03T10:00:00+00:00"
    assert notice["read"] is False
    assert by_id["notice-2"]["read"] is True
    confirm = by_id["confirm-1"]
    assert confirm["channel"] == "a2a"
    assert confirm["source"] == "pending_confirmation"
    assert confirm["sender"] == "sub-1 (helper)"
    assert confirm["snippet"] == "要删 3 条记录。"
    assert confirm["read"] is False


def test_channel_filter(client):
    assert client.get("/v1/inbox/messages?channel=a2a").json()["total"] == 3
    payload = client.get("/v1/inbox/messages?channel=telegram").json()
    assert payload["total"] == 0
    assert payload["messages"] == []  # 没有该渠道的持久化存储，不编造


def test_source_filter(client):
    payload = client.get("/v1/inbox/messages?source=notification").json()
    assert payload["total"] == 2
    assert {m["id"] for m in payload["messages"]} == {"notice-1", "notice-2"}
    payload = client.get("/v1/inbox/messages?source=pending_confirmation").json()
    assert payload["total"] == 1
    assert payload["messages"][0]["id"] == "confirm-1"


def test_pagination(client):
    page1 = client.get("/v1/inbox/messages?limit=2&offset=0").json()
    assert [m["id"] for m in page1["messages"]] == ["notice-2", "confirm-1"]
    assert page1["total"] == 3
    page2 = client.get("/v1/inbox/messages?limit=2&offset=2").json()
    assert [m["id"] for m in page2["messages"]] == ["notice-1"]
    assert client.get("/v1/inbox/messages?limit=1&offset=99").json()["messages"] == []


def test_mark_notification_read_persists_ack(client, state):
    resp = client.post("/v1/inbox/messages/notice-1/read")
    assert resp.status_code == 200
    assert resp.json()["message"]["read"] is True
    stored = next(n for n in state["notifications"] if n["id"] == "notice-1")
    assert stored["acked"] is True  # 写回既有 ack 字段，不是另起标记
    assert client.get("/v1/inbox/messages?source=notification").json()[
        "messages"
    ][1]["read"] is True


def test_mark_confirmation_read_does_not_change_status(client, state):
    resp = client.post("/v1/inbox/messages/confirm-1/read")
    assert resp.status_code == 200
    assert resp.json()["message"]["read"] is True
    stored = next(e for e in state["pending_confirmations"] if e["id"] == "confirm-1")
    assert stored["status"] == "pending"  # 标已读绝不等于表态
    assert "confirm-1" in state["inbox_read"]
    # 再标一次幂等，不重复记
    assert client.post("/v1/inbox/messages/confirm-1/read").status_code == 200
    assert state["inbox_read"].count("confirm-1") == 1


def test_summary_counts(client):
    payload = client.get("/v1/inbox/summary").json()
    assert payload["total"] == 3
    assert payload["unread"] == 2
    assert payload["by_channel"] == {"a2a": {"total": 3, "unread": 2}}
    assert payload["by_source"] == {
        "notification": {"total": 2, "unread": 1},
        "pending_confirmation": {"total": 1, "unread": 1},
    }
    client.post("/v1/inbox/messages/notice-1/read")
    payload = client.get("/v1/inbox/summary").json()
    assert payload["unread"] == 1
    assert payload["by_channel"]["a2a"]["unread"] == 1


def test_empty_list_and_summary(monkeypatch):
    empty: dict = {"notifications": [], "pending_confirmations": []}
    monkeypatch.setattr(a2a, "load_state", lambda: empty)
    monkeypatch.setattr(a2a, "save_state", lambda s: None)
    app = FastAPI()
    app.include_router(build_router())
    with TestClient(app) as test_client:
        payload = test_client.get("/v1/inbox/messages").json()
        assert payload == {"messages": [], "total": 0, "limit": 50, "offset": 0}
        summary = test_client.get("/v1/inbox/summary").json()
        assert summary == {
            "by_channel": {},
            "by_source": {},
            "total": 0,
            "unread": 0,
        }


def test_mark_read_unknown_id_404(client):
    resp = client.post("/v1/inbox/messages/no-such-id/read")
    assert resp.status_code == 404
    assert resp.json()["detail"]["code"] == "inbox_message_not_found"
