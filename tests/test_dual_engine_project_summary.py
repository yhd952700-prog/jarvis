"""Project summary judgement: TS sole authority (dual126 A).

The project summary judgement of src/gateway/projects.py
(goal task counts incl. completed_unattributed, artifact
filtering, output dedupe/owner choice, last-activity max,
20-output preview truncation, list sort) lives in
sidecar/src/project-summary.ts; Python only extracts typed
facts and refills names/titles/paths/owners locally.
Project names, goal titles, artifact paths and account ids
never cross IPC. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest

from src.dual_engine import project_summary as contract
from src.gateway import projects as projects_module


def _goal(**over):
    goal = {
        "goal_id": "g1",
        "state": "done",
        "natural_language": "ship it",
        "created_at": 40.0,
        "updated_at": 50.0,
        "tasks": [
            {"status": "completed"},
            {"status": "completed_unattributed"},
            {"status": "failed"},
            {"status": "running"},
        ],
        "artifacts": ["out\\a.txt", "/out/a.txt/", "  ", 7],
        "artifact_owners": {"out/a.txt": "alice"},
        "owner_account_id": "bob",
    }
    goal.update(over)
    return goal


def _project(**over):
    project = {
        "project_id": "p1",
        "name": "P",
        "created_at": 5.0,
        "updated_at": 10.0,
        "goal_ids": ["g1"],
    }
    project.update(over)
    return project


def test_contract_methods_and_envelope():
    assert "summarize" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_enrich_through_ts_core(monkeypatch):
    monkeypatch.setattr(
        projects_module, "_raw_goals_for_project",
        lambda pid, viewer=None: [_goal()])
    enriched, goals = projects_module._enrich_projects(
        [(_project(), True)], sort=False)[0]
    assert enriched["goal_count"] == 1
    assert enriched["last_activity_at"] == 50.0
    assert enriched["output_count"] == 1
    assert enriched["outputs"] == [
        {"path": "out/a.txt", "owner": "alice", "goal_id": "g1"}]
    assert enriched["outputs_truncated"] is False
    assert goals[0]["task_count"] == 4
    assert goals[0]["completed_tasks"] == 2
    assert goals[0]["failed_tasks"] == 1
    assert goals[0]["artifacts"] == ["out\\a.txt", "/out/a.txt/"]


def test_list_sort_and_preview(monkeypatch):
    goals = {
        "p1": [_goal(artifacts=[f"f{i}.txt" for i in range(25)],
                     artifact_owners={})],
        "p2": [],
    }
    monkeypatch.setattr(
        projects_module, "_raw_goals_for_project",
        lambda pid, viewer=None: goals[pid])
    out = projects_module._enrich_projects(
        [(_project(), True),
         (_project(project_id="p2", updated_at=99.0), True)],
        sort=True)
    assert [e["project_id"] for e, _ in out] == ["p2", "p1"]
    assert out[1][0]["output_count"] == 25
    assert len(out[1][0]["outputs"]) == 20
    assert out[1][0]["outputs_truncated"] is True


def test_core_unavailable_fails_closed(monkeypatch):
    def _down(*args, **kwargs):
        raise contract.SidecarUnavailableError("core down")

    monkeypatch.setattr(contract, "default_client", _down)
    monkeypatch.setattr(
        projects_module, "_raw_goals_for_project",
        lambda pid, viewer=None: [_goal()])
    with pytest.raises(contract.SidecarUnavailableError):
        projects_module._enrich_projects([(_project(), True)])
