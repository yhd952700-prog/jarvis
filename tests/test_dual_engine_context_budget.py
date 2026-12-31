"""Context budget judgement sole authority is the TS core
(dual267 A): src/ai/context_budget.py judges through
sidecar/src/context-budget-judgement.ts via the resident
test transport injected in conftest; only typed facts
cross IPC and a core outage fails closed."""
from __future__ import annotations

import pytest

import src.dual_engine.context_budget_judgement as contract
from src.ai import context_budget as cb


def test_resolve_window_sources(monkeypatch):
    monkeypatch.delenv("JARVIS_CONTEXT_WINDOW", raising=False)
    assert cb.resolve_context_window(
        configured=50000, provider="claude", model="x") == \
        (50000, "config")
    assert cb.resolve_context_window(
        provider="openai", model="gpt-4o-mini") == (128000, "known")
    assert cb.resolve_context_window(
        provider="acme", model="zzz") == (8192, "default")
    monkeypatch.setenv("JARVIS_CONTEXT_WINDOW", "65536")
    assert cb.resolve_context_window(configured=50000) == \
        (65536, "env")
    monkeypatch.setenv("JARVIS_CONTEXT_WINDOW", "12")
    assert cb.resolve_context_window(configured=50000) == \
        (50000, "config")


def test_deterministic_summary_layers():
    out = cb.deterministic_summary([
        {"role": "user", "seq": 1,
         "content": "我要做记账工具。预算只有三百元。"},
        {"role": "assistant", "content": "好的，已经记下。"},
        {"role": "user", "seq": 1,
         "content": "我要做记账工具。预算只有三百元。"},
    ])
    assert "【关键事实】" in out
    assert "预算只有三百元" in out
    assert "[#1]" in out
    assert out.count("预算只有三百元") == 1


def test_trim_history_budget_and_min_turns():
    history = []
    for i in range(10):
        history.append({"role": "user", "content": f"问题{i} " * 20})
        history.append({"role": "assistant",
                        "content": f"回答{i} " * 20})
    plan = cb.trim_history(
        history, window_tokens=8192, system_text="sys",
        current_message="现在的问题", keep_recent_turns=3)
    assert plan.kept_turns == 3
    assert plan.dropped_turns == 7
    assert plan.messages[0]["role"] == "system"
    assert "早期对话摘要" in plan.messages[0]["content"]
    assert plan.messages[-1] == {"role": "user",
                                 "content": "现在的问题"}
    with pytest.raises(cb.ContextBudgetExceeded):
        cb.trim_history(
            [], window_tokens=2048, system_text="系" * 5000,
            current_message="hi")


def test_probe_errors_propagate():
    class _Evil(dict):
        def get(self, *args):
            raise RuntimeError("get boom")

    with pytest.raises(RuntimeError, match="get boom"):
        cb.trim_history(
            [_Evil(role="user", content="x")],
            window_tokens=8192, system_text="s",
            current_message="c")


def test_core_unavailable_fails_closed(monkeypatch):
    def down(*args, **kw):
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", down)
    with pytest.raises(contract.SidecarUnavailableError):
        cb.resolve_context_window(provider="claude", model="x")
    with pytest.raises(contract.SidecarUnavailableError):
        cb.deterministic_summary([{"content": "预算三百元。"}])
    with pytest.raises(contract.SidecarUnavailableError):
        cb.trim_history([], window_tokens=8192, system_text="s",
                        current_message="c")
