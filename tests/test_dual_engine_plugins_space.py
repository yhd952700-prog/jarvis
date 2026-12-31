"""Plugins/sandbox real Space binding (dual-engine third batch).

The sandbox validation adapter used to fabricate a ``sandbox-local``
routing label for plugins/sandbox callers that carried no Space id.
That label is deleted: every adapter entry point requires the
caller's real ``space_id`` (shape decided once by
``src.dual_engine.computer.require_space_id``), and the plugin
sandbox manager / docker backend pass theirs through. Missing or
blank space_id fails closed -- ``missing_space_id`` at the adapter,
REJECTED at the manager/docker face -- before any backend runs.
A real space_id does not bypass validation: dangerous binds are
still refused by the TS security core.
"""
from __future__ import annotations

import pytest

from src.computer.sandbox_policy import (
    SandboxPolicyError,
    blocked_bind_reason,
    plan_mounts,
    sanitize_env_vars,
    split_bind_spec,
    validate_sandbox_security,
)

SPACE = "space-plugins-test"


@pytest.mark.parametrize("bad_space", [None, "", "   ", 123])
def test_adapter_refuses_missing_or_blank_space(bad_space):
    calls = [
        lambda: validate_sandbox_security(
            {"network_mode": "none"}, space_id=bad_space),
        lambda: plan_mounts([], space_id=bad_space),
        lambda: sanitize_env_vars({}, space_id=bad_space),
        lambda: split_bind_spec("/a:/b", space_id=bad_space),
        lambda: blocked_bind_reason("/a:/b", space_id=bad_space),
    ]
    for call in calls:
        with pytest.raises(SandboxPolicyError) as exc:
            call()
        assert exc.value.reason == "missing_space_id"


def test_adapter_accepts_real_space_and_still_validates(tmp_path):
    ok = validate_sandbox_security(
        {"binds": [f"{tmp_path}:/data:ro"], "env": {"PATH": "/usr/bin"},
         "network_mode": "none"},
        allowed_roots=[str(tmp_path)], space_id=SPACE)
    assert ok["env"] == {"PATH": "/usr/bin"}
    # A real space_id is attribution, not a bypass.
    with pytest.raises(SandboxPolicyError) as exc:
        validate_sandbox_security(
            {"binds": ["/etc:/data"], "network_mode": "none"},
            space_id=SPACE)
    assert exc.value.reason == "bind_blocked"


def test_no_fabricated_local_space_label_remains():
    import src.computer.sandbox_policy as policy

    assert not hasattr(policy, "LOCAL_VALIDATION_SPACE")


@pytest.mark.parametrize("bad_space", [None, "", "  "])
def test_manager_execute_without_space_is_rejected(bad_space):
    from src.plugins.sandbox.backends.manager import SandboxBackendManager

    manager = SandboxBackendManager(enable_docker=False)
    result = manager.execute(
        "exec-nospace", ["true"], space_id=bad_space)
    assert result.success is False
    assert result.backend_info["policy_reason"] == "missing_space_id"


def test_manager_execute_with_space_reaches_validation():
    from src.plugins.sandbox.backends.manager import SandboxBackendManager

    manager = SandboxBackendManager(enable_docker=False)
    result = manager.execute(
        "exec-space", ["true"], volumes={"/etc": "/data"},
        environment={"PATH": "/usr/bin"}, space_id=SPACE)
    assert result.success is False
    assert result.backend_info["policy_reason"] == "bind_blocked"


@pytest.mark.parametrize("bad_space", [None, ""])
def test_docker_execute_without_space_is_rejected(bad_space):
    from src.plugins.sandbox.backends.docker_backend import DockerBackend

    backend = DockerBackend()
    result = backend.execute(
        "exec-docker-nospace", ["true"], space_id=bad_space)
    assert result.success is False
    assert result.backend_info["policy_reason"] == "missing_space_id"


# --- Fourth batch: non-docker backends, direct execute -----------------
# Manager/docker were gated in the third batch; direct calls into the
# remaining backends (subprocess / gvisor / monty / restricted_python)
# used to run with no Space attribution at all. Every backend now
# validates through the same single gate before anything runs.

def _direct_backends():
    from src.plugins.sandbox.backends.gvisor import GVisorBackend
    from src.plugins.sandbox.backends.monty_backend import MontyBackend
    from src.plugins.sandbox.backends.restricted_python_backend import (
        RestrictedPythonBackend)
    from src.plugins.sandbox.backends.subprocess_backend import (
        SubprocessBackend)

    return [SubprocessBackend(), GVisorBackend(), MontyBackend(),
            RestrictedPythonBackend()]


@pytest.mark.parametrize("bad_space", [None, "", "   "])
def test_non_docker_direct_execute_without_space_is_rejected(bad_space):
    for backend in _direct_backends():
        result = backend.execute(
            "exec-direct-nospace", ["true"], space_id=bad_space)
        assert result.success is False, backend
        assert result.backend_info["policy_reason"] == "missing_space_id", (
            backend, result.backend_info)


def test_non_docker_direct_execute_real_space_still_validates_binds():
    # A real space_id is attribution, not a bypass: dangerous binds
    # are refused by the same TS core on every direct backend.
    for backend in _direct_backends():
        result = backend.execute(
            "exec-direct-bind", ["true"], volumes={"/etc": "/data"},
            environment={"PATH": "/usr/bin"}, space_id=SPACE)
        assert result.success is False, backend
        assert result.backend_info["policy_reason"] == "bind_blocked", (
            backend, result.backend_info)


def test_subprocess_direct_execute_with_real_space_runs():
    import sys

    from src.plugins.sandbox.backends.subprocess_backend import (
        SubprocessBackend)

    result = SubprocessBackend().execute(
        "exec-direct-ok",
        [sys.executable, "-c", "print('space-ok')"], space_id=SPACE)
    assert result.success is True
    assert "space-ok" in result.stdout


def test_manager_passes_space_through_to_backend():
    import sys

    from src.plugins.sandbox.backends.base import SandboxBackendType
    from src.plugins.sandbox.backends.manager import SandboxBackendManager

    manager = SandboxBackendManager(enable_docker=False)
    result = manager.execute(
        "exec-manager-ok",
        [sys.executable, "-c", "print('manager-space-ok')"],
        backend_type=SandboxBackendType.SUBPROCESS, required=True,
        space_id=SPACE)
    assert result.success is True
    assert "manager-space-ok" in result.stdout


def test_ada_and_tools_local_without_space_fail_closed():
    from src.ai.ada import ComputeEngine
    from src.ai.tools_local import python_compute

    result = ComputeEngine().run_python("print(2+2)", timeout=10)
    assert result.success is False
    assert result.backend_info["policy_reason"] == "missing_space_id"

    out = python_compute(code="result = 2 + 2")
    assert out["success"] is False


# --- CI F2: bound-scope resolution, no default Space -------------------
# Product callers that own an activity bind a runtime scope (goal run,
# chat turn, system self-check); downstream sandbox execution resolves
# attribution from that bound scope. Unbound + no explicit id stays
# fail-closed (above), and a bound scope wins over any input-supplied
# id so tool inputs cannot re-attribute work to another Space.

def test_resolve_space_id_bound_wins_and_unbound_is_none():
    from src.ai.runtime_scope import bind_space_scope, resolve_space_id

    assert resolve_space_id() is None
    assert resolve_space_id("") is None
    assert resolve_space_id("space-explicit") == "space-explicit"
    with bind_space_scope(SPACE, agent_id="f2-test",
                          system_reason="f2 test"):
        assert resolve_space_id() == SPACE
        assert resolve_space_id("space-other") == SPACE


def test_python_compute_inside_bound_scope_runs():
    from src.ai.runtime_scope import bind_space_scope
    from src.ai.tools_local import python_compute

    with bind_space_scope(SPACE, agent_id="f2-test",
                          system_reason="f2 test"):
        out = python_compute(code="result = 2 + 2",
                             space_id="space-spoofed")
    assert out["success"] is True, out
    assert out["result"] == "4"


def test_router_strips_untrusted_input_space_without_binding():
    from src.ai.tool_registry import ToolRouter
    from src.ai.tools_local import build_local_tool_registry

    registry = build_local_tool_registry()
    # space_id only inside planner/model inputs, no trusted argument
    # and no bound scope: stripped, sandbox gate fails closed.
    res = ToolRouter(registry).execute(
        "python_compute",
        {"expression": "2+3", "space_id": "space-spoofed"})
    assert res.success is False
    assert "missing_space_id" in (res.error or "")


def test_ensure_space_scope_refuses_cross_space():
    from src.ai.runtime_scope import (
        ScopeSwitchRefused,
        bind_space_scope,
        ensure_space_scope,
    )

    with bind_space_scope(SPACE, agent_id="f2-test",
                          system_reason="f2 test"):
        with ensure_space_scope(SPACE, agent_id="f2-test") as scope:
            assert scope.space == SPACE
        with pytest.raises(ScopeSwitchRefused):
            with ensure_space_scope("space-other", agent_id="f2-test"):
                pass
