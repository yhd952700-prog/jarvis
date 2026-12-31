"""派任务复验（assign-fix 4ee56160b 独立复核，2026-12-26）。

原修复测覆盖：Bot id 派活 409 试用期 -> 批准 -> 201、未知 404、
归档 409。本文件补原测未覆盖面：假审批号不放行、重复派活不重复
建执行员工、不可见 Bot 与未知同 404、同名旧员工身份冲突 fail-closed。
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


def _create_bot(client, auth_headers, name):
    resp = client.post(
        "/v1/workbench/bots",
        json={"name": name, "job": "处理客户询盘"},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["bot"]


def _assign_approved(client, auth_headers, bot_id, instruction):
    payload = {"agent_id": bot_id, "instruction": instruction,
               "background": False}
    resp = client.post("/v1/goals/assign", json=payload, headers=auth_headers)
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
    return resp


def test_bogus_approval_no_bypass_and_repeat_dispatch_single_employee(
        http_env, auth_headers):
    client, _ = http_env
    bot = _create_bot(client, auth_headers, "复验成员")
    payload = {"agent_id": bot["id"],
               "instruction": "python: result = 2+2", "background": False}
    resp = client.post("/v1/goals/assign", json=payload, headers=auth_headers)
    # 新 Bot 试用期件件必审：首派必 409 明示审批号。
    assert resp.status_code == 409, resp.text
    # 假审批号绝不放行试用期门。
    bogus = dict(payload, probation_approval_id="apr_000000000000")
    resp_bogus = client.post(
        "/v1/goals/assign", json=bogus, headers=auth_headers)
    assert resp_bogus.status_code == 409, resp_bogus.text
    resp = _assign_approved(
        client, auth_headers, bot["id"], "python: result = 2+2")
    assert resp.status_code == 201, resp.text
    assert resp.json()["assigned_employee_id"] == bot["id"]
    # 重复派活：同一执行员工，不重复建人。
    resp2 = _assign_approved(
        client, auth_headers, bot["id"], "python: result = 3+3")
    assert resp2.status_code == 201, resp2.text
    assert resp2.json()["assigned_employee_id"] == bot["id"]
    mgr = AIStateManager()
    rows = [r for r in mgr._store().list_summaries()
            if str(r.get("employee_id") or "") == bot["id"]]
    assert len(rows) == 1, rows


def test_invisible_bot_404_and_same_name_legacy_conflict_fail_closed(
        http_env, auth_headers):
    client, store = http_env
    # 不可见：别人的 Bot 与未知 id 同一 404，不暴露存在。
    other = store.create_bot(
        "other-human", {"name": "他人成员", "job": "处理询盘"})
    resp = client.post(
        "/v1/goals/assign",
        json={"agent_id": other["id"], "instruction": "整理日报"},
        headers=auth_headers,
    )
    assert resp.status_code == 404, resp.text
    # 同名旧员工稳定 id 不同：身份冲突 fail-closed，不自动合并派给旧人。
    mgr = AIStateManager()
    mgr.hire_employee("冲突成员", role_description="旧员工")
    bot = _create_bot(client, auth_headers, "冲突成员")
    resp = client.post(
        "/v1/goals/assign",
        json={"agent_id": bot["id"], "instruction": "整理日报"},
        headers=auth_headers,
    )
    assert resp.status_code == 404, resp.text
