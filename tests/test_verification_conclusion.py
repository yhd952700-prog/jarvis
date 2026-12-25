"""一句话验证结论四态（主人视角遗留，2026-12-24）。

诚实口径：没有独立审查 pass 绝不说已验证通过；已完成无证据
判证据不足；失败/审查不通过判验证失败；其余未验证。
结论是任务账本既有字段的纯投影，不写第二份状态。
"""
from __future__ import annotations

from src.gateway.task_ledger import TaskLedger, verification_conclusion


def _task(**kw):
    base = {"status": "running", "artifacts": [], "steps": [],
            "reviews": [], "attempt_count": 0,
            "assignee": {"type": "employee", "id": "bot-author"},
            "owner_account_id": "human-creator"}
    base.update(kw)
    return base


def test_verified_pass_requires_completed_and_latest_pass():
    out = verification_conclusion(_task(
        status="completed", artifacts=[{"name": "a.md"}],
        steps=[{"status": "completed",
                "assignee": {"id": "bot-author"}}],
        reviews=[{"verdict": "pass", "reviewers": ["bot-b"]},
                 {"verdict": "fail", "reviewers": ["bot-b"]}]))
    assert out["state"] == "verified_pass"
    assert out["label"] == "已验证通过"
    assert "独立审查通过" in out["sentence"]
    assert out["basis_counts"]["artifacts"] == 1
    assert out["basis_counts"]["reviews_pass"] == 1
    assert out["basis_counts"]["reviews_fail"] == 1
    assert out["latest_verdict"] == "pass"


def test_completed_without_review_is_unverified_not_pass():
    out = verification_conclusion(_task(
        status="completed", artifacts=[{"name": "a.md"}],
        steps=[{"status": "completed"}]))
    assert out["state"] == "unverified"
    assert "未经独立审查" in out["sentence"]


def test_completed_without_any_evidence_is_insufficient():
    out = verification_conclusion(_task(status="completed"))
    assert out["state"] == "insufficient_evidence"
    assert "不能确认真做完" in out["sentence"]


def test_latest_fail_and_failed_status_are_verification_failed():
    out = verification_conclusion(_task(
        status="running", reviews=[{"verdict": "fail"}]))
    assert out["state"] == "verification_failed"
    assert "最新审查不通过" in out["sentence"]
    out = verification_conclusion(_task(status="failed"))
    assert out["state"] == "verification_failed"
    assert "任务执行失败" in out["sentence"]


def test_escalate_is_insufficient_evidence():
    out = verification_conclusion(_task(
        status="reviewing", reviews=[{"verdict": "escalate"}]))
    assert out["state"] == "insufficient_evidence"
    assert "等你裁定" in out["sentence"]


def test_in_progress_reviewing_cancelled_are_unverified():
    for status in ("pending", "running", "reviewing", "cancelled"):
        out = verification_conclusion(_task(status=status))
        assert out["state"] == "unverified", status
        assert out["latest_verdict"] is None


def test_task_detail_carries_verification_projection(tmp_path):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO tasks(task_id, goal_id, title, status, space_id,"
            " assignee_type, assignee_id, owner_account_id,"
            " artifacts_json, updated_at, last_seen_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            ("task-1", "goal-1", "交付物", "reviewing", "space-a",
             "employee", "bot-author", "human-creator", '["a.md"]',
             1.0, 1.0),
        )
    detail = ledger.task_detail("task-1")
    assert detail["verification"]["state"] == "unverified"
    assert detail["verification"]["basis_counts"]["reviews_total"] == 0
    ledger.record_review_verdict(
        "task-1", space_id="space-a", verdict="pass",
        reviewers=["bot-b"],
        member_check=lambda space_id, who: who == "bot-b")
    detail = ledger.task_detail("task-1")
    assert detail["status"] == "completed"
    assert detail["verification"]["state"] == "verified_pass"
    assert detail["verification"]["basis_counts"]["reviews_pass"] == 1
