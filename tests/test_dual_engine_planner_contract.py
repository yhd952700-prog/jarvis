"""Dual-engine planner contract core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil
from types import SimpleNamespace

import pytest


def _oneshot():
    from src.dual_engine.planner_contract import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.planner_contract as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _wrapped(tasks, available, **kw):
    from src.ai.planner_contract import ExecutableAwareDecomposer

    inner = SimpleNamespace(decompose=lambda goal: tasks)
    return ExecutableAwareDecomposer(
        inner, available_capabilities=available, **kw)


def _task(cap, name="t", **inputs):
    return SimpleNamespace(capability_id=cap, name=name, inputs=inputs)


def test_executable_plan_passes_via_ts_core(ts_core):
    tasks = [_task("python_compute", expression="2+3")]
    out = _wrapped(tasks, ["python_compute"]).decompose(
        SimpleNamespace(id="g1"))
    assert out is tasks


def test_missing_capability_refused(ts_core):
    from src.ai.planner_contract import PlannerContractError

    with pytest.raises(PlannerContractError) as ei:
        _wrapped([_task("search")], ["file_write"]).decompose(
            SimpleNamespace(id="g2"))
    assert ei.value.missing == {"search"}


def test_input_layer_refused_with_task_name(ts_core):
    from src.ai.planner_contract import PlannerInputError

    with pytest.raises(PlannerInputError) as ei:
        _wrapped([_task("python_compute", name="Compute", goal="run it")],
                 ["python_compute"]).decompose(SimpleNamespace(id="g3"))
    assert ei.value.task_name == "Compute"
    assert ei.value.required == ("code", "expression")


def test_empty_registry_refuses_nothing(ts_core):
    tasks = [_task("search")]
    assert _wrapped(tasks, []).decompose(SimpleNamespace(id="g4")) is tasks


def test_no_provider_never_calls_core(monkeypatch):
    import src.dual_engine.planner_contract as contract
    from src.ai.planner_contract import ExecutableAwareDecomposer

    def boom():
        raise AssertionError("core must not be called without a provider")

    monkeypatch.setattr(contract, "default_client", boom)
    tasks = [_task("search")]
    inner = SimpleNamespace(decompose=lambda goal: tasks)
    assert ExecutableAwareDecomposer(inner).decompose(
        SimpleNamespace(id="g5")) is tasks


def test_only_system_facts_cross_ipc(monkeypatch):
    import src.dual_engine.planner_contract as contract

    seen = {}

    def transport(request):
        seen.update(request)
        return {"ok": True, "result": {"status": "pass"}}

    client = contract.PlannerContractClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    _wrapped([_task("python_compute", name="secret-name",
                    code="secret-code")],
             ["python_compute"]).decompose(SimpleNamespace(id="g6"))
    assert seen["space_id"] == "global_legacy"
    blob = repr(seen)
    assert "secret-name" not in blob
    assert "secret-code" not in blob
    assert "g6" not in blob
    assert seen["params"]["tasks"] == [
        {"capability_id": "python_compute", "present_keys": ["code"]}]


def test_space_mismatch_refused(ts_core):
    from src.dual_engine.planner_contract import (
        GLOBAL_SPACE,
        PlannerContractRefusalError,
    )

    with pytest.raises(PlannerContractRefusalError):
        ts_core.call("validate", GLOBAL_SPACE, {
            "planner_contract_space_id": "space-other",
            "has_provider": True,
            "available_capabilities": [],
            "tasks": [],
            "input_requirements": None,
        })


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.planner_contract as contract

    def transport(request):
        raise RuntimeError("sidecar down")

    client = contract.PlannerContractClient(transport)
    monkeypatch.setattr(contract, "default_client", lambda: client)
    with pytest.raises(contract.SidecarUnavailableError):
        _wrapped([_task("file_write", path="x")],
                 ["file_write"]).decompose(SimpleNamespace(id="g7"))
