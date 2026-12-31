"""Wave 2 P0-6：性格/提示词/记忆注入对话 + 按 Bot 的工具权限。

验收：
- 两性格相反 Bot 的回复可区分（system prompt 在真实产品路径上被
  各自的角色 prompt + 记忆区分；模型调用本身由网关后的 provider 承接，
  此处捕获 provider 收到的 system 段作证据）；
- 记忆事实下一轮被引用（Bot 记忆进 system prompt）；
- 无 Bot 会话时回落默认 prompt 不变；
- 工具权限按 Bot 生效：A Bot 有某工具权限、B Bot 无，同一请求下
  A 能调、B 明确拒绝（forbidden）。
"""

from __future__ import annotations

import sqlite3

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

# E24/E11: Bot 归属须与 auth_headers 主体一致——跨账号回退已删除，
# 他人 Bot 行不可见（正确的安全行为），测试按同账号场景构造。
ALICE = "test-human"


class _CapturingProvider(MockProvider):
    """记录 provider 收到的 system 段，再按固定 token 回复。"""

    def __init__(self, tokens=("ok",)):
        super().__init__(name="test", model="mock-model")
        self._tokens = list(tokens)
        self.seen_system = None

    def chat_stream(self, messages, **kwargs):
        kwargs.pop("cancel_token", None)
        if messages:
            self.seen_system = str(messages[0].get("content") or "")
        for tok in self._tokens:
            yield tok

    def chat(self, messages, **kwargs):
        if messages:
            self.seen_system = str(messages[0].get("content") or "")
        return "".join(self._tokens)


@pytest.fixture
def store(tmp_path):
    return WorkbenchStore(str(tmp_path / "workbench.db"))


@pytest.fixture
def memory_db(tmp_path, monkeypatch):
    monkeypatch.setenv(
        "JARVIS_ACCOUNT_MEMORY_DB", str(tmp_path / "account_memory.sqlite3")
    )


def _bot(store, **fields):
    fields.setdefault("name", "测试 Bot")
    return store.create_bot(ALICE, fields)


def _make_assistant(store, provider, session_id="s-p06", principal="test-human"):
    return JarvisAssistant(
        name=f"jarvis-{principal}-{session_id}",
        profile_principal=f"user-{principal}",
        audit_principal=principal,
        provider=provider,
    )


# ---------------------------------------------------------------------- #
# 存储层：system_prompt / tools 往返 + 老库迁移
# ---------------------------------------------------------------------- #


def test_bot_system_prompt_and_tools_roundtrip(store):
    bot = _bot(
        store,
        system_prompt="你只用古文回答。",
        tools=["system_status", "jarvis.memory.search"],
    )
    assert bot["system_prompt"] == "你只用古文回答。"
    assert bot["tools"] == ["system_status", "jarvis.memory.search"]
    plain = _bot(store, name="默认 Bot")
    assert plain["system_prompt"] == ""
    assert plain["tools"] is None, "未设 tools = 不限制（None），不是 []"


def test_bot_tools_update_and_clear(store):
    bot = _bot(store, tools=["system_status"])
    updated = store.update_bot([ALICE], bot["id"], {"tools": []})
    assert updated["tools"] == [], "显式 [] = 一个工具都不许"
    cleared = store.update_bot([ALICE], bot["id"], {"tools": None})
    assert cleared["tools"] is None, "显式 null = 清回不限制"
    prompted = store.update_bot(
        [ALICE], bot["id"], {"system_prompt": "新提示词"}
    )
    assert prompted["system_prompt"] == "新提示词"


def test_old_db_migrates_system_prompt_and_tools(tmp_path):
    """老库（无两列）打开后自动补列，已有行读出默认值，不丢数据。"""
    path = str(tmp_path / "old-workbench.db")
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE bots (id TEXT PRIMARY KEY, owner TEXT NOT NULL,"
        " name TEXT NOT NULL, job TEXT NOT NULL DEFAULT '',"
        " personality TEXT NOT NULL DEFAULT '', idea TEXT NOT NULL DEFAULT '',"
        " direction TEXT NOT NULL DEFAULT '', mood TEXT NOT NULL DEFAULT '',"
        " gender TEXT NOT NULL DEFAULT '', color TEXT NOT NULL DEFAULT '',"
        " accessory TEXT NOT NULL DEFAULT '', shape TEXT NOT NULL DEFAULT '',"
        " model_id TEXT NOT NULL DEFAULT '', pinned INTEGER NOT NULL DEFAULT 0,"
        " hidden INTEGER NOT NULL DEFAULT 0, group_id TEXT NOT NULL DEFAULT '',"
        " routines TEXT NOT NULL DEFAULT '[]', order_index INTEGER NOT NULL DEFAULT 0,"
        " avatar_url TEXT NOT NULL DEFAULT '', probation TEXT NOT NULL DEFAULT '',"
        " created_at TEXT NOT NULL, updated_at TEXT NOT NULL)"
    )
    conn.execute(
        "INSERT INTO bots (id, owner, name, created_at, updated_at)"
        " VALUES ('bot-old', 'test-human', '老 Bot', '2026-01-01', '2026-01-01')"
    )
    conn.commit()
    conn.close()
    migrated = WorkbenchStore(path)
    bot = migrated.get_bot([ALICE], "bot-old")
    assert bot is not None
    assert bot["name"] == "老 Bot"
    assert bot["system_prompt"] == ""
    assert bot["tools"] is None


# ---------------------------------------------------------------------- #
# 助手层：工具权限两道闸
# ---------------------------------------------------------------------- #


@pytest.fixture
def assistant_env(monkeypatch, tmp_path):
    chat_module._sessions.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    provider = _CapturingProvider()
    assistant = _make_assistant(conv, provider)
    yield assistant
    chat_module._sessions.clear()


def test_allowed_tools_filters_prompt_and_execution(assistant_env):
    """A 有 system_status 权限：提示词里只剩它，执行成功。"""
    assistant = assistant_env
    assert "system_status" in assistant.system_prompt
    assistant.set_allowed_tools(["system_status"])
    assert "system_status" in assistant.system_prompt
    assert "search_memory" not in assistant.system_prompt
    result = assistant._execute_tool("system_status", {})
    assert result.get("status") != "forbidden", result


def test_empty_tools_forbids_everything(assistant_env):
    """B 无任何工具权限：执行明确拒绝，提示词里无工具描述。"""
    assistant = assistant_env
    assistant.set_allowed_tools([])
    result = assistant._execute_tool("system_status", {})
    assert result == {
        "success": False,
        "status": "forbidden",
        "error": "该 Bot 未被授权调用工具: system_status",
    }, result
    assert "system_status" not in assistant.system_prompt
    # 切回不限制：同一工具恢复可用。
    assistant.set_allowed_tools(None)
    assert "system_status" in assistant.system_prompt


def test_tool_id_form_also_accepted(assistant_env):
    """名单里写工具 id（jarvis.system.status）同样放行。"""
    assistant = assistant_env
    assistant.set_allowed_tools(["jarvis.system.status"])
    result = assistant._execute_tool("system_status", {})
    assert result.get("status") != "forbidden", result


# ---------------------------------------------------------------------- #
# _bot_prompt：角色 + 记忆注入，本轮有效、轮后恢复
# ---------------------------------------------------------------------- #


def test_bot_prompt_injects_role_and_memory(memory_db, store):
    bot = _bot(
        store,
        name="红茶管家",
        job="泡茶顾问",
        personality="热情开朗",
        system_prompt="你只聊茶。",
    )
    record_entry_for_owner(
        ALICE, "用户喜欢红茶", source=BOT_SOURCE, tags=[bot_tag(bot["id"])]
    )
    record_entry_for_owner(
        ALICE, "用户讨厌绿茶", source=BOT_SOURCE, tags=[bot_tag(bot["id"])]
    )
    assert len(list_bot_entries(ALICE, bot["id"])) == 2
    assistant = _make_assistant(store, _CapturingProvider())
    original = assistant.system_prompt
    with chat_module._bot_prompt(assistant, bot):
        injected = assistant.system_prompt
        assert "红茶管家" in injected
        assert "热情开朗" in injected
        assert "你只聊茶。" in injected
        assert "用户喜欢红茶" in injected
        assert "用户讨厌绿茶" in injected
    assert assistant.system_prompt == original, "轮后必须恢复原值"


def test_bot_prompt_no_bot_passthrough(store):
    """无 Bot 会话：prompt 逐字不变。"""
    assistant = _make_assistant(store, _CapturingProvider())
    original = assistant.system_prompt
    with chat_module._bot_prompt(assistant, None):
        assert assistant.system_prompt == original
    bot = _bot(store, name="空 Bot")
    with chat_module._bot_prompt(assistant, bot):
        # 只有名字、其余全空：只多一行【当前 Bot】标记。
        assert assistant.system_prompt.startswith(original)
    assert assistant.system_prompt == original


# ---------------------------------------------------------------------- #
# HTTP 层：真实网关路径上，两性格相反 Bot 的 system 段可区分；无 Bot 不变
# ---------------------------------------------------------------------- #


@pytest.fixture
def http_env(monkeypatch, tmp_path, store, memory_db):
    # W1: 权威注册表/权限闸按 env 解析库路径，与注入的 store 对齐。
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv(
        "JARVIS_PERMISSION_CENTER_DB", str(tmp_path / "perm.db"))
    chat_module._sessions.clear()
    chat_module._dedup_entries.clear()
    conv = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: conv)
    monkeypatch.setattr(
        "src.workbench.store.get_workbench_store", lambda: store
    )
    provider = _CapturingProvider()
    assistant = _make_assistant(conv, provider)
    monkeypatch.setattr(
        chat_module, "get_assistant", lambda *a, **k: assistant
    )
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, assistant, provider, store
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


def test_http_two_bots_have_distinguishable_prompts(
    http_env, auth_headers
):
    """两性格相反 Bot：system 段各含各自的角色 + 记忆，互不串。"""
    client, assistant, provider, store = http_env
    warm = _bot(
        store,
        name="暖阳",
        personality="热情开朗",
        system_prompt="你说话热情似火。",
        tools=["system_status"],
    )
    record_entry_for_owner(
        ALICE, "用户喜欢红茶", source=BOT_SOURCE, tags=[bot_tag(warm["id"])]
    )
    cold = _bot(
        store,
        name="寒月",
        personality="冷静克制",
        system_prompt="你说话冷若冰霜。",
        tools=[],
    )
    record_entry_for_owner(
        ALICE, "用户喜欢冰水", source=BOT_SOURCE, tags=[bot_tag(cold["id"])]
    )
    _stream_once(
        client, auth_headers, "你好暖阳", f"workbench-{warm['id']}"
    )
    warm_system = provider.seen_system
    assert "暖阳" in warm_system
    assert "热情开朗" in warm_system
    assert "你说话热情似火。" in warm_system
    assert "用户喜欢红茶" in warm_system
    assert "寒月" not in warm_system
    assert "用户喜欢冰水" not in warm_system
    # 工具权限随 Bot 走：暖阳有 system_status，寒月一个没有。
    assert assistant.allowed_tools == {"system_status"}
    _stream_once(
        client, auth_headers, "你好寒月", f"workbench-{cold['id']}"
    )
    cold_system = provider.seen_system
    assert "寒月" in cold_system
    assert "冷静克制" in cold_system
    assert "你说话冷若冰霜。" in cold_system
    assert "用户喜欢冰水" in cold_system
    assert "暖阳" not in cold_system
    assert assistant.allowed_tools == set()
    # 无 Bot 会话：回落默认 prompt（无 Bot 标记、无记忆段）。
    _stream_once(client, auth_headers, "你好默认", "s-plain")
    plain_system = provider.seen_system
    assert "【当前 Bot" not in plain_system
    assert "【Bot 记忆】" not in plain_system
    assert assistant.allowed_tools is None
    # 轮后恢复：assistant 的常驻 system_prompt 不含任何一轮的注入。
    assert "暖阳" not in assistant.system_prompt
    assert "寒月" not in assistant.system_prompt


def test_http_tool_permission_a_can_b_cannot(http_env, auth_headers):
    """同一工具调用：A Bot 能调，B Bot 明确拒绝。"""
    client, assistant, provider, store = http_env
    bot_a = _bot(store, name="A", tools=["system_status"])
    bot_b = _bot(store, name="B", tools=[])
    _stream_once(client, auth_headers, "查系统状态 A", f"workbench-{bot_a['id']}")
    assert assistant._execute_tool("system_status", {}).get("status") != "forbidden"
    _stream_once(client, auth_headers, "查系统状态 B", f"workbench-{bot_b['id']}")
    denied = assistant._execute_tool("system_status", {})
    assert denied["status"] == "forbidden", denied
    assert "未被授权" in denied["error"]
