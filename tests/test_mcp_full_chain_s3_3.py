"""S3-3 MCP 全链测试：配置→启用→发现→登记（V7 清单）→聊天工具面调用→审计。

离线真实链路：参考 server 是真实 stdio 子进程，HTTP 发现用真实本地
FastMCP streamable HTTP 服务，不 mock 协议层。
"""

from __future__ import annotations

import asyncio
import json
import sys
import threading
import time
from pathlib import Path

import pytest
import uvicorn
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastmcp.server import FastMCP

from src.gateway.ai_management import GoalViewer
from src.gateway.mcp import build_router
from src.mcp_client import store
from src.mcp_client.bridge import (
    build_skill_manifest,
    build_tools,
    chat_tools_from_discovered,
    classify_tool,
    discover_server,
    register_into_registry,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def _cfg_env(monkeypatch, tmp_path):
    cfg = tmp_path / "servers.json"
    monkeypatch.setenv(store.CONFIG_ENV, str(cfg))
    monkeypatch.setenv("JARVIS_MCP_ADAPTER_ENABLED", "1")
    return cfg


def _ref_cfg(name="jarvis-reference", enabled=True):
    return {
        "name": name, "transport": "stdio", "command": sys.executable,
        "args": ["-m", "src.mcp_client.reference_server"],
        "env": {"PYTHONPATH": str(REPO_ROOT)}, "enabled": enabled, "timeout": 30.0,
    }


# ------------------------------------------------------------ 存储/校验
def test_store_crud_atomic_and_human_errors(_cfg_env):
    entry = store.add_server(_ref_cfg(enabled=False))
    assert entry["enabled"] is False
    raw = json.loads(Path(_cfg_env).read_text(encoding="utf-8"))
    assert raw["servers"][0]["name"] == "jarvis-reference"
    assert store.set_enabled("jarvis-reference", True)["enabled"] is True
    with pytest.raises(store.MCPConfigError, match="已经有一个叫"):
        store.add_server(_ref_cfg())
    with pytest.raises(store.MCPConfigError, match="不在允许名单"):
        store.add_server({"name": "bad", "transport": "stdio", "command": "curl"})
    with pytest.raises(store.MCPConfigError, match="没填 url"):
        store.add_server({"name": "bad2", "transport": "http"})
    with pytest.raises(store.MCPConfigError, match="没有叫"):
        store.set_enabled("ghost", True)
    assert store.remove_server("jarvis-reference") is True
    assert store.load_servers() == []


def test_empty_config_cold_start(_cfg_env, monkeypatch):
    monkeypatch.delenv("JARVIS_MCP_ADAPTER_ENABLED", raising=False)
    assert store.load_servers() == []
    assert chat_tools_from_discovered("boss") == []
    from src.ai.tools.kernel_tools import make_tools

    tools = make_tools("boss")
    assert tools  # 内置工具不受影响
    assert not any(t.tool_id.startswith("mcp.") for t in tools)


def test_bad_config_file_human_error(_cfg_env):
    Path(_cfg_env).write_text("{not json", encoding="utf-8")
    with pytest.raises(store.MCPConfigError, match="读不懂"):
        store.load_servers()


# ------------------------------------------------------------ 分类/清单
def test_classify_and_manifest():
    read_t = {"name": "get_time", "description": "get current time",
              "annotations": {"readOnlyHint": True}}
    write_t = {"name": "delete_file", "description": "delete a file", "annotations": {}}
    unknown_t = {"name": "frobnicate", "description": "does things", "annotations": {}}
    assert classify_tool(read_t) == "read"
    assert classify_tool(write_t) == "write"
    assert classify_tool(unknown_t) == "write"  # 拿不准按写（fail-closed）
    manifest = build_skill_manifest("srv", {"transport": "stdio"}, [read_t, write_t])
    assert manifest["format"] == "v7-skill-package"
    assert manifest["author"] == "mcp:srv"
    assert manifest["declared_risk"] == "HIGH"
    kinds = {t["name"]: t["kind"] for t in manifest["tools"]}
    assert kinds == {"get_time": "read", "delete_file": "write"}
    assert "来源" in manifest["description"] or "非系统指令" in manifest["description"]


# ------------------------------------------------------------ 发现（两类传输）
async def test_discover_stdio_reference_server(_cfg_env):
    tools = await discover_server(_ref_cfg())
    names = {t["name"] for t in tools}
    assert {"current_time", "calculate", "file_info"} <= names
    # R5-2 分类规则：带任意路径参数的工具一律判特权类/write，readOnlyHint
    # 不能推翻。file_info 行为只读（只报元信息），但因接受任意 path 参数，
    # 分类上是 write、走审批；current_time / calculate 仍为 read。
    kinds = {t["name"]: classify_tool(t) for t in tools}
    assert kinds["current_time"] == "read"
    assert kinds["calculate"] == "read"
    assert kinds["file_info"] == "write"


@pytest.fixture
def fastmcp_http_url():
    server = FastMCP("fake-remote-s3")

    @server.tool(name="ping")
    def ping(text: str) -> str:
        return f"pong:{text}"

    app = server.http_app(path="/mcp")
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    uv = uvicorn.Server(config)
    thread = threading.Thread(target=uv.run, daemon=True)
    thread.start()
    for _ in range(200):
        if uv.started:
            break
        time.sleep(0.05)
    port = uv.servers[0].sockets[0].getsockname()[1]
    yield f"http://127.0.0.1:{port}/mcp"
    uv.should_exit = True
    thread.join(timeout=10)


async def test_discover_http_server(fastmcp_http_url):
    tools = await discover_server(
        {"name": "remote", "transport": "http", "url": fastmcp_http_url, "timeout": 15.0})
    assert {t["name"] for t in tools} == {"ping"}


async def test_discover_bad_server_human_error(_cfg_env):
    with pytest.raises(RuntimeError, match="连不上 MCP server"):
        await discover_server({"name": "dead", "transport": "http",
                               "url": "http://127.0.0.1:9/mcp", "timeout": 2.0})


# ------------------------------------------------------------ 登记 + 执行
async def test_register_and_execute_via_tool_registry(_cfg_env):
    from src.ai.tool_registry import ToolRegistry, ToolStatus

    cfg = _ref_cfg()
    tool_dicts = await discover_server(cfg)
    registry = ToolRegistry()
    summary = register_into_registry(registry, cfg, tool_dicts)
    # R5-2：file_info 带任意 path 参数，判特权类、待审批，不直接激活。
    assert len(summary["activated"]) == 2
    assert summary["pending_approval"] == ["mcp.jarvis-reference.file_info"]
    tid = "mcp.jarvis-reference.calculate"
    assert registry.status(tid) == ToolStatus.ACTIVE
    tool = registry.get(tid)
    assert "来源 server：jarvis-reference" in tool.description
    result = registry.execute(tid, {"expression": "6*7"}, principal_id="boss")
    assert result.success, result.error
    assert "42" in str(result.output)


def test_write_tools_registered_but_not_activated(_cfg_env):
    from src.ai.tool_registry import ToolRegistry, ToolStatus

    cfg = _ref_cfg()
    registry = ToolRegistry()
    summary = register_into_registry(registry, cfg, [
        {"name": "delete_file", "description": "delete a file",
         "inputSchema": {"type": "object", "properties": {}}, "annotations": {}},
    ])
    assert summary["activated"] == []
    assert summary["pending_approval"] == ["mcp.jarvis-reference.delete_file"]
    assert registry.status("mcp.jarvis-reference.delete_file") == ToolStatus.APPROVED
    result = registry.execute("mcp.jarvis-reference.delete_file", {}, principal_id="boss")
    assert result.success is False  # 未激活，执行层拒绝


# ------------------------------------------------------------ 聊天可达
async def test_chat_surface_reaches_mcp_tool(_cfg_env):
    cfg = store.add_server(_ref_cfg())
    tool_dicts = await discover_server(cfg)
    manifest = build_skill_manifest(cfg["name"], cfg, tool_dicts)
    store.save_discovered(cfg["name"], tool_dicts, manifest)

    from src.ai.tools.kernel_tools import make_tools

    tools = make_tools("boss")
    mcp_tools = {t.tool_id: t for t in tools if t.tool_id.startswith("mcp.")}
    assert "mcp.jarvis-reference.calculate" in mcp_tools
    out = mcp_tools["mcp.jarvis-reference.calculate"].fn(expression="3+4")
    assert "7" in str(out)


# ------------------------------------------------------------ 网关管理面
def _client(viewer):
    app = FastAPI()
    app.include_router(build_router(lambda: viewer))
    return TestClient(app, raise_server_exceptions=False)


def test_gateway_management_requires_owner(_cfg_env):
    member = GoalViewer(principal="m1", subtree=("m1",), is_root=False)
    client = _client(member)
    assert client.get("/v1/mcp/servers").status_code == 403
    assert client.post("/v1/mcp/servers", json={"name": "x"}).status_code == 403


def test_gateway_full_chain(_cfg_env):
    root = GoalViewer(principal="boss", subtree=("boss",), is_root=True)
    client = _client(root)
    assert client.get("/v1/mcp/servers").json()["count"] == 0

    r = client.post("/v1/mcp/servers", json={
        "name": "jarvis-reference", "transport": "stdio", "command": sys.executable,
        "args": ["-m", "src.mcp_client.reference_server"],
        "env": {"PYTHONPATH": str(REPO_ROOT)}, "enabled": False})
    assert r.status_code == 200, r.text
    # 重名给人话
    r = client.post("/v1/mcp/servers", json={
        "name": "jarvis-reference", "transport": "stdio", "command": sys.executable})
    assert r.status_code == 422 and "已经有一个叫" in r.text
    # 坏命令给人话
    r = client.post("/v1/mcp/servers", json={
        "name": "bad", "transport": "stdio", "command": "curl"})
    assert r.status_code == 422 and "不在允许名单" in r.text
    # 未启用不能发现
    r = client.post("/v1/mcp/servers/jarvis-reference/discover")
    assert r.status_code == 409
    # 启用 → 发现 → 清单 → 调用
    assert client.post("/v1/mcp/servers/jarvis-reference/enable").status_code == 200
    r = client.post("/v1/mcp/servers/jarvis-reference/discover")
    assert r.status_code == 200, r.text
    assert "calculate" in {t["name"] for t in r.json()["tools"]}
    assert r.json()["manifest"]["format"] == "v7-skill-package"
    r = client.post("/v1/mcp/servers/jarvis-reference/call",
                    json={"tool": "calculate", "arguments": {"expression": "10/4"}})
    assert r.status_code == 200, r.text
    assert "2.5" in r.json()["result"]
    assert r.json()["source"] == "mcp:jarvis-reference"
    # 未发现工具拒绝
    r = client.post("/v1/mcp/servers/jarvis-reference/call",
                    json={"tool": "nope", "arguments": {}})
    assert r.status_code == 422
    # 停用 → 删除
    assert client.post("/v1/mcp/servers/jarvis-reference/disable").status_code == 200
    assert client.delete("/v1/mcp/servers/jarvis-reference").status_code == 200
    assert client.get("/v1/mcp/servers").json()["count"] == 0
    assert client.delete("/v1/mcp/servers/jarvis-reference").status_code == 404
