"""派任务 404 修复（connected-audit 2026-12-26 缺陷 1）。

根因：统一派活表单传 workbench Bot id（``bot-*``，权威身份）给
``POST /v1/goals/assign`` 的 ``agent_id``，后端只在旧 employees
注册表里按 agent id（``<员工名>-a<i>``）查找，workbench 创建的
员工不在该表，恒 404、无任务落台账。

修复口径：assign 解析不到 agent 时，按 Bot id 解析 workbench
权威身份（viewer 子树可见才认），为其确保执行员工（employee_id
与 Bot id 同一稳定 id，identity_mapping 精确 ID 匹配），再走
既有指派链。未知/不可见 id 仍 404，归档 Bot 409，绝不换人。
"""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient

from src.gateway.ai_management import AIStateManager
from src.workbench.store import WorkbenchStore


@pytest.fixture
def auth_headers():
    from src.security import get_jwt_handler

    token, _ = get_jwt_handler().create_token(
        subject="test-human", metadata={"kind": "human", "scope": "L0"})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def http_env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    store = WorkbenchStore(str(tmp_path / "workbench.db"))
    monkeypatch.setattr("src.gateway.workbench.get_workbench_store", lambda: store)
    monkeypatch.setattr("src.workbench.store.get_workbench_store", lambda: store)
    AIStateManager._instance = None
    from src.gateway.main import get_app

    with TestClient(get_app()) as client:
        yield client, store
    AIStateManager._instance = None


def _create_bot(client, auth_headers, name="审计成员"):
    resp = client.post(
        "/v1/workbench/bots",
        json={"name": name, "job": "处理客户询盘"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["bot"]


def test_assign_workbench_bot_id_creates_task(http_env, auth_headers):
    client, _ = http_env
    bot = _create_bot(client, auth_headers)
    payload = {
        "agent_id": bot["id"],
        "instruction": "python: result = 1+1",
        "background": False,
    }
    resp = client.post("/v1/goals/assign", json=payload, headers=auth_headers)
    # 新 Bot 试用期件件必审（S3-1）：不再是 404 员工不存在，
    # 而是明示审批号的 409；批准后凭单重试同一派活。
    if resp.status_code == 409:
        match = re.search(r"apr_[0-9a-f]+", resp.text)
        assert match, resp.text
        approval_id = match.group(0)
        approved = client.post(
            f"/v1/gate-approvals/{approval_id}/approve",
            json={}, headers=auth_headers)
        assert approved.status_code == 200, approved.text
        payload["probation_approval_id"] = approval_id
        resp = client.post(
            "/v1/goals/assign", json=payload, headers=auth_headers)
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["assigned_employee"] == "审计成员"
    assert body["assigned_employee_id"] == bot["id"]
    assert body["tasks"], body


def test_assign_unknown_bot_id_still_404(http_env, auth_headers):
    client, _ = http_env
    resp = client.post(
        "/v1/goals/assign",
        json={"agent_id": "bot-000000000000", "instruction": "整理日报"},
        headers=auth_headers,
    )
    assert resp.status_code == 404, resp.text


def test_assign_archived_bot_is_409_not_silent(http_env, auth_headers):
    client, store = http_env
    bot = _create_bot(client, auth_headers, name="归档成员")
    store.set_bot_archived(["test-human"], bot["id"], True)
    resp = client.post(
        "/v1/goals/assign",
        json={"agent_id": bot["id"], "instruction": "整理日报"},
        headers=auth_headers,
    )
    assert resp.status_code == 409, resp.text
