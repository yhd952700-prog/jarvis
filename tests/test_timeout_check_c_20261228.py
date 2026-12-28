"""timeout-check-c 20261228 guards: residual timeout shapes.

Local timeout copies (gate/launch/restart/dual) accepted evil
subclass hooks and crashed on huge ints; audit/workflow env
timeouts read inf/nan/shadow as unbounded; scheduler stored-row
timeout text crashed claiming and inf hung the handler;
startup-probe config garbage crashed after spawning the child
and inf hung; selfmod gate timeout inf/garbage escaped the
fail result; MCP probe tampered timeout read nan/negative.
"""
from __future__ import annotations

import math

import pytest


class _EvilFloat(float):
    def __float__(self):  # noqa: D105
        return 999999.0


class _EvilInt(int):
    def __float__(self):  # noqa: D105
        return 999999.0


def test_local_timeout_copies_exact_and_bounded():
    from src.common.dual_engine_value import clean_timeout_s
    from src.common.gate_value import gate_timeout
    from src.common.launch_value import judged_wait_timeout
    from src.common.restart_value import (
        judged_backoff_seconds, judged_restart_times, judged_timeout)

    for bad in (10 ** 400, _EvilFloat(5), _EvilInt(5), True, "30"):
        with pytest.raises(ValueError):
            gate_timeout(bad)
        assert judged_wait_timeout(bad, 60.0) == 60.0
        assert judged_timeout(bad, 30.0) == 30.0
        assert clean_timeout_s(bad) is None
    with pytest.raises(ValueError):
        gate_timeout(1e308)
    assert gate_timeout(30) == 30.0
    # Clamp contracts kept: finite over-cap clamps, floor kept.
    assert judged_wait_timeout(99999.0, 60.0) == 3600.0
    assert judged_timeout(99999.0, 30.0) == 3600.0
    assert judged_timeout(0.001, 30.0) == 0.1
    assert clean_timeout_s(30) == 30.0
    assert clean_timeout_s(99999.0) is None
    # Backoff / restart stamps same shape: no crash, no forge.
    assert judged_backoff_seconds(10 ** 400, 5.0) == 5.0
    assert judged_backoff_seconds(_EvilFloat(5), 5.0) == 5.0
    assert judged_backoff_seconds(-3.0, 5.0) == 0.0
    assert judged_backoff_seconds(5.0, "x") == 5.0
    assert judged_restart_times([10 ** 400, _EvilFloat(5), 12.0]) == [12.0]


def test_audit_probe_env_timeout_bounded(monkeypatch):
    from src.kernels.audit import _probe_timeout_seconds

    for raw in ("inf", "nan", "-5", "0", "５", "1_000", "1e308", "x"):
        monkeypatch.setenv("JARVIS_AUDIT_PROBE_TIMEOUT_SEC", raw)
        assert _probe_timeout_seconds() == 300.0, raw
    monkeypatch.setenv("JARVIS_AUDIT_PROBE_TIMEOUT_SEC", "60")
    assert _probe_timeout_seconds() == 60.0
    monkeypatch.delenv("JARVIS_AUDIT_PROBE_TIMEOUT_SEC")
    assert _probe_timeout_seconds() == 300.0


def test_workflow_branch_timeout_judged(monkeypatch):
    from src.workflow.engine import _branch_timeout_seconds

    monkeypatch.delenv(
        "JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", raising=False)
    assert _branch_timeout_seconds({}) == 0.0
    assert _branch_timeout_seconds({"config": {}}) == 0.0
    assert _branch_timeout_seconds(
        {"config": {"timeout_seconds": 30}}) == 30.0
    assert _branch_timeout_seconds(
        {"config": {"timeout_seconds": "30"}}) == 30.0
    # Present-but-garbage never reads unbounded and never crashes.
    for node in ({"config": ["x"]},
                 {"config": {"timeout_seconds": float("inf")}},
                 {"config": {"timeout_seconds": float("nan")}},
                 {"config": {"timeout_seconds": 1e308}},
                 {"config": {"timeout_seconds": True}},
                 {"config": {"timeout_seconds": "５"}}):
        value = _branch_timeout_seconds(node)
        assert math.isfinite(value) and 0 < value <= 86400.0, node
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "inf")
    value = _branch_timeout_seconds({})
    assert math.isfinite(value) and 0 < value <= 86400.0
    monkeypatch.setenv("JARVIS_WORKFLOW_PARALLEL_TIMEOUT_SECONDS", "45")
    assert _branch_timeout_seconds({}) == 45.0


def test_scheduler_stored_and_env_timeout_judged(monkeypatch):
    from src.tasks.local_scheduler import (
        _judged_job_timeout, default_job_timeout_seconds)

    assert _judged_job_timeout({"timeout_seconds": 30}, 300.0) == 30.0
    assert _judged_job_timeout({}, 300.0) == 300.0
    for bad in ("abc", "inf", float("inf"), float("nan"), 10 ** 400,
                True, -5, 0):
        assert _judged_job_timeout(
            {"timeout_seconds": bad}, 300.0) == 300.0, bad
    assert _judged_job_timeout(
        {"timeout_seconds": "x"}, float("inf")) == 300.0
    for raw in ("inf", "nan", "５", "1_000", "1e308", "-5", "x"):
        monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT", raw)
        with pytest.raises(ValueError):
            default_job_timeout_seconds()
    monkeypatch.setenv("JARVIS_LOCAL_SCHEDULER_JOB_TIMEOUT", "45")
    assert default_job_timeout_seconds() == 45.0


def test_startup_probe_config_timeouts_judged():
    from src.upgrade.startup_probe import (
        StartupCheckConfig, _judged_config_timeouts)

    judged = _judged_config_timeouts(StartupCheckConfig())
    assert judged == {
        "startup": 90.0, "shutdown": 15.0, "health": 1.0,
        "budget": 90.0, "fallback_rounds": 2}
    cfg = StartupCheckConfig(
        startup_timeout_seconds=float("inf"),
        shutdown_timeout_seconds="x",
        health_timeout_seconds=10 ** 400,
        health_probe_budget_seconds=float("nan"),
        health_fallback_after_missing_rounds="x")
    judged = _judged_config_timeouts(cfg)
    assert judged["startup"] == 90.0
    assert judged["shutdown"] == 15.0
    assert judged["health"] == 1.0
    assert judged["budget"] == 90.0
    assert judged["fallback_rounds"] == 2
    cfg = StartupCheckConfig(
        startup_timeout_seconds=0.001, health_timeout_seconds=0.001)
    judged = _judged_config_timeouts(cfg)
    assert judged["startup"] == 1.0  # floor kept
    assert judged["health"] == 0.2  # floor kept


def test_selfmod_and_mcp_probe_timeout_judged(monkeypatch, tmp_path):
    from src.selfmod import gates
    from src.selfmod.models import SelfModResourceLimits

    captured = {}

    class _Run:
        returncode = 0
        timed_out = False
        limit_reason = ""
        output_tail = ""

    def fake_run(command, *, cwd, limits):
        captured["timeout"] = limits.timeout_seconds
        return _Run()

    monkeypatch.setattr(gates, "run_isolated", fake_run)
    for bad in (float("inf"), float("nan"), "x", 10 ** 400, True):
        result = gates._execute(
            ["true"], cwd=tmp_path, limits=SelfModResourceLimits(),
            timeout_seconds=bad)
        assert result.status == "pass", bad
        assert captured["timeout"] == 300.0, bad
    gates._execute(
        ["true"], cwd=tmp_path, limits=SelfModResourceLimits(),
        timeout_seconds=0.001)
    assert captured["timeout"] == 1.0  # floor kept

    # Probe-timeout judging only; stub the transport SDK when
    # the local venv lacks it (CI installs the real package).
    import importlib.util
    import sys
    import types
    if importlib.util.find_spec("fastmcp") is None:
        for name in ("fastmcp", "fastmcp.client",
                     "fastmcp.client.transports", "fastmcp.server",
                     "fastmcp.tools", "mcp", "mcp.types"):
            sys.modules.setdefault(name, types.ModuleType(name))
        sys.modules["fastmcp"].Client = object
        sys.modules["fastmcp.client.transports"].StdioTransport = object
        sys.modules[
            "fastmcp.client.transports"].StreamableHttpTransport = object
        sys.modules["fastmcp.server"].FastMCP = object
        sys.modules["fastmcp.tools"].FunctionTool = object
        sys.modules["mcp.types"].CallToolResult = object
        sys.modules["mcp.types"].Tool = object
    from src.adapters.mcp import mcp_adapter
    from src.common import http_client

    seen = {}

    class _Resp:
        status_code = 200

    def fake_http(method, url, *, headers, timeout, follow_redirects,
                  trust_env=True):
        seen["timeout"] = timeout
        return _Resp()

    monkeypatch.setattr(http_client, "http_request", fake_http)
    adapter = object.__new__(mcp_adapter.MCPAdapter)
    for bad in (float("nan"), -5, "x", 10 ** 400, True):
        config = mcp_adapter.MCPServerConfig(
            name="probe", url="https://example.invalid")
        config.timeout = bad  # tampered after construction
        assert adapter._probe_http_status(config) is None
        assert seen["timeout"] == 5.0, bad
    config = mcp_adapter.MCPServerConfig(
        name="probe", url="https://example.invalid", timeout=2.0)
    assert adapter._probe_http_status(config) is None
    assert seen["timeout"] == 2.0
