"""R2 安全轨修复一（#27-4）：审批详情富集必须带 reversibility 明示。

根因：``src/gateway/approvals.py`` 的 ``_enrich`` 只补 remaining_seconds
与 run 信息，机主批准时看不到动作可否反悔。分类结论以误批补救表为准
（closing/security/r2/results/remedy-table-27-4.md）：桌面动作与消息
发送不可撤、数据写入仅整包备份级可撤（部分可撤）、主机命令按不可逆
口径；未知类别 fail-closed 按不可撤销明示。

本文件可证伪：未修复代码上每条断言都因缺 reversibility 字段而 RED。
"""
from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

import src.workflow.engine as engine_module
import src.workflow.scheduler as scheduler_module
import src.workflow.store as store_module
from src.gateway.ai_management import GoalViewer
from src.gateway.approvals import build_router as build_approvals_router
from src.gateway.approvals import classify_reversibility
from src.workflow.engine import WorkflowRuntime


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("LIUHAO_WORKFLOW_DB", str(tmp_path / "workflow_rev.db"))
    monkeypatch.setenv("LIUHAO_WORKFLOW_SCHEDULER", "0")
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    runtime = WorkflowRuntime(store=store_module.get_workflow_store(), bridge=None)
    engine_module._runtime = runtime
    yield {"store": store_module.get_workflow_store()}
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    store_module.reset_workflow_stores()


ROOT = GoalViewer(principal="root", subtree=("root",), is_root=True)


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(build_approvals_router(lambda: ROOT))
    return TestClient(app)


def _make_approval(store, *, title, operation, kind="workflow"):
    return store.create_approval(
        run_id="",
        step_id="",
        node_id="",
        def_id="adhoc",
        title=title,
        operation=operation,
        reason="",
        approvers=["root"],
        submitted_by="root",
        owner_account_id="root",
        timeout_seconds=1800,
        kind=kind,
        action_text=operation,
    )


def _detail(client, approval_id):
    response = client.get(f"/v1/approvals/{approval_id}")
    assert response.status_code == 200, response.text
    return response.json()["approval"]


# ── HTTP 富集：字段存在性 + 分类正确性 ──────────────────────────

def test_desktop_action_is_irreversible(env):
    approval = _make_approval(
        env["store"], title="桌面操作确认", operation="在桌面上点击按钮并打开窗口操作面板"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "desktop"
    assert rev["level"] == "irreversible"
    assert rev["label"] == "不可撤销"
    assert rev["remedy"]


def test_message_send_is_irreversible(env):
    approval = _make_approval(
        env["store"], title="发送确认", operation="通过渠道发送消息给客户"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "message_send"
    assert rev["level"] == "irreversible"
    assert rev["label"] == "不可撤销"


def test_data_write_is_partially_reversible(env):
    approval = _make_approval(
        env["store"], title="写入确认", operation="把技能文件写入数据目录"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "data_write"
    assert rev["level"] == "partially_reversible"
    assert rev["label"] == "部分可撤"
    assert "备份" in rev["remedy"]


def test_host_command_is_irreversible(env):
    approval = _make_approval(
        env["store"], title="命令确认", operation="在主机上执行命令清理缓存"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "host_command"
    assert rev["level"] == "irreversible"


def test_read_only_is_reversible(env):
    approval = _make_approval(
        env["store"], title="查看确认", operation="查看本月用量报表"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "read_only"
    assert rev["level"] == "reversible"


def test_unknown_category_fails_closed(env):
    approval = _make_approval(
        env["store"], title="例行确认事项", operation="按计划继续下一步"
    )
    with _client() as client:
        rev = _detail(client, approval["approval_id"])["reversibility"]
    assert rev["category"] == "unknown"
    assert rev["level"] == "irreversible"
    assert rev["label"] == "不可撤销"


def test_list_enrichment_also_carries_reversibility(env):
    _make_approval(env["store"], title="发送确认", operation="通过渠道发送消息给客户")
    with _client() as client:
        items = client.get("/v1/approvals", params={"status": "pending"}).json()["approvals"]
    assert items and all("reversibility" in item for item in items)
    assert items[0]["reversibility"]["level"] == "irreversible"


def test_action_card_carries_reversibility(env):
    card = env["store"].create_action_card(
        title="危险动作",
        action_text="在桌面上点击删除按钮",
        targets=["桌面图标"],
        risk_note="",
        impact="",
        consequence="",
        proposer="jarvis",
        source="user_said",
        submitted_by="root",
        owner_account_id="root",
    )
    with _client() as client:
        rev = _detail(client, card["approval_id"])["reversibility"]
    assert rev["level"] == "irreversible"
    assert rev["label"] == "不可撤销"


# ── 分类函数单测 ────────────────────────────────────────────────

def test_classify_unknown_defaults_irreversible():
    rev = classify_reversibility({"title": "事项", "operation": "继续处理"})
    assert rev["category"] == "unknown"
    assert rev["level"] == "irreversible"


def test_classify_respects_explicit_reversibility():
    rev = classify_reversibility(
        {
            "title": "事项",
            "operation": "继续处理",
            "reversibility": {
                "level": "partially_reversible",
                "category": "data_write",
                "remedy": "可用整包备份恢复。",
            },
        }
    )
    assert rev["level"] == "partially_reversible"
    assert rev["remedy"] == "可用整包备份恢复。"
