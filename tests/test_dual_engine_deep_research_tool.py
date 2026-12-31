"""Deep-research-tool judgement sole authority is the TS
core (dual199 A): the deep_research wrapper judges
through sidecar/src/deep-research-tool-judgement.ts via
the resident test transport injected in conftest; the
question string never crosses IPC and a core outage
fails closed.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

import src.ai.tools.deep_research_tools as tools
import src.dual_engine.deep_research_tool_judgement as contract


class FakeReport:
    def __init__(self, ok=True):
        self.ok = ok
        self.question = "q?"
        self.error = "no sources found"

    def as_dict(self):
        return {"ok": self.ok}


@pytest.fixture(autouse=True)
def fake_orchestrator(monkeypatch):
    calls = []

    def run(q, sub_questions=None, max_rounds=None,
            max_results=None, search_fn=None, read_fn=None):
        calls.append({
            "q": q,
            "sub_questions": sub_questions,
            "max_rounds": max_rounds,
            "max_results": max_results,
            "search_fn": search_fn,
            "read_fn": read_fn,
        })
        return FakeReport(ok=not q.startswith("empty"))

    monkeypatch.setattr(
        tools, "_deep_research_mod", SimpleNamespace(run=run))
    monkeypatch.setattr(
        tools, "format_report", lambda report: "# report")
    return calls


def test_question_fallback_and_empty_gate(fake_orchestrator):
    assert tools.deep_research("  hello  ")["status"] == "ok"
    assert fake_orchestrator[-1]["q"] == "hello"
    assert tools.deep_research("", q=" from kw ")["status"] == "ok"
    assert fake_orchestrator[-1]["q"] == "from kw"
    out = tools.deep_research("   ")
    assert out == {
        "success": False,
        "status": "failed",
        "error": "请提供 question 参数（要研究的问题）。",
    }
    assert tools.deep_research()["status"] == "failed"


def test_int_gates_default_on_failure(fake_orchestrator):
    tools.deep_research("x", max_rounds="5", max_results=3.9)
    assert fake_orchestrator[-1]["max_rounds"] == 5
    assert fake_orchestrator[-1]["max_results"] == 3
    tools.deep_research("x", max_rounds="bad", max_results=None)
    assert fake_orchestrator[-1]["max_rounds"] == 2
    assert fake_orchestrator[-1]["max_results"] == 6
    tools.deep_research("x", max_rounds=-1, max_results="0")
    assert fake_orchestrator[-1]["max_rounds"] == -1
    assert fake_orchestrator[-1]["max_results"] == 0


def test_outcome_status_and_error_inclusion():
    out = tools.deep_research("hello")
    assert out["success"] is True
    assert out["status"] == "ok"
    assert out["question"] == "q?"
    assert out["report"] == {"ok": True}
    assert out["report_markdown"] == "# report"
    assert "error" not in out
    out = tools.deep_research("empty topic")
    assert out["success"] is False
    assert out["status"] == "no_sources"
    assert out["error"] == "no sources found"


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        tools.deep_research("hello")
