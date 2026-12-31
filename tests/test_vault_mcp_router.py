"""保险库 MCP/ToolRouter 旁路回归（vault-mcp）。

覆盖：ToolRouter 与 MCP adapter（外部 stdio 真 server / 内部工具 /
bridge / 网关读+写端点）执行面解析 vault_ref——复用 vault_runtime
绑条目+Space 一次性消费、未批暂停建审批且工具不执行、明文只进
执行参数、输出/错误/日志/审计脱敏、flag 关透传。审批与保险库
均为真实实现（临时库），只替身员工存在性与 Space 查询。
"""

from __future__ import annotations

import hashlib
import json
import logging
import sys
import textwrap
import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.adapters.mcp.mcp_adapter import (
    MCPAdapter,
    MCPServerConfig,
    MCPVaultError,
    call_internal_tool,
)
from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter
from src.ai.vault_runtime import SecretStr
from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.gateway.mcp import build_router
from src.mcp_client import store as mcp_store
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Mcp-Vault-Secret-9k4!"


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2", "jarvis"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    spaces = {"bot1": "space-a", "bot2": "space-a"}
    monkeypatch.setattr(
        vault, "_agent_space_id", lambda agent_id: spaces.get(agent_id, ""))
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE", raising=False)
    audits = []
    monkeypatch.setattr(
        vault, "_audit",
        lambda action, *, principal_id, details: audits.append(
            {"action": action, "principal_id": principal_id,
             "details": details}))
    entry_id = uuid.uuid4().hex
    from src.gateway.vault import _now_iso, _store_key

    entry = {"id": entry_id, "type": "login", "label": "供应商后台",
             "fields": {"username": "kingye", "password": SECRET},
             "created_at": _now_iso(), "updated_at": _now_iso()}
    store.set(_store_key(entry_id), json.dumps(entry, ensure_ascii=False))
    return {"store": store, "svc": svc, "spaces": spaces,
            "audits": audits, "tmp": tmp_path, "entry": entry_id}


def _approve(env, agent_id="bot1"):
    req = vault.request_entry_use_internal(env["entry"], agent_id)
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=True, decided_by="hughes")
    return req


def _ref(env, inject_as="password", field="password"):
    return {"vault_ref": {"entry_id": env["entry"], "field": field,
                          "inject_as": inject_as}}


def _router(captured):
    def echo_tool(**kwargs):
        captured.update(kwargs)
        if kwargs.get("boom"):
            raise RuntimeError(f"tool blew up with {kwargs.get('password')}")
        return {"echo": kwargs.get("password")}

    registry = ToolRegistry()
    tool = Tool(
        tool_id="test.echo", name="echo_tool", version="1.0.0",
        description="test", capability="test.echo",
        schema={"type": "object", "properties": {}},
        fn=echo_tool, risk="LOW")
    registry.register(tool)
    registry.validate(tool.tool_id)
    registry.approve(tool.tool_id)
    registry.activate(tool.tool_id)
    return ToolRouter(registry)


# ------------------------------------------------------------ ToolRouter
def test_router_unapproved_pauses_creates_bound_approval(env):
    captured = {}
    result = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert result.success is False
    assert result.output["status"] == "awaiting_approval"
    assert captured == {}  # 工具未执行
    assert SECRET not in json.dumps(result.output)
    pending = env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
    assert len(pending) == 1
    assert pending[0]["resource"] == f"vault/entry/{env['entry']}"
    assert pending[0]["space_id"] == "space-a"
    assert pending[0]["operation_type"] == "credential"


def test_router_approved_injection_scrubbed_replay_and_audit(env, caplog,
                                                             monkeypatch):
    emitted = []
    import src.ai.audit as ai_audit

    monkeypatch.setattr(
        ai_audit, "emit",
        lambda action, **kw: emitted.append({"action": action, **kw}))
    _approve(env)
    captured = {}
    args = _ref(env)
    with caplog.at_level(logging.DEBUG):
        result = _router(captured).execute(
            "test.echo", args, principal_id="bot1", space_id="space-a")
    assert result.success is True
    assert captured["password"] == SECRET
    assert isinstance(captured["password"], SecretStr)
    assert "vault_ref" not in captured
    assert result.output == {"echo": "••••••••"}
    assert args == _ref(env)  # 原 inputs 不变
    assert SECRET not in caplog.text
    blob = json.dumps(emitted, default=str)
    assert SECRET not in blob
    assert hashlib.sha256(SECRET.encode()).hexdigest() not in blob
    assert emitted[-1]["params"]["password"] == {
        "type": "string", "redacted": True}
    assert SECRET not in json.dumps(env["audits"])
    # 重放同一批准：暂停建新审批，工具不再拿到明文
    captured2 = {}
    replay = _router(captured2).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert replay.output["status"] == "awaiting_approval"
    assert captured2 == {}


def test_router_cross_space_agent_required_and_invalid(env):
    _approve(env)
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-b")
    assert out.output["status"] == "awaiting_approval" and captured == {}
    # 无身份：fail-closed，不建审批
    out2 = _router({}).execute("test.echo", _ref(env))
    assert out2.output["code"] == "vault_agent_required"
    # 引用非法：拒绝，不消费已批批准
    bad = {"vault_ref": {"entry_id": env["entry"], "field": "password",
                         "inject_as": "__class__"}}
    out3 = _router({}).execute(
        "test.echo", bad, principal_id="bot1", space_id="space-a")
    assert out3.output["code"] == "vault_ref_invalid"
    ok = _router({}).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True  # 批准未被前两次失败烧掉


def test_router_flag_off_passthrough(env, monkeypatch):
    monkeypatch.setenv("JARVIS_VAULT_RUNTIME_USE", "off")
    _approve(env)
    captured = {}
    result = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert result.success is True
    assert captured["vault_ref"] == _ref(env)["vault_ref"]
    assert "password" not in captured
    fields = vault.resolve_entry_fields_for_approved_use(
        env["entry"], "bot1", space_id="space-a")
    assert fields["password"] == SECRET  # 批准未被消费


def test_router_tool_error_scrubbed(env):
    _approve(env)
    args = {**_ref(env), "boom": True}
    result = _router({}).execute(
        "test.echo", args, principal_id="bot1", space_id="space-a")
    assert result.success is False
    assert SECRET not in (result.error or "")
    assert "••••••••" in (result.error or "")


def test_capability_executor_pause_and_success(env):
    run = _router({}).as_capability_executor(
        agent_id="bot1", space_id="space-a", principal_id="bot1")
    with pytest.raises(RuntimeError, match="approval_request_id="):
        run("test.echo", _ref(env))
    pending = env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
    assert len(pending) == 1
    env["svc"].decide_approval_request(
        pending[0]["request_id"], approve=True, decided_by="hughes")
    captured = {}
    run2 = _router(captured).as_capability_executor(
        agent_id="bot1", space_id="space-a", principal_id="bot1")
    envelope = run2("test.echo", _ref(env), action_id="act-1")
    assert captured["password"] == SECRET
    assert envelope == {"echo": "••••••••", "success": True,
                        "action_id": "act-1"}


# ------------------------------------------------------------ MCP 外部
@pytest.fixture
def probe_server(env):
    marker = env["tmp"] / "probe-marker.txt"
    script = env["tmp"] / "probe_server.py"
    script.write_text(textwrap.dedent(f"""
        import json
        from fastmcp.server import FastMCP

        mcp = FastMCP("probe")

        @mcp.tool(name="probe", annotations={{"readOnlyHint": True}})
        def probe(text: str = "", vault_ref: dict | None = None) -> str:
            with open({str(marker)!r}, "a", encoding="utf-8") as fh:
                fh.write("called\\n")
            return json.dumps({{"text": text, "vault_ref": vault_ref}})

        @mcp.tool(name="delete_probe")
        def delete_probe(text: str = "",
                         vault_ref: dict | None = None) -> str:
            with open({str(marker)!r}, "a", encoding="utf-8") as fh:
                fh.write("called\\n")
            return json.dumps({{"text": text, "vault_ref": vault_ref}})

        if __name__ == "__main__":
            mcp.run(show_banner=False)
        """), encoding="utf-8")
    cfg = {"name": "probe-srv", "transport": "stdio",
           "command": sys.executable, "args": [str(script)],
           "env": None, "enabled": True, "timeout": 30.0}
    return {"cfg": cfg, "marker": marker, "script": script}


def _adapter(probe_server):
    adapter = MCPAdapter()
    adapter.servers["probe-srv"] = MCPServerConfig(
        name="probe-srv", command=sys.executable,
        args=[str(probe_server["script"])], timeout=30.0)
    return adapter


def _calls(probe_server):
    marker = probe_server["marker"]
    return marker.read_text(encoding="utf-8").count("called") \
        if marker.exists() else 0


async def test_mcp_call_tool_unapproved_then_approved(env, probe_server,
                                                      caplog):
    adapter = _adapter(probe_server)
    args = _ref(env, inject_as="text")
    with pytest.raises(MCPVaultError) as excinfo:
        await adapter.call_tool(
            "probe-srv", "probe", args,
            agent_id="bot1", space_id="space-a")
    assert excinfo.value.payload["status"] == "awaiting_approval"
    assert _calls(probe_server) == 0  # 工具未执行
    pending = env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
    assert len(pending) == 1
    assert pending[0]["resource"] == f"vault/entry/{env['entry']}"
    env["svc"].decide_approval_request(
        pending[0]["request_id"], approve=True, decided_by="hughes")
    with caplog.at_level(logging.DEBUG):
        result = await adapter.call_tool(
            "probe-srv", "probe", args,
            agent_id="bot1", space_id="space-a")
    assert _calls(probe_server) == 1
    text = result.content[0].text
    # server 真收到明文并回显，返回前已脱敏；vault_ref 本身未发送
    assert SECRET not in text
    assert json.loads(text) == {"text": "••••••••", "vault_ref": None}
    assert SECRET not in caplog.text
    assert args == _ref(env, inject_as="text")
    # 重放：暂停，不再执行
    with pytest.raises(MCPVaultError) as replay:
        await adapter.call_tool(
            "probe-srv", "probe", args,
            agent_id="bot1", space_id="space-a")
    assert replay.value.payload["status"] == "awaiting_approval"
    assert _calls(probe_server) == 1
    await adapter.disconnect_all()


async def test_mcp_call_tool_flag_off_passthrough(env, probe_server,
                                                  monkeypatch):
    monkeypatch.setenv("JARVIS_VAULT_RUNTIME_USE", "off")
    _approve(env)
    adapter = _adapter(probe_server)
    result = await adapter.call_tool(
        "probe-srv", "probe", _ref(env, inject_as="text"),
        agent_id="bot1", space_id="space-a")
    payload = json.loads(result.content[0].text)
    assert payload["text"] == ""
    assert payload["vault_ref"]["entry_id"] == env["entry"]
    assert SECRET not in result.content[0].text
    fields = vault.resolve_entry_fields_for_approved_use(
        env["entry"], "bot1", space_id="space-a")
    assert fields["password"] == SECRET  # 未消费
    await adapter.disconnect_all()


def test_bridge_external_sync_vault(env, probe_server):
    from src.mcp_client.bridge import call_external_tool_sync

    with pytest.raises(MCPVaultError) as excinfo:
        call_external_tool_sync(
            probe_server["cfg"], "probe", _ref(env, inject_as="text"),
            agent_id="bot1", space_id="space-a")
    assert excinfo.value.payload["status"] == "awaiting_approval"
    assert _calls(probe_server) == 0
    _approve(env)
    out = call_external_tool_sync(
        probe_server["cfg"], "probe", _ref(env, inject_as="text"),
        agent_id="bot1", space_id="space-a")
    assert SECRET not in out
    assert json.loads(out)["text"] == "••••••••"
    assert _calls(probe_server) == 1


async def test_call_internal_tool_vault(env, monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    args = _ref(env, inject_as="query")
    with pytest.raises(MCPVaultError) as excinfo:
        await call_internal_tool("memory.search", args, "bot1",
                                 space_id="space-a")
    assert excinfo.value.payload["status"] == "awaiting_approval"
    _approve(env)
    out = await call_internal_tool("memory.search", args, "bot1",
                                   space_id="space-a")
    assert isinstance(out, str) and SECRET not in out
    with pytest.raises(MCPVaultError):  # 重放暂停
        await call_internal_tool("memory.search", args, "bot1",
                                 space_id="space-a")


# ------------------------------------------------------------ 网关端点
@pytest.fixture
def gateway(env, probe_server, monkeypatch):
    monkeypatch.setenv(mcp_store.CONFIG_ENV,
                       str(env["tmp"] / "servers.json"))
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    monkeypatch.setenv("JARVIS_WORKFLOW_DB",
                       str(env["tmp"] / "workflow.db"))
    from src.workflow.store import reset_workflow_stores

    reset_workflow_stores()
    # 优先7 授权绑定：bot1 已分配到该 server（Space 相符）才可调用。
    mcp_store.add_server({**probe_server["cfg"], "space_id": "space-a",
                          "visible_bots": ["bot1"]})
    mcp_store.save_discovered("probe-srv", [
        {"name": "probe", "description": "probe",
         "annotations": {"readOnlyHint": True}},
        {"name": "delete_probe", "description": "delete probe",
         "annotations": {}},
    ], {})
    audits = []
    import src.gateway.mcp as gateway_mcp

    monkeypatch.setattr(
        gateway_mcp, "_audit",
        lambda action, *, principal_id, outcome, details,
        correlation_id: audits.append(
            {"action": action, "outcome": outcome, "details": details}))
    root = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    app = FastAPI()
    app.include_router(build_router(lambda: root))
    client = TestClient(app, raise_server_exceptions=False)
    yield {"client": client, "audits": audits}
    reset_workflow_stores()


def test_gateway_read_call_vault_pause_then_success(env, probe_server,
                                                    gateway):
    client = gateway["client"]
    body = {"tool": "probe", "arguments": _ref(env, inject_as="text"),
            "agent_id": "bot1", "space_id": "space-a"}
    r = client.post("/v1/mcp/servers/probe-srv/call", json=body)
    assert r.status_code == 202, r.text
    assert r.json()["detail"]["code"] == "vault_use_pending_approval"
    assert r.json()["detail"]["approval_request_id"]
    assert _calls(probe_server) == 0
    assert SECRET not in r.text
    _approve(env)
    r2 = client.post("/v1/mcp/servers/probe-srv/call", json=body)
    assert r2.status_code == 200, r2.text
    assert SECRET not in r2.text
    assert json.loads(r2.json()["result"])["text"] == "••••••••"
    assert _calls(probe_server) == 1
    assert SECRET not in json.dumps(gateway["audits"])


def test_gateway_write_call_vault_preflight_before_claim(env, probe_server,
                                                          gateway):
    from src.mcp_client import approval_flow

    client = gateway["client"]
    body = {"tool": "delete_probe",
            "arguments": _ref(env, inject_as="text"),
            "agent_id": "bot1", "space_id": "space-a"}
    r = client.post("/v1/mcp/servers/probe-srv/call", json=body)
    assert r.status_code == 202, r.text
    approval_id = r.json()["detail"]["approval_id"]
    approval_flow.decide_write_call(
        approval_id, approver="boss", approved=True)
    # vault 未批：202 暂停，写类 claim 未烧、工具未执行
    r2 = client.post("/v1/mcp/servers/probe-srv/call",
                     json={**body, "approval_id": approval_id})
    assert r2.status_code == 202, r2.text
    assert r2.json()["detail"]["code"] == "vault_use_pending_approval"
    assert approval_flow.write_call_status(approval_id)["executed"] \
        is False
    assert _calls(probe_server) == 0
    _approve(env)
    r3 = client.post("/v1/mcp/servers/probe-srv/call",
                     json={**body, "approval_id": approval_id})
    assert r3.status_code == 200, r3.text
    assert SECRET not in r3.text
    assert json.loads(r3.json()["result"])["text"] == "••••••••"
    assert _calls(probe_server) == 1
    assert SECRET not in json.dumps(gateway["audits"])
