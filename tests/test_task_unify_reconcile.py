"""任务合一第二期③守卫：A 存量与台账逐行对账。

缺失回填、不一致修正、冲突不抢、孤儿不删、人工接管不覆盖、
apply 幂等第二次零差；list_all_tasks 不受 200 封顶。
"""
from src.ai.team_reconcile import reconcile_team_tasks
from src.ai.team_store import TeamStore

_STATUS = {
    "awaiting_approval": "reviewing",
    "needs_model": "pending",
    "rejected": "cancelled",
    "running": "running",
    "done": "completed",
    "failed": "failed",
    "cancelled": "cancelled",
    "pending": "pending",
}


def _rec(task_id, status="done", **over):
    rec = {
        "task_id": task_id, "role": "researcher", "agent_id": "agent-1",
        "title": f"任务{task_id}", "status": status, "artifacts": [],
        "created_at": 1000.0, "meta": {"space_id": "space-1"},
    }
    rec.update(over)
    return rec


def _row(task_id, status="completed", **over):
    row = {
        "task_id": task_id, "title": f"任务{task_id}", "status": status,
        "source": "team", "space_id": "space-1",
        "assignee": {"type": "bot", "id": "agent-1", "name": "researcher"},
        "artifacts": [], "human_hold": False,
    }
    row.update(over)
    return row


class FakeStore:
    def __init__(self, records):
        self.records = records

    def list_all_tasks(self):
        return list(self.records)


class FakeLedger:
    map_view_status = staticmethod(
        lambda raw, *, has_assignee: _STATUS.get(str(raw), "pending"))

    def __init__(self, rows):
        self.rows = {r["task_id"]: r for r in rows}
        self.synced = []

    def list_tasks(self, *, source=None, limit=20, offset=0):
        rows = [r for r in self.rows.values()
                if source is None or r["source"] == source]
        return {"total": len(rows), "items": rows[offset:offset + limit]}

    def get_task(self, task_id):
        return self.rows.get(task_id)

    def sync_view_task(self, **kw):
        self.synced.append(kw)
        self.rows[kw["task_id"]] = _row(
            kw["task_id"],
            status=_STATUS.get(kw["status"], "pending"),
            title=kw["title"], source=kw["source"],
            space_id=kw["space_id"],
            assignee={"type": kw["assignee_type"], "id": kw["assignee_id"],
                      "name": kw["assignee_name"]},
            artifacts=kw["artifacts"])
        return self.rows[kw["task_id"]]


def test_dry_run_reports_without_writing():
    store = FakeStore([_rec("team_task_1"), _rec("team_task_2")])
    ledger = FakeLedger([_row("team_task_1")])
    report = reconcile_team_tasks(store, ledger)
    assert report["store_total"] == 2
    assert report["matched"] == 1
    assert report["missing_in_ledger"] == 1
    assert report["samples"]["missing_in_ledger"] == ["team_task_2"]
    assert report["applied"] == 0 and ledger.synced == []
    assert report["zero_diff"] is False


def test_apply_backfills_and_second_run_zero_diff():
    store = FakeStore([
        _rec("team_task_1"),
        _rec("team_task_2", status="awaiting_approval"),
        _rec("team_task_3", status="running"),
    ])
    ledger = FakeLedger([
        _row("team_task_1"),
        _row("team_task_3", status="pending", title="旧标题"),
    ])
    report = reconcile_team_tasks(store, ledger, apply=True)
    assert report["missing_in_ledger"] == 1
    assert report["mismatched"] == 1
    assert report["samples"]["mismatched"][0]["fields"] == ["title", "status"]
    assert report["applied"] == 2
    again = reconcile_team_tasks(store, ledger, apply=True)
    assert again["zero_diff"] is True
    assert again["matched"] == 3 and again["applied"] == 0


def test_conflict_orphan_manual_hold_never_touched():
    store = FakeStore([
        _rec("team_task_1"),
        _rec("team_task_2", status="running"),
    ])
    ledger = FakeLedger([
        _row("team_task_1", source="manual"),
        _row("team_task_2", status="pending", human_hold=True),
        _row("team_task_9"),
    ])
    report = reconcile_team_tasks(store, ledger, apply=True)
    assert report["conflicts"] == 1
    assert report["manual_override"] == 1
    assert report["orphans_in_ledger"] == 1
    assert report["applied"] == 0 and ledger.synced == []
    assert ledger.rows["team_task_1"]["source"] == "manual"
    assert "team_task_9" in ledger.rows


def test_empty_space_in_store_is_not_a_diff():
    store = FakeStore([_rec("team_task_1", meta={})])
    ledger = FakeLedger([_row("team_task_1", space_id="space-9")])
    report = reconcile_team_tasks(store, ledger, apply=True)
    assert report["zero_diff"] is True and report["applied"] == 0


def test_list_all_tasks_beyond_200(tmp_path):
    store = TeamStore(str(tmp_path / "team.db"))
    for i in range(205):
        store.create_task(role="researcher", title=f"t{i}")
    rows = store.list_all_tasks()
    assert len(rows) == 205
    assert len({r["task_id"] for r in rows}) == 205
