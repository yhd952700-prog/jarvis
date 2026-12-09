"""Wave 2 P0-7：删 Bot 级联 + 跨 Bot 隔离。

验收：
- 删 Bot 后 sessions/history/memory 均无残留；删后 GET 该 Bot 404；
- 跨 Bot 隔离：先建 A/B 两 Bot 各发消息各记一条记忆，删 A 后查 B 的
  sessions/history/memory 全在且无 A 的残留。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.ai import jarvis as lh_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider
from src.gateway import chat as chat_module
from src.gateway.account_memory import (
    BOT_SOURCE,
    bot_tag,
    list_bot_entries,
    record_entry_for_owner,
)
from src.workbench.store import WorkbenchStore

ALICE = "alice"


class _YieldingProvider(MockProvider):
    def __init__(self, tokens=("ok",)):
        super().__init__(name="test", model="mock-model")
        self._tokens = list(tokens)

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        for tok in self._tokens:
            yield tok

    def chat(self, messages, **kwargs):
        return "".join(self._tokens)


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def memory_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3")
    )


@pytest.fixture
def conv_env(monkeypatch, tmp_path):
    chat_module._sessions.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    yield conv
    chat_module._sessions.clear()


def _bot(store, owner=ALICE, **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot(owner, fields)


def _assistant(principal, session_id):
    return JarvisAssistant(
        name=f"jarvis-{principal}-{session_id}",
        profile_principal=f"user-{principal}",
        audit_principal=principal,
        provider=_YieldingProvider(),
    )


def _speak(principal, session_id, message):
    """真实 assistant 走一轮流式对话（历史落盘）。"""
    assistant = _assistant(principal, session_id)
    list(assistant.chat_stream(message))
    return assistant


# ---------------------------------------------------------------------- #
# 存储层级联：删 A 后 A 的会话（新旧两键）与记忆全清，B 全在
# ---------------------------------------------------------------------- #


def test_delete_bot_cascades_sessions_and_memory(
    store, memory_db, conv_env
):
    conv = conv_env
    bot_a = _bot(store, name="A")
    bot_b = _bot(store, name="B")
    session_a = f"workbench-{bot_a['id']}"
    session_b = f"workbench-{bot_b['id']}"
    assistant_a = _speak(ALICE, session_a, "hello A")
    _speak(ALICE, session_b, "hello B")
    # 旧键残留：0.1.0 时代的会话键（无 principal 前缀）。
    conv.append_turn(f"jarvis-{session_a}", 1, "old hello A", "old ok A")
    record_entry_for_owner(
        ALICE, "A 的记忆", source=BOT_SOURCE, tags=[bot_tag(bot_a["id"])]
    )
    record_entry_for_owner(
        ALICE, "B 的记忆", source=BOT_SOURCE, tags=[bot_tag(bot_b["id"])]
    )
    # 内存实例在位：删 Bot 时应一并出栈。
    key_a = chat_module._session_key(ALICE, session_a)
    chat_module._sessions[key_a] = assistant_a
    assert len(conv.load_turns(f"jarvis-{ALICE}-{session_a}")) == 2
    assert len(conv.load_turns(f"jarvis-{ALICE}-{session_b}")) == 2
    assert len(conv.load_turns(f"jarvis-{session_a}")) == 2
    assert len(list_bot_entries(ALICE, bot_a["id"])) == 1
    assert len(list_bot_entries(ALICE, bot_b["id"])) == 1

    assert store.delete_bot([ALICE], bot_a["id"]) is True

    # A：Bot 行、内存实例、两键历史、记忆全无。
    assert store.get_bot([ALICE], bot_a["id"]) is None
    assert key_a not in chat_module._sessions
    assert conv.load_turns(f"jarvis-{ALICE}-{session_a}") == []
    assert conv.load_turns(f"jarvis-{session_a}") == []
    assert list_bot_entries(ALICE, bot_a["id"]) == []
    # B：sessions/history/memory 全在，无 A 残留。
    assert store.get_bot([ALICE], bot_b["id"]) is not None
    assert len(conv.load_turns(f"jarvis-{ALICE}-{session_b}")) == 2
    assert [e["text"] for e in list_bot_entries(ALICE, bot_b["id"])] == ["B 的记忆"]
    # 再删一次：不存在，返回 False，B 不受影响。
    assert store.delete_bot([ALICE], bot_a["id"]) is False
    assert len(conv.load_turns(f"jarvis-{ALICE}-{session_b}")) == 2


def test_delete_bot_wrong_owner_deletes_nothing(store, memory_db, conv_env):
    """无权删：Bot 行、会话、记忆全不动（404 口径）。"""
    conv = conv_env
    bot = _bot(store, name="A")
    session = f"workbench-{bot['id']}"
    _speak(ALICE, session, "hello A")
    record_entry_for_owner(
        ALICE, "A 的记忆", source=BOT_SOURCE, tags=[bot_tag(bot["id"])]
    )
    assert store.delete_bot(["bob"], bot["id"]) is False
    assert store.get_bot([ALICE], bot["id"]) is not None
    assert len(conv.load_turns(f"jarvis-{ALICE}-{session}")) == 2
    assert len(list_bot_entries(ALICE, bot["id"])) == 1


# ---------------------------------------------------------------------- #
# HTTP 层：DELETE /bots/{id} → GET 404；B 的历史与记忆全在
# ---------------------------------------------------------------------- #


@pytest.fixture
def http_env(monkeypatch, tmp_path, store, memory_db):
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(
        "src.workbench.store.get_workbench_store", lambda: store
    )
    # workbench 路由在模块顶层已导入 get_workbench_store（不是惰性导入），
    # 只 patch 源模块打不到它；两处都要 patch。
    monkeypatch.setattr(
        "src.gateway.workbench.get_workbench_store", lambda: store
    )
    assistants = {}

    def _factory(session_id, principal, model_id=None, **kwargs):
        key = (principal, session_id)
        if key not in assistants:
            assistants[key] = JarvisAssistant(
                name=f"jarvis-{principal}-{session_id}",
                profile_principal=f"user-{principal}",
                audit_principal=principal,
                provider=_YieldingProvider(),
            )
        return assistants[key]

    monkeypatch.setattr(chat_module, "get_assistant", _factory)
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, conv, store
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._dedup_entries.clear()


def _stream_once(client, headers, message, session_id):
    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={
            "message": message,
            "session_id": session_id,
            "use_knowledge": False,
        },
        headers=headers,
    ) as resp:
        assert resp.status_code == 200, resp.text
        list(resp.iter_lines())


def test_http_delete_bot_cascade_and_isolation(http_env, auth_headers):
    """DELETE A → GET A 404；A 的 history 归零，B 的 history 与记忆全在。"""
    client, conv, store = http_env
    owner = "test-human"
    bot_a = _bot(store, owner=owner, name="A")
    bot_b = _bot(store, owner=owner, name="B")
    _stream_once(client, auth_headers, "hello A", f"workbench-{bot_a['id']}")
    _stream_once(client, auth_headers, "hello B", f"workbench-{bot_b['id']}")
    record_entry_for_owner(
        owner, "A 的记忆", source=BOT_SOURCE, tags=[bot_tag(bot_a["id"])]
    )
    record_entry_for_owner(
        owner, "B 的记忆", source=BOT_SOURCE, tags=[bot_tag(bot_b["id"])]
    )
    assert len(conv.load_turns(f"jarvis-{owner}-workbench-{bot_a['id']}")) == 2
    assert len(conv.load_turns(f"jarvis-{owner}-workbench-{bot_b['id']}")) == 2

    deleted = client.delete(f"/v1/workbench/bots/{bot_a['id']}", headers=auth_headers)
    assert deleted.status_code == 200, deleted.text
    assert deleted.json() == {"ok": True}

    gone = client.get(f"/v1/workbench/bots/{bot_a['id']}", headers=auth_headers)
    assert gone.status_code == 404, gone.text
    kept = client.get(f"/v1/workbench/bots/{bot_b['id']}", headers=auth_headers)
    assert kept.status_code == 200, kept.text

    assert conv.load_turns(f"jarvis-{owner}-workbench-{bot_a['id']}") == []
    assert len(conv.load_turns(f"jarvis-{owner}-workbench-{bot_b['id']}")) == 2
    assert list_bot_entries(owner, bot_a["id"]) == []
    assert [e["text"] for e in list_bot_entries(owner, bot_b["id"])] == ["B 的记忆"]

    hist_a = client.get(
        "/v1/chat/history",
        params={"session_id": f"workbench-{bot_a['id']}"},
        headers=auth_headers,
    )
    assert hist_a.status_code == 200, hist_a.text
    assert hist_a.json()["count"] == 0, hist_a.json()
    hist_b = client.get(
        "/v1/chat/history",
        params={"session_id": f"workbench-{bot_b['id']}"},
        headers=auth_headers,
    )
    assert hist_b.status_code == 200, hist_b.text
    assert hist_b.json()["count"] == 2, hist_b.json()
