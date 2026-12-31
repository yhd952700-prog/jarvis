"""v1.0 301 审批限额 + 302 自动选模型。

覆盖：
* 301：例程费用上限（建/改/清）、本期花费视图、到点超限跳过（运行记录
  可见）、成本算不出时不强制；网关 create/PATCH/GET spend；per-bot
  PUT /{name}/budget 端点行为不变。
* 302：auto-pick light→便宜 / hard→默认最强、价格未知时节省为 null +
  「未知价」（永不报 0）、开关读写；网关 POST /api/v2/model-hub/auto-pick 与
  GET/PUT /api/v2/model-hub/auto-pick/settings。
"""

from __future__ import annotations

import os
import tempfile
import time

os.environ.setdefault("JARVIS_WORKSPACE_ROOT", tempfile.mkdtemp(prefix="jarvis-v10-g3-"))

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.tasks.routines as R
from src.ai import auto_pick
from src.ai.auto_pick import (
    auto_pick_enabled,
    get_auto_pick_settings,
    pick_model,
    set_auto_pick_settings,
)
from src.gateway.ai_management import GoalViewer
from src.gateway.routines import build_router as build_routines_router
from src.tasks.routines import (
    RoutineError,
    RoutineRunner,
    RoutineStore,
    reset_routine_store,
    routine_spend,
)

CHEAP = {"model_id": "cheap-1", "model_name": "cheap-model", "price_per_1k_tokens": 0.0004}
STRONG = {"model_id": "strong-1", "model_name": "strong-model", "price_per_1k_tokens": 0.005}
UNPRICED = {"model_id": "x-1", "model_name": "x-model", "price_per_1k_tokens": None}


# ─── 301：存储层 ─────────────────────────────────────────────


@pytest.fixture()
def store(tmp_path):
    s = RoutineStore(db_path=str(tmp_path / "routines.db"))
    yield s
    s.close()


@pytest.fixture()
def priced(monkeypatch):
    """默认模型价固定 0.01 / 1K token（测试接缝，不动价目文件）。"""
    monkeypatch.setattr(R, "_routine_cost_price_per_1k", lambda: 0.01)


def _mk(store, *, cost_limit=None, cost_period="day", name="晨报"):
    return store.create_routine(
        name=name, owner_account_id="boss", created_by="boss",
        trigger_type="schedule", schedule="0 9 * * *", timezone_name="UTC",
        action_kind="chat_message", action_text="汇总待办", plan_title="",
        plan_goal="", plan_steps=[],
        cost_limit=cost_limit, cost_period=cost_period,
    )


def test_routine_cost_limit_create_update_clear(store):
    r = _mk(store, cost_limit=0.05, cost_period="week")
    assert r["cost_limit"] == 0.05
    assert r["cost_period"] == "week"
    updated = store.update_routine_details(r["routine_id"], cost_limit=0.02)
    assert updated["cost_limit"] == 0.02
    assert updated["cost_period"] == "week"  # 只改上限，周期不动
    cleared = store.update_routine_details(r["routine_id"], cost_limit=None)
    assert cleared["cost_limit"] is None
    # 未传 cost_limit 时不动（哨兵区分「未传」与「显式清上限」）。
    kept = store.update_routine_details(r["routine_id"], name="晚报")
    assert kept["cost_limit"] is None and kept["name"] == "晚报"


def test_routine_cost_validation(store):
    with pytest.raises(RoutineError):
        _mk(store, cost_period="year")
    with pytest.raises(RoutineError):
        _mk(store, cost_limit=-1)
    r = _mk(store)
    with pytest.raises(RoutineError):
        store.update_routine_details(r["routine_id"], cost_limit=-0.5)
    with pytest.raises(RoutineError):
        store.update_routine_details(r["routine_id"], cost_period="hour")


def test_routine_spend_view(store, priced):
    r = _mk(store, cost_limit=0.005)
    now = time.time()
    store.record_run(routine_id=r["routine_id"], trigger="manual", reason="x",
                     status="success", result_text="ok", tokens_used=300,
                     started_at=now, ended_at=now)
    store.record_run(routine_id=r["routine_id"], trigger="manual", reason="x",
                     status="success", result_text="ok", tokens_used=200,
                     started_at=now - 48 * 3600, ended_at=now - 48 * 3600)  # 昨天，不计入
    view = routine_spend(store, store.get_routine(r["routine_id"]))
    assert view["tokens_used"] == 300
    assert view["estimated_cost_usd"] == pytest.approx(0.003)
    assert view["cost_complete"] is True
    assert view["exceeded"] is False
    assert view["cost_limit"] == 0.005


def test_routine_spend_unpriced_means_unknown_not_zero(store, monkeypatch):
    """默认模型未定价 → cost=None + 未知说明，exceeded=False（绝不按 0 元判未超）。"""
    monkeypatch.setattr(R, "_routine_cost_price_per_1k", lambda: None)
    r = _mk(store, cost_limit=0.000001)
    now = time.time()
    store.record_run(routine_id=r["routine_id"], trigger="manual", reason="x",
                     status="success", result_text="ok", tokens_used=100000,
                     started_at=now, ended_at=now)
    view = routine_spend(store, store.get_routine(r["routine_id"]))
    assert view["estimated_cost_usd"] is None
    assert view["cost_complete"] is False
    assert view["exceeded"] is False
    assert "无法完全核算" in view["note"]


def _noon_utc_today() -> float:
    """当天 12:00 UTC（执行窗口 08:00-22:00 UTC 内）：触发时刻钉死在窗口内，
    不再随真实墙钟落到窗口外。"""
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).replace(
        hour=12, minute=0, second=0, microsecond=0
    ).timestamp()


def _due_routine(store, routine_id: str, *, seconds_ago: float = 60.0, now=None) -> dict:
    """把下次到点拨到过去（只错过一次 → catch_up_once，不触发跳过规则）。

    ``now`` 为触发时刻基底：到点 = 基底 - 60s，触发 = 基底，错过 60s ≤
    周期 86400s×1.5 → catch_up_once；基底取当天正午 UTC，窗口内触发，
    spend 记账仍在同一 UTC 日内。
    """
    base = float(now) if now is not None else time.time()
    routine = store.get_routine(routine_id)
    assert routine is not None
    store.update_routine(routine_id, next_run_at=base - seconds_ago)
    return store.get_routine(routine_id)


def test_routine_cap_skip_records_run(store, priced, monkeypatch):
    """超限：到点跳过，不执行，skip 记录进 runs（reason 写明已用/上限）。"""
    monkeypatch.setattr(R, "notify_chat", lambda text: True)
    r = _mk(store, cost_limit=0.000001)
    noon = _noon_utc_today()
    # E24: 手动花费记录须在触发时刻（正午）之前——list_runs 按 started_at
    # 倒序，真实墙钟晚于正午时 runs[0] 会是这条手动记录而非 skip 记录。
    store.record_run(routine_id=r["routine_id"], trigger="manual", reason="x",
                     status="success", result_text="ok", tokens_used=1000,
                     started_at=noon - 3600, ended_at=noon - 3600)
    routine = _due_routine(store, r["routine_id"], now=noon)
    record = RoutineRunner(store)._fire_one(routine, noon)
    assert record is not None
    assert record["status"] == "skipped"
    assert "费用已超上限" in record["reason"]
    assert "0.01" in record["reason"]  # 已用约 0.01（1000 token × 0.01/1K）
    runs = store.list_runs(r["routine_id"])
    assert runs and runs[0]["run_id"] == record["run_id"]
    assert runs[0]["status"] == "skipped"


def test_routine_cap_not_exceeded_fires(store, priced, monkeypatch):
    """未超限：到点正常执行（notify_chat 打桩成功 → success，不是 skipped）。"""
    monkeypatch.setattr(R, "notify_chat", lambda text: True)
    r = _mk(store, cost_limit=100.0)
    noon = _noon_utc_today()
    routine = _due_routine(store, r["routine_id"], now=noon)
    record = RoutineRunner(store)._fire_one(routine, noon)
    assert record is not None
    assert record["status"] == "success"


# ─── 301：网关 ───────────────────────────────────────────────


@pytest.fixture()
def routines_client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ROUTINES_DB", str(tmp_path / "routines.db"))
    reset_routine_store()
    viewer = GoalViewer(principal="root1", subtree=("root1",), is_root=True)
    app = FastAPI()
    app.include_router(build_routines_router(viewer_dependency=lambda: viewer))
    with TestClient(app) as client:
        yield client
    reset_routine_store()


def test_routines_gateway_cost_fields(routines_client):
    c = routines_client
    created = c.post("/v1/routines", json={
        "name": "限额例程", "trigger_type": "schedule", "schedule": "0 9 * * *",
        "timezone": "UTC", "action_kind": "chat_message", "action_text": "hi",
        "cost_limit": 0.05, "cost_period": "week",
    })
    assert created.status_code == 201, created.text
    routine = created.json()["routine"]
    assert routine["cost_limit"] == 0.05
    assert routine["cost_period"] == "week"
    rid = routine["routine_id"]

    patched = c.patch(f"/v1/routines/{rid}", json={"cost_limit": 0.02})
    assert patched.status_code == 200, patched.text
    assert patched.json()["routine"]["cost_limit"] == 0.02

    cleared = c.patch(f"/v1/routines/{rid}", json={"cost_limit": None})
    assert cleared.status_code == 200, cleared.text
    assert cleared.json()["routine"]["cost_limit"] is None

    bad = c.patch(f"/v1/routines/{rid}", json={"cost_period": "year"})
    assert bad.status_code == 422

    got = c.get(f"/v1/routines/{rid}")
    assert got.status_code == 200, got.text
    body = got.json()
    assert body["spend"]["cost_limit"] is None
    assert body["spend"]["period"] == "week"
    assert body["spend"]["cost_complete"] in (True, False)


def test_routines_gateway_cap_skip_visible_in_runs(routines_client):
    """跳过记录经 GET /v1/routines/{id}/runs 可见（301 要求面）。"""
    c = routines_client
    created = c.post("/v1/routines", json={
        "name": "跳过可见", "trigger_type": "schedule", "schedule": "0 9 * * *",
        "timezone": "UTC", "action_kind": "chat_message", "action_text": "hi",
        "cost_limit": 0.000001,
    })
    assert created.status_code == 201, created.text
    rid = created.json()["routine"]["routine_id"]
    # 直接在库里记一条上限跳过（fire 口径见存储层测试），核对 runs 面透出。
    from src.tasks.routines import get_routine_store

    store = get_routine_store()
    now = time.time()
    store.record_run(routine_id=rid, trigger="schedule",
                     reason="定时到点（已跳过：费用已超上限（本期已用约 0.01 / 上限 1e-06，每天））",
                     status="skipped", result_text="到点但费用已超上限，没执行，不补跑。",
                     started_at=now, ended_at=now)
    runs = c.get(f"/v1/routines/{rid}/runs")
    assert runs.status_code == 200, runs.text
    items = runs.json()["runs"]
    assert len(items) == 1
    assert items[0]["status"] == "skipped"
    assert "费用已超上限" in items[0]["reason"]


# ─── 301：per-bot 上限端点行为不变 ───────────────────────────


def _auth_headers() -> dict:
    from src.security import get_jwt_handler

    token, _payload = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"}
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(autouse=True)
def _isolate_workspace(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    from src.gateway.ai_management import AIStateManager

    AIStateManager._instance = None
    yield


def test_employee_budget_put_still_sets_cost_limit():
    """PUT /v1/employees/{name}/budget 设费用上限的行为不变（OpsPage 设上限 UI 调它）。"""
    from src.gateway.main import get_app

    app = get_app()
    headers = _auth_headers()
    with TestClient(app) as c:
        put = c.put(
            "/v1/employees/jarvis-default/budget",
            json={"cost_limit": 5, "period": "day"},
            headers=headers,
        )
        assert put.status_code == 200, put.text
        assert put.json()["policy"]["cost_limit"] == 5
        got = c.get("/v1/employees/jarvis-default/budget", headers=headers)
        assert got.status_code == 200, got.text
        assert got.json()["policy"]["cost_limit"] == 5
        assert got.json()["policy"]["period"] == "day"


# ─── 302：auto_pick 服务 ─────────────────────────────────────


def test_auto_pick_light_cheapest_with_savings():
    out = pick_model("帮我把这句话翻译成英文", candidates=[CHEAP, STRONG], default_model=STRONG)
    assert out["difficulty"] == "light"
    assert out["model_id"] == "cheap-1"
    assert out["estimated_savings_usd"] is not None
    assert out["estimated_savings_usd"] > 0
    assert out["price_known"] is True
    assert "light" in out["reason"]


def test_auto_pick_hard_strongest_no_downgrade():
    out = pick_model(
        "请写一份详细的市场分析报告，包含竞争格局、定价策略与三年规划",
        candidates=[CHEAP, STRONG], default_model=STRONG,
    )
    assert out["difficulty"] == "hard"
    assert out["model_id"] == "strong-1"
    assert out["estimated_savings_usd"] == 0.0  # 选中即默认，无节省可报


def test_auto_pick_unknown_price_savings_null_never_zero():
    out = pick_model("翻译一下", candidates=[UNPRICED], default_model=UNPRICED)
    assert out["estimated_savings_usd"] is None
    assert out["price_known"] is False
    assert "未知价" in out["note"]


def test_auto_pick_no_candidates():
    out = pick_model("你好", candidates=[], default_model=None)
    assert out["model_id"] is None
    assert out["estimated_savings_usd"] is None


def test_auto_pick_settings_roundtrip(tmp_path):
    path = str(tmp_path / "auto_pick.json")
    assert auto_pick_enabled(path) is False
    assert get_auto_pick_settings(path) == {"enabled": False}
    assert set_auto_pick_settings(True, path) == {"enabled": True}
    assert auto_pick_enabled(path) is True
    assert set_auto_pick_settings(False, path) == {"enabled": False}


# ─── 302：网关 ───────────────────────────────────────────────


@pytest.fixture()
def models_client(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(
        auto_pick, "_discover_candidates", lambda: [dict(CHEAP), dict(STRONG)]
    )
    monkeypatch.setattr(
        auto_pick, "_discover_default",
        lambda candidates: dict(STRONG),
    )
    from src.gateway.model_hub_api import router as models_router

    app = FastAPI()
    app.include_router(models_router)
    with TestClient(app) as client:
        yield client


def test_models_auto_pick_endpoints(models_client):
    c = models_client
    headers = _auth_headers()
    picked = c.post("/api/v2/model-hub/auto-pick", json={"task_text": "帮我把这句话翻译成英文"},
                    headers=headers)
    assert picked.status_code == 200, picked.text
    body = picked.json()
    assert body["difficulty"] == "light"
    assert body["model_id"] == "cheap-1"
    assert body["estimated_savings_usd"] is not None and body["estimated_savings_usd"] > 0

    hard = c.post("/api/v2/model-hub/auto-pick",
                  json={"task_text": "请写一份详细的市场分析报告，包含竞争格局与三年规划"},
                  headers=headers)
    assert hard.status_code == 200, hard.text
    assert hard.json()["difficulty"] == "hard"
    assert hard.json()["model_id"] == "strong-1"

    settings = c.get("/api/v2/model-hub/auto-pick/settings", headers=headers)
    assert settings.status_code == 200, settings.text
    assert settings.json() == {"enabled": False}
    updated = c.put("/api/v2/model-hub/auto-pick/settings", json={"enabled": True},
                    headers=headers)
    assert updated.status_code == 200, updated.text
    assert updated.json() == {"enabled": True}
    assert c.get("/api/v2/model-hub/auto-pick/settings", headers=headers).json() == {"enabled": True}


def test_models_auto_pick_requires_auth(models_client):
    c = models_client
    assert c.post("/api/v2/model-hub/auto-pick", json={"task_text": "hi"}).status_code in (401, 403)
    assert c.get("/api/v2/model-hub/auto-pick/settings").status_code in (401, 403)
