"""成果 outcome 统一字段（复核接力②，2026-12-25）。

不一致实证（integration 1da6da9ac）：任务详情只有
verification/artifacts/error、无 outcome/result_text；队员任务
只有 result_text/artifacts/error、无 verification/outcome 且状态
枚举 done/awaiting_approval 与台账七态不同名；列表项两者皆无。
统一口径：三面都带 outcome{state,label,result_text,artifacts,
error,verification_state}，纯投影不写第二份状态；缺失诚实
None/[]，绝不编造结果文本或验证结论。
"""
from __future__ import annotations

from src.gateway.task_ledger import TaskLedger, task_outcome


def test_outcome_completed_with_result_and_artifacts():
    out = task_outcome({
        "status": "completed",
        "result_text": " 报告已写完 ",
        "artifacts": [{"name": "a.md"}, "b.md", {"name": "a.md"}, ""],
        "steps": [{"status": "completed", "artifacts": ["c.md"]}],
        "error": "",
        "verification": {"state": "verified_pass", "label": "已验证通过"},
    })
    assert out == {
        "state": "completed",
        "label": "已完成",
        "result_text": "报告已写完",
        "artifacts": ["a.md", "b.md", "c.md"],
        "error": None,
        "verification_state": "verified_pass",
    }


def test_outcome_honest_empty_when_missing():
    out = task_outcome({"status": "running"})
    assert out["state"] == "running"
    assert out["result_text"] is None
    assert out["artifacts"] == []
    assert out["error"] is None
    assert out["verification_state"] is None


def test_outcome_maps_team_aliases_and_unknown():
    assert task_outcome({"status": "done"})["state"] == "completed"
    assert task_outcome(
        {"status": "awaiting_approval"})["state"] == "reviewing"
    assert task_outcome(
        {"status": "pending_assignment"})["state"] == "pending"
    assert task_outcome(
        {"status": "pending_assignment"})["label"] == "待指派"
    out = task_outcome({"status": "weird", "result_text": 123,
                        "error": "  boom  ",
                        "verification": {"state": "bogus"}})
    assert out["state"] == "unknown"
    assert out["result_text"] is None
    assert out["error"] == "boom"
    assert out["verification_state"] is None


def test_outcome_failed_keeps_error_no_result():
    out = task_outcome({"status": "failed", "error": "超时",
                        "result_text": ""})
    assert out["state"] == "failed"
    assert out["label"] == "失败"
    assert out["error"] == "超时"
    assert out["result_text"] is None


def _insert(ledger, task_id, status, artifacts="[]", error=None):
    with ledger._tx() as conn:
        conn.execute(
            "INSERT INTO tasks(task_id, goal_id, title, status, space_id,"
            " assignee_type, assignee_id, owner_account_id,"
            " artifacts_json, error, created_at, updated_at, last_seen_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (task_id, "g1", "t", status, None, "employee", "bot-a",
             "human-1", artifacts, error, 1.0, 2.0, 2.0))


def test_detail_and_list_carry_same_outcome_shape(tmp_path):
    ledger = TaskLedger(str(tmp_path / "tasks.db"))
    _insert(ledger, "t-done", "completed", '[{"name": "a.md"}]')
    detail = ledger.task_detail("t-done")
    assert detail["outcome"]["state"] == "completed"
    assert detail["outcome"]["artifacts"] == ["a.md"]
    # 台账无 result_text 字段：诚实 None，不拿标题/描述冒充成果。
    assert detail["outcome"]["result_text"] is None
    # outcome.verification_state 与 verification.state 同源一致。
    assert detail["outcome"]["verification_state"] == \
        detail["verification"]["state"]
    items = ledger.list_tasks(limit=10)["items"]
    assert len(items) == 1
    assert set(items[0]["outcome"]) == set(detail["outcome"])
    assert items[0]["outcome"]["state"] == "completed"
    # 列表不查审查史：verification_state 诚实 None，不冒充已验证。
    assert items[0]["outcome"]["verification_state"] is None
    got = ledger.get_task("t-done")
    assert got["outcome"]["state"] == "completed"


def test_team_view_carries_outcome_and_honest_verification():
    from src.gateway.ai_management import _team_task_view

    view = _team_task_view(None, {
        "task_id": "team-1", "status": "done",
        "result_text": "队员成果", "artifacts": ["x.md"],
        "error": "", "meta": {},
    })
    assert view["outcome"]["state"] == "completed"
    assert view["outcome"]["result_text"] == "队员成果"
    assert view["outcome"]["artifacts"] == ["x.md"]
    assert view["outcome"]["verification_state"] is None
    assert view["verification"] is None
    # 只有台账行：result_text 诚实空，outcome 同形状。
    view2 = _team_task_view({
        "task_id": "team-2", "title": "t", "status": "failed",
        "assignee": {"id": "bot-a", "name": "甲"},
        "artifacts": [], "error": "炸了", "space_id": None,
        "created_at_epoch": 1.0, "started_at_epoch": None,
        "completed_at_epoch": None,
    }, None)
    assert view2["outcome"]["state"] == "failed"
    assert view2["outcome"]["result_text"] is None
    assert view2["outcome"]["error"] == "炸了"
    assert set(view2["outcome"]) == set(view["outcome"])
