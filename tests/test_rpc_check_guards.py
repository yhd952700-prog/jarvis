"""rpc-check guards: MCP client bridge remote-call shapes fail-closed."""
import asyncio
import types

import pytest

from src.common.rpc_value import (
    rpc_arguments_or_none, rpc_fingerprint, rpc_result_text,
)
from src.mcp_client import bridge


def _runner():
    r = bridge._LoopRunner.__new__(bridge._LoopRunner)
    r._adapters = {}
    r._server_locks = {}
    return r


def test_call_entry_judges_garbage_before_adapter():
    r = _runner()
    for cfg, tool, args, kw in [
        (None, "tool", {}, {}),
        ({}, "tool", {}, {}),
        ({"name": {"secret": "x"}}, "tool", {}, {}),
        ({"name": "s"}, {"secret": 1}, {}, {}),
        ({"name": "s"}, "tool", ["a"], {}),
        ({"name": "s"}, "tool", {"x": float("nan")}, {}),
        ({"name": "s"}, "tool", {}, {"agent_id": {"secret": 1}}),
        ({"name": "s"}, "tool", {}, {"space_id": ["sp"]}),
    ]:
        with pytest.raises(ValueError) as exc:
            asyncio.run(r._call(cfg, tool, args, **kw))
        assert "secret" not in str(exc.value)


def test_discover_entry_judges_garbage_before_adapter():
    for cfg in (None, {}, {"name": ["x"]}, {"name": "  "}):
        with pytest.raises(ValueError):
            asyncio.run(bridge.discover_server(cfg))


def test_arguments_json_safe_bounded():
    assert rpc_arguments_or_none({"a": [1, "x", None, True]}) == {
        "a": [1, "x", None, True]}
    assert rpc_arguments_or_none(["a"]) is None
    assert rpc_arguments_or_none({1: "a"}) is None
    assert rpc_arguments_or_none({"x": float("inf")}) is None
    assert rpc_arguments_or_none({"x": {1, 2}}) is None
    deep = cur = {}
    for _ in range(40):
        cur["n"] = {}
        cur = cur["n"]
    assert rpc_arguments_or_none(deep) is None


def test_fingerprint_hashes_secrets_and_distinguishes_configs():
    cfg = {"name": "s", "command": "c", "env": {"API_KEY": "sk-live-123"},
           "headers": {"Authorization": "Bearer abc"}}
    fp = rpc_fingerprint(cfg)
    assert fp and "sk-live-123" not in fp and "Bearer" not in fp
    assert len(fp) == 64
    other = dict(cfg, env={"API_KEY": "sk-other"})
    assert rpc_fingerprint(other) != fp
    assert rpc_fingerprint({"env": {"x": {1, 2}}}) is None
    assert rpc_fingerprint(None) is None


def test_result_text_judges_content_shapes():
    ok = types.SimpleNamespace(
        content=[types.SimpleNamespace(text="hi")],
        is_error=False, structured_content=None)
    assert rpc_result_text(ok, "tool") == "hi"
    bad_text = types.SimpleNamespace(
        content=[types.SimpleNamespace(text={"secret": "x"})],
        is_error=False, structured_content=None)
    out = rpc_result_text(bad_text, "tool")
    assert "secret" not in out
    fake_error = types.SimpleNamespace(
        content=[types.SimpleNamespace(text="fine")],
        is_error="false", structured_content=None)
    assert rpc_result_text(fake_error, "tool") == "fine"
    real_error = types.SimpleNamespace(
        content=[types.SimpleNamespace(text="boom")],
        is_error=True, structured_content=None)
    assert "boom" in rpc_result_text(real_error, "tool")
    structured = types.SimpleNamespace(
        content=[], is_error=False,
        structured_content={"x": {1, 2}, "secret": "y"})
    out = rpc_result_text(structured, "tool")
    assert "secret" not in out and "y" not in out
    assert rpc_result_text(None, "tool")
    assert rpc_result_text(types.SimpleNamespace(content="abc"), "tool")


def test_call_sync_judges_timeout_and_identity():
    with pytest.raises(ValueError):
        bridge.call_external_tool_sync(
            {"name": "s"}, "tool", {}, timeout=float("nan"))
    with pytest.raises(ValueError):
        bridge.call_external_tool_sync(
            {"name": {"secret": 1}}, "tool", {}, timeout=5)
