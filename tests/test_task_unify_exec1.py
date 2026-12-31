"""任务合一执行第一步守卫：A 派活执行记录直写台账 steps/runs（source=team，旧编号保留）。"""
from src.ai.team_service import _sync_team_task_to_ledger
from src.gateway import task_ledger as ledger_mod


class FakeLedger:
    def __init__(self):
        self.calls = []

    def sync_team_execution(self, record, *, space_id=None):
        call = dict(record)
        call["source"] = "team"
        call["space_id"] = space_id
        call["assignee_id"] = record.get("agent_id")
        self.calls.append(call)
        return record


def _record(status="running"):
    return {
        "task_id": "team_task_abc123", "title": "查资料", "status": status,
        "role": "researcher", "agent_id": "agent-1",
        "created_at": 1000.0, "artifacts": [{"path": "/x.md"}],
        "meta": {"space_id": "space-1"},
    }


def test_create_syncs_ledger_old_id_source_team(monkeypatch):
    fake = FakeLedger()
    monkeypatch.setattr(ledger_mod, "get_task_ledger", lambda: fake)
    _sync_team_task_to_ledger(_record())
    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call["task_id"] == "team_task_abc123"
    assert call["source"] == "team"
    assert call["status"] == "running"
    assert call["space_id"] == "space-1"
    assert call["assignee_id"] == "agent-1"


def test_ledger_failure_does_not_raise(monkeypatch):
    def boom():
        raise RuntimeError("ledger down")
    monkeypatch.setattr(ledger_mod, "get_task_ledger", boom)
    _sync_team_task_to_ledger(_record())  # 不抛，派活不被台账拖垮


def test_team_statuses_map_to_seven_states():
    m = ledger_mod.TaskLedger.map_view_status
    assert m("awaiting_approval", has_assignee=True) == "reviewing"
    assert m("needs_model", has_assignee=True) == "pending"
    assert m("rejected", has_assignee=True) == "cancelled"
    assert m("done", has_assignee=True) == "completed"
