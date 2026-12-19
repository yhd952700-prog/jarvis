"""Tool Registry/Router — MASTER-SPEC Phase 9 tests (LCore 已删，装配唯一面在此）。"""
from src.ai.tool_registry import Tool, ToolStatus, ToolRegistry, ToolRouter


def _tool(tool_id="t1", capability="execution_pipeline", fn=None):
    return Tool(
        tool_id=tool_id,
        name=f"tool-{tool_id}",
        version="1.0.0",
        description=f"does {capability}",
        capability=capability,
        schema={},
        fn=fn or (lambda **kw: {"ok": True}),
    )


class TestToolRegistryLifecycle:
    def test_full_lifecycle(self):
        reg = ToolRegistry()
        tid = reg.register(_tool())
        assert reg.status(tid) == ToolStatus.REGISTERED
        assert reg.validate(tid) is True
        assert reg.status(tid) == ToolStatus.VALIDATED
        assert reg.approve(tid) is True
        assert reg.status(tid) == ToolStatus.APPROVED
        assert reg.activate(tid) is True
        assert reg.status(tid) == ToolStatus.ACTIVE

    def test_activate_requires_approval(self):
        reg = ToolRegistry()
        tid = reg.register(_tool())
        # Skip validate/approve -> activate must fail.
        assert reg.activate(tid) is False
        assert reg.status(tid) == ToolStatus.REGISTERED

    def test_approve_requires_validate(self):
        reg = ToolRegistry()
        tid = reg.register(_tool())
        assert reg.approve(tid) is False
        assert reg.status(tid) == ToolStatus.REGISTERED

    def test_validate_rejects_incomplete_tool(self):
        reg = ToolRegistry()
        bad = Tool(tool_id="bad", name="", version="1", description="",
                   capability="", schema={}, fn=None)
        reg.register(bad)
        assert reg.validate("bad") is False
        assert reg.status("bad") == ToolStatus.REGISTERED

    def test_suspend_and_revoke(self):
        reg = ToolRegistry()
        tid = reg.register(_tool())
        reg.validate(tid); reg.approve(tid); reg.activate(tid)
        assert reg.suspend(tid) is True
        assert reg.status(tid) == ToolStatus.SUSPENDED
        assert reg.revoke(tid) is True
        assert reg.status(tid) == ToolStatus.REVOKED


class TestToolRegistryExecute:
    def test_execute_only_when_active(self):
        reg = ToolRegistry()
        tid = reg.register(_tool())
        # Not yet active -> execution refused.
        result = reg.execute(tid, {})
        assert result.success is False
        assert "not active" in result.error

    def test_execute_calls_real_fn(self):
        reg = ToolRegistry()
        calls = []
        tid = reg.register(_tool(fn=lambda **kw: calls.append(kw) or {"ran": True}))
        reg.validate(tid); reg.approve(tid); reg.activate(tid)

        result = reg.execute(tid, {"x": 1})
        assert result.success is True
        assert result.output == {"ran": True}
        assert calls == [{"x": 1}]  # fn actually invoked with inputs

    def test_execute_unknown_tool(self):
        reg = ToolRegistry()
        result = reg.execute("ghost", {})
        assert result.success is False
        assert "unknown tool" in result.error

    def test_execute_fn_exception(self):
        reg = ToolRegistry()

        def boom(**kw):
            raise ValueError("boom")

        tid = reg.register(_tool(fn=boom))
        reg.validate(tid); reg.approve(tid); reg.activate(tid)
        result = reg.execute(tid, {})
        assert result.success is False
        assert result.error == "boom"


class TestToolRouter:
    def test_route_to_matching_capability(self):
        reg = ToolRegistry()
        tid = reg.register(_tool(tool_id="a", capability="execution_pipeline"))
        reg.validate(tid); reg.approve(tid); reg.activate(tid)

        router = ToolRouter(reg)
        tool = router.route("execution_pipeline")
        assert tool is not None
        assert tool.tool_id == "a"

    def test_execute_no_active_tool(self):
        reg = ToolRegistry()
        router = ToolRouter(reg)
        result = router.execute("execution_pipeline", {})
        assert result.success is False
        assert "no active tool" in result.error

    def test_route_skips_inactive_tool(self):
        reg = ToolRegistry()
        tid = reg.register(_tool(tool_id="a", capability="execution_pipeline"))
        # Registered but never activated -> not routed.
        router = ToolRouter(reg)
        assert router.route("execution_pipeline") is None




class TestExecutableCapabilities:
    def test_only_active_capabilities_provided(self):
        from src.ai.tool_registry import executable_capabilities

        reg = ToolRegistry()
        tid = reg.register(_tool(tool_id="a", capability="cap_a"))
        assert executable_capabilities(reg)() == set()
        reg.validate(tid); reg.approve(tid); reg.activate(tid)
        assert executable_capabilities(reg)() == {"cap_a"}
