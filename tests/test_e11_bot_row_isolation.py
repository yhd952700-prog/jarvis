"""E11 修复 1 回归：跨账号 Bot 行越权（HTTP 级 + 函数级）。

审计（2026-12-10）函数级实跑复现：bob 调 alice 的 Bot，
_bot_row_for_session 无条件回退取整行，alice 记忆原文（银行账号尾号）
被注入 bob 会话 system prompt。本文件在 HTTP 层复现同一场景：

* bob 用 workbench-<alice-bot-id> 会话发消息 → 模型收到的 messages
  里不含 alice 的 Bot 职责/记忆原文（且 bot_row 为 None）；
* alice 用自己的 Bot 会话 → 正常注入（正向对照，不过度拦截）；
* 根账号 boss 用成员 Bot 会话 → 正常注入（subtree 全覆盖）；
* 未登记主体只认本人：自己 owner 的 Bot 可读、他人 Bot 不可读；
* principal=None（进程内无调用方）→ None，不取任何 Bot 行。

全部用例使用独立临时数据目录 + 真实 FastAPI 应用 + 真实 JWT；
模型调用由 capturing provider 承接，不碰真模型、不碰真网。
"""

from __future__ import annotations

import os
from typing import Dict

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
    record_entry_for_owner,
)
from src.workbench.store import WorkbenchStore

SECRET = "Alice 的银行账号尾号 1234"
JOB = "处理 Alice 的私人财务"
BOT_NAME = "Alice 私人助理"

_PROVIDER_ENVS = (
    "JARVIS_EMBEDDING_PROVIDER",
    "JARVIS_EMBEDDING_MODEL",
    "JARVIS_EMBEDDING_API_KEY",
    "JARVIS_KNOWLEDGE_ALLOW_MOCK",
    "OPENAI_API_KEY",
    "OPENAI_BASE_URL",
    "OLLAMA_BASE_URL",
    "JARVIS_OLLAMA_BASE_URL",
    "JARVIS_ENV",
    "APP_ENV",
)


def _headers(subject: str) -> Dict[str, str]:
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject=subject, metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


def _make_tree(root: str = "boss", members=("alice", "bob")) -> None:
    from src.kernels.identity import get_identity_manager

    manager = get_identity_manager()
    manager.register_root_account(root)
    for member in members:
        manager.create_member_account(
            actor=root, principal=member, role="operator"
        )


@pytest.fixture
def env(monkeypatch, tmp_path):
    """身份树（boss 根 + alice/bob 成员）+ 工作台库 + 记忆库，全部临时目录。"""
    for name in _PROVIDER_ENVS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("JARVIS_ENV", "development")
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit_store.db"))
    monkeypatch.setenv("JARVIS_HUMAN_IDENTITIES_BACKEND", "file")
    monkeypatch.setenv(
        "JARVIS_HUMAN_IDENTITIES_FILE", str(tmp_path / "humans.json")
    )
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3")
    )

    import src.kernels.identity as identity_module

    monkeypatch.setattr(identity_module, "_global_manager", None)
    _make_tree()

    store = WorkbenchStore(str(tmp_path / "workbench.db"))
    monkeypatch.setattr(
        "src.workbench.store.get_workbench_store", lambda: store
    )
    bot = store.create_bot(
        "alice",
        {
            "name": BOT_NAME,
            "job": JOB,
            "system_prompt": "你是 Alice 的私人助理。",
        },
    )
    record_entry_for_owner(
        "alice", SECRET, source=BOT_SOURCE, tags=[bot_tag(bot["id"])]
    )
    yield store, bot
    monkeypatch.setattr(identity_module, "_global_manager", None)


class _CapturingProvider(MockProvider):
    """接住发给模型的 messages，供断言“记忆原文进没进模型输入”。"""

    def __init__(self, captured):
        super().__init__(name="test", model="mock-model")
        self._captured = captured

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        self._captured["messages"] = list(messages or [])
        yield "ok"

    def chat(self, messages, **kwargs):
        self._captured["messages"] = list(messages or [])
        return "ok"


@pytest.fixture
def http_client(monkeypatch, tmp_path, env):
    store, bot = env
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    captured: Dict[str, object] = {}

    def _fake_get_assistant(session_id, principal, model_id=None, **kwargs):
        captured["model_id"] = model_id
        captured["session_id"] = session_id
        assistant = JarvisAssistant(
            name=f"jarvis-{principal}-{session_id}",
            profile_principal=f"user-{principal}",
            audit_principal=principal,
            provider=_CapturingProvider(captured),
        )
        captured["assistant"] = assistant
        return assistant

    monkeypatch.setattr(chat_module, "get_assistant", _fake_get_assistant)
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store, bot, captured
    chat_module._sessions.clear()
    chat_module._session_users.clear()
    chat_module._dedup_entries.clear()


def _messages_text(captured) -> str:
    return str(captured.get("messages") or "")


def test_bot_row_for_session_cross_account(env):
    """函数级：bob 取不到 alice 的 Bot 行；本人/根可取；无调用方取不到。"""
    store, bot = env
    session = f"workbench-{bot['id']}"
    assert chat_module._bot_row_for_session(session, "bob") is None
    assert (
        chat_module._bot_row_for_session(session, "alice")["id"] == bot["id"]
    )
    assert (
        chat_module._bot_row_for_session(session, "boss")["id"] == bot["id"]
    )
    assert chat_module._bot_row_for_session(session, None) is None
    assert chat_module._bot_row_for_session("s-plain", "bob") is None
    # 未登记主体只认本人：自己 owner 的 Bot 可读、他人 Bot 不可读。
    own = store.create_bot("mallory", {"name": "Mallory 的 Bot"})
    assert (
        chat_module._bot_row_for_session(f"workbench-{own['id']}", "mallory")[
            "id"
        ]
        == own["id"]
    )
    assert chat_module._bot_row_for_session(session, "mallory") is None


def test_http_chat_cross_account_bot_isolation(http_client):
    """HTTP 级：bob 调 alice 的 Bot 会话，模型输入里不见 alice 的秘密。

    同一应用、同一会话 id，三方依次发消息：bob 被拒（bot_row None 且
    无注入）、alice 正常注入（正向对照）、boss 正常注入（根 subtree）。
    """
    client, _store, bot, captured = http_client
    session = f"workbench-{bot['id']}"

    resp = client.post(
        "/v1/chat",
        json={
            "message": "你好，我是 bob",
            "session_id": session,
            "use_knowledge": False,
        },
        headers=_headers("bob"),
    )
    assert resp.status_code == 200, resp.text
    assert captured["assistant"].bot_row is None
    assert SECRET not in _messages_text(captured), captured.get("messages")
    assert JOB not in _messages_text(captured)
    assert BOT_NAME not in _messages_text(captured)

    resp = client.post(
        "/v1/chat",
        json={
            "message": "你好，我是 alice",
            "session_id": session,
            "use_knowledge": False,
        },
        headers=_headers("alice"),
    )
    assert resp.status_code == 200, resp.text
    assert captured["assistant"].bot_row["id"] == bot["id"]
    assert SECRET in _messages_text(captured)
    assert JOB in _messages_text(captured)

    resp = client.post(
        "/v1/chat",
        json={
            "message": "你好，我是 boss",
            "session_id": session,
            "use_knowledge": False,
        },
        headers=_headers("boss"),
    )
    assert resp.status_code == 200, resp.text
    assert captured["assistant"].bot_row["id"] == bot["id"]
    assert SECRET in _messages_text(captured)
