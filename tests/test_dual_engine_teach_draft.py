"""Dual-engine 114A: teach draft judgement TS sole authority."""
from __future__ import annotations

import pytest


def _ev(kind, ts, params=None, seq=0):
    return {"kind": kind, "params": params or {}, "ts": ts, "_seq": seq}


def test_filter_and_summarize_branches():
    from src.tasks.teach import filter_events, summarize_events

    kept, stats = filter_events([
        _ev("mouse_move", 0.0, {"x": 0, "y": 0}),
        _ev("mouse_move", 0.05, {"x": 1, "y": 1}),
        _ev("mouse_click", 0.2, {"x": 3, "y": 4}),
        _ev("wait", 0.3, {"seconds": 1.5}),
        _ev("wait", 0.4, {"seconds": 2}),
    ])
    assert [e["kind"] for e in kept] == ["mouse_move", "mouse_click", "wait"]
    assert kept[-1]["params"]["seconds"] == 3.5
    assert stats["mouse_move_dropped"] == 1
    assert stats["wait_merged"] == 1

    steps = summarize_events([
        _ev("key_text", 0.0, {"text": "secret"}, seq=1),
        _ev("key_press", 0.1, {"key": "Enter"}, seq=2),
    ])
    assert steps[0]["needs_manual_input"] is True
    assert steps[0]["approval_required"] is True
    assert "secret" not in steps[0]["title"]
    assert steps[1]["risk"] == "medium"
    assert steps[1]["approval_required"] is True


def test_draft_risks_order():
    from src.tasks.teach import draft_risks

    risks = draft_risks([
        {"risk": "medium", "title": "输入文字（3 字，内容已脱敏）",
         "approval_required": True},
        {"risk": "medium", "title": "打开网页：https://example.com",
         "approval_required": True},
    ])
    assert len(risks) == 4
    assert "键入" in risks[0]
    assert "导航" in risks[1]
    assert "审批" in risks[2]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.teach_draft as contract
    from src.tasks.teach import filter_events

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        filter_events([_ev("wait", 0.0, {"seconds": 1})])
