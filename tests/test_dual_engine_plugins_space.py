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
