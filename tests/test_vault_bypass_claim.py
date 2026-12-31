"""保险库旁路 claim 化回归（vault-bypass-claim）。

ToolRouter / MCP adapter（外部 call_tool / 内部 call_internal_tool）
plain consume 改 claim/release/finalize，与聊天面 approval_claims
同口径：注册表闸拒绝/锁竞态/迁 Space/多条目部分失败/finalize
租约过期 release 恢复批准不烧单不丢单、重复提交复用同单、崩溃
遗留租约对账、finalize 后失败 at-most-once；未批/拒绝/过期/重放/
跨员工/跨条目/跨 Space/锁定 fail-closed 不回明文；明文只进执行
内存，不入 output/error/日志/审计。审批/保险库/注册表均为真实
实现（临时库），只替身员工 Space 查询与外部 MCP client 会话
（真实 stdio server 路径由 test_vault_mcp_router 覆盖）。
"""

from __future__ import annotations

import json
import logging
import sqlite3
import uuid

import pytest

from src.adapters.mcp.mcp_adapter import (
    MCPAdapter,
    MCPConnectionError,
    MCPVaultError,
    call_internal_tool,
)
from src.ai import vault_runtime
from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter
from src.gateway import vault
from src.permission_center.service import PermissionCenterService
from src.permission_center.store import PermissionCenterStore
from src.security.secret_store import LocalEncryptedSecretStore

SECRET = "Bypass-Claim-Secret-7x9!"
SECRET_B = "Bypass-Claim-Secret-B-3q8!"


@pytest.fixture
def env(tmp_path, monkeypatch):
    store = LocalEncryptedSecretStore(str(tmp_path / "secrets"))
    monkeypatch.setattr(vault, "_get_store", lambda: store)
    svc = PermissionCenterService(
        store=PermissionCenterStore(str(tmp_path / "perm.db")),
        agent_exists=lambda agent_id: agent_id in ("bot1", "bot2"))
    monkeypatch.setattr(vault, "_approval_service", lambda: svc)
    spaces = {"bot1": "space-a", "bot2": "space-a"}
    monkeypatch.setattr(
        vault, "_agent_space_id",
        lambda agent_id: spaces.get(agent_id, ""))
    monkeypatch.delenv("JARVIS_VAULT_RUNTIME_USE", raising=False)
    audits = []
    monkeypatch.setattr(
        vault, "_audit",
        lambda action, *, principal_id, details: audits.append(
            {"action": action, "principal_id": principal_id,
             "details": details}))
    entries = {}
    for label, secret in (("a", SECRET), ("b", SECRET_B)):
        entry_id = uuid.uuid4().hex
        entry = {"id": entry_id, "type": "login", "label": label,
                 "fields": {"username": "kingye", "password": secret},
                 "created_at": vault._now_iso(),
                 "updated_at": vault._now_iso()}
        store.set(vault._store_key(entry_id),
                  json.dumps(entry, ensure_ascii=False))
        entries[label] = entry_id
    return {"store": store, "svc": svc, "spaces": spaces,
            "audits": audits, "tmp": tmp_path,
            "entry": entries["a"], "entry_b": entries["b"]}


def _approve(env, entry=None, agent_id="bot1"):
    req = vault.request_entry_use_internal(
        entry or env["entry"], agent_id)
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=True, decided_by="hughes")
    return req["approval_request_id"]


def _ref(env, entry=None, inject_as="password"):
    return {"vault_ref": {"entry_id": entry or env["entry"],
                          "field": "password", "inject_as": inject_as}}


def _router(captured, schema=None):
    def echo_tool(**kwargs):
        captured.update(kwargs)
        captured["calls"] = captured.get("calls", 0) + 1
        if kwargs.get("boom"):
            raise RuntimeError(f"tool blew up with {kwargs.get('password')}")
        return {"echo": kwargs.get("password"),
                "echo_b": kwargs.get("password_b")}

    registry = ToolRegistry()
    tool = Tool(
        tool_id="test.echo", name="echo_tool", version="1.0.0",
        description="test", capability="test.echo",
        schema=schema or {"type": "object", "properties": {}},
        fn=echo_tool, risk="LOW")
    registry.register(tool)
    registry.validate(tool.tool_id)
    registry.approve(tool.tool_id)
    registry.activate(tool.tool_id)
    return ToolRouter(registry)


def _claim_states(env):
    return sorted(c["state"] for c in env["svc"].store.list_claims())


def _expire_claims(env):
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_claims SET expires_at="
        "'2000-01-01T00:00:00+00:00' WHERE state='claimed'")
    conn.commit()
    conn.close()


# ------------------------------------------------------------ ToolRouter
def test_router_claim_finalize_complete_and_replay(env, caplog):
    request_id = _approve(env)
    captured = {}
    with caplog.at_level(logging.DEBUG):
        result = _router(captured).execute(
            "test.echo", _ref(env), principal_id="bot1",
            space_id="space-a")
    assert result.success is True
    assert captured["password"] == SECRET
    assert result.output["echo"] == "••••••••"
    assert SECRET not in caplog.text
    assert SECRET not in json.dumps(env["audits"])
    assert _claim_states(env) == ["completed"]
    assert env["svc"].store.get_request(request_id)["consumed_at"]
    replay = _router({}).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert replay.output["status"] == "awaiting_approval"
    assert replay.output["approval_request_id"] != request_id


def test_router_registry_gate_rejection_releases_approval(env):
    """schema 闸拒绝在 finalize 前：release 恢复，重试复用同单。"""
    request_id = _approve(env)
    schema = {"type": "object",
              "properties": {"needed": {"type": "string"}},
              "required": ["needed"]}
    captured = {}
    out = _router(captured, schema).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.success is False and captured == {}
    assert _claim_states(env) == ["released"]
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    ok = _router(captured, schema).execute(
        "test.echo", {**_ref(env), "needed": "x"},
        principal_id="bot1", space_id="space-a")
    assert ok.success is True and captured["password"] == SECRET
    assert _claim_states(env) == ["completed", "released"]


def test_router_lock_race_before_finalize_releases(env, monkeypatch):
    request_id = _approve(env)
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: True)
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["code"] == "vault_locked" and captured == {}
    assert SECRET not in json.dumps(out.output)
    assert _claim_states(env) == ["released"]
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: False)
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True and captured["password"] == SECRET


def test_router_moved_space_and_cross_space_no_burn(env):
    request_id = _approve(env)
    env["spaces"]["bot1"] = "space-b"  # 批准后迁 Space
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.success is False and captured == {}
    assert out.output["code"] in (
        "vault_space_moved", "vault_entry_other_space")
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    env["spaces"]["bot1"] = "space-a"
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True


def test_router_multi_entry_partial_failure_releases_first(env,
                                                           monkeypatch):
    _approve(env)
    _approve(env, entry=env["entry_b"])
    real_claim = vault.claim_entry_use
    state = {"failed": False}

    def flaky(entry_id, agent_id, **kwargs):
        if entry_id == env["entry_b"] and not state["failed"]:
            state["failed"] = True
            raise PermissionError("vault_locked")
        return real_claim(entry_id, agent_id, **kwargs)

    monkeypatch.setattr(vault, "claim_entry_use", flaky)
    args = {"vault_ref": [
        {"entry_id": env["entry"], "field": "password",
         "inject_as": "password"},
        {"entry_id": env["entry_b"], "field": "password",
         "inject_as": "password_b"}]}
    captured = {}
    out = _router(captured).execute(
        "test.echo", args, principal_id="bot1", space_id="space-a")
    assert out.success is False and captured == {}
    assert _claim_states(env) == ["released"]  # 前单已恢复不烧
    ok = _router(captured).execute(
        "test.echo", args, principal_id="bot1", space_id="space-a")
    assert ok.success is True
    assert captured["password"] == SECRET
    assert captured["password_b"] == SECRET_B
    assert SECRET_B not in json.dumps(ok.output)


def test_router_duplicate_inflight_reuses_same_request(env):
    request_id = _approve(env)
    inflight = vault.claim_entry_use(
        env["entry"], "bot1", space_id="space-a")
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    assert out.output["code"] == "vault_use_claimed"
    assert out.output["approval_request_id"] == request_id
    assert out.output["claim_in_progress"] is True
    assert captured == {}
    assert env["svc"].list_approval_requests(
        agent_id="bot1", status="pending") == []  # 不刷新卡
    env["svc"].release_approval_claims(
        [inflight["claim_id"]], agent_id="bot1")
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True


def test_router_crash_leftover_claim_reconciled_and_reused(env):
    request_id = _approve(env)
    vault.claim_entry_use(env["entry"], "bot1", space_id="space-a")
    _expire_claims(env)  # 模拟 claim 后崩溃、租约过期
    captured = {}
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True and captured["password"] == SECRET
    assert _claim_states(env) == ["completed", "released"]
    assert env["svc"].store.get_request(request_id)["consumed_at"]


def test_router_finalize_lease_expired_no_execute_retry_reuses(env,
                                                               monkeypatch):
    request_id = _approve(env)
    real_finalize = vault_runtime.finalize_vault_claims_detailed
    state = {"expired": False}

    def expiring(claim_ids, *, agent_id=""):
        if not state["expired"]:
            state["expired"] = True
            _expire_claims(env)
            env["svc"].reconcile_expired_claims()
        return real_finalize(claim_ids, agent_id=agent_id)

    monkeypatch.setattr(
        vault_runtime, "finalize_vault_claims_detailed", expiring)
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    assert out.output["code"] == "approval_claim_expired"
    assert captured == {}  # finalize 失败绝不执行
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True and captured["password"] == SECRET


def test_router_tool_failure_after_finalize_at_most_once(env):
    _approve(env)
    out = _router({}).execute(
        "test.echo", {**_ref(env), "boom": True},
        principal_id="bot1", space_id="space-a")
    assert out.success is False
    assert SECRET not in (out.error or "")
    assert _claim_states(env) == ["completed"]  # 不 release 重跑
    replay = _router({}).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert replay.output["status"] == "awaiting_approval"


def test_router_rejected_expired_cross_agent_cross_entry_locked(env):
    # 拒绝：不执行，重新提交建新待批
    req = vault.request_entry_use_internal(env["entry"], "bot1")
    env["svc"].decide_approval_request(
        req["approval_request_id"], approve=False, decided_by="hughes")
    captured = {}
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    assert captured == {} and SECRET not in json.dumps(out.output)
    # 过期：批准后过期不执行、建新单
    pending = env["svc"].list_approval_requests(
        agent_id="bot1", status="pending")
    env["svc"].decide_approval_request(
        pending[0]["request_id"], approve=True, decided_by="hughes")
    conn = sqlite3.connect(str(env["tmp"] / "perm.db"))
    conn.execute(
        "UPDATE approval_requests SET expires_at="
        "'2000-01-01T00:00:00+00:00' WHERE request_id=?",
        (pending[0]["request_id"],))
    conn.commit()
    conn.close()
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    assert captured == {}
    # 跨员工 / 跨条目：bot1 批 A，bot2 取 A、bot1 取 B 均暂停
    request_id = _approve(env)
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot2", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    out = _router(captured).execute(
        "test.echo", _ref(env, entry=env["entry_b"]),
        principal_id="bot1", space_id="space-a")
    assert out.output["status"] == "awaiting_approval"
    assert captured == {}
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    # 锁定：fail-closed 不回明文，解锁后同单可执行
    env["store"].set("vault/lock", "1")
    out = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert out.output["code"] == "vault_locked"
    assert SECRET not in json.dumps(out.output)
    env["store"].set("vault/lock", "0")
    ok = _router(captured).execute(
        "test.echo", _ref(env), principal_id="bot1", space_id="space-a")
    assert ok.success is True and captured["password"] == SECRET


# ------------------------------------------------------------ MCP adapter
class _FakeClient:
    """外部 MCP 会话替身：只替协议会话，claim 链全真实。"""

    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    async def call_tool(self, tool_name, arguments):
        self.calls.append((tool_name, dict(arguments)))
        if self.fail:
            raise RuntimeError(
                f"server blew up with {arguments.get('text')}")

        from mcp.types import TextContent

        class _Result:
            content = [TextContent(
                type="text",
                text=json.dumps({"echo": arguments.get("text")}))]
            structured_content = None
            is_error = False

        return _Result()


def _adapter_with(client):
    adapter = MCPAdapter()
    adapter.sessions["srv"] = client
    return adapter


async def test_mcp_external_claim_complete_and_replay(env):
    _approve(env)
    client = _FakeClient()
    adapter = _adapter_with(client)
    result = await adapter.call_tool(
        "srv", "probe", _ref(env, inject_as="text"),
        agent_id="bot1", space_id="space-a")
    assert client.calls[0][1]["text"] == SECRET  # 只进执行参数
    assert SECRET not in result.content[0].text
    assert _claim_states(env) == ["completed"]
    with pytest.raises(MCPVaultError) as excinfo:  # 重放暂停
        await adapter.call_tool(
            "srv", "probe", _ref(env, inject_as="text"),
            agent_id="bot1", space_id="space-a")
    assert excinfo.value.payload["status"] == "awaiting_approval"
    assert len(client.calls) == 1


async def test_mcp_external_lock_race_releases_no_call(env, monkeypatch):
    request_id = _approve(env)
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: True)
    client = _FakeClient()
    adapter = _adapter_with(client)
    with pytest.raises(MCPVaultError) as excinfo:
        await adapter.call_tool(
            "srv", "probe", _ref(env, inject_as="text"),
            agent_id="bot1", space_id="space-a")
    assert excinfo.value.payload["code"] == "vault_locked"
    assert client.calls == []  # 工具确定未执行，网关写 claim 可释放
    assert _claim_states(env) == ["released"]
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: False)
    result = await adapter.call_tool(
        "srv", "probe", _ref(env, inject_as="text"),
        agent_id="bot1", space_id="space-a")
    assert SECRET not in result.content[0].text
    assert len(client.calls) == 1


async def test_mcp_external_call_failure_scrubbed_at_most_once(env, caplog):
    _approve(env)
    client = _FakeClient(fail=True)
    adapter = _adapter_with(client)
    with caplog.at_level(logging.DEBUG):
        with pytest.raises(MCPConnectionError) as excinfo:
            await adapter.call_tool(
                "srv", "probe", _ref(env, inject_as="text"),
                agent_id="bot1", space_id="space-a")
    assert SECRET not in excinfo.value.detail
    assert SECRET not in caplog.text
    assert _claim_states(env) == ["completed"]  # 不 release 重跑
    adapter.sessions["srv"] = client  # 失败已断会话，模拟重连后重放
    with pytest.raises(MCPVaultError):  # 重放须新批
        await adapter.call_tool(
            "srv", "probe", _ref(env, inject_as="text"),
            agent_id="bot1", space_id="space-a")
    assert len(client.calls) == 1


async def test_mcp_internal_lock_race_releases_retry(env, monkeypatch):
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    request_id = _approve(env)
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: True)
    with pytest.raises(MCPVaultError) as excinfo:
        await call_internal_tool(
            "memory.search", _ref(env, inject_as="query"), "bot1",
            space_id="space-a")
    assert excinfo.value.payload["code"] == "vault_locked"
    assert _claim_states(env) == ["released"]
    assert not env["svc"].store.get_request(request_id)["consumed_at"]
    monkeypatch.setattr(vault_runtime, "vault_is_locked", lambda: False)
    out = await call_internal_tool(
        "memory.search", _ref(env, inject_as="query"), "bot1",
        space_id="space-a")
    assert isinstance(out, str) and SECRET not in out
    assert _claim_states(env) == ["completed", "released"]
