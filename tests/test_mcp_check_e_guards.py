"""mcp-check-e guards: namespace/case-shadow/split-secret residual."""
import json

import pytest

from src.common import mcp_value as m
from src.mcp_client import store as s

SECRET = "sk-" + "A" * 32


def test_name_and_identity_namespace_reserved_windows():
    for bad in ("CON", "con.txt", "COM1", "aux", "null",
                "global_legacy", "srv.", "progra~1"):
        assert m.mcp_name_or_none(bad) is None, bad
    assert m.mcp_name_or_none("console") == "console"
    assert m.mcp_name_or_none("my-server_1") == "my-server_1"
    for bad in ("agent:alice", "human/alice", "agent.alice",
                "space:acme", "CON", "con.txt", "alice:ads",
                "alice::$DATA", "alice%3aads", "%61lice",
                "alice%20bob", "../alice", "a/b"):
        assert m.mcp_identity_or_none(bad) is None, bad
    assert m.mcp_identity_or_none("alice") == "alice"
    assert m.mcp_identity_or_none("café") == "café"
    assert m.mcp_identity_or_none("100% coverage") == "100% coverage"


def test_case_shadow_duplicates():
    with pytest.raises(s.MCPConfigError):
        s.validate_server(
            {"name": "ALPHA", "transport": "http",
             "url": "https://example.com/mcp"},
            existing_names={"Alpha"})
    entry = s.validate_server(
        {"name": "srv", "transport": "http",
         "url": "https://example.com/mcp",
         "visible_bots": ["alice", "ALICE", "bob"]})
    assert entry["visible_bots"] == ["alice", "bob"]
    assert m.mcp_mapping_or_none({"PATH": "a", "path": "b"}) is None
    assert m.mcp_mapping_or_none({"PATH": "a", "HOME": "b"}) == {
        "PATH": "a", "HOME": "b"}


def test_split_secret_and_shadow_glyph_text():
    for split in ("s.k-" + "A" * 32, "sk@-" + "A" * 32,
                  "sk_-" + "A" * 32, "ghp/." + "A" * 32,
                  "sk#-" + "A" * 32):
        assert m.mcp_args_or_none([split]) is None, split
        assert m.mcp_description_or_empty("x " + split) == "", split
        assert m.mcp_result_text_or_empty("out " + split) == "", split
    assert m.mcp_description_or_empty("hi \ue000there") == ""
    assert m.mcp_description_or_empty("hi \u0378there") == ""
    assert m.mcp_description_or_empty("\u0301hello") == ""
    assert m.mcp_reason_or_none("ok \ue000") is None
    assert m.mcp_description_or_empty("查询 café 状态") == "查询 café 状态"
    assert m.mcp_args_or_none(["--port", "8080"]) == ["--port", "8080"]


def test_secret_value_innocuous_key_and_redact(monkeypatch):
    stored = {}

    class FakeVault:
        def set(self, ref, text, ownership=None):
            stored[ref] = text

    monkeypatch.setattr(s, "_vault", lambda: FakeVault())
    entry = s.validate_server(
        {"name": "srv", "transport": "http",
         "url": "https://example.com/mcp",
         "headers": {"X-Custom": "Bearer " + SECRET, "X-Ok": "plain"}})
    assert SECRET not in json.dumps(entry)
    assert entry["headers"]["X-Custom"].startswith("vault:")
    assert entry["headers"]["X-Ok"] == "plain"
    redacted = s.redact_server({
        "name": "srv",
        "url": "https://example.com/mcp?x=" + SECRET,
        "args": ["--api-key", SECRET, "--port", "8080"],
        "env": {"A": "v"}})
    assert SECRET not in json.dumps(redacted)
    assert "8080" in json.dumps(redacted)


def test_discovered_tool_names_and_duplicate_json_keys(tmp_path):
    disc = tmp_path / "discovered.json"
    disc.write_text(json.dumps({"srv": {"tools": [
        {"name": SECRET, "description": "ok"},
        {"name": "x" * 5000},
        {"name": "bad\ue000name"},
        {"name": "get_info", "description": "ok"},
        {"name": "GET_INFO", "description": "shadow dup"},
    ], "manifest": {"a": 1}}}), encoding="utf-8")
    tools = s.load_discovered(disc)["srv"]["tools"]
    assert [t["name"] for t in tools] == ["get_info"]

    cfg = tmp_path / "servers.json"
    cfg.write_text(
        '{"servers":[{"name":"srv","enabled":false,"enabled":true}]}',
        encoding="utf-8")
    with pytest.raises(s.MCPConfigError):
        s.load_servers(cfg)
    cfg.write_text(json.dumps(
        {"servers": [{"name": "Alpha"}, {"name": "ALPHA"}]}),
        encoding="utf-8")
    assert [e["name"] for e in s.load_servers(cfg)] == ["Alpha"]


def test_visible_to_canonical_identity():
    cfg = {"space_id": "acme", "visible_bots": ["alice"]}
    assert s.server_visible_to(cfg, "ａｌｉｃｅ", "ａｃｍｅ") is True
    assert s.server_visible_to(cfg, "alice", "acme") is True
    assert s.server_visible_to(cfg, "ALICE", "acme") is False
    assert s.server_visible_to(
        {"visible_bots": ["ａｌｉｃｅ"]}, "alice") is True
    assert s.server_visible_to(
        {"space_id": "agent:acme", "visible_bots": ["alice"]},
        "alice", "agent:acme") is False
