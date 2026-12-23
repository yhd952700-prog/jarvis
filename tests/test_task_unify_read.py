"""任务合一第二期②守卫：/team/members/tasks* 读面改查台账+执行记录。

任务实体（标题/归属/产物/创建时间）以统一台账为准，执行记录补
精确状态（awaiting_approval 等七态装不下的子状态）/进度/成果；
存量无台账行（③对账前）不消失；非 team 来源台账行不串入。
"""
import pytest

from src.gateway.ai_management import (
    _get_team_member_task,
    _list_team_member_tasks,
    _team_task_view,
)


def _exec(task_id="team_task_1", status="awaiting_approval", **over):
    rec = {
        "task_id": task_id, "role": "researcher", "agent_id": "agent-1",
        "title": "旧标题", "plan_id": "plan-1", "status": status,
        "step_index": 1, "step_total": 3, "result_text": "",
        "artifacts": [], "sources": [], "error": "",
        "tokens_used": None, "tokens_estimated": False,
        "created_at": 1000.0, "started_at": None, "ended_at": None,
        "correlation_id": task_id, "meta": {"space_id": "space-1"},
    }
    rec.update(over)
    return rec


def _ledger(task_id="team_task_1", status="reviewing", **over):
    task = {
        "task_id": task_id, "title": "台账标题", "status": status,
        "source": "team", "space_id": "space-1",
        "assignee": {"type": "bot", "id": "agent-1", "name": "researcher"},
        "artifacts": [{"path": "/x.md"}], "error": "",
        "created_at_epoch": 1000.0, "completed_at_epoch": None,
        "started_at_epoch": None,
    }
    task.update(over)
    return task


class FakeStore:
    def __init__(self, records):
        self.records = {r["task_id"]: r for r in records}

    def list_tasks(self, *, role=None, status=None, limit=50):
        rows = list(self.records.values())
        if role:
            rows = [r for r in rows if r["role"] == role]
        if status:
            rows = [r for r in rows if r["status"] == status]
        return rows[:limit]

    def get_task(self, task_id):
        if task_id not in self.records:
            raise KeyError(task_id)
        return self.records[task_id]

    def list_messages(self, correlation_id, limit=50):
        return [{"correlation_id": correlation_id, "summary": "hi"}]


class FakeLedger:
    def __init__(self, tasks):
        self.tasks = {t["task_id"]: t for t in tasks}
        self.list_calls = []

    def list_tasks(self, *, source=None, limit=20, **kw):
        self.list_calls.append({"source": source, "limit": limit})
        rows = [t for t in self.tasks.values()
                if source is None or t["source"] == source]
        return {"total": len(rows), "limit": limit, "offset": 0,
                "items": rows[:limit]}

    def get_task(self, task_id):
        return self.tasks.get(task_id)


def test_view_ledger_entity_wins_exec_precise_status_kept():
    view = _team_task_view(_ledger(), _exec())
    assert view["title"] == "台账标题"          # 实体以台账为准
    assert view["artifacts"] == [{"path": "/x.md"}]
    assert view["status"] == "awaiting_approval"  # 精确子状态来自执行记录
    assert view["ledger_status"] == "reviewing"   # 七态如实并列，不隐藏
    assert view["step_index"] == 1 and view["step_total"] == 3
    assert view["space_id"] == "space-1"


def test_view_ledger_only_synthesizes_team_shape():
    view = _team_task_view(_ledger(status="completed",
                                   completed_at_epoch=2000.0), None)
    assert view["status"] == "done"
    assert view["role"] == "researcher"
    assert view["agent_id"] == "agent-1"
    assert view["created_at"] == 1000.0
    assert view["ended_at"] == 2000.0


def test_view_exec_only_stock_not_hidden():
    view = _team_task_view(None, _exec(status="done"))
    assert view["status"] == "done"
    assert view["ledger_status"] is None
    assert view["space_id"] == "space-1"


def test_list_unions_ledger_and_stock_filters_and_sorts():
    store = FakeStore([
        _exec("team_task_1", created_at=1000.0),
        _exec("team_task_old", status="done", role="coder",
              created_at=3000.0),
    ])
    ledger = FakeLedger([
        _ledger("team_task_1"),
        _ledger("team_task_ledger_only", status="running",
                created_at_epoch=2000.0,
                assignee={"type": "bot", "id": "a2", "name": "coder"}),
        _ledger("other_1", source="manual", created_at_epoch=4000.0),
    ])
    tasks = _list_team_member_tasks(store, ledger, limit=50)
    assert [t["task_id"] for t in tasks] == [
        "team_task_old", "team_task_ledger_only", "team_task_1"]
    assert ledger.list_calls and ledger.list_calls[0]["source"] == "team"
    by_role = _list_team_member_tasks(store, ledger, role="coder")
    assert {t["task_id"] for t in by_role} == {
        "team_task_old", "team_task_ledger_only"}
    by_status = _list_team_member_tasks(
        store, ledger, status="awaiting_approval")
    assert [t["task_id"] for t in by_status] == ["team_task_1"]


def test_get_detail_merges_and_messages():
    store = FakeStore([_exec()])
    ledger = FakeLedger([_ledger()])
    view, messages = _get_team_member_task(store, ledger, "team_task_1")
    assert view["title"] == "台账标题"
    assert messages and messages[0]["summary"] == "hi"


def test_get_non_team_ledger_task_not_leaked():
    store = FakeStore([])
    ledger = FakeLedger([_ledger("other_1", source="manual")])
    with pytest.raises(KeyError):
        _get_team_member_task(store, ledger, "other_1")
    with pytest.raises(KeyError):
        _get_team_member_task(store, ledger, "missing")
