"""MCP surface guards (mcp-check 20261226).

Registration: docs/MCP-CHECK-20261226.md
"""
import pytest

from src.adapters.mcp.mcp_adapter import MCPAdapter, MCPServerConfig
from src.common.mcp_value import (
    mcp_args_or_none, mcp_mapping_or_none, mcp_name_or_none,
    mcp_timeout_or_none, mcp_url_or_none,
)
from src.mcp_client import bridge, store


def test_authority_shapes():
    assert mcp_name_or_none(" srv-1 ") == "srv-1"
    for bad in (["srv"], 42, "a\nb", "x" * 65, "", "-lead"):
        assert mcp_name_or_none(bad) is None
    assert mcp_timeout_or_none(30) == 30.0
    for bad in ("30", True, float("nan"), float("inf"), 0, -1, 601, None):
        assert mcp_timeout_or_none(bad) is None
    assert mcp_args_or_none(["--flag", "v"]) == ["--flag", "v"]
    for bad in ("--flag", [42], ["x" * 4097], ["a"] * 65):
        assert mcp_args_or_none(bad) is None
    assert mcp_mapping_or_none({"A": "1"}) == {"A": "1"}
    for bad in (["A=1"], {1: "x"}, {"A": ["x"]}, {"A\nB": "x"},
                {"A": "x" * 8193}):
        assert mcp_mapping_or_none(bad) is None
    assert mcp_url_or_none("https://example.com/mcp") == \
        "https://example.com/mcp"
    for bad in ("https://", "https://exa mple.com/mcp",
                "javascript:alert(1)", "https://user:pw@example.com/mcp",
                ["https://example.com"]):
        assert mcp_url_or_none(bad) is None


def test_classify_hints_and_locators_fail_closed():
    base = {"name": "get_thing", "description": "get thing"}
    for hint in ("false", 1, "true", []):
        assert bridge.classify_tool(
            {**base, "annotations": {"readOnlyHint": hint}}) == "write"
    assert bridge.classify_tool(
        {**base, "annotations": {"readOnlyHint": True}}) == "read"
    assert bridge.classify_tool(
        {**base, "annotations": {"readOnlyHint": False}}) == "write"
    for schema in (
        {"type": "object", "properties": {"targetUrl": {"type": "string"}}},
        {"type": "object", "properties": {"filePath": {"type": "string"}}},
        {"type": "object", "$defs": {"x": {"type": "object", "properties":
                                            {"path": {"type": "string"}}}}},
        {"type": "object", "patternProperties": {".*": {
            "type": "object", "properties": {"url": {"type": "string"}}}}},
        {"type": "object", "properties": {"opts": {"type": "object",
         "properties": {"endpointUrl": {"type": "string"}}}}},
    ):
        assert bridge.classify_tool(
            {**base, "inputSchema": schema,
             "annotations": {"readOnlyHint": True}}) == "write"


def test_store_validate_and_set_enabled_shapes(tmp_path):
    path = tmp_path / "servers.json"
    entry = store.add_server(
        {"name": "s1", "transport": "stdio", "command": "python3",
         "enabled": False}, path=path)
    assert entry["enabled"] is False
    with pytest.raises(store.MCPConfigError):
        store.set_enabled("s1", "false", path=path)
    assert store.get_server("s1", path=path)["enabled"] is False
    assert store.set_enabled("s1", True, path=path)["enabled"] is True
    bad_payloads = (
        {"name": "s2", "transport": "stdio", "command": "python3",
         "space_id": ["sp"]},
        {"name": "s2", "transport": "stdio", "command": "python3",
         "env": {"PYTHONPATH": ["/x"]}},
        {"name": "s2", "transport": "stdio", "command": "python3",
         "args": ["--api-key", "sk-plain-secret"]},
        {"name": "s2", "transport": "stdio", "command": "python3",
         "args": ["--token:sk-plain-secret"]},
        {"name": "s2", "transport": "http", "url": "https://"},
        {"name": "s2", "transport": "http",
         "url": "https://example.com/mcp#token=sk-plain-secret"},
        {"name": "s2", "transport": "http",
         "url": "https://example.com/mcp",
         "headers": {"X-Custom": ["a"]}},
        {"name": "s2", "transport": "stdio", "command": "python3",
         "timeout": "30"},
        {"name": ["s2"], "transport": "stdio", "command": "python3"},
        {"name": "s2", "transport": ["stdio"], "command": "python3"},
    )
    for payload in bad_payloads:
        with pytest.raises(store.MCPConfigError):
            store.validate_server(payload)


def test_adapter_config_shapes():
    cfg = MCPServerConfig.from_store_cfg(
        {"name": "x", "command": "python3", "args": ["--flag"],
         "timeout": 7})
    assert cfg.args == ["--flag"] and cfg.timeout == 7.0
    for bad in (
        {"name": ["x"]},
        {"name": "x", "args": "--flag"},
        {"name": "x", "args": [42]},
        {"name": "x", "timeout": "x"},
        {"name": "x", "timeout": True},
        {"name": "x", "timeout": float("nan")},
        {"name": "x", "env": ["A=1"]},
        {"name": "x", "headers": {"A": ["1"]}},
        {"name": "x", "transport": ["stdio"]},
        {"name": "x", "transport": "http", "url": "javascript:alert(1)"},
        "not-a-dict",
    ):
        with pytest.raises(ValueError):
            MCPServerConfig.from_store_cfg(bad)
    with pytest.raises(ValueError):
        MCPServerConfig(name="x", command="python3", enabled="false")
    with pytest.raises(ValueError):
        MCPServerConfig(name="x", command="python3", args="--flag")
    with pytest.raises(ValueError):
        MCPAdapter({"x": "not-a-config"})
    with pytest.raises(ValueError):
        MCPAdapter({42: MCPServerConfig(name="x")})


def test_visibility_discovered_and_build_tools_shapes(tmp_path):
    assert store.server_visible_to(["x"], "bot1") is False
    assert store.server_visible_to(
        {"space_id": ["sp"], "visible_bots": ["bot1"]},
        "bot1", "sp") is False
    assert store.server_visible_to(
        {"space_id": "", "visible_bots": ["bot1"]}, ["bot1"]) is False
    path = tmp_path / "discovered.json"
    with pytest.raises(store.MCPConfigError):
        store.save_discovered(["s"], [], {}, path=path)
    with pytest.raises(store.MCPConfigError):
        store.save_discovered("s", "not-tools", {}, path=path)
    tools = bridge.build_tools(
        {"name": "s1", "enabled": True},
        [{"name": "get_a", "description": "get"},
         {"name": "get_a", "description": "get"},
         {"name": ["get_b"], "description": "get"},
         {"name": "x" * 201, "description": "get"}])
    assert [t.tool_id for t in tools] == ["mcp.s1.get_a"]


def test_manifest_shapes_no_repr():
    manifest = bridge.build_skill_manifest(
        "s1", {"transport": ["stdio"]},
        [{"name": ["get_a"], "description": ["x"]},
         {"name": "get_b", "description": "get b"}])
    assert [t["name"] for t in manifest["tools"]] == ["get_b"]
    assert "get_a" not in str(manifest)
    assert manifest["source"]["transport"] == "stdio"
