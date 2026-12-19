"""第十批分片A 负测：jarvis.py 保留组继续收敛重复判定/样板。

钉住收敛后的唯一权威口径（收敛前下列源码计数应红）：
- falsy 文本强制转换单权威 _text（str(x or "") 只剩定义一处）；
- self 防御读取单权威 _self_field（getattr(self, 只剩一处，
  缺失回默认、已存 falsy 原样不被默认吞）；
- payload status 单判定 _payload_status、空工具结果提示单构造；
- 审批 request_id 单提取 _approval_request_id、tool_claim
  request_id 单读、vault extras 单构造 _vault_extras
  （_vault_order 调用只剩一处且每次新鲜 list）；
- check_tool 样板单点（agent/tool/gate_args 只写一遍）；
- 审计 log_event 样板单点 _audit（principal/scope/correlation
  不分叉）、会话 append 样板单点 _append_conv
  （owner_principal 只剩 append_turn 与单点两处）；
- Space 语义不回退：_session_space_id 三态（None/""/原样）、
  Bot 轮次记忆落该 Bot space_id、无 Bot 落 "" 桶。
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from src.ai import jarvis as jarvis_module
from src.ai.conversation_store import ConversationStore
from src.ai.jarvis import JarvisAssistant
from src.ai.providers import MockProvider
from src.kernels.audit import AuditEventType, AuditScope

JARVIS_SRC = (
    Path(__file__).resolve().parents[2] / "src" / "ai" / "jarvis.py"
).read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def isolate_conversation_store(tmp_path, monkeypatch):
    store = ConversationStore(db_path=str(tmp_path / "conv.db"))
    monkeypatch.setattr(jarvis_module, "get_conversation_store", lambda: store)
    return store


def make_assistant(name="ten10"):
    return JarvisAssistant(
        name=name,
        provider=MockProvider(name="test", model="mock-model"),
    )


def count(pattern):
    return len(re.findall(pattern, JARVIS_SRC))


def test_text_and_self_field_single_authority_source():
    assert count(r'str\([^\n]*? or ""\)') == 1
    assert count(r"getattr\(self,") == 1
    assert hasattr(jarvis_module, "_text")


def test_text_semantics_unchanged():
    text = jarvis_module._text
    assert text(None) == text(0) == text(False) == text("") == ""
    assert text(" x ") == " x "
    assert text(123) == "123"


def test_self_field_defaults_and_falsy_preserved():
    a = make_assistant(name="ten10-self-field")
    assert a._self_field("no_such_field_ten10") is None
    assert a._self_field("no_such_field_ten10", 0) == 0
    a.turn = 0
    assert a._self_field("turn", 99) == 0
    a.allowed_tools = set()
    assert a._self_field("allowed_tools", None) == set()
    assert a._self_field("principal", "") == a.principal


def test_payload_status_and_empty_hint_single_authority():
    assert count(r'payload\.get\("status"\)') == 1
    assert JARVIS_SRC.count("返回空结果") == 1
    status = jarvis_module._payload_status
    assert status({}) == ""
    assert status({"status": None}) == ""
    assert status({"status": "error"}) == "error"
    # 澄清/失败判定口径不变
    assert jarvis_module._clarification_question(
        {"status": "needs_clarification", "question": "哪天？"}) == "哪天？"
    assert "执行失败" in jarvis_module._tool_feedback_text(
        "t", {"status": "failed", "error": "坏了"})
    assert "已设置提醒" in jarvis_module._tool_feedback_text(
        "t", {"status": "ok", "message": "已设置提醒"})


def test_empty_hint_exact_wording_unchanged():
    hint = jarvis_module._empty_tool_output_hint
    assert hint("t", None) == (
        "[工具 t 返回空结果] 工具没有返回值（null）。"
        "请检查参数是否命中数据，或用一句话告诉用户没有找到内容，不要编造。")
    assert hint("t", "  ") == (
        "[工具 t 返回空结果] 输出为空字符串（0 字符）。"
        "这通常表示目标存在但没有内容或查询无匹配；请如实告知用户，不要编造。")
    assert hint("t", []) == (
        "[工具 t 返回空结果] 输出为空列表（0 条）。"
        "请如实告知用户没有匹配项，不要编造。")
    assert hint("t", {}) == (
        "[工具 t 返回空结果] 输出为空对象。"
        "请如实告知用户没有内容，不要编造。")
    assert hint("t", {"a": 1}) is None
    assert hint("t", 0) is None


def test_approval_request_id_and_vault_extras_single_authority():
    assert count(r'approv' + r'al_request"\) or \{\}') == 1
    assert JARVIS_SRC.count("tool_claim.get(") == 2
    assert JARVIS_SRC.count("_vault_order()") == 2  # 定义 + _vault_extras
    extract = jarvis_module._approval_request_id
    assert extract({}) is None
    assert extract({"approval_request": None}) is None
    assert extract({"approval_request": {}}) is None
    assert extract({"approval_request": {"request_id": "r-1"}}) == "r-1"
    extras = jarvis_module._vault_extras(tool_approval_request_id="r-1")
    assert extras == {
        "approval_order": ["vault", "tool"],
        "tool_approval_request_id": "r-1",
    }
    assert list(extras) == ["approval_order", "tool_approval_request_id"]
    extras["approval_order"].append("mutated")
    assert jarvis_module._vault_extras()["approval_order"] == ["vault", "tool"]


def test_check_tool_boilerplate_single_point_source():
    assert count(r"\bcheck_tool\(") == 1
    assert JARVIS_SRC.count("args=gate_args") == 1


def test_audit_and_conv_append_single_point(monkeypatch):
    assert count(r"\blog_event\(") == 1
    assert JARVIS_SRC.count("scope=AuditScope.L1") == 1
    assert JARVIS_SRC.count("self._conv_store.append(") == 1
    assert JARVIS_SRC.count("owner_principal=self.audit_principal") == 2

    a = make_assistant(name="ten10-audit-append")
    seen = {}
    monkeypatch.setattr(
        jarvis_module, "log_event",
        lambda *args, **kwargs: seen.update(args=args, kwargs=kwargs))
    a._audit(AuditEventType.ACCESS_DENIED, "deny",
             {"turn": 1}, "corr-1")
    assert seen["args"] == (AuditEventType.ACCESS_DENIED,)
    assert seen["kwargs"] == {
        "principal_id": a.audit_principal,
        "scope": AuditScope.L1,
        "outcome": "deny",
        "details": {"turn": 1},
        "correlation_id": "corr-1",
    }

    appended = {}
    monkeypatch.setattr(
        a._conv_store, "append",
        lambda *args, **kwargs: appended.update(args=args, kwargs=kwargs))
    a._append_conv(3, "assistant", "hi", status="completed")
    assert appended["args"] == (a.principal, 3, "assistant", "hi")
    assert appended["kwargs"] == {
        "owner_principal": a.audit_principal, "status": "completed"}


def test_execute_tool_shapes_unchanged():
    a = make_assistant(name="ten10-tool-shapes")
    assert a._execute_tool("no_such_tool_ten10", {}) == {
        "success": False, "status": "unknown_tool",
        "error": "未知工具: no_such_tool_ten10",
    }
    tool_name = a._tool_list[0].name
    a.allowed_tools = set()
    forbidden = a._execute_tool(tool_name, {})
    assert forbidden["success"] is False
    assert forbidden["status"] == "forbidden"
    assert tool_name in forbidden["error"]


def test_space_extraction_three_states_not_regressed():
    a = make_assistant(name="ten10-space-states")
    assert a._session_space_id() is None
    a.bot_row = {"id": "bot-1"}
    assert a._session_space_id() == ""
    a.bot_row = {"id": " bot-1 ", "space_id": "space-ten10"}
    assert a._session_space_id() == "space-ten10"
    assert a._avatar_agent_id() == "bot-1"
    a.bot_row = {"id": "  ", "space_id": None}
    assert a._session_space_id() == ""
    assert a._avatar_agent_id() == a.agent_id


def test_bot_turn_memory_space_not_regressed(monkeypatch):
    a = make_assistant(name="ten10-space-memory")
    a.bot_row = {"id": "bot-1", "space_id": "space-ten10"}
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == "space-ten10"


def test_no_bot_turn_memory_bucket_unchanged(monkeypatch):
    a = make_assistant(name="ten10-no-bot-memory")
    seen = {}
    real_store = a.memory.store

    def spy(key, value, **kwargs):
        seen.update(kwargs)
        return real_store(key, value, **kwargs)

    monkeypatch.setattr(a.memory, "store", spy)
    assert a.chat("hello")["status"] == "completed"
    assert seen.get("space_id") == ""
