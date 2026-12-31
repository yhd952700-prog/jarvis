"""Wave 3 P1(b)：发送时即时保存（Hughes 2026-12-09 12:39 第 2 条原文验收：
“用户发送消息后立即保存”；裁定 W2M-1，Wave 2 唯一 FAIL 的修复）。

验收：
- POST /v1/chat/presave 立即把 user turn 写库（状态 pending），刷新/重启后
  GET /v1/chat/history 仍能读回；
- 同一 client_request_id 重发 presave 不写重复行（幂等）；
- 流式请求用同一 client_request_id 认领 presave 轮次：不重复写 user 行，
  完成后 user 行状态翻成 completed，全程恰好两行；
- 导航指令走通后 retract 撤回 pending 行，历史里不留孤儿消息；
- presave 仍要认证（豁免的只是限流中间件的慢速身份校验，JWT 校验不变），
  无 token → 401；
- 老库（无 client_request_id 列）自动补列，presave 可用。
"""

from __future__ import annotations

import json
import sqlite3

import pytest
from fastapi.testclient import TestClient

from src.ai import jarvis as lh_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider
from src.gateway import chat as chat_module

_PRINCIPAL = "jarvis-test-human-s-p02"
_SESSION = "s-p02"
_MSG = "W3 presave 探针 A 请用一句话介绍你自己"


class _YieldingProvider(MockProvider):
    """按 token 列表流式产出（绕开 Mock 的“未配模型”引导文案）。"""

    def __init__(self, tokens, name="test", model="mock-model"):
        super().__init__(name=name, model=model)
        self._tokens = list(tokens)

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        for tok in self._tokens:
            yield tok

    def chat(self, messages, **kwargs):
        return "".join(self._tokens)


def _make_assistant(store, provider):
    return JarvisAssistant(
        name=_PRINCIPAL,
        profile_principal="user-test-human",
        audit_principal="test-human",
        provider=provider,
    )


# ---------------------------------------------------------------------- #
# Store 层：presave / 认领 / 撤回 / 老库迁移
# ---------------------------------------------------------------------- #


def test_presave_writes_pending_user_row(tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    turn = store.presave_user_turn(
        _PRINCIPAL, _MSG, client_request_id="key-1"
    )
    assert turn == 1
    rows = store.load_turns(_PRINCIPAL)
    assert len(rows) == 1
    assert rows[0]["role"] == "user"
    assert rows[0]["content"] == _MSG
    assert rows[0]["status"] == "pending"
    assert rows[0]["turn"] == 1


def test_presave_is_idempotent_per_client_request_id(tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    first = store.presave_user_turn(_PRINCIPAL, _MSG, client_request_id="key-1")
    second = store.presave_user_turn(
        _PRINCIPAL, _MSG, client_request_id="key-1"
    )
    assert second == first
    assert len(store.load_turns(_PRINCIPAL)) == 1, "同键重发不得写重复行"
    # 不同键是另一条消息：正常开新轮。
    third = store.presave_user_turn(
        _PRINCIPAL, "另一条", client_request_id="key-2"
    )
    assert third == 2
    assert len(store.load_turns(_PRINCIPAL)) == 2


def test_presave_without_key_writes_each_time(tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    assert store.presave_user_turn(_PRINCIPAL, _MSG) == 1
    assert store.presave_user_turn(_PRINCIPAL, _MSG) == 2


def test_find_presaved_turn_only_matches_pending(tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    store.presave_user_turn(_PRINCIPAL, _MSG, client_request_id="key-1")
    assert store.find_presaved_turn(_PRINCIPAL, "key-1") == 1
    assert store.find_presaved_turn(_PRINCIPAL, "no-such-key") is None
    assert store.find_presaved_turn(_PRINCIPAL, "") is None
    store.mark_user_turn_status(_PRINCIPAL, 1, "completed")
    assert store.find_presaved_turn(_PRINCIPAL, "key-1") is None, (
        "已认领的轮次不再被二次认领"
    )
    assert store.load_turns(_PRINCIPAL)[0]["status"] == "completed"


def test_retract_removes_only_pending_row(tmp_path):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    store.presave_user_turn(_PRINCIPAL, _MSG, client_request_id="key-1")
    assert store.retract_presaved_turn(_PRINCIPAL, "key-1") is True
    assert store.load_turns(_PRINCIPAL) == []
    assert store.retract_presaved_turn(_PRINCIPAL, "key-1") is False
    # 已完成的轮次绝不被撤回。
    store.presave_user_turn(_PRINCIPAL, _MSG, client_request_id="key-2")
    store.mark_user_turn_status(_PRINCIPAL, 1, "completed")
    assert store.retract_presaved_turn(_PRINCIPAL, "key-2") is False
    assert len(store.load_turns(_PRINCIPAL)) == 1


def test_presave_migrates_legacy_db_without_client_request_id(tmp_path):
    """老库（无 client_request_id 列）自动补列，presave 可用，旧行仍在。"""
    db_path = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(db_path)
    conn.execute(
        "CREATE TABLE conversation_turns ("
        " seq INTEGER PRIMARY KEY AUTOINCREMENT,"
        " principal_id TEXT NOT NULL, turn INTEGER NOT NULL,"
        " role TEXT NOT NULL, content TEXT NOT NULL,"
        " created_at REAL NOT NULL DEFAULT (strftime('%s', 'now')))"
    )
    conn.execute(
        "INSERT INTO conversation_turns (principal_id, turn, role, content)"
        " VALUES (?, 1, 'user', '旧库第一句')",
        (_PRINCIPAL,),
    )
    conn.commit()
    conn.close()
    store = ConversationStore(db_path=db_path)
    cols = {
        row[1]
        for row in sqlite3.connect(db_path)
        .execute("PRAGMA table_info(conversation_turns)")
        .fetchall()
    }
    assert "client_request_id" in cols
    turn = store.presave_user_turn(
        _PRINCIPAL, _MSG, client_request_id="key-1"
    )
    assert turn == 2, "轮次号接在旧行之后"
    rows = store.load_turns(_PRINCIPAL)
    assert [r["content"] for r in rows] == ["旧库第一句", _MSG]


# ---------------------------------------------------------------------- #
# Assistant 层：认领 presave 轮次，不重复写 user 行
# ---------------------------------------------------------------------- #


def test_stream_adopts_presaved_turn_without_duplicate_user_row(tmp_path, monkeypatch):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: store)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    assistant = _make_assistant(store, _YieldingProvider(["Hel", "lo", "!"]))
    turn = store.presave_user_turn(
        _PRINCIPAL, _MSG, client_request_id="key-1"
    )
    # 按网关顺序：preflight 开轮 → 认领 presave 轮次 → 生成器 turn_prepared。
    assert assistant.preflight_chat(_MSG) is None
    assistant.adopt_presaved_turn(turn)
    reply = "".join(assistant.chat_stream(_MSG, turn_prepared=True))
    assert reply == "Hello!"
    rows = store.load_turns(_PRINCIPAL)
    assert len(rows) == 2, f"认领后应恰好 user + assistant 两行，实际：{rows}"
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert rows[0]["content"] == _MSG
    assert rows[0]["turn"] == 1
    assert rows[0]["status"] == "completed", "完成后 user 行状态翻成 completed"
    assert rows[1]["content"] == "Hello!"
    assert rows[1]["status"] == "completed"


# ---------------------------------------------------------------------- #
# HTTP 层：presave → history 可读 → stream 认领 → retract
# ---------------------------------------------------------------------- #


@pytest.fixture
def http_env(monkeypatch, tmp_path):
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: store)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    provider = _YieldingProvider(["Hel", "lo", "!"])
    assistant = _make_assistant(store, provider)
    monkeypatch.setattr(
        chat_module, "get_assistant", lambda *a, **k: assistant
    )
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, assistant, store
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._dedup_entries.clear()


def _events_from_lines(lines):
    parsed = []
    for line in lines:
        if line.startswith("data: "):
            parsed.append(json.loads(line[len("data: "):]))
    return parsed


def test_http_presave_visible_in_history_before_stream(http_env, auth_headers):
    """presave 后、stream 之前：history 已有 user 消息（状态 pending）。"""
    client, _assistant, store = http_env
    resp = client.post(
        "/v1/chat/presave",
        json={
            "message": _MSG,
            "session_id": _SESSION,
            "client_request_id": "key-http-1",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["turn"] == 1
    assert body["status"] == "pending"
    assert body["presaved"] is True
    rows = store.load_turns(_PRINCIPAL)
    assert len(rows) == 1 and rows[0]["status"] == "pending"
    hist = client.get(
        "/v1/chat/history", params={"session_id": _SESSION}, headers=auth_headers
    )
    assert hist.status_code == 200, hist.text
    payload = hist.json()
    assert payload["count"] == 1, payload
    assert payload["history"][0]["content"] == _MSG
    assert payload["history"][0]["status"] == "pending"
    # 同键重发 presave：幂等，不写重复行。
    again = client.post(
        "/v1/chat/presave",
        json={
            "message": _MSG,
            "session_id": _SESSION,
            "client_request_id": "key-http-1",
        },
        headers=auth_headers,
    )
    assert again.status_code == 200, again.text
    assert again.json()["turn"] == 1
    assert len(store.load_turns(_PRINCIPAL)) == 1


def test_http_stream_claims_presaved_turn(http_env, auth_headers):
    """presave → stream（同 client_request_id）：全程恰好两行，无重复 user 行。"""
    client, _assistant, store = http_env
    pre = client.post(
        "/v1/chat/presave",
        json={
            "message": _MSG,
            "session_id": _SESSION,
            "client_request_id": "key-http-2",
        },
        headers=auth_headers,
    )
    assert pre.status_code == 200, pre.text
    done = None
    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={
            "message": _MSG,
            "session_id": _SESSION,
            "use_knowledge": False,
            "client_request_id": "key-http-2",
        },
        headers=auth_headers,
    ) as resp:
        assert resp.status_code == 200, resp.text
        for line in resp.iter_lines():
            if not line:
                continue
            for event in _events_from_lines([line]):
                if event.get("type") == "done":
                    done = event
    assert done is not None and done.get("status") == "completed"
    rows = store.load_turns(_PRINCIPAL)
    assert len(rows) == 2, f"认领后应恰好两行，实际：{rows}"
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert rows[0]["content"] == _MSG
    assert rows[0]["status"] == "completed"
    assert rows[1]["content"] == "Hello!"
    hist = client.get(
        "/v1/chat/history", params={"session_id": _SESSION}, headers=auth_headers
    )
    payload = hist.json()
    assert payload["count"] == 2 and payload["total"] == 2


def test_http_stream_without_presave_still_works(http_env, auth_headers):
    """老客户端（无 presave、直接调 stream）：原 P0-2 流内乐观保存不变。"""
    client, _assistant, store = http_env
    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={"message": _MSG, "session_id": _SESSION, "use_knowledge": False},
        headers=auth_headers,
    ) as resp:
        assert resp.status_code == 200, resp.text
        list(resp.iter_lines())
    rows = store.load_turns(_PRINCIPAL)
    assert len(rows) == 2
    assert [r["role"] for r in rows] == ["user", "assistant"]


def test_http_retract_removes_pending_presave(http_env, auth_headers):
    """导航指令走通后 retract：pending 行消失，history 为空；再撤返回 False。"""
    client, _assistant, store = http_env
    pre = client.post(
        "/v1/chat/presave",
        json={
            "message": "打开操作台",
            "session_id": _SESSION,
            "client_request_id": "key-nav-1",
        },
        headers=auth_headers,
    )
    assert pre.status_code == 200, pre.text
    assert len(store.load_turns(_PRINCIPAL)) == 1
    ret = client.post(
        "/v1/chat/presave/retract",
        json={"session_id": _SESSION, "client_request_id": "key-nav-1"},
        headers=auth_headers,
    )
    assert ret.status_code == 200, ret.text
    assert ret.json()["retracted"] is True
    assert store.load_turns(_PRINCIPAL) == []
    hist = client.get(
        "/v1/chat/history", params={"session_id": _SESSION}, headers=auth_headers
    )
    assert hist.json()["count"] == 0
    ret2 = client.post(
        "/v1/chat/presave/retract",
        json={"session_id": _SESSION, "client_request_id": "key-nav-1"},
        headers=auth_headers,
    )
    assert ret2.status_code == 200, ret2.text
    assert ret2.json()["retracted"] is False


def test_http_presave_requires_auth(http_env):
    """豁免的只是限流中间件的慢速身份校验，JWT 认证本身不变：无 token → 401。"""
    client, _assistant, _store = http_env
    resp = client.post(
        "/v1/chat/presave",
        json={
            "message": _MSG,
            "session_id": _SESSION,
            "client_request_id": "key-noauth",
        },
    )
    assert resp.status_code == 401, resp.text
    ret = client.post(
        "/v1/chat/presave/retract",
        json={"session_id": _SESSION, "client_request_id": "key-noauth"},
    )
    assert ret.status_code == 401, ret.text
