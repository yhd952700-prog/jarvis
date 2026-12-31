"""止血线3（优先7）：授权主体贯穿 MCP/Connector 执行面。

验收：未授权员工拿不到工具；撤销后下一次调用即拒。
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.gateway.ai_management import GoalViewer
from src.gateway.mcp import build_router
from src.integrations.connection_center import (
    BotNotVisibleError,
    ConnectionCenter,
    InMemoryCredentialVault,
)
from src.mcp_client import store
from src.mcp_client.bridge import (
    authorized_mcp_tool_ids,
    build_skill_manifest,
    chat_tools_from_discovered,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
READ_TOOL = {"name": "calculate", "description": "calculate expression",
             "inputSchema": {"type": "object",
                             "properties": {"expression": {"type": "string"}}},
             "annotations": {"readOnlyHint": True}}


@pytest.fixture(autouse=True)
def _cfg_env(monkeypatch, tmp_path):
    cfg = tmp_path / "servers.json"
    monkeypatch.setenv(store.CONFIG_ENV, str(cfg))
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    return cfg


def _add_server(name="ref", *, space_id="", visible_bots=None, enabled=True):
    cfg = store.add_server({
        "name": name, "transport": "stdio", "command": sys.executable,
        "args": ["-m", "src.mcp_client.reference_server"],
        "env": {"PYTHONPATH": str(REPO_ROOT)}, "enabled": enabled,
        "timeout": 30.0, "space_id": space_id,
        "visible_bots": visible_bots or []})
    store.save_discovered(name, [READ_TOOL],
                          build_skill_manifest(name, cfg, [READ_TOOL]))
    return cfg


# ------------------------------------------------------------ 绑定判定
def test_server_visible_to_matrix():
    unbound = {"space_id": "", "visible_bots": []}
    assert store.server_visible_to(unbound, "") is True       # 机主手动
    assert store.server_visible_to(unbound, "jarvis") is True  # 本体
    assert store.server_visible_to(unbound, "bot-a", "sp1") is False
    bound = {"space_id": "sp1", "visible_bots": ["bot-a"]}
    assert store.server_visible_to(bound, "bot-a", "sp1") is True
    assert store.server_visible_to(bound, "bot-a", "sp2") is False
    assert store.server_visible_to(bound, "bot-b", "sp1") is False
    assert store.server_visible_to(bound, "jarvis") is False  # 本体不跨 Space
    allocated = {"space_id": "", "visible_bots": ["bot-a"]}
    assert store.server_visible_to(allocated, "bot-a", "sp9") is True
    assert store.server_visible_to(allocated, "bot-b", "sp9") is False


def test_chat_surface_filters_by_employee(_cfg_env):
    _add_server(space_id="sp1", visible_bots=["bot-a"])
    assert chat_tools_from_discovered("user-boss", agent_id="bot-b",
                                      space_id="sp1") == []
    assert chat_tools_from_discovered("user-boss", agent_id="bot-a",
                                      space_id="sp2") == []
    tools = chat_tools_from_discovered("user-boss", agent_id="bot-a",
                                       space_id="sp1")
    assert [t.tool_id for t in tools] == ["mcp.ref.calculate"]
    assert authorized_mcp_tool_ids("bot-b", "sp1") == set()
    assert authorized_mcp_tool_ids("bot-a", "sp1") == {"mcp.ref.calculate"}


def test_unbound_server_is_owner_only(_cfg_env):
    _add_server()
    assert chat_tools_from_discovered("user-boss", agent_id="bot-a",
                                      space_id="sp1") == []
    tools = chat_tools_from_discovered("user-boss")  # Jarvis 本体面
    assert [t.tool_id for t in tools] == ["mcp.ref.calculate"]


# ------------------------------------------------------------ 撤销即拒
def test_revoke_next_call_denied(_cfg_env):
    _add_server(space_id="sp1", visible_bots=["bot-a"])
    tools = chat_tools_from_discovered("user-boss", agent_id="bot-a",
                                       space_id="sp1")
    assert "7" in str(tools[0].fn(expression="3+4"))
    # 移出名单 -> 下一次调用即拒（不等缓存淘汰）
    store.update_server("ref", {"visible_bots": []})
    with pytest.raises(PermissionError, match="未被授权"):
        tools[0].fn(expression="3+4")
    # 恢复名单 -> 可用；停用 -> 即拒；删除 -> 即拒
    store.update_server("ref", {"visible_bots": ["bot-a"]})
    assert "7" in str(tools[0].fn(expression="3+4"))
    store.set_enabled("ref", False)
    with pytest.raises(PermissionError, match="已停用"):
        tools[0].fn(expression="3+4")
    store.set_enabled("ref", True)
    store.remove_server("ref")
    with pytest.raises(PermissionError, match="已被删除"):
        tools[0].fn(expression="3+4")


# ------------------------------------------------------------ 脱敏 + env 入 vault
def test_secret_env_migrates_to_vault_and_echo_redacted(_cfg_env, monkeypatch):
    vault = InMemoryCredentialVault()
    monkeypatch.setattr(store, "_vault", lambda: vault)
    entry = store.add_server({
        "name": "sec", "transport": "stdio", "command": sys.executable,
        "env": {"PYTHONPATH": str(REPO_ROOT), "API_TOKEN": "s3cr3t-value"},
        "enabled": True, "space_id": "sp1", "visible_bots": ["bot-a"]})
    assert entry["env"]["API_TOKEN"] == "vault:mcp/sec/env/API_TOKEN"
    assert entry["env"]["PYTHONPATH"] == str(REPO_ROOT)
    raw = Path(_cfg_env).read_text(encoding="utf-8")
    assert "s3cr3t-value" not in raw
    assert vault.get("mcp/sec/env/API_TOKEN", space_id="sp1") == "s3cr3t-value"
    assert vault.get("mcp/sec/env/API_TOKEN", space_id="sp2") is None
    redacted = store.redact_server(entry)
    assert redacted["env"] == {"PYTHONPATH": "***", "API_TOKEN": "***"}
    # 解析：同 Space 可、跨 Space fail-closed
    resolved = store.resolve_server_secrets(entry, space_id="sp1")
    assert resolved["env"]["API_TOKEN"] == "s3cr3t-value"
    entry2 = {**entry, "space_id": ""}
    with pytest.raises(store.MCPConfigError, match="fail-closed"):
        store.resolve_server_secrets(entry2, space_id="sp2")
    # 脱敏占位符回传更新 = 保留旧引用，不写坏
    updated = store.update_server("sec", {"env": {"PYTHONPATH": "***",
                                                  "API_TOKEN": "***"}})
    assert updated["env"]["API_TOKEN"] == "vault:mcp/sec/env/API_TOKEN"
    assert updated["env"]["PYTHONPATH"] == str(REPO_ROOT)


def test_secret_env_vault_unavailable_fail_closed(_cfg_env, monkeypatch):
    def _boom():
        raise RuntimeError("no backend")

    monkeypatch.setattr(store, "_vault", _boom)
    with pytest.raises(store.MCPConfigError, match="必须存保险库"):
        store.add_server({
            "name": "sec", "transport": "stdio", "command": sys.executable,
            "env": {"API_TOKEN": "s3cr3t-value"}, "enabled": True})
    assert store.load_servers() == []  # 明文零落盘


# ------------------------------------------------------------ 网关面
def _client():
    app = FastAPI()
    root = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    app.include_router(build_router(lambda: root))
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_redaction_binding_and_cache_invalidation(_cfg_env, monkeypatch):
    vault = InMemoryCredentialVault()
    monkeypatch.setattr(store, "_vault", lambda: vault)
    invalidations = []
    import src.ai.jarvis as jarvis_mod

    monkeypatch.setattr(jarvis_mod, "invalidate_tool_cache",
                        lambda: invalidations.append(1))
    client = _client()
    r = client.post("/v1/mcp/servers", json={
        "name": "ref", "transport": "stdio", "command": sys.executable,
        "args": ["-m", "src.mcp_client.reference_server"],
        "env": {"PYTHONPATH": str(REPO_ROOT), "API_TOKEN": "s3cr3t-value"},
        "enabled": True, "space_id": "sp1", "visible_bots": ["bot-a"]})
    assert r.status_code == 200, r.text
    assert "s3cr3t-value" not in r.text
    assert r.json()["server"]["env"]["API_TOKEN"] == "***"
    assert r.json()["server"]["space_id"] == "sp1"
    assert r.json()["server"]["visible_bots"] == ["bot-a"]
    listed = client.get("/v1/mcp/servers")
    assert "s3cr3t-value" not in listed.text
    assert listed.json()["servers"][0]["env"]["PYTHONPATH"] == "***"
    # 未分配员工调用 -> 403；已分配（不存在员工）过绑定后被员工校验拦
    store.save_discovered("ref", [READ_TOOL],
                          build_skill_manifest("ref", {}, [READ_TOOL]))
    r = client.post("/v1/mcp/servers/ref/call", json={
        "tool": "calculate", "arguments": {"expression": "1+1"},
        "bot_id": "bot-b"})
    assert r.status_code == 403, r.text
    assert "mcp_not_allocated" in r.text
    # bot-a 在名单内但无实际 Space（员工不存在）与绑定 sp1 不符 -> 403
    r = client.post("/v1/mcp/servers/ref/call", json={
        "tool": "calculate", "arguments": {"expression": "1+1"},
        "bot_id": "bot-a"})
    assert r.status_code == 403 and "mcp_not_allocated" in r.text
    # 未绑 Space 但已分配：过绑定闸，之后被员工存在校验拦（422）
    store.update_server("ref", {"space_id": ""})
    r = client.post("/v1/mcp/servers/ref/call", json={
        "tool": "calculate", "arguments": {"expression": "1+1"},
        "bot_id": "bot-a"})
    assert r.status_code == 422 and "unknown_bot" in r.text
    # 停用/删除都失效工具缓存
    before = len(invalidations)
    assert client.post("/v1/mcp/servers/ref/disable").status_code == 200
    assert client.delete("/v1/mcp/servers/ref").status_code == 200
    assert len(invalidations) >= before + 2


# ------------------------------------------------------------ 聊天双闸
def _assistant(bot_id, space_id):
    from src.ai.jarvis import JarvisAssistant
    from src.ai.tool_registry import Tool

    a = object.__new__(JarvisAssistant)
    a.agent_id = bot_id
    a.bot_row = {"id": bot_id, "space_id": space_id}
    a.allowed_tools = None
    a._tool_prompt = ""
    a.system_prompt = "base"
    a._tool_list = [Tool(
        tool_id="mcp.ref.calculate", name="mcp_ref_calculate",
        version="1.0.0", description="calc", capability="mcp.ref.calculate",
        schema={"type": "object", "properties": {}},
        fn=lambda **kw: "7", risk="LOW", permission="workspace.read")]
    return a


def test_chat_prompt_and_execute_gate(_cfg_env):
    _add_server(space_id="sp1", visible_bots=["bot-a"])
    denied = _assistant("bot-b", "sp1")
    denied.set_allowed_tools(None)
    assert "mcp_ref_calculate" not in denied.system_prompt
    out = denied._execute_tool("mcp_ref_calculate", {"expression": "3+4"})
    assert out["status"] == "forbidden"

    allowed = _assistant("bot-a", "sp1")
    allowed.set_allowed_tools(None)
    assert "mcp_ref_calculate" in allowed.system_prompt
    # 撤销分配后名单不变，提示闸也立刻收回、执行闸即拒
    store.update_server("ref", {"visible_bots": []})
    allowed.set_allowed_tools(None)
    assert "mcp_ref_calculate" not in allowed.system_prompt
    out = allowed._execute_tool("mcp_ref_calculate", {"expression": "3+4"})
    assert out["status"] == "forbidden"


# ------------------------------------------------------------ Connector 接线
def test_valid_access_token_for_bot_and_revoke(tmp_path):
    vault = InMemoryCredentialVault()
    center = ConnectionCenter(path=str(tmp_path / "cc.db"), vault=vault)
    vault.set("connctr/google-drive", json.dumps({
        "access_token": "tok-1", "expires_at": time.time() + 3600}))
    center.upsert_connected("google-drive", scopes=[],
                            credential_ref="connctr/google-drive",
                            visible_bots=["bot-a"])
    assert center.valid_access_token_for_bot(
        "google-drive", "bot-a") == "tok-1"
    assert center.credential_for_bot("google-drive", "bot-a")
    with pytest.raises(BotNotVisibleError):
        center.valid_access_token_for_bot("google-drive", "bot-b")
    # 移出名单 -> 下一次即拒；恢复后撤销连接 -> 下一次即拒
    center.set_visible_bots("google-drive", [])
    with pytest.raises(BotNotVisibleError):
        center.valid_access_token_for_bot("google-drive", "bot-a")
    center.set_visible_bots("google-drive", ["bot-a"])
    assert center.valid_access_token_for_bot(
        "google-drive", "bot-a") == "tok-1"
    center.revoke("google-drive")
    with pytest.raises(BotNotVisibleError):
        center.valid_access_token_for_bot("google-drive", "bot-a")


def test_gateway_patch_rebind_and_revoke(_cfg_env, monkeypatch):
    monkeypatch.setattr(store, "_vault", lambda: InMemoryCredentialVault())
    client = _client()
    r = client.post("/v1/mcp/servers", json={
        "name": "ref", "transport": "stdio", "command": sys.executable,
        "enabled": True})
    assert r.status_code == 200, r.text
    assert r.json()["server"]["visible_bots"] == []
    r = client.patch("/v1/mcp/servers/ref", json={
        "space_id": "sp1", "visible_bots": ["bot-a"]})
    assert r.status_code == 200, r.text
    assert r.json()["server"]["visible_bots"] == ["bot-a"]
    assert store.server_visible_to(store.get_server("ref"), "bot-a", "sp1")
    r = client.patch("/v1/mcp/servers/ref", json={"visible_bots": []})
    assert r.status_code == 200
    assert not store.server_visible_to(store.get_server("ref"), "bot-a", "sp1")
    assert client.patch("/v1/mcp/servers/ghost",
                        json={"visible_bots": []}).status_code == 404
