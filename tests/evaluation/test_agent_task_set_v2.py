"""Route I expansion v2: schema strictness + lifecycle + concurrency.

Real ToolRegistry/ToolRouter runs. LLM tool-choice stays NOT_VERIFIED.
"""
from __future__ import annotations

import threading

from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter


def _router(schema, fn=None):
    reg = ToolRegistry(timeout_seconds=5.0)
    tool = Tool(tool_id="t", name="t", version="1", description="t",
                capability="cap.t", schema=schema,
                fn=fn or (lambda **kw: kw), permission="workspace.read")
    reg.register(tool)
    assert reg.validate("t") and reg.approve("t") and reg.activate("t")
    return reg, ToolRouter(reg)


def test_bool_is_not_integer():
    calls = []
    _, router = _router(
        {"type": "object", "properties": {"x": {"type": "integer"}},
         "required": ["x"]},
        lambda x: calls.append(x))
    assert not router.execute("cap.t", {"x": True}).success
    assert calls == []


def test_array_items_validated():
    calls = []
    _, router = _router(
        {"type": "object",
         "properties": {"xs": {"type": "array",
                               "items": {"type": "integer"}}},
         "required": ["xs"]},
        lambda xs: calls.append(xs))
    assert not router.execute("cap.t", {"xs": [1, "a"]}).success
    assert router.execute("cap.t", {"xs": [1, 2]}).success
    assert calls == [[1, 2]]


def test_enum_enforced():
    _, router = _router(
        {"type": "object",
         "properties": {"m": {"type": "string", "enum": ["a", "b"]}},
         "required": ["m"]})
    assert not router.execute("cap.t", {"m": "c"}).success
    assert router.execute("cap.t", {"m": "a"}).success


def test_additional_properties_false_rejected():
    _, router = _router(
        {"type": "object", "properties": {"x": {"type": "integer"}},
         "additionalProperties": False})
    assert not router.execute("cap.t", {"x": 1, "y": 2}).success
    assert router.execute("cap.t", {"x": 1}).success


def test_revoked_tool_not_executable():
    reg, router = _router({"type": "object", "properties": {}})
    assert router.execute("cap.t", {}).success
    assert reg.revoke("t")
    assert not router.execute("cap.t", {}).success


def test_concurrent_executions_all_land():
    seen, lock = [], threading.Lock()

    def work(n):
        with lock:
            seen.append(n)
        return n * 2

    _, router = _router(
        {"type": "object", "properties": {"n": {"type": "integer"}},
         "required": ["n"]}, work)
    results = []
    threads = [threading.Thread(
        target=lambda i=i: results.append(
            router.execute("cap.t", {"n": i}))) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    assert len(results) == 20
    assert all(r.success for r in results)
    assert sorted(seen) == list(range(20))
