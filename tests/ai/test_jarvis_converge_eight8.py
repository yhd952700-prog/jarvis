"""第八批分片B 负测：jarvis.py 保留组重复判定收敛。

钉住收敛后的唯一权威口径（收敛前下列源码计数/单点断言应红）：
- 会话 Space 提取单权威 _session_space_id：bot_row space_id 只在一处
  读取；无 bot_row→None、dict 无 space→"" 语义不变；Bot 轮次记忆
  仍落该 Bot 的 space_id（Space 负测不回退），无 Bot 落 "" 桶不变；
- 工具 payload 解析与 needs_clarification 判定单权威：_tool_feedback_text
  复用 _clarification_question，判定词只出现一处；
- env 整数解析单权威 _env_int：两处上限函数同走它，fallback/clamp
  语义不变；
- 权限中心 deny 构造单点；_run_turn interrupted 赋值与失败日志样板
  单点；迁 Space 判定与 vault 锁检查单点。
"""

from __future__ import annotations

import inspect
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


def make_assistant(name="eight8"):
    return JarvisAssistant(
        name=name,
        provider=MockProvider(name="test", model="mock-model"),
    )


def test_session_space_single_authority_source():
    assert JARVIS_SRC.count('get("space_id")') == 1, (
        "bot_row space_id 只许 _session_space_id 一处读取"
    )
    assert hasattr(JarvisAssistant, "_session_space_id")


def test_session_space_semantics_preserved():
    a = make_assistant(name="eight8-space-semantics")
    assert a._session_space_id() is None  # 无 bot_row
    a.bot_row = {"id": "bot-1"}
    assert a._session_space_id() == ""  # dict 无 space
    a.bot_row = {"id": "bot-1", "space_id": "space-eight8"}
    assert a._session_space_id() == "space-eight8"
    a.bot_row = "not-a-dict"
    assert a._session_space_id() is None


def test_bot_turn_memory_space_not_regressed(monkeypatch):
    a = make_assistant(name="eight8-space-memory")
    a.bot_row = {"id": "bot-1", "space_id": "space-eight8"}
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == "space-eight8"


def test_no_bot_turn_memory_bucket_unchanged(monkeypatch):
    a = make_assistant(name="eight8-no-bot-memory")
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == ""


def test_clarification_judgment_single_authority():
    assert JARVIS_SRC.count('"needs_clarification"') == 1
    feedback_src = inspect.getsource(jarvis_module._tool_feedback_text)
    assert "_clarification_question" in feedback_src
    # 行为不变：结构化与 JSON 字符串两形同判，成功 message 不误判。
    q = jarvis_module._clarification_question
    assert q({"status": "needs_clarification", "question": "哪天？"}) == "哪天？"
    assert q('{"question": "几点？"}') == "几点？"
    assert q({"status": "ok", "message": "已设置"}) == ""
    text = jarvis_module._tool_feedback_text(
        "t", {"status": "needs_clarification", "question": "哪天？"})
    assert "哪天？" in text and "需要确认" in text
    err = jarvis_module._tool_feedback_text(
        "t", {"status": "error", "error": "boom"})
    assert "执行失败" in err and "boom" in err
    assert "空列表" in jarvis_module._tool_feedback_text("t", "[]")


def test_env_int_single_authority(monkeypatch):
    assert hasattr(jarvis_module, "_env_int")
    monkeypatch.setenv("JARVIS_TOOL_CACHE_MAX", "not-a-number")
    assert jarvis_module._tool_cache_max() == 64
    monkeypatch.setenv("JARVIS_TOOL_CACHE_MAX", "0")
    assert jarvis_module._tool_cache_max() == 1
    monkeypatch.setenv("JARVIS_TOOL_OUTPUT_LIMIT", "10")
    assert jarvis_module._tool_output_limit() == 1000
    monkeypatch.setenv("JARVIS_TOOL_OUTPUT_LIMIT", "99999999")
    assert jarvis_module._tool_output_limit() == 1_000_000
    monkeypatch.delenv("JARVIS_TOOL_OUTPUT_LIMIT")
    assert jarvis_module._tool_output_limit() == 32000


def test_permission_denied_single_construction():
    assert JARVIS_SRC.count("权限中心拦截工具") == 1
    denied = JarvisAssistant._permission_denied(
        "demo", {"decision": "deny", "reason": "nope"})
    assert denied["status"] == "forbidden"
    assert denied["success"] is False
    assert "demo" in denied["error"] and "nope" in denied["error"]
    assert denied["permission_gate"]["decision"] == "deny"


def test_run_turn_interrupted_and_failure_log_single_point():
    run_src = inspect.getsource(JarvisAssistant._run_turn)
    assert run_src.count('status = "interrupted"') == 1
    assert run_src.count("_log_llm_call_failure(") == 1
    # provider 调用参数单点构造：双传输五处手写收敛为一份 kwargs。
    assert run_src.count("static_system_prefix") == 1
    # 第十批：bot_row 防御读取经 _self_field 单权威，仍只一处。
    assert JARVIS_SRC.count('_self_field("bot_row")') == 1


def test_execute_tool_space_move_and_lock_single_point():
    exec_src = inspect.getsource(JarvisAssistant._execute_tool)
    assert exec_src.count("current_agent_space(") == 1
    assert exec_src.count("vault_is_locked()") == 1
    # 员工归属单次判定：一次工具执行内不反复重算（防中途换行分叉）。
    assert exec_src.count("_avatar_agent_id()") == 1
