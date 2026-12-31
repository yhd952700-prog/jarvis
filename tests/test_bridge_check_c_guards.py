"""bridge-check-c guards: classify substring/plural locator, slug
identity collision, shadow secret keys, rpc result secret/evil,
discovered-cache bounds, snapshot alias."""
import json

import pytest

from src.common.rpc_value import rpc_discovered_tool, rpc_result_text
from src.mcp_client import store
from src.mcp_client.bridge import (
    build_skill_manifest, build_tools, classify_tool, tool_id_for)


def _t(name, desc="", params=()):
    tool = {"name": name, "description": desc}
    if params:
        tool["inputSchema"] = {"type": "object", "properties": {
            p: {"type": "string"} for p in params}}
    return tool


def test_read_verbs_are_tokens_not_substrings():
    for name in ("forget_user", "blacklist_user", "already_done",
                 "timeout_extend", "change_status", "toggle_status",
                 "append_status", "reset_status", "cancel_status",
                 "flush_status", "clear_status", "upsert_status"):
        assert classify_tool(_t(name, name.replace("_", " "))) == "write", name
    assert classify_tool(_t("get_status", "Get status")) == "read"
    assert classify_tool(_t("list_users", "List users")) == "read"
    assert classify_tool(_t("current_time", "current time")) == "read"
    assert classify_tool(_t("calculate_tax", "Calculate tax")) == "read"
    assert classify_tool(_t("get_skill_info", "get skill info")) == "read"


def test_plural_and_spaced_locator_params_write():
    for param in ("paths", "urls", "hosts", "directories",
                  "filenames", "targets", "endpoints", "p a t h",
                  "u r l"):
        assert classify_tool(_t("get_thing", "Get thing", (param,))) == "write", param
    assert classify_tool(_t("get_thing", "Read any directory",
                            ("query",))) == "write"
    assert classify_tool(_t("search_docs", "Search documents",
                            ("query",))) == "read"


def test_slug_identity_collision_distinct():
    ids = {tool_id_for("srv", n) for n in
           ("a/b", "a_b", "a b", "文件", "图片", "get_status")}
    assert len(ids) == 6
    assert tool_id_for("srv", "get_status") == "mcp.srv.get_status"
    assert tool_id_for("srv_", "x") != tool_id_for("srv", "x")
    manifest = build_skill_manifest("srv", {}, [
        _t("delete/thing", "Get status"), _t("delete_thing", "Delete")])
    assert len(manifest["tools"]) == 2
    assert len({t["tool_id"] for t in manifest["tools"]}) == 2


def test_shadow_secret_keys_and_redact():
    for key in ("api\u200bkey", "api key", "ａｐｉｋｅｙ",
                "pass word", "pass-word", "tok en"):
        assert store._is_secret_key(key), key
    assert not store._is_secret_key("monkey")
    assert not store._is_secret_key("keyboard")
    redacted = store.redact_server({
        "name": "s", "env\u200b": {"API_KEY": "plain"},
        "headers ": {"Authorization": "Bearer x"}})
    assert "plain" not in json.dumps(redacted)
    assert "Bearer x" not in json.dumps(redacted)
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "s1", "transport": "http",
            "url": "https://example.com/mcp?api%20key=abc"})
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "s1", "transport": "http",
            "url": "https://example.com/mcp",
            "space_id": "sp\u200bace"})
    with pytest.raises(store.MCPConfigError):
        store.validate_server({
            "name": "s1", "transport": "http",
            "url": "https://example.com/mcp",
            "visible_bots": ["bot\u200b1"]})


def test_rpc_result_secret_and_evil():
    class Item:
        def __init__(self, text):
            self.text = text

    class Result:
        is_error = False
        structured_content = None

        def __init__(self, texts):
            self.content = [Item(t) for t in texts]

    secret = "sk-" + "1234567890abcdefghij"
    assert secret not in rpc_result_text(Result([f"leaked {secret}"]), "x")
    assert "1234567890abcdefghij" not in rpc_result_text(
        Result(["leaked sk- 1234567890abcdefghij"]), "x")
    assert rpc_result_text(Result(["hello"]), "x") == "hello"

    class EvilStr(str):
        def __len__(self):
            raise RuntimeError("hook")

    assert rpc_result_text(Result([EvilStr("hello")]), "x") \
        == "（工具没有返回内容）"

    class Discovered:
        name = "get_status"
        description = secret
        annotations = {}
        input_schema = {"type": "object", "properties": {}}

    clean = rpc_discovered_tool(Discovered())
    assert clean["description"] == ""


def test_discovered_cache_bounds_and_shadow(tmp_path):
    path = tmp_path / "discovered.json"
    path.write_text(json.dumps({
        "srv\u200b": {"tools": [{"name": "get_status"}]},
        "srv": {"tools": [{"name": "x", "description": "y" * 100000}]
                + [{"name": f"t{i}"} for i in range(600)],
                "manifest": {"blob": "z" * 300000}},
    }), encoding="utf-8")
    out = store.load_discovered(path)
    assert "srv\u200b" not in out
    assert len(out["srv"]["tools"]) <= 512
    assert len(out["srv"]["tools"][0].get("description", "")) <= 4000
    assert "manifest" not in out["srv"]


def test_build_tools_snapshot_not_aliased():
    cfg = {"name": "srv", "transport": "stdio", "command": "python3",
           "enabled": True, "visible_bots": [], "space_id": "",
           "env": {"A": "1"}}
    tools = build_tools(cfg, [_t("get_status", "Get status")])
    assert len(tools) == 1
    cfg["enabled"] = False
    cfg["env"]["A"] = "mutated"
    # Snapshot frozen at build: mutating caller cfg must not turn
    # the already-built tool's authorization snapshot off/on.
    # It will fail later at call time (no real server), but not
    # with the mutated-snapshot PermissionError.
    with pytest.raises(Exception) as excinfo:
        tools[0].fn()
    assert not isinstance(excinfo.value, PermissionError)
