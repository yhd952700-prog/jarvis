"""S3-4 统一台账：只读聚合各既有存储、单源失败只坏一节、端点可达。

聚合面不另立事实源：本测试全部以注入的假存储验证字段口径映射，
并断言聚合过程不调用任何写方法（假存储根本没有写方法）。
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai import fleet_status, resident_pump
from src.ai.probation import new_probation_record


class FakeEmployeeStore:
    def export_employees(self):
        record = new_probation_record(origin="created", now=1000.0)
        return [
            {
                "employee_id": "emp-1", "name": "巡检 Bot",
                "owner_account_id": "root", "probation": record,
                "total_tasks_submitted": 5, "total_tasks_completed": 3,
                "total_tasks_failed": 1,
            },
            {
                "employee_id": "emp-2", "name": "老 Bot",
                "owner_account_id": "root", "probation": None,
                "total_tasks_submitted": 9, "total_tasks_completed": 9,
                "total_tasks_failed": 0,
            },
        ]


class FakeQueue:
    def status(self):
        return {"queued": 2, "running": 1, "overflow": 0,
                "max_concurrency": 3, "max_queue": 50}


class FakeLedger:
    def summary(self):
        return {
            "counts": {"tasks": 4, "steps": 7, "runs": 4},
            "by_status": {"completed": 2, "executing": 1, "reviewing": 1},
            "recent_migrations": [],
        }


class FakeRoutineStore:
    def list_routines(self, *, limit=100, offset=0):
        return [
            {"id": "r1", "name": "晨间简报", "enabled": True,
             "auto_paused": False, "first_run_pending": False,
             "trigger_type": "schedule", "action_kind": "agent_goal",
             "agent_bot": "", "next_run_at": 123.0, "last_run_at": 100.0,
             "plan_steps": [{"x": 1}]},
            {"id": "r2", "name": "暂停的例程", "enabled": False,
             "auto_paused": True, "first_run_pending": True,
             "trigger_type": "schedule", "action_kind": "create_plan",
             "agent_bot": "", "next_run_at": None, "last_run_at": None},
        ]


def _build(**over):
    kw = {
        "employee_store": FakeEmployeeStore(),
        "queue": FakeQueue(),
        "ledger": FakeLedger(),
        "routine_store": FakeRoutineStore(),
        "now": 4242.0,
    }
    kw.update(over)
    return fleet_status.build_fleet_status(**kw)


def test_fleet_status_aggregates_all_sources():
    view = _build()
    assert view["generated_at"] == 4242.0
    bots = view["bots"]
    assert bots["total"] == 2
    assert bots["on_probation"] == 1  # 新 Bot 默认试用期
    assert bots["promoted"] == 1  # 无记录按存量已转正
    first = bots["bots"][0]
    assert first["name"] == "巡检 Bot"
    assert first["probation_state"] == "probation"
    assert first["total_tasks_completed"] == 3

    assert view["queue"]["queued"] == 2
    assert view["ledger"]["by_status"]["completed"] == 2
    routines = view["routines"]
    assert routines["total"] == 2 and routines["enabled"] == 1
    assert routines["auto_paused"] == 1 and routines["first_run_pending"] == 1
    assert "plan_steps" not in routines["routines"][0]  # 轻量字段，不带正文

    headline = view["headline"]
    assert headline["queued_tasks"] == 2
    assert headline["active_tasks"] == 2  # executing + reviewing，非终态
    assert "circuits" in view and "pumps" in view


def test_fleet_status_single_source_failure_degrades_only_that_section():
    class BrokenStore:
        def export_employees(self):
            raise RuntimeError("store unreadable")

    view = _build(employee_store=BrokenStore())
    assert "error" in view["bots"]
    assert view["queue"]["queued"] == 2  # 其余节不受影响
    assert view["routines"]["total"] == 2


def test_fleet_status_pumps_section_reflects_registry(monkeypatch):
    class StubPump:
        bot_id = "bot-z"

        def status(self):
            return {"bot_id": "bot-z", "state": "running", "resident": True}

    monkeypatch.setattr(resident_pump, "PUMPS", {"bot-z": StubPump()})
    view = _build()
    assert view["pumps"]["counts"]["running"] == 1
    assert view["headline"]["running_bots"] == 1


def test_fleet_router_serves_status(monkeypatch):
    fixed = _build()
    monkeypatch.setattr(
        fleet_status, "build_fleet_status",
        lambda **kw: fixed,
    )
    app = FastAPI()
    app.include_router(fleet_status.build_fleet_router())
    client = TestClient(app)
    response = client.get("/v1/fleet/status")
    assert response.status_code == 200
    body = response.json()
    assert body["headline"]["queued_tasks"] == 2
    assert body["bots"]["total"] == 2
