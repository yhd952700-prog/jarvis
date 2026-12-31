"""Dual-engine goal notify core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.goal_notify import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.goal_notify as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _entry(state, **extra):
    base = {
        "goal_id": "g1",
        "state": state,
        "natural_language": "整理本周的项目进展并生成摘要",
    }
    base.update(extra)
    return base


def test_outcomes_judge_through_ts_core(ts_core):
    from src.tasks.goal_notify import goal_notification_text

    _, body = goal_notification_text(_entry("completed"))
    assert "已完成" in body
    _, body = goal_notification_text(_entry("completed", failed_tasks="2"))
    assert "2 项没有成功" in body
    _, body = goal_notification_text(_entry(" Cancelled "))
    assert "已停止" in body
    _, body = goal_notification_text(_entry("failed", failed_tasks=3))
    assert "没有完成" in body
    assert "3 项" in body


def test_artifact_gate_and_counting_quirks(ts_core):
    from src.tasks.goal_notify import goal_notification_text

    entry = _entry("completed", natural_language="生成一份报告文件")
    _, body = goal_notification_text(entry)
    assert "没有产出任何文件" in body
    entry["artifacts"] = [{"path": "out/report.md", "exists": False}]
    _, body = goal_notification_text(entry)
    assert "没有产出任何文件" in body
    entry["artifacts"] = [{"path": "out/report.md", "exists": 0}]
    _, body = goal_notification_text(entry)
    assert "已完成" in body


def test_overflow_quirk_preserved(ts_core):
    from src.tasks.goal_notify import goal_notification_text

    with pytest.raises(OverflowError):
        goal_notification_text(
            _entry("failed", failed_tasks=float("inf")))


def test_core_unavailable_fails_closed():
    from src.dual_engine.goal_notify import GoalNotifyClient
    from src.tasks.goal_notify import goal_notification_text, notify_goal_outcome

    def dead_transport(request):
        raise RuntimeError("sidecar down")

    client = GoalNotifyClient(dead_transport)
    with pytest.raises(Exception, match="unavailable"):
        goal_notification_text(_entry("completed"), client=client)
    # The notify face swallows every failure by contract: no
    # notification is fabricated when the core is down.
    assert notify_goal_outcome(
        _entry("completed"), client=client) == []
