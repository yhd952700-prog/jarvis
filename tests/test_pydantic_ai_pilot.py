"""Pydantic AI 试点测试（flag 默认关；模型为 FunctionModel/TestModel Mock，
如实标注，不冒充真外部调用）。未装 [pydantic-ai] extra 时真执行用例 skip
并写明原因，flag/缺失路径用例仍跑。"""
import importlib.util

import pytest

from src.ai import pydantic_ai_pilot as pilot

HAS_PAI = importlib.util.find_spec("pydantic_ai") is not None
needs_pai = pytest.mark.skipif(
    not HAS_PAI, reason="pydantic-ai-slim 未安装（可选 extra [pydantic-ai]）")


def test_flag_default_off(monkeypatch):
    monkeypatch.delenv(pilot.FLAG_ENV, raising=False)
    assert pilot.pilot_enabled() is False
    with pytest.raises(pilot.PilotDisabledError):
        pilot.run_pilot("hi", space_id="s1", agent_id="a1", approve=True)


def test_requires_space_context(monkeypatch):
    monkeypatch.setenv(pilot.FLAG_ENV, "1")
    if not HAS_PAI:
        with pytest.raises(pilot.PilotUnavailableError):
            pilot.run_pilot("hi", space_id="s1", agent_id="a1", approve=True)
    else:
        with pytest.raises(ValueError):
            pilot.run_pilot("hi", space_id="", agent_id="a1", approve=True)


@needs_pai
def test_approved_tool_executes_and_structured_output(monkeypatch):
    monkeypatch.setenv(pilot.FLAG_ENV, "1")
    r = pilot.run_pilot("summarize", space_id="space-1", agent_id="agent-1",
                        approve=True)
    assert r["model_kind"] == "mock:function"  # Mock 如实标注
    assert r["deferred_seen"] is True
    assert r["output"] == {"summary": "done", "score": 5}
    assert r["output_type"] == "PilotOutput"
    assert r["tool_calls"] == [{"tool": "lookup", "key": "k1",
                                "space_id": "space-1", "agent_id": "agent-1"}]
    assert r["usage_requests"] >= 1  # 末轮 run 的 usage


@needs_pai
def test_denied_tool_never_executes(monkeypatch):
    monkeypatch.setenv(pilot.FLAG_ENV, "1")
    r = pilot.run_pilot("summarize", space_id="space-1", agent_id="agent-1",
                        approve=False)
    assert r["deferred_seen"] is True
    assert r["tool_calls"] == []  # 未批零执行
    assert r["output"]["score"] == 5  # 结构化输出仍成立


@needs_pai
def test_testmodel_structured_output(monkeypatch):
    monkeypatch.setenv(pilot.FLAG_ENV, "1")
    from pydantic_ai.models.test import TestModel

    r = pilot.run_pilot(
        "hi", space_id="s1", agent_id="a1", approve=True,
        model=TestModel(custom_output_args={"summary": "ok", "score": 7}))
    assert r["model_kind"] == "mock:test"
    assert r["output"] == {"summary": "ok", "score": 7}
