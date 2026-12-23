"""Builtin-wrapper judgement sole authority is the TS
core (dual200 A): the calculate / knowledge_search /
knowledge_ingest / web_search wrappers in
src/ai/tools/plugin_tools.py judge through
sidecar/src/builtin-wrapper-judgement.ts via the
resident test transport injected in conftest; the
expression/query/text/title strings never cross IPC
and a core outage fails closed.
"""
from __future__ import annotations

import pytest

import src.ai.tools.builtin as builtin
import src.ai.tools.plugin_tools as tools
import src.dual_engine.builtin_wrapper_judgement as contract


class FakeResult:
    def __init__(self, ok=True, output=None, error="boom"):
        self.ok = ok
        self.output = {"value": 3} if output is None else output
        self.error = error


@pytest.fixture(autouse=True)
def fake_builtin_tools(monkeypatch):
    calls = []

    def make(name):
        class FakeTool:
            def execute(self, **kwargs):
                calls.append((name, kwargs))
                body = str(kwargs.get(
                    "expression", kwargs.get(
                        "query", kwargs.get("text", ""))))
                return FakeResult(ok=not body.startswith("fail"))

        return FakeTool

    for name in ("CalculatorTool", "KnowledgeSearchTool",
                 "KnowledgeIngestTool", "WebResearchTool"):
        monkeypatch.setattr(builtin, name, make(name))
    return calls


def test_fallback_and_empty_gates(fake_builtin_tools):
    assert tools.calculate("1+2") == '{"value": 3}'
    assert fake_builtin_tools[-1] == (
        "CalculatorTool", {"expression": "1+2"})
    assert tools.calculate("", expr="4+5") == '{"value": 3}'
    assert fake_builtin_tools[-1][1] == {"expression": "4+5"}
    assert tools.calculate("   ") == (
        "请提供 expression 参数（数学表达式，如 '2 + 3 * 4'）。")
    assert tools.knowledge_search("", q="hello") == '{"value": 3}'
    assert tools.knowledge_search(" ") == "请提供 query 参数（要搜的问题）。"
    assert tools.knowledge_ingest("", content="body") == '{"value": 3}'
    assert tools.knowledge_ingest() == "请提供 text 参数（要存进知识库的文字）。"
    assert tools.web_search("", q="news") == '{"value": 3}'
    assert tools.web_search() == "请提供 query 参数（要查的问题）。"


def test_int_and_title_gates(fake_builtin_tools):
    tools.knowledge_search("x", top_k="5")
    assert fake_builtin_tools[-1][1] == {"query": "x", "top_k": 5}
    tools.web_search("x", max_results=3.9)
    assert fake_builtin_tools[-1][1] == {"query": "x", "max_results": 3}
    with pytest.raises(ValueError, match="invalid literal"):
        tools.knowledge_search("x", top_k="bad")
    with pytest.raises(TypeError):
        tools.web_search("x", max_results=None)
    # Empty gate fires before the int probe.
    assert tools.knowledge_search("", top_k="bad") == (
        "请提供 query 参数（要搜的问题）。")
    tools.knowledge_ingest("body", title="  Title  ")
    assert fake_builtin_tools[-1][1] == {"text": "body", "title": "Title"}
    tools.knowledge_ingest("body", title="   ")
    assert fake_builtin_tools[-1][1] == {"text": "body", "title": None}


def test_outcome_error_prefixes():
    assert tools.calculate("fail") == "计算失败：boom"
    assert tools.knowledge_search("fail") == "知识库检索不可用：boom"
    assert tools.knowledge_ingest("fail") == "知识库存入不可用：boom"
    assert tools.web_search("fail") == "联网检索不可用：boom"


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        tools.calculate("1+2")
