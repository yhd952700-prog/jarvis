"""Team summary judgement: TS sole authority (dual129 A)."""
from __future__ import annotations

import pytest

from src.ai.team_service import TeamService
from src.ai.team_store import TeamStore
from src.dual_engine import team_summary as contract


def test_contract_methods_and_envelope():
    assert frozenset({"summarize", "team_summary"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_summarize_buckets_lines_entries(tmp_path):
    store = TeamStore(str(tmp_path / "team.db"))
    service = TeamService(store=store)
    done = store.create_task(role="coder", title="写完的", plan_id="p1")
    store.complete_task(done["task_id"], "成果", sources=["src-a"])
    failed = store.create_task(role="coder", title="写崩的", plan_id="p1")
    store.fail_task(failed["task_id"], "语法错误")
    blocked = store.create_task(role="analyst", title="卡住的", plan_id="p2")
    store.block_task(blocked["task_id"], "")
    pending = store.create_task(role="reminder", title="进行中", plan_id="p1")
    out = service.summarize(task_ids=[
        done["task_id"], failed["task_id"], blocked["task_id"],
        pending["task_id"], "team_task_nope"])
    assert [t["task_id"] for t in out["completed"]] == [done["task_id"]]
    assert out["completed"][0]["sources"] == ["src-a"]
    assert [t["task_id"] for t in out["failed"]] == [failed["task_id"]]
    assert [t["task_id"] for t in out["blocked"]] == [blocked["task_id"]]
    assert [t["task_id"] for t in out["pending"]] == [pending["task_id"]]
    assert "已完成 1 项，未完成 3 项" in out["summary_text"]
    assert "语法错误" in out["summary_text"]
    assert "卡住了" in out["summary_text"]
    store.close()


def test_team_summary_counts(tmp_path):
    store = TeamStore(str(tmp_path / "team.db"))
    store.create_task(role="coder", title="活")
    out = store.team_summary()
    assert out["total_members"] >= 1
    assert out["running_count"] == len(out["running"])
    assert out["failed_count"] == len(out["failed"])
    assert out["escalated_count"] == sum(
        1 for item in out["failed"] if item["escalated"])
    store.close()


def test_summarize_missing_status_key_error():
    tasks = [{"status": "done", "task_id": "a", "role": "coder",
              "agent_id": "x", "title": "t"}, {"task_id": "b"}]
    with pytest.raises(KeyError) as excinfo:
        contract.judge_summarize(tasks, "", lambda role: role)
    assert str(excinfo.value) == "'status'"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(RuntimeError):
        contract.judge_team_summary([])
