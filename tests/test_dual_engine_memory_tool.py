"""Dual-engine 193A: memory-tool judgement TS sole authority.

The verdicts (operation dispatch order, per-operation
required-field gates and error selection, get found
verdict, priority value/str form) live only in
sidecar/src/memory-tool-judgement.ts; MemoryTool in
src/ai/tools/builtin.py is a thin adapter extracting
typed facts. Operation/content/item/query text never
cross IPC. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest


class _Item:
    def __init__(self, id="i1", content="hello",
                 item_type="general", priority=None,
                 access_count=2, activation=0.12345):
        self.id = id
        self.content = content
        self.item_type = item_type
        self.priority = priority
        self.access_count = access_count
        self.activation = activation


class _Priority:
    value = "high"


class _Memory:
    capacity = 50

    def __init__(self):
        self.calls = []
        self.item = _Item(priority=_Priority())

    def add(self, content=None, item_type=None):
        self.calls.append(("add", content, item_type))
        return self.item

    def get(self, item_id):
        self.calls.append(("get", item_id))
        return self.item if item_id == "i1" else None

    def search(self, query):
        self.calls.append(("search", query))
        return [_Item(id="a"), _Item(id="b"), _Item(id="c")]

    def active_items(self, limit=None):
        self.calls.append(("active_items", limit))
        return [_Item(id="a")]

    def remove(self, item_id):
        self.calls.append(("remove", item_id))
        return item_id == "i1"

    def clear(self):
        self.calls.append(("clear",))


def _memory_tool(memory=None):
    """Load builtin.py bypassing src.ai.tools.__init__
    (heavy optional deps); the adapter under test is
    the real MemoryTool."""
    import importlib.util
    import sys
    import types
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    if "src.ai.tools.builtin" not in sys.modules:
        for name, rel in (("src", "src"), ("src.ai", "src/ai"),
                          ("src.ai.tools", "src/ai/tools")):
            if name not in sys.modules:
                pkg = types.ModuleType(name)
                pkg.__path__ = [str(root / rel)]
                sys.modules[name] = pkg
        for mod in ("src.ai.tools.base", "src.ai.tools.builtin"):
            if mod not in sys.modules:
                spec = importlib.util.spec_from_file_location(
                    mod, root / (mod.replace(".", "/") + ".py"))
                module = importlib.util.module_from_spec(spec)
                sys.modules[mod] = module
                spec.loader.exec_module(module)
    cls = sys.modules["src.ai.tools.builtin"].MemoryTool
    return cls(working_memory=memory or _Memory())


def test_contract_envelope_and_space_guard():
    from src.dual_engine import memory_tool_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "memory_tool_judgement", contract.GLOBAL_SPACE,
        {"phase": "dispatch"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.MemoryToolContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_memory_tool_through_ts_core():
    memory = _Memory()
    tool = _memory_tool(memory)
    added = tool._execute("add", content="hello", item_type="note")
    assert added == {
        "operation": "add",
        "item": {"id": "i1", "content": "hello", "type": "general",
                 "priority": "high"},
        "success": True,
    }
    # Priority without .value falls back to str() (old contract).
    memory.item = _Item(priority=7)
    assert tool._execute(
        "add", content="x")["item"]["priority"] == "7"
    got = tool._execute("get", item_id="i1")
    assert got["found"] is True
    assert got["item"]["access_count"] == 2
    missing = tool._execute("get", item_id="nope")
    assert missing == {"operation": "get", "item": None,
                       "found": False}
    found = tool._execute("search", query="hel", limit=2)
    assert found["count"] == 2
    assert [r["id"] for r in found["results"]] == ["a", "b"]
    listed = tool._execute("list", limit=5)
    assert listed["count"] == 1
    assert listed["total_capacity"] == 50
    assert listed["items"][0]["activation"] == 0.123
    assert tool._execute(
        "remove", item_id="i1")["removed"] is True
    assert tool._execute("clear") == {
        "operation": "clear", "success": True}
    with pytest.raises(
            ValueError,
            match="'content' is required for 'add' operation"):
        tool._execute("add")
    with pytest.raises(
            ValueError,
            match="'item_id' is required for 'get' operation"):
        tool._execute("get")
    with pytest.raises(
            ValueError,
            match="'query' is required for 'search' operation"):
        tool._execute("search")
    with pytest.raises(
            ValueError,
            match="'item_id' is required for 'remove' operation"):
        tool._execute("remove")
    with pytest.raises(ValueError, match="Unknown operation: bogus"):
        tool._execute("bogus")
    with pytest.raises(ValueError, match="Unknown operation: ADD"):
        tool._execute("ADD")


def test_core_unavailable_fails_closed(monkeypatch):
    from src.dual_engine import memory_tool_judgement as contract

    def boom(*args, **kwargs):
        raise contract.MemoryToolContractError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.MemoryToolContractError):
        _memory_tool()._execute("clear")
