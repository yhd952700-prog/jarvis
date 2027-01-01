"""保险库写审批两单顺序/暂停语义回归（vault-write-order）。

网关 MCP 写类 + vault_ref：提交即建保险库单与写单（双单号、
写单绑员工+Space）、重复提交复用、任意顺序批准、任一拒绝/过期
不执行不消费另一单、暂停恢复只凭写单号、claim 后保险库暂停
释放认领不丢单。聊天 _execute_tool：peek 工具闸 -> 预检保险库
-> 真过闸，任一暂停不烧另一单批准。审批/保险库/外部 stdio
server 均为真实实现（临时库），明文不入响应/审计/日志。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import sys
import textwrap
import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.ai.jarvis import JarvisAssistant
from src.ai.tool_registry import Tool, ToolRegistry
from src.gateway import vault
from src.gateway.ai_management import GoalViewer
from src.gateway.mcp import build_router
from src.mcp_client import approval_flow
from src.mcp_client import store as mcp_store
from src.permission_center import runtime_gate
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Write-Order-Secret-5t8!"


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2", "jarvis"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    monkeypatch.setattr(runtime_gate, "get_gate_service", lambda: svc)
    spaces = {"bot1": "space-a", "bot2": "space-a"}
    monkeypatch.setattr(
        vault, "_agent_space_id", lambda agent_id: spaces.get(agent_id, ""))
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE", raising=False)
    monkeypatch.delenv("JARVIS_PERMISSION_RUNTIME_GATE", raising=False)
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


@pytest.fixture
def probe_server(env):
    marker = env["tmp"] / "probe-marker.txt"
    script = env["tmp"] / "probe_server.py"
    script.write_text(textwrap.dedent(f"""
        import json
        from fastmcp.server import FastMCP

        mcp = FastMCP("probe")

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
           "env": None, "enabled": True, "timeout": 30.0,
           # 授权绑定（优先7）：员工调用须在 visible_bots 名单
           "visible_bots": ["bot1", "bot2"]}
    return {"cfg": cfg, "marker": marker, "script": script}


@pytest.fixture
def gateway(env, probe_server, monkeypatch):
    monkeypatch.setenv(mcp_store.CONFIG_ENV,
                       str(env["tmp"] / "servers.json"))
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    monkeypatch.setenv("JARVIS_WORKFLOW_DB",
                       str(env["tmp"] / "workflow.db"))
    from src.workflow.store import reset_workflow_stores

    reset_workflow_stores()
    mcp_store.add_server(probe_server["cfg"])
    mcp_store.save_discovered("probe-srv", [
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


def _body(env, **over):
    body = {"tool": "delete_probe",
            "arguments": {"vault_ref": {
                "entry_id": env["entry"], "field": "password",
                "inject_as": "text"}},
            "agent_id": "bot1", "space_id": "space-a"}
    body.update(over)
    return body


def _calls(probe_server):
    marker = probe_server["marker"]
    return marker.read_text(encoding="utf-8").count("called") \
        if marker.exists() else 0


def _submit(gateway, env, **over):
    return gateway["client"].post(
        "/v1/mcp/servers/probe-srv/call", json=_body(env, **over))


def _callback(gateway, env, approval_id, **over):
    body = {"tool": "delete_probe", "arguments": {},
            "approval_id": approval_id}
    body.update(over)
    return gateway["client"].post(
        "/v1/mcp/servers/probe-srv/call", json=body)


def _decide_vault(env, request_id, approve=True):
    env["svc"].decide_approval_request(
        request_id, approve=approve, decided_by="hughes")


def _write_rows():
    from src.workflow.store import get_workflow_store

    return [r for r in get_workflow_store().list_approvals(limit=200)
            if r.get("def_id") == approval_flow.MCP_WRITE_DEF_ID]


# ------------------------------------------------------------ 网关两单
def test_submit_creates_both_singles_reuse_and_bound_resume(
        env, probe_server, gateway, caplog):
    r = _submit(gateway, env)
    assert r.status_code == 202, r.text
    detail = r.json()["detail"]
    assert detail["code"] == "write_tool_pending_approval"
    assert detail["vault_status"] == "awaiting_approval"
    write_id = detail["approval_id"]
    vault_id = detail["vault_approval_request_id"]
    assert write_id and vault_id and write_id != vault_id
    assert SECRET not in r.text and _calls(probe_server) == 0
    status = approval_flow.write_call_status(write_id)
    assert status["agent_id"] == "bot1"
    assert status["space_id"] == "space-a"
    assert status["vault_approval_request_id"] == vault_id
    # 重复提交同一调用：复用同一写单与同一保险库单，不刷重复单
    r_dup = _submit(gateway, env)
    assert r_dup.status_code == 202, r_dup.text
    assert r_dup.json()["detail"]["approval_id"] == write_id
    assert r_dup.json()["detail"]["vault_approval_request_id"] == vault_id
    assert r_dup.json()["detail"]["reused"] is True
    assert len(_write_rows()) == 1
    assert len(env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")) == 1
    # 只批写单：回调暂停在保险库单，双单号齐备，claim 未烧
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=True)
    r2 = _callback(gateway, env, write_id)
    assert r2.status_code == 202, r2.text
    d2 = r2.json()["detail"]
    assert d2["code"] == "vault_use_pending_approval"
    assert d2["approval_id"] == write_id
    assert d2["vault_approval_request_id"] == vault_id
    assert approval_flow.write_call_status(write_id)["executed"] is False
    assert _calls(probe_server) == 0
    # 回调换员工：拒绝且两单都不消费
    _decide_vault(env, vault_id)
    r_bad = _callback(gateway, env, write_id, agent_id="bot2")
    assert r_bad.status_code == 409, r_bad.text
    assert r_bad.json()["detail"]["code"] == "approval_identity_mismatch"
    assert _calls(probe_server) == 0
    assert vault.preflight_bot_use(
        env["entry"], "bot1", space_id="space-a") is None
    # 只凭写单号恢复（不带 agent/space/arguments）：绑定身份执行一次
    with caplog.at_level(logging.DEBUG):
        r3 = _callback(gateway, env, write_id)
    assert r3.status_code == 200, r3.text
    assert SECRET not in r3.text and SECRET not in caplog.text
    assert json.loads(r3.json()["result"])["text"] == "••••••••"
    assert _calls(probe_server) == 1
    assert SECRET not in json.dumps(gateway["audits"])
    assert SECRET not in json.dumps(env["audits"])
    # 重放同一写单：不重复执行
    r4 = _callback(gateway, env, write_id)
    assert r4.status_code == 409, r4.text
    assert _calls(probe_server) == 1


def test_submit_identity_space_and_locked_rejected_no_orphan_write(
        env, probe_server, gateway):
    # agent 与 bot 不是同一人
    r = _submit(gateway, env, bot_id="bot2")
    assert r.status_code == 422, r.text
    # 自报 Space 与员工实际 Space 不等：不建永远消费不了的单
    r = _submit(gateway, env, space_id="space-b")
    assert r.status_code == 403, r.text
    assert r.json()["detail"]["code"] == "vault_space_mismatch"
    # 保险库锁定：建写单前拒绝
    env["store"].set("vault/lock", "1")
    r = _submit(gateway, env)
    assert r.status_code == 403, r.text
    assert r.json()["detail"]["code"] == "vault_locked"
    env["store"].delete("vault/lock")
    # 引用非法：同样不留孤儿写单
    bad = _body(env)
    bad["arguments"] = {"vault_ref": {
        "entry_id": env["entry"], "field": "password",
        "inject_as": "__class__"}}
    r = gateway["client"].post(
        "/v1/mcp/servers/probe-srv/call", json=bad)
    assert r.status_code == 403, r.text
    assert _write_rows() == []
    assert env["svc"].list_approval_requests(
        agent_id="bot1", status="pending") == []
    assert _calls(probe_server) == 0


def test_write_rejected_vault_approval_not_consumed(
        env, probe_server, gateway):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    _decide_vault(env, vault_id)
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=False)
    r = _callback(gateway, env, write_id)
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "write_tool_not_approved"
    assert _calls(probe_server) == 0
    # 保险库批准未被拒绝的写单消费
    assert vault.preflight_bot_use(
        env["entry"], "bot1", space_id="space-a") is None


def test_vault_rejected_then_renewed_claim_not_burned(
        env, probe_server, gateway):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=True)
    _decide_vault(env, vault_id, approve=False)
    # 保险库拒绝后回调：不执行、claim 不烧、生成新保险库单暂停
    r = _callback(gateway, env, write_id)
    assert r.status_code == 202, r.text
    new_vault_id = r.json()["detail"]["vault_approval_request_id"]
    assert new_vault_id and new_vault_id != vault_id
    assert approval_flow.write_call_status(write_id)["executed"] is False
    assert _calls(probe_server) == 0
    _decide_vault(env, new_vault_id)
    r2 = _callback(gateway, env, write_id)
    assert r2.status_code == 200, r2.text
    assert _calls(probe_server) == 1
    assert SECRET not in r2.text


def test_vault_approval_expired_renews_without_burning_claim(
        env, probe_server, gateway):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=True)
    _decide_vault(env, vault_id)
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at="
        "'2000-01-01T00:00:00+00:00' WHERE request_id=?", (vault_id,))
    conn.commit()
    conn.close()
    r = _callback(gateway, env, write_id)
    assert r.status_code == 202, r.text
    new_vault_id = r.json()["detail"]["vault_approval_request_id"]
    assert new_vault_id and new_vault_id != vault_id
    assert approval_flow.write_call_status(write_id)["executed"] is False
    assert _calls(probe_server) == 0
    _decide_vault(env, new_vault_id)
    assert _callback(gateway, env, write_id).status_code == 200
    assert _calls(probe_server) == 1


def test_write_pending_expired_vault_not_consumed(
        env, probe_server, gateway):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    _decide_vault(env, vault_id)
    conn = sqlite3.connect(str(env["tmp"] / "workflow.db"))
    conn.execute(
        "UPDATE workflow_approvals SET expires_at=1 WHERE approval_id=?",
        (write_id,))
    conn.commit()
    conn.close()
    r = _callback(gateway, env, write_id)
    assert r.status_code == 409, r.text
    assert r.json()["detail"]["code"] == "write_tool_approval_expired"
    assert _calls(probe_server) == 0
    assert vault.preflight_bot_use(
        env["entry"], "bot1", space_id="space-a") is None


def test_claim_released_when_vault_pauses_inside_executor(
        env, probe_server, gateway, monkeypatch):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=True)
    _decide_vault(env, vault_id)
    # 模拟预检通过后、工具调用前保险库状态变化（竞态暂停）
    from src.adapters.mcp.mcp_adapter import MCPVaultError
    from src.mcp_client import bridge

    original = bridge.call_external_tool_sync
    state = {"raised": False}

    def flaky(cfg, tool, arguments, agent_id="", space_id=None,
              authorize=None):
        if not state["raised"]:
            state["raised"] = True
            raise MCPVaultError({
                "success": False, "status": "awaiting_approval",
                "error": "保险库暂停", "approval_request_id": vault_id,
                "vault_entry_id": env["entry"]})
        return original(cfg, tool, arguments,
                        agent_id=agent_id, space_id=space_id,
                        authorize=authorize)

    monkeypatch.setattr(bridge, "call_external_tool_sync", flaky)
    r = _callback(gateway, env, write_id)
    assert r.status_code == 202, r.text
    assert r.json()["detail"]["approval_id"] == write_id
    # claim 已释放：同一写单可恢复，不丢单、不重复执行
    assert approval_flow.write_call_status(write_id)["executed"] is False
    assert _calls(probe_server) == 0
    r2 = _callback(gateway, env, write_id)
    assert r2.status_code == 200, r2.text
    assert _calls(probe_server) == 1
    assert SECRET not in r2.text


def test_agent_moved_space_old_binding_does_not_execute(
        env, probe_server, gateway):
    detail = _submit(gateway, env).json()["detail"]
    write_id, vault_id = detail["approval_id"], \
        detail["vault_approval_request_id"]
    approval_flow.decide_write_call(
        write_id, approver="boss", approved=True)
    _decide_vault(env, vault_id)
    env["spaces"]["bot1"] = "space-b"
    r = _callback(gateway, env, write_id)
    assert r.status_code == 403, r.text
    assert r.json()["detail"]["code"] == "vault_space_mismatch"
    assert _calls(probe_server) == 0
    assert approval_flow.write_call_status(write_id)["executed"] is False
    assert vault.preflight_bot_use(
        env["entry"], "bot1", space_id="space-a") is None
    env["spaces"]["bot1"] = "space-a"
    assert _callback(gateway, env, write_id).status_code == 200
    assert _calls(probe_server) == 1


def test_flag_off_write_passthrough_unchanged(
        env, probe_server, gateway, monkeypatch):
    monkeypatch.setenv("JARVIS_VAULT_RUNTIME_USE", "off")
    # flag 关：vault_ref 原样透传，Space 自报不拦、不建保险库单
    r = _submit(gateway, env, space_id="space-b")
    assert r.status_code == 202, r.text
    detail = r.json()["detail"]
    assert detail["vault_status"] == "not_required"
    assert detail["vault_approval_request_id"] is None
    assert env["svc"].list_approval_requests(
        agent_id="bot1", status="pending") == []
    approval_flow.decide_write_call(
        detail["approval_id"], approver="boss", approved=True)
    r2 = _callback(gateway, env, detail["approval_id"])
    assert r2.status_code == 200, r2.text
    assert SECRET not in r2.text
    payload = json.loads(r2.json()["result"])
    assert payload["text"] == ""
    assert payload["vault_ref"]["entry_id"] == env["entry"]
    assert _calls(probe_server) == 1


# ------------------------------------------------------------ approval_flow
def test_approval_flow_reuse_binding_and_pause_release(tmp_path):
    from src.workflow.store import WorkflowStore

    store = WorkflowStore(str(tmp_path / "wf.db"))
    rec = approval_flow.request_write_call(
        server="s", tool="delete_file", arguments={"path": "/tmp/x"},
        submitted_by="owner", owner_account_id="owner", store=store,
        bot_id="bot1", agent_id="bot1", space_id="space-a",
        vault_approval_request_id="vault-1")
    dup = approval_flow.request_write_call(
        server="s", tool="delete_file", arguments={"path": "/tmp/x"},
        submitted_by="owner", owner_account_id="owner", store=store,
        bot_id="bot1", agent_id="bot1", space_id="space-a")
    assert dup["approval_id"] == rec["approval_id"]
    assert dup["reused"] is True and dup["status"] == "pending"
    other_agent = approval_flow.request_write_call(
        server="s", tool="delete_file", arguments={"path": "/tmp/x"},
        submitted_by="owner", owner_account_id="owner", store=store,
        bot_id="bot2", agent_id="bot2", space_id="space-a")
    assert other_agent["approval_id"] != rec["approval_id"]
    status = approval_flow.write_call_status(rec["approval_id"], store=store)
    assert status["agent_id"] == "bot1" and status["space_id"] == "space-a"
    assert status["vault_approval_request_id"] == "vault-1"
    approval_flow.decide_write_call(
        rec["approval_id"], approver="owner", approved=True, store=store)

    class Pause(Exception):
        pass

    def paused(server, tool, arguments):
        raise Pause()

    with pytest.raises(Pause):
        approval_flow.execute_write_call(
            rec["approval_id"], executor=paused, store=store,
            pause_exceptions=(Pause,))
    assert approval_flow.write_call_status(
        rec["approval_id"], store=store)["executed"] is False
    out = approval_flow.execute_write_call(
        rec["approval_id"],
        executor=lambda s, t, a: "done", store=store,
        pause_exceptions=(Pause,))
    assert out["executed"] is True
    # 非暂停异常：claim 不释放（at-most-once 防副作用重复）
    rec2 = approval_flow.request_write_call(
        server="s", tool="delete_file", arguments={"path": "/tmp/y"},
        submitted_by="owner", owner_account_id="owner", store=store)
    approval_flow.decide_write_call(
        rec2["approval_id"], approver="owner", approved=True, store=store)

    def boom(server, tool, arguments):
        raise RuntimeError("maybe executed")

    with pytest.raises(RuntimeError):
        approval_flow.execute_write_call(
            rec2["approval_id"], executor=boom, store=store,
            pause_exceptions=(Pause,))
    assert approval_flow.write_call_status(
        rec2["approval_id"], store=store)["executed"] is True


# ------------------------------------------------------------ 聊天两单
def _assistant(captured, agent_id="bot1", space_id="space-a"):
    def echo_tool(**kwargs):
        captured.update(kwargs)
        return {"echo": kwargs.get("password")}

    registry = ToolRegistry()
    tool = Tool(
        tool_id="jarvis.system.status", name="system_status",
        version="1.0.0", description="test", capability="system.status",
        schema={"type": "object", "properties": {}},
        fn=echo_tool, risk="LOW")
    registry.register(tool)
    registry.validate(tool.tool_id)
    registry.approve(tool.tool_id)
    registry.activate(tool.tool_id)
    assistant = JarvisAssistant.__new__(JarvisAssistant)
    assistant._tool_list = [tool]
    assistant.tools = registry
    assistant.allowed_tools = None
    assistant.audit_principal = "alice"
    assistant.last_turn_correlation_id = "corr-1"
    assistant.agent_id = agent_id
    assistant.bot_row = {"id": agent_id, "space_id": space_id}
    assistant.principal = "workbench-" + agent_id
    return assistant


def _chat_args(env):
    # operation_type=payment 触发保留边界工具审批，与保险库单构成两单
    return {"operation_type": "payment",
            "vault_ref": {"entry_id": env["entry"], "field": "password",
                          "inject_as": "password"}}


def _pending(env, resource):
    return [r for r in env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
        if bool(r.get("resource")) == resource]


def test_chat_vault_first_then_tool_gate_neither_burns_other(env):
    captured = {}
    out = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out["status"] == "awaiting_approval"
    assert out["approval_order"] == ["vault", "tool"]
    assert captured == {} and SECRET not in json.dumps(out)
    # 第一暂停只有保险库单，工具单尚未建
    assert len(_pending(env, True)) == 1
    assert _pending(env, False) == []
    vault_id = out["approval_request_id"]
    _decide_vault(env, vault_id)
    # 保险库批准后重试：暂停在工具单，保险库批准未消费；
    # 再重试复用同一工具单，不刷重复卡
    out2 = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out2["status"] == "awaiting_approval"
    assert out2["vault_status"] == "approved"
    assert captured == {}
    assert vault.preflight_bot_use(
        env["entry"], "bot1", space_id="space-a") is None
    gate_id = out2["approval_request_id"]
    out3 = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out3["approval_request_id"] == gate_id
    assert len(_pending(env, False)) == 1
    _decide_vault(env, gate_id)
    out4 = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out4 == {"echo": "••••••••"}
    assert captured["password"] == SECRET
    assert SECRET not in json.dumps(env["audits"])


def test_chat_tool_approved_first_vault_pause_does_not_burn_it(env):
    # 先单独建并批准工具单（保留边界），保险库未批
    gate = runtime_gate.check_tool(
        "bot1", "system_status", tool_id="jarvis.system.status",
        args={"operation_type": "payment"})
    assert gate["decision"] == "awaiting_approval"
    _decide_vault(env, gate["approval_request"]["request_id"])
    captured = {}
    out = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out["status"] == "awaiting_approval"
    assert out["tool_approval_status"] == "allow"
    assert captured == {}
    # 工具批准仍在位未被保险库暂停烧掉
    peek = runtime_gate.check_tool(
        "bot1", "system_status", tool_id="jarvis.system.status",
        args={"operation_type": "payment"}, peek=True)
    assert peek["decision"] == "allow" and peek["peek"] is True
    _decide_vault(env, out["approval_request_id"])
    out2 = _assistant(captured)._execute_tool(
        "system_status", _chat_args(env))
    assert out2 == {"echo": "••••••••"}
    assert captured["password"] == SECRET


def test_chat_gate_deny_creates_no_vault_single(env):
    # 不存在员工 + 保留边界：peek 直接 deny，不建保险库单
    captured = {}
    out = _assistant(captured, agent_id="ghost")._execute_tool(
        "system_status", _chat_args(env))
    assert out["status"] == "forbidden"
    assert captured == {}
    assert env["svc"].list_approval_requests(
        agent_id="ghost", status="pending") == []
    assert env["svc"].list_approval_requests(
        agent_id="bot1", status="pending") == []
