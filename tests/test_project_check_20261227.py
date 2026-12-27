"""project-check guards: project summary verdict backfill judged.

summary-check-c judged the envelope; the verdict refill in
gateway/projects (_enrich_batch/_goal_summary_out) was the
registered residual. Probes were temp-dir only, fake judge.
"""
import copy

import pytest

import src.dual_engine.project_summary as ps
import src.gateway.projects as P

BATCH = [
    ({"project_id": "p1", "updated_at": 10, "created_at": 1},
     [{"goal_id": "g1", "state": "done", "owner_account_id": "bob",
       "artifacts": ["a.txt", "b.txt"], "artifact_owners": {},
       "tasks": [{"status": "completed"}]},
      {"goal_id": "g2", "state": "open", "artifacts": ["c.txt"],
       "artifact_owners": {"c.txt": "alice"}, "tasks": []}], True),
    ({"project_id": "p2", "updated_at": 5, "created_at": 1}, [], True),
]
GOOD = {"entries": [
    {"goal_count": 2, "last_activity": {"kind": "float", "value": 10.0},
     "output_count": 3,
     "outputs": [{"goal": 0, "artifact": 0, "owner": "goal"},
                 {"goal": 0, "artifact": 1, "owner": "goal"},
                 {"goal": 1, "artifact": 0, "owner": "artifact"}],
     "outputs_capped": False,
     "goals": [{"task_count": 1, "completed_tasks": 1, "failed_tasks": 0,
                "artifact_indices": [0, 1], "owners_is_dict": True},
               {"task_count": 0, "completed_tasks": 0, "failed_tasks": 0,
                "artifact_indices": [0], "owners_is_dict": True}]},
    {"goal_count": 0, "last_activity": {"kind": "float", "value": 5.0},
     "output_count": 0, "outputs": [], "outputs_capped": False,
     "goals": []}],
    "order": [0, 1]}


def run(monkeypatch, plan, batch=None):
    monkeypatch.setattr(ps, "judge", lambda *a, **k: copy.deepcopy(plan))
    return P._enrich_batch(copy.deepcopy(batch or BATCH), sort=True)


def bad(monkeypatch, mutate):
    plan = copy.deepcopy(GOOD)
    mutate(plan)
    with pytest.raises(ps.ProjectSummaryContractError):
        run(monkeypatch, plan)


def test_good_verdict_refills(monkeypatch):
    result = run(monkeypatch, GOOD)
    assert [r[0]["project_id"] for r in result] == ["p1", "p2"]
    assert result[0][0]["output_count"] == 3
    assert result[0][0]["outputs"][2]["owner"] == "alice"
    assert result[0][1][0]["artifacts"] == ["a.txt", "b.txt"]


def test_order_judged(monkeypatch):
    for order in ([-1, 0], [0, 0], [True, 0], [0, 99], [0], "01"):
        bad(monkeypatch, lambda p, o=order: p.update(order=o))
    bad(monkeypatch, lambda p: p.update(entries=p["entries"][:1]))
    bad(monkeypatch, lambda p: p["entries"][0].update(api_key="SECRET"))


def test_goal_verdict_judged(monkeypatch):
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        artifact_indices=[-1]))
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        artifact_indices=[0, 0]))
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        artifact_indices=[2]))
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        task_count=999, completed_tasks=-5))
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        completed_tasks=1, failed_tasks=1))
    bad(monkeypatch, lambda p: p["entries"][0]["goals"][0].update(
        owners_is_dict="false"))
    bad(monkeypatch, lambda p: p["entries"][0].update(goals=[]))


def test_entry_counts_and_outputs_judged(monkeypatch):
    bad(monkeypatch, lambda p: p["entries"][0].update(goal_count=999))
    bad(monkeypatch, lambda p: p["entries"][0].update(output_count=999))
    bad(monkeypatch, lambda p: p["entries"][0].update(
        outputs_capped="false"))
    bad(monkeypatch, lambda p: p["entries"][0]["outputs"].__setitem__(
        0, {"goal": -1, "artifact": 0, "owner": "default"}))
    bad(monkeypatch, lambda p: p["entries"][0]["outputs"][0].update(
        owner={"api_key": "SECRET"}))
    bad(monkeypatch, lambda p: p["entries"][0]["outputs"].append(
        dict(p["entries"][0]["outputs"][0])))
    bad(monkeypatch, lambda p: p["entries"][0]["outputs"][0].update(
        artifact=9))


def test_last_activity_and_plan_shape_judged(monkeypatch):
    bad(monkeypatch, lambda p: p["entries"][0].update(
        last_activity={"kind": "float", "value": {"api_key": "SECRET"}}))
    bad(monkeypatch, lambda p: p["entries"][0].update(
        last_activity={"kind": "x", "value": 1}))
    bad(monkeypatch, lambda p: p["entries"][0].update(
        last_activity={"kind": "float", "value": float("nan")}))
    with pytest.raises(ps.ProjectSummaryContractError):
        run(monkeypatch, ["x"])
    with pytest.raises(ps.ProjectSummaryContractError):
        run(monkeypatch, None)


def test_preview_cap_consistency(monkeypatch):
    batch = [({"project_id": "p1"},
              [{"goal_id": "g1", "state": "open",
                "artifacts": [f"f{i}.txt" for i in range(25)],
                "tasks": []}], True)]
    plan = {"entries": [{
        "goal_count": 1, "last_activity": {"kind": "none"},
        "output_count": 25,
        "outputs": [{"goal": 0, "artifact": i, "owner": "default"}
                    for i in range(20)],
        "outputs_capped": True,
        "goals": [{"task_count": 0, "completed_tasks": 0,
                   "failed_tasks": 0,
                   "artifact_indices": list(range(25)),
                   "owners_is_dict": False}]}], "order": [0]}
    result = run(monkeypatch, plan, batch)
    assert result[0][0]["outputs_truncated"] is True
    assert len(result[0][0]["outputs"]) == 20
    plan["entries"][0]["outputs_capped"] = False
    with pytest.raises(ps.ProjectSummaryContractError):
        run(monkeypatch, plan, batch)
