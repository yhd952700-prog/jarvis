"""吉祥物 mascot13b：补上批诚实缺口。

① material-supplied 前端按钮（adapter supplyMaterial + 控制台受阻区，
   桌面/手机同源 consoleHTML；waiting_on=Hughes 才出按钮；not_waiting/
   报错明示不冒充成功）；
② plans 步骤 blocked 归属：assignee 固定角色/created_by 不能确证员工，
   无 bot_id 不发事件；步骤自带 bot_id 才发 blocked/resolved 同 task_id；
③ 13 状态徽标/原因行 headless 目检在截图（JOURNAL-mascot13b），
   这里只做静态接线断言。
"""

from __future__ import annotations

import pathlib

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
from src.workflow.engine import WorkflowRuntime

ROOT = pathlib.Path(__file__).resolve().parents[1]
from _ui2_adapter import adapter_text as _adapter_text
VIEWER = GoalViewer(principal="root", subtree=("root",), is_root=True)


@pytest.fixture
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow_13b.db"))
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    engine_module._runtime = WorkflowRuntime(
        store=store_module.get_workflow_store(), bridge=None)
    reset_avatar_engine()
    yield
    reset_avatar_engine()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


def _client():
    app = FastAPI()
    app.include_router(build_plans_router(lambda: VIEWER))
    app.include_router(build_approvals_router(lambda: VIEWER))
    return TestClient(app)


def _running_plan(client, steps):
    created = client.post("/v1/plans", json={
        "title": "13b 计划", "goal": "验证步骤受阻归属", "steps": steps})
    assert created.status_code == 201, created.text
    plan_id = created.json()["plan"]["plan_id"]
    assert client.post(f"/v1/plans/{plan_id}/submit").status_code == 200
    assert client.post(f"/v1/plans/{plan_id}/approve",
                       json={}).status_code == 200
    assert client.post(f"/v1/plans/{plan_id}/start").status_code == 200
    return plan_id


def _step(client, plan_id, n, status, note=""):
    resp = client.post(f"/v1/plans/{plan_id}/steps/{n}/status",
                       json={"status": status, "note": note})
    assert resp.status_code == 200, resp.text
    return resp.json()["plan"]


# ── ② plans 步骤 blocked 归属 ─────────────────────────────────────────

def test_plan_step_blocked_with_bot_id_emits_and_resolves(env):
    client = _client()
    plan_id = _running_plan(client, [{
        "title": "查数据", "what": "查", "assignee": "researcher",
        "risk": "low", "bot_id": "bot-13b",
    }])
    plan = _step(client, plan_id, 1, "blocked", note="缺客户名单")
    # bot_id 透传落库（校验器白名单不再剥掉）。
    assert plan["steps"][0]["bot_id"] == "bot-13b"
    snap = get_avatar_engine().snapshot("bot-13b")
    assert snap.state is AvatarState.BLOCKED
    assert [t["task_id"] for t in snap.blocked_tasks] == [
        f"plan:{plan_id}:step:1"]
    assert snap.blocked_tasks[0]["reason"] == "缺客户名单"
    # 与 a2b 缺材料 waiting_on=Hughes 区分，不冒充补材料入口。
    assert snap.blocked_tasks[0]["waiting_on"] == "Hughes 回话"
    # 离开 blocked（继续）同 task_id 解除。
    _step(client, plan_id, 1, "running")
    snap = get_avatar_engine().snapshot("bot-13b")
    assert snap.state is not AvatarState.BLOCKED
    assert snap.blocked_tasks == ()


def test_plan_step_blocked_without_bot_id_emits_nothing(env):
    """只有 assignee 固定角色：不能确证员工，保持不发、不猜。"""
    client = _client()
    plan_id = _running_plan(client, [{
        "title": "查数据", "what": "查", "assignee": "captain",
        "risk": "low",
    }])
    plan = _step(client, plan_id, 1, "blocked", note="等回话")
    assert plan["steps"][0]["bot_id"] == ""
    engine = get_avatar_engine()
    for guess in ("captain", "jarvis", "root"):
        snap = engine.snapshot(guess)
        assert snap.blocked_tasks == (), guess
        assert snap.state is not AvatarState.BLOCKED, guess
    _step(client, plan_id, 1, "skipped")  # 解除路径同样不发、不报错


def test_plan_cancel_resolves_blocked_bot_step(env):
    client = _client()
    plan_id = _running_plan(client, [{
        "title": "写报告", "what": "写", "assignee": "coder",
        "risk": "low", "bot_id": "bot-cancel",
    }])
    _step(client, plan_id, 1, "blocked", note="等确认")
    assert get_avatar_engine().snapshot("bot-cancel").blocked_tasks
    resp = client.post(f"/v1/plans/{plan_id}/cancel", json={})
    assert resp.status_code == 200, resp.text
    snap = get_avatar_engine().snapshot("bot-cancel")
    assert snap.blocked_tasks == ()
    assert snap.state is not AvatarState.BLOCKED


def test_routine_plan_steps_keep_bot_id():
    from src.tasks.routines import validate_plan_steps

    steps = validate_plan_steps([{
        "title": "t", "what": "w", "assignee": "organizer",
        "bot_id": " bot-r ",
    }])
    assert steps[0]["bot_id"] == "bot-r"


# ── ① material-supplied 前端接线（静态断言，目检见截图） ─────────────

def test_frontend_material_supplied_wiring():
    adapter = _adapter_text()  # index 内嵌段（F-02）
    assert '"/v1/tasks/" + enc(needId(taskId, "任务 ID"))' in adapter
    assert '"/material-supplied"' in adapter
    assert "supplyMaterial: supplyMaterial" in adapter

    html = (ROOT / "ui2-workbench" / "index.html").read_text(encoding="utf-8")
    # ci-i: blocked/waiting sections render in computer-island
    # (desktop + mobile same component), snapshot assembled in host.
    comp = (ROOT / "frontend/src/workbench/computer-island.tsx") \
        .read_text(encoding="utf-8")
    assert "snap.blocked.map" in comp and "snap.waiting.map" in comp
    assert comp.index("snap.waiting.map") < comp.index("snap.blocked.map")
    # 只有缺材料语义（waiting_on=Hughes）才出补材料按钮。
    assert 't.waiting_on==="Hughes"&&t.task_id' in html
    assert "onSupplyMaterial(t.taskId)" in comp
    assert "onSupplyMaterial(t.taskId)}>继续</button>" in comp  # ci55 short label, wiring same
    assert "不是等补材料，补齐入口不适用" in comp
    # 成功/not_waiting/报错三路明示，不冒充成功、不本地清受阻态。
    assert 'r.status==="material_supplied"' in html
    assert "补材料未生效：" in html
    assert "补材料失败：" in html
    assert "JarvisAdapter.supplyMaterial(taskId,e.id)" in html  # ci-i
