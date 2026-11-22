"""S3-2 机主纠错回路测试。

覆盖定版口径（规格第六节，八-ter 第 2 项）：
- 纠正沉淀为常驻规矩：{适用 Bot/全局、规矩内容、来源纠正原文摘要、
  生效时间、状态}，落盘持久化（重启读回仍在）；
- 生效机制：规矩真进 Bot 执行上下文（Agent.execute 组装的 prompt）——
  加规矩后含规矩、撤销后不再含、单 Bot 规矩不影响其他 Bot、全局规矩
  对所有 Bot 生效；主助手 system 段含全局规矩；
- 可查可撤销：按 Bot 查全部生效规矩、逐条撤销留痕不删史；
- 聊天通路：list_correction_rules / manage_correction_rules 工具可达；
- 不做纠正自动识别：本文件只测显式沉淀路径。
"""

from __future__ import annotations

import json

import pytest

from src.ai import correction_rules as cr
from src.ai.correction_rules import (
    CorrectionRuleError,
    CorrectionRuleStore,
    add_correction_rule,
    correction_rules_block,
    list_correction_rules,
    revoke_correction_rule,
)


@pytest.fixture(autouse=True)
def _isolated_store(tmp_path, monkeypatch):
    """规矩库指向临时文件；审计/工作区根一并隔离，绝不碰真实数据。"""
    monkeypatch.setenv("LIUHAO_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("LIUHAO_CORRECTION_RULES_DB", str(tmp_path / "rules.json"))
    cr.reset_default_store()
    yield tmp_path
    cr.reset_default_store()


def _store(tmp_path) -> CorrectionRuleStore:
    return CorrectionRuleStore(path=str(tmp_path / "rules.json"))


# ─── 规矩库：沉淀 / 持久化 / 字段形状 ────────────────────────────


def test_add_rule_shape_and_persistence(tmp_path):
    store = _store(tmp_path)
    rule = store.add_rule(
        "brief-bot", "简报必须先给结论再给明细", source="你这简报写反了，先说结论", by="owner"
    )
    assert rule["bot"] == "brief-bot"
    assert rule["scope"] == "bot"
    assert rule["content"] == "简报必须先给结论再给明细"
    assert rule["source"] == "你这简报写反了，先说结论"
    assert rule["status"] == "active"
    assert rule["created_at"] is not None
    assert rule["history"][0]["event"] == "created"
    # 落盘：新开一个 store 实例读同一文件，规矩仍在（重启不丢）。
    reopened = _store(tmp_path)
    rules = reopened.list_rules("brief-bot")
    assert [r["id"] for r in rules] == [rule["id"]]


def test_global_scope_aliases(tmp_path):
    store = _store(tmp_path)
    for alias in ("", "*", "global", "全局"):
        rule = store.add_rule(alias, f"全局规矩-{alias or '空'}")
        assert rule["bot"] == cr.GLOBAL_SCOPE
        assert rule["scope"] == "global"


def test_add_rule_rejects_empty_content(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(CorrectionRuleError):
        store.add_rule("bot-a", "   ")


def test_service_layer_roundtrip(_isolated_store):
    rule = add_correction_rule("bot-a", "回复只用中文", source="别夹英文")
    assert list_correction_rules("bot-a")[0]["id"] == rule["id"]
    assert list_correction_rules("bot-b") == []


# ─── 可查可撤销：留痕不删史 ─────────────────────────────────────


def test_revoke_keeps_history_and_stops_effect(tmp_path):
    store = _store(tmp_path)
    rule = store.add_rule("bot-a", "出门前先报天气")
    revoked = store.revoke_rule(rule["id"], by="owner", reason="机主改主意")
    assert revoked["status"] == "revoked"
    assert revoked["revoked_by"] == "owner"
    assert revoked["revoke_reason"] == "机主改主意"
    assert revoked["revoked_at"] is not None
    events = [h["event"] for h in revoked["history"]]
    assert events == ["created", "revoked"]
    # 默认列表不再出现；带 include_revoked 仍可查（不删史）。
    assert store.list_rules("bot-a") == []
    kept = store.list_rules("bot-a", include_revoked=True)
    assert [r["id"] for r in kept] == [rule["id"]]
    # 幂等：再撤销一次不报错、不重复留痕。
    again = store.revoke_rule(rule["id"], by="owner")
    assert [h["event"] for h in again["history"]] == ["created", "revoked"]


def test_revoke_unknown_rule_raises(tmp_path):
    store = _store(tmp_path)
    with pytest.raises(CorrectionRuleError):
        store.revoke_rule("rule-nope")


def test_list_effective_includes_global_and_own_only(tmp_path):
    store = _store(tmp_path)
    store.add_rule("bot-a", "A 的规矩")
    store.add_rule("bot-b", "B 的规矩")
    store.add_rule("", "全局规矩")
    effective = store.list_rules(effective_for="bot-a")
    contents = [r["content"] for r in effective]
    assert contents == ["全局规矩", "A 的规矩"]  # 全局在前、专属在后
    own = store.list_rules("bot-a")
    assert [r["content"] for r in own] == ["A 的规矩"]


# ─── 生效机制：规矩进执行上下文 ─────────────────────────────────


class _CapturingProvider:
    """受控 provider：记录每次真正发给模型的 prompt。"""

    def __init__(self) -> None:
        self.prompts: list = []

    def generate_with_retry(self, prompt: str, **kwargs) -> str:
        self.prompts.append(prompt)
        return "ok"


def _agent(bot_key: str):
    from src.ai.employee import Agent

    provider = _CapturingProvider()
    agent = Agent(
        id=f"{bot_key}-a0",
        agent_type="general",
        name=f"{bot_key}-general-0",
        provider=provider,
        system_prompt="你是一个干活的 Bot。",
        metadata={"bot_key": bot_key},
    )
    return agent, provider


def test_agent_context_contains_own_and_global_rules():
    add_correction_rule("bot-a", "写报告先给结论")
    add_correction_rule("", "所有回复只用中文")
    agent, provider = _agent("bot-a")
    result = agent.execute("写一份周报")
    assert result["status"] == "completed"
    prompt = provider.prompts[-1]
    assert cr.BLOCK_HEADER in prompt
    assert "写报告先给结论" in prompt
    assert "所有回复只用中文" in prompt


def test_agent_context_isolated_between_bots():
    add_correction_rule("bot-a", "只有 A 要守的规矩")
    agent_b, provider_b = _agent("bot-b")
    agent_b.execute("干活")
    prompt = provider_b.prompts[-1]
    assert "只有 A 要守的规矩" not in prompt
    assert cr.BLOCK_HEADER not in prompt  # 无生效规矩时不塞空段


def test_agent_context_drops_rule_after_revoke():
    rule = add_correction_rule("bot-a", "临时规矩 XYZ")
    agent, provider = _agent("bot-a")
    agent.execute("干活")
    assert "临时规矩 XYZ" in provider.prompts[-1]
    revoke_correction_rule(rule["id"])
    agent.execute("再干活")
    assert "临时规矩 XYZ" not in provider.prompts[-1]
    assert correction_rules_block("bot-a") == ""


def test_employee_agents_carry_bot_key_and_rules(tmp_path):
    """员工本体路径：_create_agents 写入归属键，执行时按员工名注入。"""
    from src.ai.employee_store import EmployeeStore

    add_correction_rule("worker-1", "交付前先自检一遍")
    store = EmployeeStore(path=str(tmp_path / "employees.json"))
    emp = store.create_employee("worker-1", agent_count=1, enable_observability=False)
    agent = next(iter(emp.agents.values()))
    assert agent.metadata.get("bot_key") == "worker-1"
    provider = _CapturingProvider()
    agent.provider = provider
    agent.provider_resolver = None
    agent.execute("交付这个任务")
    assert "交付前先自检一遍" in provider.prompts[-1]
    # 归属键随员工落盘：重读后仍在。
    store.save(emp)
    loaded = store.load("worker-1")
    loaded_agent = next(iter(loaded.agents.values()))
    assert loaded_agent.metadata.get("bot_key") == "worker-1"


def test_assistant_system_prompt_contains_global_rules():
    from src.ai.liuhao import LiuHaoAssistant
    from src.ai.providers import MockProvider

    add_correction_rule("", "称呼机主一律用 Boss")
    assistant = LiuHaoAssistant(
        name="test-corr",
        provider=MockProvider(name="test", model="mock-model"),
    )
    messages = assistant._build_messages("你好")
    system_text = messages[0]["content"]
    assert "称呼机主一律用 Boss" in system_text
    # 专属规矩不进主助手上下文。
    add_correction_rule("other-bot", "别的 Bot 的规矩 QQQ")
    messages = assistant._build_messages("你好")
    assert "别的 Bot 的规矩 QQQ" not in messages[0]["content"]


# ─── 聊天通路：工具可达 ─────────────────────────────────────────


def _chat_tools():
    from src.ai.tools.kernel_tools import make_tools

    built = {t.name: t for t in make_tools("user-owner", include_disabled=True)}
    return built


def test_chat_tools_add_list_revoke():
    tools = _chat_tools()
    manage = tools["manage_correction_rules"]
    listing = tools["list_correction_rules"]

    out = manage.fn(
        action="add", bot="chat-bot", content="聊天沉淀的规矩", source="你又忘了"
    )
    payload = json.loads(out)
    assert payload["status"] == "ok"
    rule_id = payload["rule"]["id"]

    listed = json.loads(listing.fn(bot="chat-bot"))
    assert [r["id"] for r in listed["rules"]] == [rule_id]

    revoked = json.loads(manage.fn(action="revoke", rule_id=rule_id))
    assert revoked["status"] == "ok"
    assert revoked["rule"]["status"] == "revoked"
    assert "暂无纠错规矩" in listing.fn(bot="chat-bot")


def test_chat_tools_reject_bad_calls():
    tools = _chat_tools()
    manage = tools["manage_correction_rules"]
    assert "content" in manage.fn(action="add", bot="chat-bot", content="")
    assert "rule_id" in manage.fn(action="revoke")
    assert "只支持" in manage.fn(action="explode")
