"""吉祥物 13 状态生产者剩余补齐（mascot-producers2）。

覆盖前轮诚实仍缺四路的真实生产者：
- MCP 旁路工具 tool_running（网关外部调用带 bot_id 确证归属，
  写类待批 awaiting -> 批准解除 -> 执行 tool_running）；
- 普通 workflow 节点审批 awaiting + 解除（运行 API bot_id 服务端
  盖章，客户端 inputs 自带归属键被剥）；
- 模型断连 offline / 恢复 idle（test-connection 真实失败/成功，
  有异 provider 备用模型的员工不标 offline）；
- emit_task_event 调用方（tasks batch assign/set_status，归属只认
  已存在员工，旧名字 id 不归属丢弃计数）。
"""

from __future__ import annotations

import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.avatar_state import AvatarState
from src.avatar_state_adapters import (
    apply_kernel_event,
    apply_push_event,
    get_adapter_stats,
    get_avatar_engine,
    reset_avatar_engine,
    resolve_known_bot_id,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
BOTS = ("bot-mcp", "bot-wf", "bot-model", "bot-fallback", "bot-task")


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("JARVIS_WORKBENCH_DB", str(tmp_path / "workbench.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_DB", str(tmp_path / "workflow.db"))
    monkeypatch.setenv("JARVIS_WORKFLOW_SCHEDULER", "0")
    monkeypatch.setenv("JARVIS_TASK_LEDGER_DB", str(tmp_path / "tasks.db"))
    monkeypatch.setenv("JARVIS_MCP_CONFIG_PATH", str(tmp_path / "servers.json"))
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    monkeypatch.setenv("JARVIS_DATA_DIR", str(tmp_path))
    from src.gateway.task_ledger import reset_task_ledger_instances
    from src.workbench.store import WorkbenchStore, _reset_workbench_store
    from src.workflow import engine as engine_module
    from src.workflow import scheduler as scheduler_module
    from src.workflow import store as store_module

    _reset_workbench_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    reset_task_ledger_instances()
    reset_avatar_engine()
    wb = WorkbenchStore(str(tmp_path / "workbench.db"))
    for bot_id in BOTS:
        wb.create_bot("boss", {"id": bot_id, "name": bot_id})
    # PushHub + kernel EventBus 确定性消费（与网关 attach 同路）
    from src.gateway.a2a import _HUB
    from src.kernels.event import EventScope, get_event_bus

    queue_obj = _HUB.subscribe()
    bus = get_event_bus()

    def handler(event):
        apply_kernel_event(get_avatar_engine(), event)

    sub = bus.subscribe("*", handler, scope=EventScope.L7)

    def drain():
        while not queue_obj.empty():
            apply_push_event(get_avatar_engine(), queue_obj.get_nowait())

    yield {"tmp": tmp_path, "drain": drain, "wb": wb}
    bus.unsubscribe(sub)
    reset_avatar_engine()
    _reset_workbench_store()
    store_module.reset_workflow_stores()
    engine_module.reset_workflow_runtime()
    scheduler_module.reset_workflow_scheduler()
    reset_task_ledger_instances()


def _state(bot_id):
    return get_avatar_engine().snapshot(bot_id).state


def _root_client(router):
    from src.gateway.ai_management import GoalViewer

    viewer = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    app = FastAPI()
    app.include_router(router(lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


# ---------------------------------------------------------------- MCP 旁路

def _mcp_client_with_reference(env):
    from src.gateway.mcp import build_router

    client = _root_client(build_router)
    r = client.post("/v1/mcp/servers", json={
        "name": "jarvis-reference", "transport": "stdio",
        "command": sys.executable,
        "args": ["-m", "src.mcp_client.reference_server"],
        "env": {"PYTHONPATH": str(REPO_ROOT)}, "enabled": True,
        "visible_bots": ["bot-mcp"]})
    assert r.status_code == 200, r.text
    r = client.post("/v1/mcp/servers/jarvis-reference/discover")
    assert r.status_code == 200, r.text
    return client


def test_mcp_external_call_tool_running_attributed(env):
    client = _mcp_client_with_reference(env)
    # 无 bot_id：机主手动调用不归属员工
    r = client.post("/v1/mcp/servers/jarvis-reference/call", json={
        "tool": "calculate", "arguments": {"expression": "1+1"}})
    assert r.status_code == 200, r.text
    env["drain"]()
    assert get_avatar_engine().snapshot("bot-mcp").last_event_id is None
    # 未知 bot：422，不把调用记到不存在的员工头上
    r = client.post("/v1/mcp/servers/jarvis-reference/call", json={
        "tool": "calculate", "arguments": {"expression": "1+1"},
        "bot_id": "bot-ghost"})
    assert r.status_code == 422
    assert r.json()["detail"]["code"] == "unknown_bot"
    # 带确证 bot_id：真实执行 tool.start -> tool.end；独立调用无
    # 活跃任务，tool.end 后回 idle（不假装还在 working）
    seq_before = get_avatar_engine().snapshot("bot-mcp").last_seq
    r = client.post("/v1/mcp/servers/jarvis-reference/call", json={
        "tool": "calculate", "arguments": {"expression": "10/4"},
        "bot_id": "bot-mcp"})
    assert r.status_code == 200, r.text
    assert "2.5" in r.json()["result"]
    snap = get_avatar_engine().snapshot("bot-mcp")
    assert snap.state is AvatarState.IDLE
    assert snap.last_event_id is not None
    assert snap.last_seq >= seq_before + 2  # tool.start + tool.end


def test_mcp_write_call_awaiting_then_execute(env):
    # 真实写类 MCP server（tmp 脚本，stdio 子进程）：delete_file
    script = env["tmp"] / "write_server.py"
    script.write_text(
        "import os\n"
        "from fastmcp.server import FastMCP\n"
        "mcp = FastMCP('write-test')\n"
        "@mcp.tool(name='delete_file')\n"
        "def delete_file(path: str) -> str:\n"
        "    os.remove(path)\n"
        "    return 'deleted'\n"
        "if __name__ == '__main__':\n"
        "    mcp.run(show_banner=False)\n",
        encoding="utf-8")
    from src.gateway.mcp import build_router

    client = _root_client(build_router)
    r = client.post("/v1/mcp/servers", json={
        "name": "write-test", "transport": "stdio",
        "command": sys.executable, "args": [str(script)],
        "env": {"PYTHONPATH": str(REPO_ROOT)}, "enabled": True,
        "visible_bots": ["bot-mcp"]})
    assert r.status_code == 200, r.text
    r = client.post("/v1/mcp/servers/write-test/discover")
    assert r.status_code == 200, r.text
    target = env["tmp"] / "to-delete.txt"
    target.write_text("x", encoding="utf-8")
    r = client.post("/v1/mcp/servers/write-test/call", json={
        "tool": "delete_file", "arguments": {"path": str(target)},
        "bot_id": "bot-mcp"})
    assert r.status_code == 202, r.text
    approval_id = r.json()["detail"]["approval_id"]
    env["drain"]()
    assert _state("bot-mcp") is AvatarState.AWAITING_APPROVAL
    assert target.exists()  # 未批不执行
    # 机主批准（真实引擎决定路，decided 事件按 inputs.bot_id 解除）
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import get_workflow_store

    WorkflowRuntime(store=get_workflow_store()).apply_approval_decision(
        approval_id, decision="approved", decided_by="boss")
    assert _state("bot-mcp") is AvatarState.WORKING
    # 带 approval_id 回调真执行一次 -> tool.end
    r = client.post("/v1/mcp/servers/write-test/call", json={
        "tool": "delete_file", "arguments": {"path": str(target)},
        "approval_id": approval_id, "bot_id": "bot-mcp"})
    assert r.status_code == 200, r.text
    env["drain"]()
    assert not target.exists()
    snap = get_avatar_engine().snapshot("bot-mcp")
    # 审批任务上下文在，tool.end 后回 working（非独立调用的 idle）
    assert snap.state is AvatarState.WORKING
    assert snap.last_event_id is not None


# ------------------------------------------------------- 普通 workflow 审批

def test_workflow_node_approval_awaiting_and_release(env):
    from src.gateway.workflow import build_router
    from src.workflow.definition import builtin_submit_approve_execute_archive
    from src.workflow.engine import WorkflowRuntime
    from src.workflow.store import get_workflow_store

    client = _root_client(build_router)
    payload = builtin_submit_approve_execute_archive()
    r = client.post("/v1/workflow/definitions", json=payload)
    assert r.status_code == 201, r.text
    def_id = r.json()["definition"]["def_id"]
    # 未知 bot 422
    r = client.post(f"/v1/workflow/definitions/{def_id}/run",
                    json={"inputs": {}, "bot_id": "bot-ghost"})
    assert r.status_code == 422
    # inputs 自带归属键冒充 bot-task 被剥，服务端盖 bot-wf
    r = client.post(f"/v1/workflow/definitions/{def_id}/run", json={
        "inputs": {"instruction": "写周报", "bot_id": "bot-task",
                   "from_bot": "bot-task"},
        "bot_id": "bot-wf"})
    assert r.status_code == 201, r.text
    run_id = r.json()["run"]["run_id"]
    deadline = time.time() + 8
    while time.time() < deadline and _state("bot-wf") is not (
            AvatarState.AWAITING_APPROVAL):
        time.sleep(0.03)
    assert _state("bot-wf") is AvatarState.AWAITING_APPROVAL
    assert get_avatar_engine().snapshot("bot-task").last_event_id is None
    approvals = get_workflow_store().list_approvals(run_id=run_id)
    pending = [a for a in approvals if a["status"] == "pending"]
    assert pending
    WorkflowRuntime(store=get_workflow_store()).apply_approval_decision(
        pending[0]["approval_id"], decision="rejected", decided_by="boss")
    assert _state("bot-wf") is AvatarState.IDLE


# ------------------------------------------------------------- 模型断连

class _Upstream(BaseHTTPRequestHandler):
    def do_GET(self):
        body = json.dumps({"models": [{"name": "llama-test:8b"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def test_model_disconnect_offline_and_restore(env):
    from src.gateway import model_hub_api
    from src.gateway.account_context import (
        AccountContext,
        _standalone_node,
        require_account_principal,
    )
    from src.model_hub.service import ModelHubService
    from src.security.secret_store import InMemorySecretStore
    from src.workbench.agent_registry import WorkbenchAgentRegistry

    wb_db = str(env["tmp"] / "workbench.db")
    svc = ModelHubService(
        db_path=str(env["tmp"] / "mh.db"),
        secret_store=InMemorySecretStore(),
        agent_exists=WorkbenchAgentRegistry(wb_db).exists)
    model_hub_api._service = svc
    app = FastAPI()
    app.include_router(model_hub_api.router)
    app.dependency_overrides[require_account_principal] = lambda: (
        AccountContext(principal="boss", node=_standalone_node("boss"),
                       subtree=("boss",), standalone=True))
    client = TestClient(app, raise_server_exceptions=False)
    try:
        # provider A 指向关闭端口（真实连接失败），provider B 备用
        pa = svc.create_provider(display_name="A", adapter_type="ollama",
                                 protocol="ollama",
                                 base_url="http://127.0.0.1:9",
                                 auth_kind="none")
        pb = svc.create_provider(display_name="B", adapter_type="ollama",
                                 protocol="ollama",
                                 base_url="http://127.0.0.1:9",
                                 auth_kind="none")
        ma = svc.create_model(pa["provider_id"], "m-a")
        mb = svc.create_model(pb["provider_id"], "m-b")
        svc.set_binding("bot-model", mode="independent",
                        default_model_pk=ma["model_pk"])
        svc.set_binding("bot-fallback", mode="independent",
                        default_model_pk=ma["model_pk"],
                        fallback_model_pk=mb["model_pk"])
        get_avatar_engine().emit("bot-model", "connection.restored")
        get_avatar_engine().emit("bot-fallback", "connection.restored")
        r = client.post(
            f"/api/v2/model-hub/providers/{pa['provider_id']}"
            "/test-connection")
        assert r.json()["ok"] is False, r.text
        assert _state("bot-model") is AvatarState.OFFLINE
        # 有异 provider 备用模型：还能干活，不标 offline
        assert _state("bot-fallback") is AvatarState.IDLE
        # 真实上游恢复 -> connected -> offline 员工回 idle
        server = HTTPServer(("127.0.0.1", 0), _Upstream)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            svc.update_provider(pa["provider_id"], {
                "base_url": f"http://127.0.0.1:{server.server_address[1]}"})
            r = client.post(
                f"/api/v2/model-hub/providers/{pa['provider_id']}"
                "/test-connection")
            assert r.json()["ok"] is True, r.text
        finally:
            server.shutdown()
        assert _state("bot-model") is AvatarState.IDLE
    finally:
        model_hub_api._service = None
        svc.close()


# ------------------------------------------------------- emit_task_event 调用方

def test_tasks_batch_assign_and_status_emit(env):
    from src.gateway.task_ledger import get_task_ledger
    from src.gateway.tasks_api import build_router

    ledger = get_task_ledger()
    ledger.sync_goal({
        "goal_id": "G-1", "state": "running", "title": "写报告",
        "owner_account_id": "boss",
        "tasks": [{"id": "s1", "name": "执行", "status": "running"}],
    })
    client = _root_client(build_router)
    # 批量派活给确证员工 -> queued 任务层（员工状态不变）
    r = client.post("/tasks/batch", json={
        "task_ids": ["G-1"], "action": "assign",
        "assignee_type": "employee", "assignee_id": "bot-task",
        "assignee_name": "bot-task"})
    assert r.status_code == 200, r.text
    assert r.json()["succeeded"] == 1, r.text
    env["drain"]()
    snap = get_avatar_engine().snapshot("bot-task")
    assert snap.task_states["G-1"].status.value == "queued"
    # 批量改完成 -> completed
    r = client.post("/tasks/batch", json={
        "task_ids": ["G-1"], "action": "set_status", "status": "completed"})
    assert r.status_code == 200, r.text
    env["drain"]()
    assert _state("bot-task") is AvatarState.COMPLETED
    # 旧名字 id 不是真员工：不归属，丢弃计数。计数在 POST 前取：
    # 内核 push.* 单订阅在请求内同步计数（ci37-mascot），drain
    # 只补队列投递，恰好一次增量才是正确口径。
    before = get_adapter_stats()["dropped_unattributed"]
    r = client.post("/tasks/batch", json={
        "task_ids": ["G-1"], "action": "assign",
        "assignee_type": "employee", "assignee_id": "老名字",
        "assignee_name": "老名字"})
    assert r.status_code == 200, r.text
    env["drain"]()
    assert get_adapter_stats()["dropped_unattributed"] == before + 1
    assert get_avatar_engine().snapshot("老名字").last_event_id is None


def test_resolve_known_bot_id(env):
    assert resolve_known_bot_id("bot-mcp") == "bot-mcp"
    assert resolve_known_bot_id("jarvis") == "jarvis"
    assert resolve_known_bot_id("bot-ghost") == ""
    assert resolve_known_bot_id("") == ""
    assert resolve_known_bot_id(None) == ""
