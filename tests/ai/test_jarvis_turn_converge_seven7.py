"""第七批分片A 负测：jarvis 聊天主控单管线收敛。

钉住收敛后的唯一权威口径（收敛前双管线分叉，下列断言应红）：
- chat / chat_stream 同一工具轮上限（MAX_TOOL_ROUNDS+1 次生成、末轮
  强制纯文本），非流式末轮不再把工具调用 JSON 当回复返回；
- 流式 _build_messages 失败（context 超限）与非流式同收口：error
  状态 + 失败文案帧，不原样冒泡到网关；
- 兜底授权拒绝清 _presaved_turn，不串下一轮；拒绝轮不写 user 行；
- presave 决策唯一权威在 jarvis：网关 event_stream 不再直调
  _presave_user_turn（双写面退役）；
- _generate_with_tools 第二工具 loop 退役；
- Space 后加不回退：Bot 会话轮次记忆仍落该 Bot 的 space_id。
"""

from __future__ import annotations

import inspect
from pathlib import Path

import pytest

from src.ai import jarvis as jarvis_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import BaseProvider, MockProvider


@pytest.fixture(autouse=True)
def isolate_conversation_store(tmp_path, monkeypatch):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(jarvis_module, "get_conversation_store", lambda: store)
    return store


def make_assistant(name="seven7", provider=None):
    return JarvisAssistant(
        name=name,
        provider=provider or MockProvider(name="test", model="mock-model"),
    )


class AlwaysToolProvider(BaseProvider):
    """每轮都请求工具：双传输都应在同一上限收口。"""

    def __init__(self):
        super().__init__(name="test", model="mock-model")
        self.chat_calls = 0
        self.stream_calls = 0

    def chat(self, messages, **kwargs):
        self.chat_calls += 1
        return '{"tool": "system_status", "args": {}}'

    def chat_stream(self, messages, **kwargs):
        self.stream_calls += 1
        yield '{"tool": "system_status", "args": {}}'


def test_non_stream_tool_loop_same_cap_as_stream():
    p = AlwaysToolProvider()
    a = make_assistant(name="seven7-cap-chat", provider=p)
    result = a.chat("查状态")
    # 与流式同口径：MAX_TOOL_ROUNDS 次工具执行 + 末轮强制纯文本生成。
    assert p.chat_calls == jarvis_module.MAX_TOOL_ROUNDS + 1
    assert result["status"] == "completed"


def test_stream_tool_loop_same_cap_as_non_stream():
    p = AlwaysToolProvider()
    a = make_assistant(name="seven7-cap-stream", provider=p)
    items = list(a.chat_stream("查状态"))
    assert p.stream_calls == jarvis_module.MAX_TOOL_ROUNDS + 1
    assert a.last_turn_status == "completed"
    tool_events = [i for i in items if isinstance(i, dict)]
    assert len(tool_events) == jarvis_module.MAX_TOOL_ROUNDS


def test_stream_build_messages_failure_is_contained(monkeypatch):
    """context 超限类 _build_messages 失败：流式不得原样冒泡。"""
    a = make_assistant(name="seven7-build-fail")

    def boom(message):
        raise RuntimeError("context window exceeded (test)")

    monkeypatch.setattr(a, "_build_messages", boom)
    items = list(a.chat_stream("hello"))  # 不抛
    assert a.last_turn_status == "error"
    assert items, "失败文案应作为帧产出，与非流式 reply 同源"
    assert "context window exceeded" not in "".join(
        str(i) for i in items
    ), "原始异常不得外发"


def test_denied_turn_clears_presaved_and_writes_no_user_row(
    isolate_conversation_store, monkeypatch
):
    a = make_assistant(name="seven7-denied")
    # 模拟网关已认领 presave 后流内兜底授权拒绝。
    a.adopt_presaved_turn(7)
    monkeypatch.setattr(
        a,
        "_authorize_chat",
        lambda message, phase: {
            "reply": "denied-test",
            "status": "denied",
            "reason": "test",
            "turn": a.turn,
            "correlation_id": "x",
            "agent": a.principal,
        },
    )
    items = list(a.chat_stream("hello", turn_prepared=True))
    assert items == ["denied-test"]
    assert a._presaved_turn is None, "拒绝轮预存标记必须清，不得串下一轮"
    assert isolate_conversation_store.load_recent(a.principal, limit=10) == []


def test_gateway_has_no_presave_double_write():
    gateway = (
        Path(__file__).resolve().parents[2] / "src" / "gateway" / "chat.py"
    ).read_text(encoding="utf-8")
    assert "_presave_user_turn(" not in gateway, (
        "presave 唯一权威在 jarvis 单管线，网关不得再直调预存"
    )


def test_second_tool_loop_retired():
    assert not hasattr(JarvisAssistant, "_generate_with_tools"), (
        "第二工具 loop 必须退役，双传输共用 _run_turn"
    )
    assert hasattr(JarvisAssistant, "_run_turn")


def test_bot_turn_memory_still_lands_in_bot_space(monkeypatch):
    """Space 后加负测：收敛不得把 Bot 轮次记忆打回 global 桶。"""
    a = make_assistant(name="seven7-space")
    a.bot_row = {"id": "bot-1", "space_id": "space-seven7"}
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    result = a.chat("hello")
    assert result["status"] == "completed"
    assert seen.get("space_id") == "space-seven7"


def test_chat_and_stream_share_one_pipeline_source():
    chat_src = inspect.getsource(JarvisAssistant.chat)
    stream_src = inspect.getsource(JarvisAssistant.chat_stream)
    assert "_run_turn" in chat_src
    assert "_run_turn" in stream_src
    # 双管线标志物不得在两个入口各写一份。
    for marker in ("_authorize_chat", "_commit_turn", "_local_no_model_reply"):
        assert marker not in chat_src
        assert marker not in stream_src
