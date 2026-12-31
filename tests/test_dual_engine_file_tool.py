"""Dual-engine 194A: file-tool judgement TS sole authority.

The verdicts (path-escape gate selection, operation
dispatch order, per-operation gates and error
selection, exists triple-probe form, list entry
type/size form, exact size/max_size comparison)
live only in sidecar/src/file-tool-judgement.ts;
FileTool in src/ai/tools/builtin.py is a thin
adapter extracting typed facts. Path and file
content never cross IPC. Core unavailable fails
closed.
"""
from __future__ import annotations

import sys
import types

import pytest


def _file_tool(base_dir):
    """Load builtin.py bypassing src.ai.tools.__init__
    (heavy optional deps); the adapter under test is
    the real FileTool."""
    import importlib.util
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
    cls = sys.modules["src.ai.tools.builtin"].FileTool
    return cls(base_dir=str(base_dir))


class _Queue:
    def __init__(self, outcome=None):
        self.outcome = outcome
        self.calls = []

    def write_queued(self, key, fn):
        self.calls.append(key)
        if self.outcome is not None:
            return self.outcome
        fn()
        return {"ok": True, "message": ""}


@pytest.fixture
def queue(monkeypatch):
    stub = _Queue()
    module = types.ModuleType("src.gateway.a2a")
    module.FILE_WRITE_QUEUE = stub
    for name in ("src.gateway",):
        if name not in sys.modules:
            pkg = types.ModuleType(name)
            pkg.__path__ = []
            sys.modules[name] = pkg
    monkeypatch.setitem(sys.modules, "src.gateway.a2a", module)
    return stub


def test_contract_envelope_and_space_guard():
    from src.dual_engine import file_tool_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "file_tool_judgement", contract.GLOBAL_SPACE,
        {"phase": "dispatch"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.FileToolContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_file_tool_through_ts_core(tmp_path, queue):
    tool = _file_tool(tmp_path)
    written = tool._execute("write", "a.txt", content="hello")
    assert written == {
        "operation": "write", "path": "a.txt",
        "size": 5, "success": True,
    }
    assert (tmp_path / "a.txt").read_text() == "hello"
    appended = tool._execute("append", "a.txt", content="!")
    assert appended["bytes_appended"] == 1
    read = tool._execute("read", "a.txt")
    assert read == {
        "operation": "read", "path": "a.txt",
        "content": "hello!", "size": 6,
    }
    # Equal size passes; strictly greater rejects.
    assert tool._execute("read", "a.txt", max_size=6)["size"] == 6
    with pytest.raises(
            ValueError,
            match=r"File size \(6 bytes\) exceeds max_size "
                  r"\(5 bytes\)"):
        tool._execute("read", "a.txt", max_size=5)
    with pytest.raises(FileNotFoundError, match="File not found"):
        tool._execute("read", "missing.txt")
    (tmp_path / "sub").mkdir()
    listed = tool._execute("list", ".")
    assert listed["count"] == 2
    by_name = {e["name"]: e for e in listed["entries"]}
    assert by_name["a.txt"] == {
        "name": "a.txt", "type": "file", "size": 6}
    assert by_name["sub"] == {
        "name": "sub", "type": "directory", "size": None}
    with pytest.raises(FileNotFoundError, match="Directory not found"):
        tool._execute("list", "missing")
    with pytest.raises(ValueError, match="Path is not a directory"):
        tool._execute("list", "a.txt")
    assert tool._execute("exists", "a.txt") == {
        "operation": "exists", "path": "a.txt",
        "exists": True, "is_file": True, "is_dir": False,
    }
    assert tool._execute("exists", "missing") == {
        "operation": "exists", "path": "missing",
        "exists": False, "is_file": False, "is_dir": False,
    }
    assert tool._execute("delete", "missing")["deleted"] is False
    with pytest.raises(
            ValueError, match="Cannot delete non-empty directory"):
        tool._execute("delete", ".")
    assert tool._execute("delete", "sub")["deleted"] is True
    assert tool._execute("delete", "a.txt")["deleted"] is True
    assert not (tmp_path / "a.txt").exists()
    with pytest.raises(ValueError, match="Unknown operation: READ"):
        tool._execute("READ", "a.txt")
    # Escape gate beats unknown operation.
    with pytest.raises(ValueError, match="escapes the allowed"):
        tool._execute("bogus", "../outside.txt")


def test_write_queue_timeout_through_ts_core(tmp_path, queue):
    queue.outcome = {"ok": False, "message": "queue full"}
    tool = _file_tool(tmp_path)
    with pytest.raises(TimeoutError, match="queue full"):
        tool._execute("write", "a.txt", content="x")
    with pytest.raises(TimeoutError, match="queue full"):
        tool._execute("append", "a.txt", content="x")


def test_core_unavailable_fails_closed(tmp_path, monkeypatch):
    from src.dual_engine import file_tool_judgement as contract

    def boom(*args, **kwargs):
        raise contract.FileToolContractError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.FileToolContractError):
        _file_tool(tmp_path)._execute("exists", "a.txt")
