"""MCP 面扫查第二批：畸形存量配置/发现缓存 fail-closed + 分类绕过封堵。

实证缺口（2026-12-26）：
- visible_bots 写成字符串 "bot1" 时逐字匹配，员工 "b" 被授权；
- enabled="false"（字符串）经 bool() 变 True，停用变启用；
- timeout=NaN/True 放行校验；
- get_and_purge / list_and_wipe / fetch_and_transfer_funds 等
  破坏/转移类工具因含只读动词被判 read 直接放行；
- 嵌套 schema 里的 path 参数绕过定位符判定；
- 存量 servers.json 重复名时 get_server 取首条、聊天面 dict 取末条，
  授权判定与执行复核看的不是同一条配置；无名条目让 add/授权面崩；
- discovered.json 畸形（tools 非数组/条目非对象）让聊天/授权面崩。
"""
import json

import pytest

from src.mcp_client import store
from src.mcp_client.bridge import classify_tool


# ---------------------------------------------------------- 分类绕过
@pytest.mark.parametrize("name,desc", [
    ("get_and_purge_records", "get records then purge them"),
    ("list_and_wipe", "list then wipe everything"),
    ("search_destroy", "search and destroy"),
    ("fetch_and_transfer_funds", "fetch balance and transfer funds"),
    ("get_then_erase", "get then erase"),
    ("list_revoke_tokens", "list and revoke tokens"),
    ("get_payment_status_and_refund", "get payment status and refund"),
    ("purgeRecords", "purge records"),
])
def test_destructive_tokens_classify_write(name, desc):
    assert classify_tool({"name": name, "description": desc}) == "write"


def test_read_tools_still_read():
    # token 判定不能误伤：skill 含 kill 子串、payload 含 pay 子串。
    assert classify_tool({"name": "get_skill_info",
                          "description": "get skill info"}) == "read"
    assert classify_tool({"name": "list_payloads",
                          "description": "list payloads"}) == "read"
    assert classify_tool({"name": "search_docs",
                          "description": "search documents",
                          "inputSchema": {"type": "object", "properties": {
                              "query": {"type": "string"}}}}) == "read"


def test_nested_locator_param_classifies_write():
    tool = {"name": "get_status", "description": "status",
            "inputSchema": {"type": "object", "properties": {
                "opts": {"type": "object", "properties": {
                    "path": {"type": "string"}}}}}}
    assert classify_tool(tool) == "write"
    tool2 = {"name": "get_status", "description": "status",
             "inputSchema": {"type": "object", "properties": {
                 "targets": {"type": "array", "items": {
                     "type": "object", "properties": {
                         "url": {"type": "string"}}}}}}}
    assert classify_tool(tool2) == "write"


@pytest.mark.parametrize("param", ["command", "cmd", "script", "code",
                                   "sql", "target", "destination",
                                   "endpoint", "host"])
def test_privileged_params_classify_write(param):
    tool = {"name": "get_result", "description": "get result",
            "inputSchema": {"type": "object", "properties": {
                param: {"type": "string"}}}}
    assert classify_tool(tool) == "write"


def test_classify_non_dict_fail_closed():
    assert classify_tool("get_status") == "write"  # type: ignore[arg-type]
    assert classify_tool(None) == "write"  # type: ignore[arg-type]


# ---------------------------------------------------------- 授权/启用
def test_visible_bots_string_not_char_matched():
    cfg = {"space_id": "", "visible_bots": "bot1"}
    assert store.server_visible_to(cfg, "b", None) is False
    assert store.server_visible_to(cfg, "bot1", None) is False
    cfg2 = {"space_id": "", "visible_bots": [123, None]}
    assert store.server_visible_to(cfg2, "123", None) is False


def test_server_enabled_strict_bool():
    assert store.server_enabled({"enabled": True}) is True
    for bad in ("false", "true", 1, "yes", None):
        assert store.server_enabled({"enabled": bad}) is False
    assert store.server_enabled({}) is False


def test_validate_rejects_string_enabled_and_bad_timeout():
    base = {"name": "x", "transport": "http", "url": "https://e.com"}
    with pytest.raises(store.MCPConfigError):
        store.validate_server({**base, "enabled": "false"})
    for bad in ("nan", float("nan"), float("inf"), True):
        with pytest.raises(store.MCPConfigError):
            store.validate_server({**base, "timeout": bad})
    ok = store.validate_server({**base, "enabled": True, "timeout": 30})
    assert ok["enabled"] is True and ok["timeout"] == 30.0


# ---------------------------------------------------------- 存量文件
def test_load_servers_dedupes_first_wins_and_drops_nameless(tmp_path):
    p = tmp_path / "servers.json"
    p.write_text(json.dumps({"servers": [
        {"name": "dup", "enabled": True, "space_id": "sp1",
         "visible_bots": ["bot-a"]},
        {"name": "dup", "enabled": True, "space_id": "",
         "visible_bots": ["bot-b"]},
        {"enabled": True},
        {"name": 123, "enabled": True},
        "junk",
        {"name": "solo", "enabled": False},
    ]}), encoding="utf-8")
    servers = store.load_servers(p)
    assert [s["name"] for s in servers] == ["dup", "solo"]
    # 首条为准：与 get_server 同一条，授权判定不被末条覆盖。
    assert servers[0]["space_id"] == "sp1"
    assert store.get_server("dup", p)["visible_bots"] == ["bot-a"]


def test_load_discovered_sanitizes_malformed(tmp_path):
    p = tmp_path / "discovered.json"
    p.write_text(json.dumps({
        "good": {"tools": [{"name": "get_x"}, "junk", 42],
                 "manifest": {"name": "m"}},
        "bad-tools": {"tools": "get_x", "manifest": "junk"},
        "bad-entry": "junk",
    }), encoding="utf-8")
    data = store.load_discovered(p)
    assert data["good"]["tools"] == [{"name": "get_x"}]
    assert data["good"]["manifest"] == {"name": "m"}
    assert data["bad-tools"]["tools"] == []
    assert "manifest" not in data["bad-tools"]
    assert "bad-entry" not in data
