"""Dual-engine 196A: research-tool judgement TS sole authority.

The verdicts behind WebResearchTool,
KnowledgeSearchTool and KnowledgeIngestTool in
src/ai/tools/builtin.py (web enabled gate, report
ok gate with error fallback form, knowledge
available gate with reason fallback form for both
knowledge tools) live only in
sidecar/src/research-tool-judgement.ts; the tools
are thin adapters extracting typed facts. Query,
text, title and result content never cross IPC.
Core unavailable fails closed.
"""
from __future__ import annotations

import sys
import types

import pytest


def _builtin():
    """Load builtin.py bypassing src.ai.tools.__init__
    (heavy optional deps); adapters under test are
    the real tool classes."""
    import importlib.util
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if "src.ai.tools.builtin" not in sys.modules:
        for name, rel in (("src", "src"), ("src.ai", "src/ai"),
                          ("src.ai.tools", "src/ai/tools")):
            if name not in sys.modules:
                pkg = types.ModuleType(name)
                pkg.__path__ = [str(root / rel)]
                sys.modules[name] = pkg
        for mod in ("src.ai.tools.base", "src.ai.tools.builtin"):
            if mod not in sys.modules:
                spec = importlib.util.spec_from_file_location(
                    mod, root / (mod.replace(".", "/") + ".py"))
                module = importlib.util.module_from_spec(spec)
                sys.modules[mod] = module
                spec.loader.exec_module(module)
    return sys.modules["src.ai.tools.builtin"]


class _Unavailable(Exception):
    pass


class _Source:
    title = "T"
    url = "https://example.invalid/x"
    site = "example"
    published_at = "2026-12-22"
    snippet = "S"


class _Report:
    def __init__(self, ok=True, error=None):
        self.ok = ok
        self.error = error
        self.query = "q"
        self.search_phrase = "q"
        self.fetched_at = "2026-12-22T00:00:00Z"
        self.providers = ["hn"]
        self.sources = [_Source()]


@pytest.fixture
def fakes(monkeypatch):
    state = types.SimpleNamespace(
        enabled=True, report=_Report(),
        search_payload={
            "available": True, "query": "q",
            "results": [{"id": 1}], "count": 7,
        },
        ingest_payload={
            "available": True, "document_id": "d1",
            "chunks": 2, "vectors": 9, "deduplicated": False,
        },
        search_calls=[], ingest_calls=[], web_calls=[],
    )
    web = types.ModuleType("src.ai.web_research")
    web.enabled = lambda: state.enabled

    def search(query, limit=6):
        state.web_calls.append((query, limit))
        return state.report

    web.search = search
    knowledge = types.ModuleType("src.knowledge.tool")
    knowledge.KnowledgeSearchUnavailable = _Unavailable

    def knowledge_search(query, top_k=4, threshold=None):
        state.search_calls.append((query, top_k, threshold))
        return state.search_payload

    def knowledge_ingest_text(text, title=None):
        state.ingest_calls.append((text, title))
        return state.ingest_payload

    knowledge.knowledge_search = knowledge_search
    knowledge.knowledge_ingest_text = knowledge_ingest_text
    if "src.knowledge" not in sys.modules:
        pkg = types.ModuleType("src.knowledge")
        pkg.__path__ = []
        monkeypatch.setitem(sys.modules, "src.knowledge", pkg)
    monkeypatch.setitem(sys.modules, "src.ai.web_research", web)
    monkeypatch.setitem(sys.modules, "src.knowledge.tool", knowledge)
    # ``from src.ai import web_research`` in builtin.py resolves the
    # parent package attribute before sys.modules, so when an earlier
    # test already imported the real module the fake above is bypassed
    # and the real enabled() probe leaks in (conftest pins
    # JARVIS_WEB_RESEARCH=0, so the gate reads disabled). Patch the
    # parent attributes too so the fake controls both lookup paths;
    # monkeypatch restores them on teardown.
    ai_pkg = sys.modules.get("src.ai")
    if ai_pkg is not None:
        monkeypatch.setattr(ai_pkg, "web_research", web, raising=False)
    monkeypatch.setattr(
        sys.modules["src.knowledge"], "tool", knowledge, raising=False)
    return state


def test_contract_envelope_and_space_guard():
    from src.dual_engine import research_tool_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "research_tool_judgement", contract.GLOBAL_SPACE,
        {"phase": "web_enabled"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.ResearchToolContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_web_gates_through_ts_core(fakes):
    tool = _builtin().WebResearchTool()
    result = tool._execute("q", max_results=3)
    assert result["total_results"] == 1
    assert result["results"][0]["title"] == "T"
    assert fakes.web_calls == [("q", 3)]
    fakes.enabled = False
    with pytest.raises(ValueError, match="联网检索未开启"):
        tool._execute("q")
    assert fakes.web_calls == [("q", 3)]  # search not reached
    fakes.enabled = True
    fakes.report = _Report(ok=False, error="provider down")
    with pytest.raises(
            ValueError,
            match="联网检索失败，未返回任何来源：provider down"):
        tool._execute("q")
    fakes.report = _Report(ok=False, error="")
    with pytest.raises(
            ValueError,
            match="联网检索失败，未返回任何来源：各检索源均无结果"):
        tool._execute("q")
    fakes.report = _Report(ok=0, error=None)
    with pytest.raises(ValueError, match="各检索源均无结果"):
        tool._execute("q")


def test_knowledge_gates_through_ts_core(fakes):
    search_tool = _builtin().KnowledgeSearchTool()
    assert search_tool._execute("q", top_k=2) == {
        "query": "q", "total_results": 1,
        "results": [{"id": 1}], "knowledge_vectors": 7,
    }
    assert fakes.search_calls == [("q", 2, None)]
    fakes.search_payload = {
        "available": False, "reason": "no embedder"}
    with pytest.raises(_Unavailable, match="no embedder"):
        search_tool._execute("q")
    fakes.search_payload = {"available": 0, "reason": ""}
    with pytest.raises(_Unavailable, match="知识库不可用"):
        search_tool._execute("q")

    ingest_tool = _builtin().KnowledgeIngestTool()
    assert ingest_tool._execute("body", title="t") == {
        "document_id": "d1", "chunks": 2,
        "knowledge_vectors": 9, "deduplicated": False,
    }
    assert fakes.ingest_calls == [("body", "t")]
    fakes.ingest_payload = {
        "available": False, "reason": "index locked"}
    with pytest.raises(_Unavailable, match="index locked"):
        ingest_tool._execute("body")
    fakes.ingest_payload = {"available": None, "reason": None}
    with pytest.raises(_Unavailable, match="知识库不可用"):
        ingest_tool._execute("body")


def test_core_unavailable_fails_closed(fakes, monkeypatch):
    from src.dual_engine import research_tool_judgement as contract

    def boom(*args, **kwargs):
        raise contract.ResearchToolContractError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.ResearchToolContractError):
        _builtin().WebResearchTool()._execute("q")
    assert fakes.web_calls == []  # fail closed before search
    with pytest.raises(contract.ResearchToolContractError):
        _builtin().KnowledgeSearchTool()._execute("q")
    with pytest.raises(contract.ResearchToolContractError):
        _builtin().KnowledgeIngestTool()._execute("body")
