"""用量汇总端点（``/v1/usage``）回归。

覆盖：汇总总量与分模型、每任务成本、分页、未知模型价格处理
（费用 null + ``unknown_price``，不崩、不编造成本）、空数据、
``days`` 窗口、成员视角只看自己。

夹具沿用 ``test_account_usage_events.py`` 的模式：临时库 +
``record_usage`` 造行 + monkeypatch ``_price_table`` 固定定价。
"""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway import account_usage
from src.gateway.ai_management import GoalViewer
from src.gateway.usage_summary import build_router


@pytest.fixture()
def usage_db(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_ACCOUNT_USAGE_DB", str(tmp_path / "usage.sqlite3"))
    account_usage._initialised.clear()
    yield
    account_usage._initialised.clear()


@pytest.fixture()
def priced(monkeypatch):
    """把已定价模型固定为 10 元 / 1K token；未定价模型仍不在表里。"""
    monkeypatch.setattr(
        account_usage,
        "_price_table",
        lambda models: {"priced-model": 10.0}
        if "priced-model" in list(models)
        else {},
    )


def _seed() -> None:
    rows = [
        # 目标执行行：correlation_id 带 :task: 后缀，session 为 goal:<id>。
        ("root1", "root1", "priced-model", 200, 40, "goal:g1", "goal:g1:task:task-a:1"),
        ("root1", "root1", "priced-model", 100, 20, "goal:g1", "goal:g1:task:task-a:2"),
        ("root1", "root1", "priced-model", 50, 10, "goal:g1", "goal:g1:task:task-b"),
        # 聊天行：按 session_id 归组。
        ("child_a", "child_a", "unpriced-model", 30, 6, "sess-1", "corr-chat-1"),
        ("child_a", "child_a", "priced-model", 100, 0, "sess-2", "corr-chat-2"),
    ]
    for actor, owner, model, tokens_in, tokens_out, session_id, correlation in rows:
        assert account_usage.record_usage(
            actor=actor,
            key_owner=owner,
            model=model,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            session_id=session_id,
            correlation_id=correlation,
            estimated=False,
        )


def _client(viewer):
    app = FastAPI()
    app.include_router(build_router(viewer_dependency=lambda: viewer))
    return TestClient(app)


@pytest.fixture()
def root_client():
    viewer = GoalViewer(
        principal="root1", subtree=("root1", "child_a"), is_root=True
    )
    return _client(viewer)


@pytest.fixture()
def member_client():
    viewer = GoalViewer(principal="child_a", subtree=("child_a",), is_root=False)
    return _client(viewer)


def test_summary_totals_and_by_model(usage_db, priced, root_client):
    _seed()
    response = root_client.get("/v1/usage/summary")
    assert response.status_code == 200
    body = response.json()
    assert body["calls"] == 5
    assert body["tokens_in"] == 480
    assert body["tokens_out"] == 76
    assert body["total_tokens"] == 556
    # 已定价合计：task-a 360 token -> 3.6，task-b 60 -> 0.6，sess-2 100 -> 1.0。
    assert body["cost"] == 5.2
    assert body["cost_complete"] is False
    assert body["unknown_models"] == ["unpriced-model"]
    models = {entry["model"]: entry for entry in body["by_model"]}
    assert models["priced-model"]["cost"] == 5.2
    assert models["priced-model"]["tokens_in"] == 450
    assert models["unpriced-model"]["cost"] is None
    assert models["unpriced-model"]["pricing_status"] == "unknown"


def test_summary_by_task_and_by_bot(usage_db, priced, root_client):
    _seed()
    body = root_client.get("/v1/usage/summary").json()
    tasks = {entry["task_id"]: entry for entry in body["by_task"]}
    assert set(tasks) == {"task-a", "task-b", "sess-1", "sess-2"}
    task_a = tasks["task-a"]
    assert task_a["calls"] == 2
    assert task_a["tokens_in"] == 300
    assert task_a["tokens_out"] == 60
    assert task_a["total_tokens"] == 360
    assert task_a["cost"] == 3.6
    assert task_a["pricing_status"] == "priced"
    assert task_a["source"] == "correlation_task"
    assert task_a["model"] == "priced-model"
    assert tasks["sess-1"]["source"] == "chat_session"
    assert tasks["sess-1"]["cost"] is None
    assert tasks["sess-1"]["pricing_status"] == "unknown_price"
    assert tasks["sess-1"]["unknown_models"] == ["unpriced-model"]
    bots = {entry["bot_id"]: entry for entry in body["by_bot"]}
    assert bots["root1"]["calls"] == 3
    assert bots["root1"]["cost"] == 4.2
    assert bots["child_a"]["calls"] == 2
    assert bots["child_a"]["cost"] is None


def test_by_task_pagination(usage_db, priced, root_client):
    _seed()
    page1 = root_client.get("/v1/usage/by-task?limit=2&offset=0").json()
    assert page1["total"] == 4
    assert page1["count"] == 2
    assert page1["has_more"] is True
    # 费用降序：task-a 3.6、sess-2 1.0 在前；未定价组沉底。
    assert [entry["task_id"] for entry in page1["tasks"]] == ["task-a", "sess-2"]
    page2 = root_client.get("/v1/usage/by-task?limit=2&offset=2").json()
    assert page2["count"] == 2
    assert page2["has_more"] is False
    assert [entry["task_id"] for entry in page2["tasks"]] == ["task-b", "sess-1"]
    assert {entry["task_id"] for entry in page1["tasks"]} .isdisjoint(
        {entry["task_id"] for entry in page2["tasks"]}
    )


def test_unknown_price_never_invented_as_zero(usage_db, priced, root_client):
    _seed()
    body = root_client.get("/v1/usage/by-task").json()
    sess1 = next(entry for entry in body["tasks"] if entry["task_id"] == "sess-1")
    assert sess1["cost"] is None, "未定价模型不能按 0 元展示"
    assert sess1["pricing_status"] == "unknown_price"
    assert sess1["cost_known_part"] == 0.0
    summary = root_client.get("/v1/usage/summary").json()
    assert summary["cost"] == 5.2, "合计只含已定价部分"
    assert summary["cost_complete"] is False


def test_empty_ledger(usage_db, priced, root_client):
    summary = root_client.get("/v1/usage/summary").json()
    assert summary["calls"] == 0
    assert summary["tokens_in"] == 0
    assert summary["tokens_out"] == 0
    assert summary["total_tokens"] == 0
    assert summary["cost"] == 0.0
    assert summary["cost_complete"] is True
    assert summary["unknown_models"] == []
    assert summary["by_model"] == []
    assert summary["by_task"] == []
    assert summary["by_bot"] == []
    by_task = root_client.get("/v1/usage/by-task").json()
    assert by_task["total"] == 0
    assert by_task["tasks"] == []
    assert by_task["has_more"] is False


def test_days_window_excludes_old_rows(usage_db, priced, root_client):
    _seed()
    with account_usage._lock, account_usage._connect() as connection:
        connection.execute(
            "UPDATE account_usage_events SET created_at=? WHERE correlation_id=?",
            ("2020-01-01T00:00:00+00:00", "corr-chat-2"),
        )
        connection.commit()
    summary = root_client.get("/v1/usage/summary?days=30").json()
    assert summary["calls"] == 4
    assert summary["tokens_in"] == 380
    assert "sess-2" not in {entry["task_id"] for entry in summary["by_task"]}
    full = root_client.get("/v1/usage/summary").json()
    assert full["calls"] == 5


def test_member_view_only_own_actor_rows(usage_db, priced, member_client):
    _seed()
    summary = member_client.get("/v1/usage/summary").json()
    assert summary["scope"] == "self"
    assert summary["calls"] == 2
    assert summary["tokens_in"] == 130
    assert summary["cost"] == 1.0
    assert summary["cost_complete"] is False
    assert {entry["task_id"] for entry in summary["by_task"]} == {"sess-1", "sess-2"}
