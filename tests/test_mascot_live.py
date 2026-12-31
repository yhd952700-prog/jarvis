"""吉祥物 mascot-live：计划步骤 bot_id 写入方（能确证才写）。

写入方三处：
① routines create_plan 到点：routine.agent_bot 确证成员工 ID 后写入
   （存量例程亦覆盖；无命中/重名不写、不猜）；
② gateway routines 创建 create_plan 例程：能确证先写入 plan_steps；
③ POST /v1/plans 顶层 bot_id 整计划派活：确证后填空步骤，
   确证不了 422 明示。步骤显式 bot_id 不被覆盖。
带 bot_id 步骤 blocked/resolved 事件为 mascot13b 既有，本文件验
写入后 blocked 真归属到该员工。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.avatar_state import AvatarState
from src.avatar_state_adapters import get_avatar_engine, reset_avatar_engine
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router as build_approvals_router
from src.gateway.plans import build_router as build_plans_router
from src.tasks.routines import (
    RoutineRunner,
    RoutineStore,
    resolve_agent_bot_id,
    stamp_plan_steps_bot_id,
)
from src.workbench.store import _reset_workbench_store, get_workbench_store
from src.workflow.engine import WorkflowRuntime

VIEWER = GoalViewer(principal="root", subtree=("root",), is_root=True)


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    _reset_workbench_store()
    reset_avatar_engine()
    yield tmp_path
    reset_avatar_engine()
    _reset_workbench_store()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _bot(name, owner="root"):
    return get_workbench_store().create_bot(owner, {"name": name})


def _client():
    app = FastAPI()
    app.include_router(build_plans_router(lambda: VIEWER))
    app.include_router(build_approvals_router(lambda: VIEWER))
    return TestClient(app)


def test_resolve_agent_bot_id_only_when_confirmed(env):
    bot = _bot("小研")
    _bot("重名")
    _bot("重名")
    assert resolve_agent_bot_id(bot["id"], "root") == bot["id"]
    assert resolve_agent_bot_id("小研", "root") == bot["id"]
    # 无命中 / 重名 / 空 / 跨 owner：不能确证，回空不猜。
    assert resolve_agent_bot_id("不存在", "root") == ""
    assert resolve_agent_bot_id("重名", "root") == ""
    assert resolve_agent_bot_id("", "root") == ""
    assert resolve_agent_bot_id(bot["id"], "someone-else") == ""
    # stamp 只填空位，不覆盖步骤显式 bot_id。
    steps = [{"bot_id": ""}, {"bot_id": "explicit"}, {}]
    stamp_plan_steps_bot_id(steps, bot["id"])
    assert [s["bot_id"] for s in steps] == [bot["id"], "explicit", bot["id"]]


def test_plan_create_top_level_bot_id_stamps_and_blocked_emits(env):
    bot = _bot("派活员工")
    client = _client()
    created = client.post("/v1/plans", json={
        "title": "live 计划", "goal": "验证写入方", "bot_id": "派活员工",
        "steps": [
            {"title": "查", "what": "查", "assignee": "researcher"},
            {"title": "写", "what": "写", "assignee": "coder",
             "bot_id": "explicit-bot"},
        ]})
    assert created.status_code == 201, created.text
    plan = created.json()["plan"]
    assert plan["steps"][0]["bot_id"] == bot["id"]
    assert plan["steps"][1]["bot_id"] == "explicit-bot"
    plan_id = plan["plan_id"]
    assert client.post(f"/v1/plans/{plan_id}/submit").status_code == 200
    assert client.post(f"/v1/plans/{plan_id}/approve",
                       json={}).status_code == 200
    assert client.post(f"/v1/plans/{plan_id}/start").status_code == 200
    resp = client.post(f"/v1/plans/{plan_id}/steps/1/status",
                       json={"status": "blocked", "note": "缺名单"})
    assert resp.status_code == 200, resp.text
    snap = get_avatar_engine().snapshot(bot["id"])
    assert snap.state is AvatarState.BLOCKED
    assert [t["task_id"] for t in snap.blocked_tasks] == [
        f"plan:{plan_id}:step:1"]


def test_plan_create_unknown_bot_id_422_not_silent(env):
    _bot("真员工")
    client = _client()
    resp = client.post("/v1/plans", json={
        "title": "t", "goal": "g", "bot_id": "查无此人",
        "steps": [{"title": "查", "what": "查", "assignee": "captain"}]})
    assert resp.status_code == 422, resp.text
    assert resp.json()["detail"]["code"] == "unknown_bot"
    # 不带 bot_id 仍可建（未派给具体员工），步骤 bot_id 保持空。
    resp = client.post("/v1/plans", json={
        "title": "t", "goal": "g",
        "steps": [{"title": "查", "what": "查", "assignee": "captain"}]})
    assert resp.status_code == 201, resp.text
    assert resp.json()["plan"]["steps"][0]["bot_id"] == ""


def _routine(env, agent_bot):
    store = RoutineStore(str(env / "routines.db"))
    routine = store.create_routine(
        name="建计划例程", owner_account_id="root", created_by="root",
        trigger_type="schedule", schedule="0 9 * * *",
        timezone_name="Asia/Shanghai", action_kind="create_plan", action_text="",
        plan_title="例程计划", plan_goal="g", agent_bot=agent_bot,
        plan_steps=[{"title": "查", "what": "查", "assignee": "researcher"}])
    return store, routine


def test_routine_create_plan_stamps_confirmed_agent_bot(env):
    bot = _bot("例程员工")
    store, routine = _routine(env, "例程员工")  # 存量口径：名字确证
    record = RoutineRunner(store).run_once(routine, trigger="manual")
    assert record["status"] in ("success", "succeeded", "completed", "ok"), record
    plan = store_module.get_workflow_store().get_plan(record["plan_id"])
    assert plan["steps"][0]["bot_id"] == bot["id"]


def test_routine_create_plan_unconfirmed_agent_bot_stays_empty(env):
    store, routine = _routine(env, "不存在的员工")
    record = RoutineRunner(store).run_once(routine, trigger="manual")
    plan = store_module.get_workflow_store().get_plan(record["plan_id"])
    assert plan["steps"][0]["bot_id"] == ""
