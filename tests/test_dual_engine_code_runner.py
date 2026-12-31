"""Dual-engine 195A: code-runner judgement TS sole authority.

The verdicts (timeout clamp selection evaluated
twice, backend availability gate and reason
fallback form, execution outcome dispatch with
message fallback form, result form selection)
live only in sidecar/src/code-runner-judgement.ts;
CodeRunnerTool in src/ai/tools/builtin.py is a
thin adapter extracting typed facts. Code, Space
id and output never cross IPC. Core unavailable
fails closed.
"""
from __future__ import annotations

import enum
import sys
import types

import pytest


def _code_runner_tool():
    """Load builtin.py bypassing src.ai.tools.__init__
    (heavy optional deps); the adapter under test is
    the real CodeRunnerTool."""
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
    return sys.modules["src.ai.tools.builtin"].CodeRunnerTool()


class _Status(enum.Enum):
    SUCCESS = "success"
    FAILED = "failed"
    REJECTED = "rejected"
    TIMEOUT = "timeout"


class _Result:
    def __init__(self, success=True, error=None, status=_Status.SUCCESS,
                 output="", stdout=""):
        self.success = success
        self.error = error
        self.status = status
        self.output = output
        self.stdout = stdout


class _Backend:
    available = True
    reason = None
    result = _Result()
    instances = []

    def __init__(self, default_timeout=None):
        self.default_timeout = default_timeout
        self.execute_kwargs = None
        _Backend.instances.append(self)

    def is_available(self):
        return _Backend.available

    @property
    def _unavailable_reason(self):
        return _Backend.reason

    def execute(self, **kwargs):
        self.execute_kwargs = kwargs
        return _Backend.result


@pytest.fixture
def backend(monkeypatch):
    _Backend.available = True
    _Backend.reason = None
    _Backend.result = _Result()
    _Backend.instances = []
    base = types.ModuleType("src.plugins.sandbox.backends.base")
    base.ExecutionStatus = _Status
    restricted = types.ModuleType(
        "src.plugins.sandbox.backends.restricted_python_backend")
    restricted.RestrictedPythonBackend = _Backend
    scope = types.ModuleType("src.ai.runtime_scope")
    scope.resolve_space_id = lambda space_id: space_id or "bound-space"
    for name in ("src.plugins", "src.plugins.sandbox",
                 "src.plugins.sandbox.backends"):
        if name not in sys.modules:
            pkg = types.ModuleType(name)
            pkg.__path__ = []
            monkeypatch.setitem(sys.modules, name, pkg)
    monkeypatch.setitem(
        sys.modules, "src.plugins.sandbox.backends.base", base)
    monkeypatch.setitem(
        sys.modules,
        "src.plugins.sandbox.backends.restricted_python_backend",
        restricted)
    monkeypatch.setitem(sys.modules, "src.ai.runtime_scope", scope)
    return _Backend


def test_contract_envelope_and_space_guard():
    from src.dual_engine import code_runner_judgement as contract

    assert contract.GLOBAL_SPACE == "global_legacy"
    request = contract.build_request(
        "code_runner_judgement", contract.GLOBAL_SPACE,
        {"phase": "outcome"})
    assert request["space_id"] == "global_legacy"
    with pytest.raises(contract.CodeRunnerContractError):
        contract.build_request("nope", contract.GLOBAL_SPACE, {})


def test_success_and_result_forms_through_ts_core(backend):
    tool = _code_runner_tool()
    backend.result = _Result(
        output="{'a': 1}", stdout="hello\n")
    assert tool._execute("result = {'a': 1}", timeout=5.9) == {
        "output": "hello\n", "result": {"a": 1}, "success": True,
    }
    # int() truncates, clamp applied at both evaluations.
    instance = backend.instances[-1]
    assert instance.default_timeout == 5
    assert instance.execute_kwargs["timeout"] == 5
    assert instance.execute_kwargs["space_id"] == "bound-space"
    assert instance.execute_kwargs["command"][1:] == [
        "-c", "result = {'a': 1}"]
    # Unparseable truthy output falls back to the raw string.
    backend.result = _Result(output="not a literal (", stdout="")
    assert tool._execute("x", timeout=0.9)["result"] == \
        "not a literal ("
    assert backend.instances[-1].default_timeout == 1
    assert backend.instances[-1].execute_kwargs["timeout"] == 1
    # Falsy raw output is returned as-is, unparsed.
    backend.result = _Result(output="", stdout="out")
    assert tool._execute("x", timeout=-30) == {
        "output": "out", "result": "", "success": True,
    }
    assert backend.instances[-1].default_timeout == 1


def test_unavailable_gate_through_ts_core(backend):
    tool = _code_runner_tool()
    backend.available = False
    backend.reason = "no restricted python here"
    with pytest.raises(
            ValueError,
            match="Code runner backend unavailable: "
                  "no restricted python here"):
        tool._execute("x")
    backend.reason = ""
    with pytest.raises(
            ValueError,
            match="Code runner backend unavailable: "
                  "RestrictedPython not installed"):
        tool._execute("x")
    backend.reason = None
    with pytest.raises(
            ValueError,
            match="RestrictedPython not installed"):
        tool._execute("x")


def test_outcome_dispatch_through_ts_core(backend):
    tool = _code_runner_tool()
    backend.result = _Result(
        success=False, error="import os blocked",
        status=_Status.REJECTED)
    with pytest.raises(
            ValueError,
            match="disallowed pattern rejected by sandbox: "
                  "import os blocked"):
        tool._execute("import os")
    # Falsy error falls back to the status value.
    backend.result = _Result(
        success=False, error="", status=_Status.REJECTED)
    with pytest.raises(
            ValueError,
            match="disallowed pattern rejected by sandbox: rejected"):
        tool._execute("import os")
    backend.result = _Result(
        success=False, error="boom", status=_Status.FAILED)
    with pytest.raises(ValueError, match="Execution error: boom"):
        tool._execute("x")
    backend.result = _Result(
        success=False, error=None, status=_Status.TIMEOUT)
    with pytest.raises(ValueError, match="Execution error: timeout"):
        tool._execute("x")


def test_core_unavailable_fails_closed(backend, monkeypatch):
    from src.dual_engine import code_runner_judgement as contract

    def boom(*args, **kwargs):
        raise contract.CodeRunnerContractError("core down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.CodeRunnerContractError):
        _code_runner_tool()._execute("x")
