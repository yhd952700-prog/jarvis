"""审查闭环真缺陷回归（主人复核 2026-12-24）。

1 自动派审查者不得被自审门拒（审查子任务不算作者/步骤）；
2 escalate 裁决后 verification 不再等裁定、也不冒充独立通过；
3 run_limit 不得截断 reviews 投影；list_runs 同刻按 rowid 定序；
4 空交付 pass 不得说已验证通过（须证据 + 独立审查者）；
5 basis artifacts 规范化去空去重合并 step、verdict 小写/unknown。
"""
from __future__ import annotations

from src.ai.delegation_registry import DelegationRegistry
from src.gateway.review_orchestration import (
    apply_escalation_decision,
    assign_reviewer,
)
from src.gateway.task_ledger import TaskLedger, verification_conclusion


def _ledger(tmp_path, *, status="reviewing", human_hold=0,
            artifacts_json="[]"):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO tasks(task_id, goal_id, title, status,"
            " assignee_type, assignee_id, assignee_name,"
            " owner_account_id, space_id, human_hold, artifacts_json,"
            " updated_at, last_seen_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            ("task-1", "goal-1", "交付物", status, "employee",
             "bot-author", "bot-author", "human-creator", "space-a",
             human_hold, artifacts_json, 1.0, 1.0))
    return ledger


def _step(ledger, key, assignee, status="completed", artifacts="[]"):
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO task_steps(step_id, task_id, step_key, name,"
            " status, assignee_type, assignee_id, artifacts_json,"
            " last_seen_at) VALUES (?,?,?,?,?,?,?,?,?)",
            (f"id-{key}", "task-1", key, key, status, "employee",
             assignee, artifacts, 1.0))


class _SpaceStore:
    def __init__(self, bots):
        self._bots = bots

    def bots_in_space(self, space_id):
        return [b for b in self._bots if b.get("_in") == space_id]


def _bot(bot_id, space="space-a"):
    return {"bot_id": bot_id, "space_id": space, "_in": space}


def _member(space_id, who):
    return who in {"bot-b", "bot-c", "bot-step"}


# ── 缺陷 1：自动派审查者被自审门拒 ─────────────────────────────

def test_assigned_reviewer_can_pass_self_review_gate(tmp_path):
    ledger = _ledger(tmp_path, artifacts_json='["a.md"]')
    _step(ledger, "s1", "bot-step")
    result = assign_reviewer(
        "task-1", ledger=ledger, registry=DelegationRegistry(),
        space_store=_SpaceStore(
            [_bot("bot-author"), _bot("bot-step"), _bot("bot-b")]))
    assert result["assigned"] is True
    # 步作者 bot-step 也不是独立审查者，自动派活须跳过。
    assert result["reviewer_id"] == "bot-b"
    step = ledger.list_steps("task-1")[-1]
    assert step["capability_id"] == "peer_review"
    # 审查子任务不进步骤计数（只数真工作步骤 s1）。
    detail = ledger.task_detail("task-1")
    assert detail["subtask_total"] == 1
    assert detail["verification"]["basis_counts"]["steps_total"] == 1
    # 审查者落 pass 不被自审门拒（审查子任务 assignee 不是作者）。
    ledger.assert_review_independence(
        "task-1", space_id="space-a", reviewers=["bot-b"],
        member_check=_member)
    task = ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="pass",
        reviewers=["bot-b"], member_check=_member)
    assert task["status"] == "completed"
    detail = ledger.task_detail("task-1")
    assert detail["verification"]["state"] == "verified_pass"


def test_legacy_unmarked_review_subtask_excluded_from_authors(tmp_path):
    """旧版已派的无标记审查子任务（assignment step_key 可认）同样排除。"""
    ledger = _ledger(tmp_path, artifacts_json='["a.md"]')
    step = ledger.create_subtask(
        "task-1", name="审查：交付物", status="pending",
        assignee_type="employee", assignee_id="bot-b",
        assignee_name="bot-b", actor="peer_review")
    ledger.record_review_assignment(
        "task-1", space_id="space-a", assigned=True,
        detail={"reviewer_id": "bot-b", "author_id": "bot-author",
                "step_key": step["step_key"], "attempt": 0})
    ledger.assert_review_independence(
        "task-1", space_id="space-a", reviewers=["bot-b"],
        member_check=_member)
    detail = ledger.task_detail("task-1")
    assert detail["verification"]["basis_counts"]["steps_total"] == 0


# ── 缺陷 2：escalate 裁决后 verification ──────────────────────

def _escalated(tmp_path):
    ledger = _ledger(tmp_path, artifacts_json='["a.md"]')
    ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="escalate",
        reviewers=["bot-b"], member_check=_member,
        approval_sink=lambda task, reviewers, detail: {
            "approval_id": "ap-1", "kind": "task_review"})
    detail = ledger.task_detail("task-1")
    assert "等你裁定" in detail["verification"]["sentence"]
    return ledger


def test_escalation_approved_not_waiting_not_verified(tmp_path):
    ledger = _escalated(tmp_path)
    apply_escalation_decision(
        "task-1", decision="approved", decided_by="human-creator",
        approval_id="ap-1", space_id="space-a", ledger=ledger)
    detail = ledger.task_detail("task-1")
    assert detail["status"] == "completed"
    ver = detail["verification"]
    assert "等你裁定" not in ver["sentence"]
    # 裁决接受交付 ≠ 独立审查通过，不得冒充已验证通过。
    assert ver["state"] != "verified_pass"
    assert "裁决" in ver["sentence"]
    assert "独立审查" in ver["sentence"]
    assert ver["latest_decision"] == "approved"
    assert ver["basis_counts"]["escalation_decisions"] == 1
    assert ver["basis_counts"]["reviews_escalate"] == 1


def test_escalation_rejected_not_waiting(tmp_path):
    ledger = _escalated(tmp_path)
    apply_escalation_decision(
        "task-1", decision="rejected", decided_by="human-creator",
        approval_id="ap-1", space_id="space-a", ledger=ledger)
    detail = ledger.task_detail("task-1")
    assert detail["status"] == "running"
    ver = detail["verification"]
    assert "等你裁定" not in ver["sentence"]
    assert ver["state"] == "verification_failed"
    assert "打回" in ver["sentence"]
    assert ver["latest_decision"] == "rejected"


# ── 缺陷 3：run_limit 截断 reviews ────────────────────────────

def test_reviews_not_truncated_by_run_limit(tmp_path):
    ledger = _ledger(tmp_path, artifacts_json='["a.md"]')
    ledger.record_review_assignment(
        "task-1", space_id="space-a", assigned=True,
        detail={"reviewer_id": "bot-b", "step_key": "review-x",
                "attempt": 0})
    ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="pass",
        reviewers=["bot-b"], member_check=_member)
    # 之后灌入远超 run_limit 的普通事件，reviews/assignment 不得消失。
    with ledger._tx() as conn:
        for i in range(60):
            ledger._append_run(
                conn, task_id="task-1", step_id=None, step_key=None,
                event="note", status_from="completed",
                status_to="completed", actor_type="system",
                actor_id="", detail={"i": i})
    detail = ledger.task_detail("task-1", run_limit=5)
    assert len(detail["runs"]) == 5
    assert [r["verdict"] for r in detail["reviews"]] == ["pass"]
    assert detail["review_assignment"]["reviewer_id"] == "bot-b"
    assert detail["verification"]["state"] == "verified_pass"


def test_list_runs_same_timestamp_rowid_order(tmp_path):
    ledger = _ledger(tmp_path)
    with ledger._tx() as conn:
        for i in range(3):
            conn.execute(
                "INSERT INTO task_runs(run_id, task_id, event, at)"
                " VALUES (?,?,?,?)",
                (f"run-{i}", "task-1", "note", 100.0))
    runs = ledger.list_runs("task-1", limit=10)
    assert [r["run_id"] for r in runs] == ["run-2", "run-1", "run-0"]


# ── 缺陷 4：空交付 pass 不得已验证通过 ────────────────────────

def _task(**kw):
    base = {"status": "completed", "artifacts": [], "steps": [],
            "reviews": [], "attempt_count": 0,
            "assignee": {"type": "employee", "id": "bot-author"},
            "owner_account_id": "human-creator"}
    base.update(kw)
    return base


def test_empty_delivery_pass_is_not_verified():
    out = verification_conclusion(_task(
        reviews=[{"verdict": "pass", "reviewers": ["bot-b"]}]))
    assert out["state"] == "insufficient_evidence"
    assert "已验证通过" not in out["sentence"]


def test_pass_with_only_review_step_is_not_evidence():
    out = verification_conclusion(_task(
        steps=[{"status": "completed", "capability_id": "peer_review",
                "assignee": {"id": "bot-b"}}],
        reviews=[{"verdict": "pass", "reviewers": ["bot-b"]}]))
    assert out["state"] == "insufficient_evidence"
    assert out["basis_counts"]["steps_total"] == 0


def test_pass_anonymous_or_author_reviewer_not_verified():
    for reviewers in ([], ["bot-author"], ["human-creator"],
                      ["bot-step"]):
        out = verification_conclusion(_task(
            artifacts=["a.md"],
            steps=[{"status": "completed",
                    "assignee": {"id": "bot-step"}}],
            reviews=[{"verdict": "pass", "reviewers": reviewers}]))
        assert out["state"] != "verified_pass", reviewers
        assert "独立审查" in out["sentence"], reviewers


def test_pass_with_evidence_and_independent_reviewer_verified():
    out = verification_conclusion(_task(
        artifacts=["a.md"],
        steps=[{"status": "completed", "assignee": {"id": "bot-step"}}],
        reviews=[{"verdict": "pass", "reviewers": ["bot-b"]}]))
    assert out["state"] == "verified_pass"


# ── 缺陷 5：basis 规范化 ──────────────────────────────────────

def test_basis_artifacts_normalized_merged_deduped():
    out = verification_conclusion(_task(
        artifacts=[" a.md ", "", None, {"name": "b.md"}, {"name": " "},
                   {}, "a.md", {"path": "a.md"}],
        steps=[
            {"status": " Completed ", "artifacts": ["b.md", "c.md", ""],
             "assignee": {"id": "bot-step"}},
            {"status": "failed", "artifacts": [{"url": "d.md"}],
             "assignee": {"id": "bot-step"}},
            # 审查步骤的 artifacts 是审查痕迹，不算交付物。
            {"status": "completed", "capability_id": "peer_review",
             "artifacts": ["review-note.md"],
             "assignee": {"id": "bot-b"}},
        ],
        reviews=[{"verdict": " PASS ", "reviewers": ["bot-b"]}]))
    counts = out["basis_counts"]
    assert counts["artifacts"] == 4  # a/b/c/d，去空去重合并 step
    assert counts["steps_total"] == 2
    assert counts["steps_completed"] == 1
    assert counts["steps_failed"] == 1
    assert out["latest_verdict"] == "pass"
    assert out["state"] == "verified_pass"


def test_verdict_case_and_unknown_counted():
    out = verification_conclusion(_task(
        status="reviewing", artifacts=["a.md"],
        reviews=[{"verdict": "WeIrD"}, {"verdict": "FAIL"},
                 {"verdict": ""}, {"verdict": "Escalate"}]))
    counts = out["basis_counts"]
    assert counts["reviews_total"] == 4
    assert counts["reviews_fail"] == 1
    assert counts["reviews_escalate"] == 1
    assert counts["reviews_unknown"] == 2
    assert out["latest_verdict"] == "weird"
    # 最新结论未知：不得说通过/等裁定。
    assert out["state"] == "unverified"
