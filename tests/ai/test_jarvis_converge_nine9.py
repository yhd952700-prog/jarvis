"""第九批分片B 负测：jarvis.py 保留组继续收敛重复判定/双面。

钉住收敛后的唯一权威口径（收敛前下列源码计数应红）：
- 工具失败结果单构造 _tool_failure：success=False 字面只一处，
  vault 两单 approval_order 字面只一处且每次新鲜 list；
  claim release/complete 样板各单点；
- 轮次失败文案单点：user_facing_failure 调用只一处；
- provider 字段读取单权威 _provider_field：getattr(self.provider
  只一处（model/name/owner 口径不变）；
- last_turn 四元组赋值单点 _set_last_turn、轮次结果 dict 单构造
  _turn_result（拒绝/完成同构不变）；
- Space 语义不回退：Bot 轮次记忆落该 Bot space_id、无 Bot 落
  "" 桶（与八批同口径守卫）。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from src.ai import jarvis as jarvis_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider

JARVIS_SRC = (
    Path(__file__).resolve().parents[2] / "src" / "ai" / "jarvis.py"
).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def isolate_conversation_store(tmp_path, monkeypatch):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(jarvis_module, "get_conversation_store", lambda: store)
    return store


def make_assistant(name="nine9"):
    return JarvisAssistant(
        name=name,
        provider=MockProvider(name="test", model="mock-model"),
    )


def test_tool_failure_single_construction_source():
    assert JARVIS_SRC.count('"success": False') == 1
    assert JARVIS_SRC.count('["vault", "tool"]') == 1
    assert JARVIS_SRC.count("release_claims(") == 1
    assert JARVIS_SRC.count("complete_claims(") == 1
    assert hasattr(jarvis_module, "_tool_failure")
    assert hasattr(jarvis_module, "_vault_order")


def test_tool_failure_shape_and_fresh_order():
    fail = jarvis_module._tool_failure(
        "forbidden", "no", code="x", approval_order=jarvis_module._vault_order())
    assert fail == {
        "success": False, "status": "forbidden", "error": "no",
        "code": "x", "approval_order": ["vault", "tool"],
    }
    first = jarvis_module._vault_order()
    first.append("mutated")
    assert jarvis_module._vault_order() == ["vault", "tool"]


def test_permission_denied_and_execute_tool_shapes_unchanged():
    denied = JarvisAssistant._permission_denied(
        "t", {"reason": "r", "decision": "deny"})
    assert denied["success"] is False
    assert denied["status"] == "forbidden"
    assert denied["error"] == "权限中心拦截工具 t：r"
    assert denied["permission_gate"]["decision"] == "deny"

    a = make_assistant(name="nine9-tool-shapes")
    unknown = a._execute_tool("no_such_tool_nine9", {})
    assert unknown == {
        "success": False, "status": "unknown_tool",
        "error": "未知工具: no_such_tool_nine9",
    }
    tool_name = a._tool_list[0].name
    a.allowed_tools = set()
    forbidden = a._execute_tool(tool_name, {})
    assert forbidden["success"] is False
    assert forbidden["status"] == "forbidden"
    assert tool_name in forbidden["error"]


def test_failure_text_and_provider_field_single_authority():
    assert JARVIS_SRC.count("user_facing_failure(") == 1
    assert JARVIS_SRC.count("getattr(self.provider") == 1
    a = make_assistant(name="nine9-provider-field")
    assert a._provider_field("model") == "mock-model"
    assert a._provider_field("name") == "test"
    assert a._provider_field("missing_field") is None
    assert a._provider_field("missing_field", "unknown") == "unknown"
    assert a.stats()["model"] == "mock-model"


def test_last_turn_and_result_single_authority():
    assert JARVIS_SRC.count("self.last_turn_status =") == 1
    assert JARVIS_SRC.count('"agent": self.principal') == 1
    a = make_assistant(name="nine9-last-turn")
    a._set_last_turn("denied", "msg", "why", None)
    assert (a.last_turn_status, a.last_turn_error,
            a.last_turn_reason, a.last_turn_technical_detail) == (
                "denied", "msg", "why", None)
    result = a._turn_result("hi", "completed")
    assert result == {
        "reply": "hi", "status": "completed", "turn": a.turn,
        "correlation_id": a.last_turn_correlation_id, "agent": a.principal,
    }
    denied = a._turn_result("no", "denied", reason="why")
    assert denied["reason"] == "why" and denied["status"] == "denied"


def test_bot_turn_memory_space_not_regressed(monkeypatch):
    a = make_assistant(name="nine9-space-memory")
    a.bot_row = {"id": "bot-1", "space_id": "space-nine9"}
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == "space-nine9"


def test_no_bot_turn_memory_bucket_unchanged(monkeypatch):
    a = make_assistant(name="nine9-no-bot-memory")
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == ""
