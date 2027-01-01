"""任务市场分片B：独立审查强制门负测（Hughes 2026-12-19）。

账本层唯一强制：自审（assignee/creator/步执行者）拒且零副作用、
跨 Space 审查者拒、非 reviewing 拒、escalate 汇入既有
workflow_approvals 待办（去重）、pass/fail 状态流不变。
"""
from __future__ import annotations

import pytest

from src.gateway.task_ledger import LedgerError, TaskLedger

MEMBERS = {"space-a": {"bot-b", "bot-c", "human-1"}}


def _member(space_id, who):
    return who in MEMBERS.get(space_id, set())


def _ledger(tmp_path, status="reviewing"):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO tasks(task_id, goal_id, title, status, space_id,"
            " assignee_type, assignee_id, owner_account_id,"
            " updated_at, last_seen_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
            ("task-1", "goal-1", "交付物", status, "space-a",
             "employee", "bot-author", "human-creator", 1.0, 1.0),
        )
        conn.execute(
            "INSERT INTO task_steps(step_id, task_id, step_key, name,"
            " status, assignee_type, assignee_id, last_seen_at)"
            " VALUES (?,?,?,?,?,?,?,?)",
            ("step-1", "task-1", "s1", "做事", "completed",
             "employee", "bot-step", 1.0),
        )
    return ledger


def _snapshot(ledger):
    task = ledger.get_task("task-1")
    return (task["status"], task["attempt_count"], task["human_hold"],
            len(ledger.list_runs("task-1")))


@pytest.mark.parametrize("reviewer", ["bot-author", "human-creator",
                                      "bot-step"])
def test_self_review_rejected_zero_side_effects(tmp_path, reviewer):
    ledger = _ledger(tmp_path)
    before = _snapshot(ledger)
    with pytest.raises(LedgerError) as exc:
        ledger.record_review_verdict(
            "task-1", space_id="space-a", verdict="pass",
            reviewers=[reviewer, "bot-b"], member_check=_member)
    assert exc.value.status_code == 403
    assert exc.value.code == "self_review_forbidden"
    assert _snapshot(ledger) == before


def test_anonymous_review_rejected(tmp_path):
    ledger = _ledger(tmp_path)
    before = _snapshot(ledger)
    with pytest.raises(LedgerError) as exc:
        ledger.record_review_verdict(
            "task-1", space_id="space-a", verdict="pass",
            member_check=_member)
    assert exc.value.code == "reviewers_required"
    assert _snapshot(ledger) == before


def test_cross_space_reviewer_rejected_zero_side_effects(tmp_path):
    ledger = _ledger(tmp_path)
    before = _snapshot(ledger)
    with pytest.raises(LedgerError) as exc:
        ledger.record_review_verdict(
            "task-1", space_id="space-a", verdict="pass",
            reviewers=["bot-outsider"], member_check=_member)
    assert exc.value.status_code == 403
    assert exc.value.code == "reviewer_not_in_space"
    assert _snapshot(ledger) == before


def test_member_check_failure_fails_closed(tmp_path):
    ledger = _ledger(tmp_path)

    def boom(space_id, who):
        raise RuntimeError("store down")

    with pytest.raises(LedgerError) as exc:
        ledger.record_review_verdict(
            "task-1", space_id="space-a", verdict="pass",
            reviewers=["bot-b"], member_check=boom)
    assert exc.value.code == "reviewer_not_in_space"
    assert ledger.get_task("task-1")["status"] == "reviewing"


def test_non_reviewing_rejected(tmp_path):
    ledger = _ledger(tmp_path, status="running")
    with pytest.raises(LedgerError) as exc:
        ledger.record_review_verdict(
            "task-1", space_id="space-a", verdict="pass",
            reviewers=["bot-b"], member_check=_member)
    assert exc.value.status_code == 409
    assert exc.value.code == "task_not_reviewing"


def test_preflight_same_gate(tmp_path):
    ledger = _ledger(tmp_path)
    ledger.assert_review_independence(
        "task-1", space_id="space-a", reviewers=["bot-b"],
        member_check=_member)
    with pytest.raises(LedgerError) as exc:
        ledger.assert_review_independence(
            "task-1", space_id="space-a", reviewers=["bot-author"],
            member_check=_member)
    assert exc.value.code == "self_review_forbidden"


def test_pass_fail_flow_unchanged(tmp_path):
    ledger = _ledger(tmp_path)
    task = ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="fail",
        reviewers=["bot-b"], member_check=_member)
    assert task["status"] == "running" and task["attempt_count"] == 1
    assert "review_approval" not in task


def test_escalate_files_workflow_approval_todo(tmp_path, monkeypatch):
    """escalate 真汇 workflow_approvals（tmp 库），重复不重复建。"""
    from src.workflow import store as wf

    wf_store = wf.WorkflowStore(str(tmp_path / "wf.db"))
    monkeypatch.setattr(wf, "get_workflow_store", lambda: wf_store)
    ledger = _ledger(tmp_path)
    task = ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="escalate",
        reviewers=["bot-b", "bot-c"], member_check=_member)
    assert task["status"] == "reviewing" and task["human_hold"]
    approval = task["review_approval"]
    assert approval["kind"] == "task_review"
    assert approval["ref_id"] == "task-1"
    assert approval["status"] == "pending"
    assert approval["space_id"] == "space-a"
    assert approval["agent_id"] == "bot-author"
    assert approval["approvers"] == ["human-creator"]
    # 重复 escalate 复用同一 pending 待办，不重复建单。
    again = ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="escalate",
        reviewers=["bot-b"], member_check=_member)
    assert again["review_approval"]["approval_id"] == approval["approval_id"]
    pending = [a for a in wf_store.list_approvals(status="pending")
               if a["kind"] == "task_review"]
    assert len(pending) == 1


def test_is_space_member_membership_and_bot_binding(tmp_path, monkeypatch):
    """成员判定唯一实现：membership 行 / bot_bindings / 跨 Space 拒。"""
    from src.company_space import store as cs

    # 单例按 _default_db_path 同步（88d13a1）：直接塞 _store 会被
    # 路径核对关掉换回默认库，成员判定全 False。走既有 fixture
    # 口径：env 指 tmp 库 + reset + get_company_space_store。
    monkeypatch.setenv("JARVIS_COMPANY_SPACE_DB",
                       str(tmp_path / "company.db"))
    cs._reset_company_space_store()
    try:
        store = cs.get_company_space_store()
        company = store.create_company("Acme", "human-1")
        space_id = company["space_id"]
        store.bind_bot("bot-b", company["company_id"])
        monkeypatch.setattr(cs, "_workbench_bot_space",
                            lambda agent_id: (False, ""))
        assert cs.is_space_member(space_id, "human-1") is True
        assert cs.is_space_member(space_id, "bot-b") is True
        assert cs.is_space_member(space_id, "bot-outsider") is False
        assert cs.is_space_member("space-nope", "bot-b") is False
        assert cs.is_space_member(space_id, "") is False
    finally:
        cs._reset_company_space_store()
