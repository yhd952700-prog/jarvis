"""Orca audit guard: fleet/worktree admission judgement."""
from src.common.fleet_value import (
    fleet_admission, judged_fleet_assignments)


def test_one_task_one_worktree():
    rows = [{"task_id": "a", "worktree": "/w/a"},
            {"task_id": "b", "worktree": "/w/b"}]
    assert judged_fleet_assignments(rows) == rows
    dup_wt = [{"task_id": "a", "worktree": "/w/x"},
              {"task_id": "b", "worktree": "/w/x"}]
    assert judged_fleet_assignments(dup_wt) is None
    dup_task = [{"task_id": "a", "worktree": "/w/1"},
                {"task_id": "a", "worktree": "/w/2"}]
    assert judged_fleet_assignments(dup_task) is None


def test_garbage_assignments_rejected():
    assert judged_fleet_assignments("nope") is None
    assert judged_fleet_assignments([{"task_id": "a"}]) is None
    assert judged_fleet_assignments(
        [{"task_id": True, "worktree": "/w"}]) is None
    assert judged_fleet_assignments(
        [{"task_id": "a", "worktree": "relative"}]) is None
    assert judged_fleet_assignments(
        [{"task_id": "a", "worktree": "/w/../etc"}]) is None


def test_fleet_cap_never_overopens():
    assert fleet_admission(5, 6) == "admit"
    assert fleet_admission(6, 6) == "full"
    assert fleet_admission(7, 6) == "full"
    assert fleet_admission(0, 0) == "full"


def test_unknown_count_or_cap_refused():
    assert fleet_admission(None, 6) == "refused"
    assert fleet_admission("5", 6) == "refused"
    assert fleet_admission(True, 6) == "refused"
    assert fleet_admission(5, None) == "refused"
    assert fleet_admission(-1, 6) == "refused"
    assert fleet_admission(5, -6) == "refused"
