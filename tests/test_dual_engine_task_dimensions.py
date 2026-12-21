"""Dual-engine 109A: task dimensions TS sole authority."""
from __future__ import annotations

import pytest

T0 = 1764547200.0


def _tasks():
    return [
        {"status": "completed", "assignee": {"id": "bot-a"},
         "space_id": "sp1", "created_at_epoch": T0,
         "completed_at_epoch": T0 + 24 * 3600.0},
        {"status": "completed", "assignee": {"id": "bot-a"},
         "space_id": "sp1", "created_at_epoch": T0,
         "completed_at_epoch": T0 + 48 * 3600.0},
        {"status": "failed", "assignee": {"id": "bot-b"},
         "space_id": "sp2"},
        {"status": "running", "space_id": ""},
        {"status": "cancelled", "assignee": {"id": "bot-b"},
         "space_id": "sp2"},
    ]


def test_dimensions_from_ledger_rows():
    from src.common.metrics_registry import task_dimension_aggregate

    out = task_dimension_aggregate(_tasks())
    assert out["status_distribution"] == {
        "cancelled": 1, "completed": 2, "failed": 1, "running": 1}
    assert out["cycle"]["sample"] == 2
    assert out["cycle"]["p50_hours"] == 36.0
    assert out["cycle"]["mean_hours"] == 36.0
    by_assignee = {row["assignee_id"]: row for row in out["by_assignee"]}
    assert by_assignee["bot-a"]["completed"] == 2
    assert by_assignee["bot-a"]["completion_rate_terminal"] == 1.0
    assert by_assignee["bot-b"]["completion_rate_terminal"] == 0.0
    assert by_assignee["unassigned"]["open"] == 1
    assert by_assignee["unassigned"]["completion_rate_terminal"] is None
    by_space = {row["space_id"]: row for row in out["by_space"]}
    assert by_space["no_space"]["total"] == 1
    assert [row["assignee_id"] for row in out["by_assignee"]] == [
        "bot-a", "bot-b", "unassigned"]


def test_empty_dimensions():
    from src.common.metrics_registry import task_dimension_aggregate

    out = task_dimension_aggregate([])
    assert out["status_distribution"] == {}
    assert out["cycle"] == {"sample": 0, "excluded_no_time": 0,
                            "p50_hours": None, "p90_hours": None,
                            "mean_hours": None}
    assert out["by_assignee"] == []
    assert out["by_space"] == []


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.task_dimensions as contract
    from src.common.metrics_registry import task_dimension_aggregate

    def boom():
        raise RuntimeError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        task_dimension_aggregate(_tasks())
