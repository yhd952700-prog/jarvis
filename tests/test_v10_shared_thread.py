"""G5 (A10) 共享话题 HTTP 契约测试。

覆盖（过 HTTP，不是只测 store）：
* 建共享话题：参与者名单落盘，当前负责 Bot 为名单首位；
* 两位参与者 Bot 依次发言：GET 读回时逐条带 Bot 署名、顺序不变；
* 交接：active_bot 变更 + 交接事件在话题历史里可见（kind='event'），
  非参与者交接 / 交接给当前负责 Bot / 非参与者发言一律 400；
* 不存在的话题 404；
* 单 Bot 回归：单参与者话题可用，且共享话题操作不影响既有单 Bot
  会话（conversation_turns 原样读写）。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.ai.conversation_store import ConversationStore
from src.gateway import shared_threads as shared_threads_module
from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


@pytest.fixture(autouse=True)
def isolate_store(monkeypatch, tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(
        shared_threads_module, "get_conversation_store", lambda: store
    )
    return store


@pytest.fixture
def client():
    app = get_app()
    return TestClient(app, raise_server_exceptions=False)


def _auth() -> dict:
    token, _payload = create_access_token(
        "human-g5-tester",
        roles=["admin"],
        ttl=600,
        metadata={"kind": "human", "scope": "L0"},
    )
    return {"Authorization": f"Bearer {token}"}


def _create(client, title="询盘跟进", bots=("BotA", "BotB")):
    resp = client.post(
        "/v1/threads/shared",
        json={"title": title, "bot_names": list(bots)},
        headers=_auth(),
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["thread"]


def test_create_shared_thread_persists_participants(client):
    thread = _create(client)
    assert thread["thread_id"].startswith("shared-")
    assert thread["title"] == "询盘跟进"
    assert thread["participants"] == ["BotA", "BotB"]
    assert thread["active_bot"] == "BotA"
    assert thread["messages"] == []


def test_create_requires_participants(client):
    resp = client.post(
        "/v1/threads/shared",
        json={"title": "空话题", "bot_names": []},
        headers=_auth(),
    )
    assert resp.status_code == 400
    assert "至少需要一个参与" in resp.json()["detail"]


def test_two_bots_speak_with_attribution(client):
    thread = _create(client)
    tid = thread["thread_id"]
    r1 = client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotA", "text": "询盘已分类，客户要报价。"},
        headers=_auth(),
    )
    assert r1.status_code == 201, r1.text
    r2 = client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotB", "text": "收到，我来算全成本价。"},
        headers=_auth(),
    )
    assert r2.status_code == 201, r2.text
    got = client.get(f"/v1/threads/shared/{tid}", headers=_auth())
    assert got.status_code == 200, got.text
    messages = got.json()["thread"]["messages"]
    assert [(m["bot_name"], m["kind"], m["content"]) for m in messages] == [
        ("BotA", "message", "询盘已分类，客户要报价。"),
        ("BotB", "message", "收到，我来算全成本价。"),
    ]


def test_handoff_recorded_and_visible_in_history(client):
    thread = _create(client)
    tid = thread["thread_id"]
    client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotA", "text": "先由我接手。"},
        headers=_auth(),
    )
    resp = client.post(
        f"/v1/threads/{tid}/handoff",
        json={"to_bot": "BotB"},
        headers=_auth(),
    )
    assert resp.status_code == 200, resp.text
    updated = resp.json()["thread"]
    assert updated["active_bot"] == "BotB"
    assert updated["handoff"] == {
        "from_bot": "BotA",
        "to_bot": "BotB",
        "event": "话题已从「BotA」交接给「BotB」。",
    }
    # 交接事件在读回的历史里可见，不是静默改写。
    got = client.get(f"/v1/threads/shared/{tid}", headers=_auth())
    messages = got.json()["thread"]["messages"]
    assert [(m["bot_name"], m["kind"], m["content"]) for m in messages] == [
        ("BotA", "message", "先由我接手。"),
        ("BotB", "event", "话题已从「BotA」交接给「BotB」。"),
    ]
    # 交接后新负责 Bot 可以继续发言。
    r = client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotB", "text": "已接手，继续跟进。"},
        headers=_auth(),
    )
    assert r.status_code == 201, r.text


def test_handoff_rejects_non_participant_and_same_bot(client):
    thread = _create(client)
    tid = thread["thread_id"]
    resp = client.post(
        f"/v1/threads/{tid}/handoff",
        json={"to_bot": "BotC"},
        headers=_auth(),
    )
    assert resp.status_code == 400
    assert "不是本话题的参与" in resp.json()["detail"]
    resp = client.post(
        f"/v1/threads/{tid}/handoff",
        json={"to_bot": "BotA"},
        headers=_auth(),
    )
    assert resp.status_code == 400
    assert "已经是当前负责" in resp.json()["detail"]


def test_message_by_non_participant_rejected(client):
    thread = _create(client)
    tid = thread["thread_id"]
    resp = client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "BotC", "text": "我不是参与者。"},
        headers=_auth(),
    )
    assert resp.status_code == 400
    assert "不是本话题的参与" in resp.json()["detail"]


def test_unknown_thread_404(client):
    assert (
        client.get("/v1/threads/shared/shared-nope", headers=_auth()).status_code
        == 404
    )
    assert (
        client.post(
            "/v1/threads/shared-nope/message",
            json={"bot_name": "BotA", "text": "x"},
            headers=_auth(),
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/v1/threads/shared-nope/handoff",
            json={"to_bot": "BotB"},
            headers=_auth(),
        ).status_code
        == 404
    )


def test_list_shared_threads(client):
    _create(client, title="话题一", bots=("BotA", "BotB"))
    _create(client, title="话题二", bots=("BotA",))
    resp = client.get("/v1/threads/shared", headers=_auth())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["total"] == 2
    assert {t["title"] for t in body["threads"]} == {"话题一", "话题二"}


def test_single_bot_thread_regression(client, isolate_store):
    """单 Bot 回归：单参与者话题可用；既有单 Bot 会话原样读写。"""
    store = isolate_store
    store.append("jarvis-alice", 1, "user", "你好")
    store.append_turn("jarvis-alice", 2, "第二问", "第二答")
    before = [m["content"] for m in store.load("jarvis-alice")]

    thread = _create(client, title="单人话题", bots=("Solo",))
    tid = thread["thread_id"]
    assert thread["active_bot"] == "Solo"
    r = client.post(
        f"/v1/threads/{tid}/message",
        json={"bot_name": "Solo", "text": "一个人也能聊。"},
        headers=_auth(),
    )
    assert r.status_code == 201, r.text
    got = client.get(f"/v1/threads/shared/{tid}", headers=_auth())
    assert len(got.json()["thread"]["messages"]) == 1

    # 共享话题操作没有动单 Bot 会话的历史。
    assert [m["content"] for m in store.load("jarvis-alice")] == before
    assert before == ["你好", "第二问", "第二答"]
