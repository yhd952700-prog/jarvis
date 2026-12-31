"""MCP 唯一权威批负测（2026-12-19 分片A）。

口径：协议/会话/工具发现判定走 FastMCP（Apache-2.0，基于官方 mcp SDK）
唯一权威；server 注册唯一权威是 src/mcp_client/store.py；适配层不得再有
第二套配置注册表/健康检查子进程/资源提示词手写缓存。边界负测：跨 Space、
敏感（destructive）恒走审批分类、明文凭证拒、后端不可用 fail-closed。
"""

from __future__ import annotations

import pytest

from src.mcp_client import store
from src.mcp_client.bridge import classify_tool, discover_server, fresh_authorized_cfg


# ---------------------------------------------------------- 工具发现判定
def test_destructive_hint_forces_write_classification():
    # 官方 ToolAnnotations.destructiveHint=true 即破坏性工具，
    # 名字再像只读也必须走审批（write 类），恒问不放行。
    assert classify_tool({
        "name": "get_record", "description": "get a record",
        "annotations": {"destructiveHint": True},
    }) == "write"
    assert classify_tool({
        "name": "get_record", "description": "get a record",
        "annotations": {"destructive_hint": True},
    }) == "write"
    # 注解自相矛盾（自称只读 + 破坏性）fail-closed 按破坏性判。
    assert classify_tool({
        "name": "get_record", "description": "get a record",
        "annotations": {"readOnlyHint": True, "destructiveHint": True},
    }) == "write"


# ---------------------------------------------------------- 明文凭证拒
def test_plaintext_credentials_in_url_args_auth_rejected():
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "x", "transport": "http",
            "url": "https://user:pass@example.com/mcp"})
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "x", "transport": "http",
            "url": "https://example.com/mcp?token=abc123"})
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "x", "transport": "stdio", "command": "python3",
            "args": ["server.py", "--api-key=abc123"]})
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "x", "transport": "http",
            "url": "https://example.com/mcp", "auth": "Bearer abc123"})


def test_clean_http_config_with_oauth_still_accepted():
    entry = store.validate_server({
        "name": "x", "transport": "http",
        "url": "https://example.com/mcp", "auth": "oauth"})
    assert entry["auth"] == "oauth"


# ---------------------------------------------------------- 发现 fail-closed
@pytest.mark.asyncio
async def test_discovery_list_tools_failure_is_not_fake_success(monkeypatch):
    """tools/list 失败不得伪装成「连接成功、零工具」。"""
    import src.adapters.mcp.mcp_adapter as adapter_mod

    class _FakeClient:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def list_tools(self):
            raise RuntimeError("tools/list exploded")

    monkeypatch.setattr(adapter_mod, "Client", _FakeClient)
    adapter = adapter_mod.MCPAdapter()
    adapter.servers["ref"] = adapter_mod.MCPServerConfig(
        name="ref", command="python3", args=["-c", "pass"], enabled=True)
    assert await adapter.connect_server("ref") is False
    assert "ref" not in adapter.sessions
    assert adapter.get_connection_error("ref") is not None


@pytest.mark.asyncio
async def test_discover_unreachable_backend_raises_not_empty():
    with pytest.raises(RuntimeError):
        await discover_server({
            "name": "down", "transport": "http",
            "url": "http://127.0.0.1:9/mcp", "timeout": 2.0,
            "enabled": True})


# ---------------------------------------------------------- 唯一注册权威
def test_adapter_has_no_second_registry_or_dead_surfaces():
    import src.adapters.mcp.mcp_adapter as adapter_mod

    for dead in ("load_config", "save_config", "add_server", "remove_server",
                 "read_resource", "get_prompt", "list_resources",
                 "list_prompts", "get_all_resources", "get_all_prompts"):
        assert not hasattr(adapter_mod.MCPAdapter, dead), dead
    for dead in ("initialize_mcp", "get_mcp_adapter", "shutdown_mcp",
                 "run_health_checks"):
        assert not hasattr(adapter_mod, dead), dead


def test_from_store_cfg_single_conversion():
    from src.adapters.mcp.mcp_adapter import MCPServerConfig

    cfg = MCPServerConfig.from_store_cfg({
        "name": "ref", "transport": "http", "url": "https://example.com/mcp",
        "headers": {"Authorization": "Bearer x"}, "auth": "oauth",
        "timeout": 7, "enabled": False, "space_id": "sp1",
        "visible_bots": ["bot-a"]})
    assert cfg.name == "ref"
    assert cfg.transport == "http"
    assert cfg.url == "https://example.com/mcp"
    assert cfg.headers == {"Authorization": "Bearer x"}
    assert cfg.auth == "oauth"
    assert cfg.timeout == 7.0
    # 调用面已做启用/授权新鲜复核，执行配置恒 enabled。
    assert cfg.enabled is True


# ---------------------------------------------------------- 跨 Space 负测
def test_cross_space_and_unlisted_bot_denied(tmp_path, monkeypatch):
    cfg_path = tmp_path / "servers.json"
    monkeypatch.setenv(store.CONFIG_ENV, str(cfg_path))
    store.add_server({
        "name": "ref", "transport": "stdio", "command": "python3",
        "args": ["-c", "pass"], "enabled": True,
        "space_id": "sp1", "visible_bots": ["bot-a"]})
    # 同员工跨 Space 拒；未列名员工同 Space 拒；Jarvis 本体跨绑 Space 拒。
    with pytest.raises(PermissionError):
        fresh_authorized_cfg("ref", "bot-a", "sp2")
    with pytest.raises(PermissionError):
        fresh_authorized_cfg("ref", "bot-b", "sp1")
    with pytest.raises(PermissionError):
        fresh_authorized_cfg("ref", "", None)
    # 正例：列名员工 + 绑定 Space 放行。
    assert fresh_authorized_cfg("ref", "bot-a", "sp1")["name"] == "ref"
