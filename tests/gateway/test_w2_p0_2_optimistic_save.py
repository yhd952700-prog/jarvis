"""Wave 2 P0-2：聊天记录乐观保存。

验收：
- 发消息后 Thinking… 出现时立即刷新，消息仍在（流式首 token 到达前
  user turn 已落盘）；
- 流中断时用户消息仍在，assistant 行标 ``interrupted``（含已生成的
  partial 文本），状态本身可恢复；
- 重登录/重启后消息与回复都在（同一 store 读回）；
- /v1/chat/history count 与消息数一致；conversation_turns 行数与消息数一致。
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from src.ai import jarvis as lh_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider, TurnCancelToken
from src.gateway import chat as chat_module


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


class _InterruptibleProvider(_YieldingProvider):
    """取消置位后下一 token 处抛 TurnCancelled（模拟客户端断开）。"""

    def __init__(self, tokens, token, **kwargs):
        super().__init__(tokens, **kwargs)
        self._cancel_token = token

    def chat_stream(self, messages, **kwargs):
        from src.ai.providers import TurnCancelled

        kwargs.pop("cancel_token", None)
        for tok in self._tokens:
            if self._cancel_token is not None and self._cancel_token.cancelled:
                raise TurnCancelled("client_disconnected")
            yield tok


def _make_assistant(store, provider, session_id="s-p02", principal="test-human"):
    return JarvisAssistant(
        name=f"jarvis-{principal}-{session_id}",
        profile_principal=f"user-{principal}",
        audit_principal=principal,
        provider=provider,
    )


@pytest.fixture
def env(monkeypatch, tmp_path):
    """真实 assistant + 隔离会话库 + 流式 provider。"""
    chat_module._sessions.clear()
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(lh_module, "get_conversation_store", lambda: store)
    monkeypatch.setattr(chat_module, "get_conversation_store", lambda: store)
    provider = _YieldingProvider(["Hel", "lo", "!"])
    assistant = _make_assistant(store, provider)
    yield assistant, store, provider
    chat_module._sessions.clear()


def _rows(store, principal_id):
    return store.load_turns(principal_id)


def test_stream_presaves_user_turn_before_first_token(env):
    """首 token 到达前，user turn 已落盘；assistant 行尚未写。"""
    assistant, store, _ = env
    gen = assistant.chat_stream("hello optimistic")
    first = next(gen)
    assert first == "Hel"
    rows = _rows(store, assistant.principal)
    assert len(rows) == 1, f"首 token 前应只有 user 行，实际：{rows}"
    assert rows[0]["role"] == "user"
    assert rows[0]["content"] == "hello optimistic"
    assert rows[0]["status"] == "completed"
    assert rows[0]["turn"] == 1
    # 消费完：assistant 行补上，行数与消息数一致。
    rest = list(gen)
    assert "".join([first, *rest]) == "Hello!"
    rows = _rows(store, assistant.principal)
    assert len(rows) == 2
    assert [r["role"] for r in rows] == ["user", "assistant"]
    assert rows[1]["content"] == "Hello!"
    assert rows[1]["status"] == "completed"


def test_stream_completion_history_count_matches(env):
    """完成轮次：history 条数 == conversation_turns 行数。"""
    assistant, store, _ = env
    list(assistant.chat_stream("hello count"))
    history = store.load(assistant.principal)
    assert len(history) == 2
    page = store.load_page(assistant.principal)
    assert page["total"] == 2
    assert len(page["history"]) == 2
    assert page["history"][0]["status"] == "completed"
    assert page["history"][1]["status"] == "completed"


def test_stream_interruption_marks_assistant_incomplete(env):
    """流中断：user 行在，assistant 行标 interrupted + partial 文本。"""
    assistant, store, _ = env
    token = TurnCancelToken()
    assistant.provider = _InterruptibleProvider(
        ["part1-", "part2"], token
    )
    gen = assistant.chat_stream("hello interrupt", cancel_token=token)
    first = next(gen)
    assert first == "part1-"
    token.cancel()
    rest = list(gen)
    assert rest == [], f"取消后不应再产 token，实际：{rest}"
    assert assistant.last_turn_status == "interrupted"
    rows = _rows(store, assistant.principal)
    assert len(rows) == 2, f"中断后应有 user + assistant 两行，实际：{rows}"
    assert rows[0]["role"] == "user"
    assert rows[0]["content"] == "hello interrupt"
    assert rows[1]["role"] == "assistant"
    assert rows[1]["status"] == "interrupted"
    assert rows[1]["content"] == "part1-", "partial 文本须保留，状态才可恢复"


def test_non_stream_chat_still_writes_both_rows(env):
    """非流式路径不受影响：一次写两行（无预存时走 append_turn）。"""
    assistant, store, _ = env
    result = assistant.chat("hello sync")
    assert result["status"] == "completed"
    assert result["reply"] == "Hello!"
    rows = _rows(store, assistant.principal)
    assert len(rows) == 2
    assert [r["role"] for r in rows] == ["user", "assistant"]


# ---------------------------------------------------------------------- #
# HTTP 层：真实 assistant 经 /v1/chat/stream，流中查 history。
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


def test_http_stream_user_row_visible_mid_stream(http_env, auth_headers):
    """Thinking… 时（首 token 已到）查 history：user 消息已在。"""
    client, assistant, store = http_env
    seen_token = False
    saw_user_row_mid_stream = False
    done = None
    with client.stream(
        "POST",
        "/v1/chat/stream",
        json={"message": "hello http", "session_id": "s-p02", "use_knowledge": False},
        headers=auth_headers,
    ) as resp:
        assert resp.status_code == 200, resp.text
        for line in resp.iter_lines():
            if not line:
                continue
            for event in _events_from_lines([line]):
                if event.get("type") == "token" and not seen_token:
                    seen_token = True
                    # 首 token 到达即查库：user 行必须已落盘。泵线程可能已跑完
                    # 整轮（assistant 行也已写），故只断言 user 行在位，不锁
                    # 定总行数；严格的“首 token 前恰好一行”由助手层单测覆盖。
                    rows = _rows(store, assistant.principal)
                    saw_user_row_mid_stream = any(
                        r["role"] == "user" and r["content"] == "hello http"
                        for r in rows
                    )
                if event.get("type") == "done":
                    done = event
    assert seen_token, "流里应有 token"
    assert saw_user_row_mid_stream, "首 token 到达时 user 行必须已落盘"
    assert done is not None and done.get("status") == "completed"
    # 流结束后 history 与库行数一致。
    hist = client.get(
        "/v1/chat/history", params={"session_id": "s-p02"}, headers=auth_headers
    )
    assert hist.status_code == 200, hist.text
    payload = hist.json()
    assert payload["count"] == 2, payload
    assert payload["total"] == 2
    assert [m["role"] for m in payload["history"]] == ["user", "assistant"]
    assert payload["history"][0]["content"] == "hello http"
    assert payload["history"][1]["content"] == "Hello!"
    assert payload["history"][1]["status"] == "completed"
    rows = _rows(store, assistant.principal)
    assert len(rows) == 2, "conversation_turns 行数与消息数一致"
