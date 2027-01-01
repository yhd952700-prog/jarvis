"""Route I/J v26: tool-exec thread cap (hung-tool pile-up).

Probed before writing: ToolRegistry.execute spawns a daemon thread
per call with no in-flight bound; timeout only abandons the wait, so
repeated calls to a hung tool leaked one live thread each (8 timeouts
= 8 hung threads, still growing). Fix: bounded in-flight slots
(JARVIS_TOOL_MAX_IN_FLIGHT, default 64); slot released only when the
worker truly finishes, full cap fails fast as busy BEFORE
pre_execute_hook (vault finalize must not burn on a busy refusal),
hook rejection releases the slot.
LLM tool-choice/garak remain NOT_VERIFIED.
"""
from __future__ import annotations

import os
import tempfile
import threading
import time

os.environ.setdefault(
    "AUDIT_DB_PATH",
    os.path.join(tempfile.gettempdir(), "ij26-toolcap-audit.db"))
os.environ.setdefault(
    "MEMORY_DB_PATH",
    os.path.join(tempfile.gettempdir(), "ij26-toolcap-mem.db"))

import pytest  # noqa: E402

import src.ai.tool_registry as tr  # noqa: E402
from src.ai.tool_registry import Tool, ToolRegistry  # noqa: E402


@pytest.fixture
def cap():
    saved = tr._TOOL_THREAD_SEMAPHORE

    def _set(n):
        tr._TOOL_THREAD_SEMAPHORE = threading.BoundedSemaphore(n)

    yield _set
    tr._TOOL_THREAD_SEMAPHORE = saved


def _registry(fn, tool_id="t"):
    reg = ToolRegistry(timeout_seconds=1)
    reg.register(Tool(
        tool_id=tool_id, name=tool_id, version="1", description="t",
        capability="cap.x",
        schema={"type": "object", "properties": {}},
        fn=fn, permission="workspace.read"))
    reg.validate(tool_id)
    reg.approve(tool_id)
    reg.activate(tool_id)
    return reg


def test_hung_calls_exhaust_cap_then_busy_no_new_thread(cap):
    cap(2)
    hang = threading.Event()
    calls = []

    def fn():
        calls.append(1)
        hang.wait(10)
        return "late"

    for _ in range(2):
        with pytest.raises(tr.ToolExecutionTimeout):
            tr._run_tool_with_timeout(fn, {}, 0.2)
    t0 = time.monotonic()
    with pytest.raises(tr.ToolExecutionBusy):
        tr._run_tool_with_timeout(fn, {}, 0.2)
    assert time.monotonic() - t0 < 0.5  # fail fast, no queueing
    assert len(calls) == 2  # busy call never spawned/ran fn
    hang.set()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            assert tr._run_tool_with_timeout(lambda: "ok", {}, 1) == "ok"
            break
        except tr.ToolExecutionBusy:
            time.sleep(0.05)
    else:
        raise AssertionError("slots never released after workers ended")


def test_execute_busy_before_hook_and_fn(cap):
    cap(1)
    assert tr._acquire_tool_slot()  # occupy the only slot
    hook_calls = []
    fn_calls = []
    reg = _registry(lambda: fn_calls.append(1) or "ok")
    try:
        result = reg.execute(
            "t", {}, pre_execute_hook=lambda: hook_calls.append(1))
    finally:
        tr._release_tool_slot()
    assert result.success is False
    assert result.output["status"] == "busy"
    assert result.output["retryable"] is True
    assert hook_calls == []  # vault finalize not burned on busy
    assert fn_calls == []


def test_hook_rejection_releases_slot(cap):
    cap(1)
    reg = _registry(lambda: "ok")
    rejected = reg.execute(
        "t", {},
        pre_execute_hook=lambda: {"success": False, "error": "no"})
    assert rejected.success is False
    # Slot freed: next call runs instead of busy.
    assert reg.execute("t", {}).success is True


def test_success_and_exception_release_slot(cap):
    cap(1)
    reg = _registry(lambda: "ok")
    for _ in range(3):
        assert reg.execute("t", {}).success is True

    def boom():
        raise RuntimeError("boom")

    reg2 = _registry(boom, tool_id="b")
    assert reg2.execute("b", {}).success is False
    assert reg.execute("t", {}).success is True


def test_timeout_holds_slot_until_worker_ends(cap):
    cap(1)
    hang = threading.Event()
    reg = _registry(lambda: hang.wait(10) or "late")
    first = reg.execute("t", {})  # times out at 1s, worker still hung
    assert first.success is False
    assert first.output["status"] == "timeout"
    second = reg.execute("t", {})
    assert second.success is False
    assert second.output["status"] == "busy"
    hang.set()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        if reg.execute("t", {}).success:
            break
        time.sleep(0.05)
    else:
        raise AssertionError("slot never released after hung worker ended")
