"""Skill draft review judgement: TS sole authority (dual145 A)."""
from __future__ import annotations

from src.dual_engine import skill_draft_review as contract
from src.gateway.skill_draft_review import (
    build_goal_retrospective,
    build_workflow_retrospective,
)


def test_contract_methods_and_envelope():
    assert frozenset({"goal", "workflow", "team_failure"}) == contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_goal_retrospective_outcome_and_evidence():
    review = build_goal_retrospective({
        "state": "completed",
        "natural_language": "周报",
        "goal_id": "g1",
        "assigned_agent": "bot1",
        "completed_at": 1700000000,
        "evaluation": {"outcome": "partial", "summary": "  基本  完成 ",
                       "replan_required": True},
        "tasks": [
            {"id": "t1", "name": "查数", "status": "completed",
             "result": "拿到数据", "verification": "已核", "score": 9},
            {"id": "t2", "name": "发信", "status": "failed",
             "error": "超时"},
        ],
    })
    assert review["outcome"] == "partial"
    assert review["title"] == "部分复盘：周报"
    assert review["completed_task_count"] == 1
    assert review["failed_task_count"] == 1
    assert review["task_ids"] == ["t1", "t2"]
    assert "评估摘要：基本 完成" in review["text"]
    assert "失败教训（子任务「发信」）：超时" in review["text"]
    assert "验证结论（子任务「查数」）：已核，得分 9。" in review["text"]
    assert "重新规划" in review["text"]
    assert build_goal_retrospective({"state": "running"}) is None
    assert build_goal_retrospective(
        {"state": "completed", "tasks": []}) is None


def test_workflow_retrospective_dedupe_and_employee():
    review = build_workflow_retrospective(
        {"status": "completed", "name": "流程", "run_id": "r1",
         "def_id": "d1", "finished_at": 1700000000,
         "inputs": {"submitted_by": "acct", "agent_id": " bot9 "},
         "error": "同错"},
        [
            {"step_id": "s1", "name": "查", "status": "completed",
             "outputs": {"goal_id": "g1", "summary": "查完了"}},
            {"step_id": "s2", "name": "发", "status": "failed",
             "error": "同错", "outputs": {"goal_id": "g1"}},
            {"step_id": "s3", "name": "再发", "status": "rejected",
             "error": "同错"},
        ],
    )
    assert review["outcome"] == "partial"
    assert review["employee_id"] == "bot9"
    assert review["goal_ids"] == ["g1"]
    assert review["text"].count("同错") == 1
    assert build_workflow_retrospective({"status": "cancelled"}, []) is None
