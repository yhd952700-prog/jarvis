"""Route I expansion v3: permission fail-closed, isolation, timeout.

Real ToolRegistry/ToolRouter runs. LLM tool-choice NOT_VERIFIED.
"""
from __future__ import annotations

import time

from src.ai.tool_registry import Tool, ToolRegistry, ToolRouter


def _router(permission="workspace.read", fn=None, timeout=5.0):
    reg = ToolRegistry(timeout_seconds=timeout)
    reg.register(Tool(tool_id="t", name="t", version="1", description="t",
                      capability="cap.t",
                      schema={"type": "object", "properties": {}},
                      fn=fn or (lambda: "ok"), permission=permission))
    assert reg.validate("t") and reg.approve("t") and reg.activate("t")
    return reg, ToolRouter(reg)


def test_write_permission_fail_closed_by_default():
    calls = []
    _, router = _router("workspace.write", lambda: calls.append(1))
    assert not router.execute("cap.t", {}).success
    assert calls == []


def test_unknown_capability_rejected():
    _, router = _router()
    assert not router.execute("cap.nope", {}).success


def test_tool_exception_isolated_registry_still_usable():
    state = {"fail": True}
    def fn():
        if state["fail"]:
            raise RuntimeError("boom")
        return "ok"
    _, router = _router(fn=fn)
    assert not router.execute("cap.t", {}).success
    state["fail"] = False
    assert router.execute("cap.t", {}).success


def test_suspended_tool_rejected():
    reg, router = _router()
    assert router.execute("cap.t", {}).success
    assert reg.suspend("t")
    assert not router.execute("cap.t", {}).success


def test_timeout_bounded():
    _, router = _router(fn=lambda: time.sleep(3), timeout=0.3)
    start = time.monotonic()
    result = router.execute("cap.t", {})
    assert not result.success
    assert time.monotonic() - start < 8.0
