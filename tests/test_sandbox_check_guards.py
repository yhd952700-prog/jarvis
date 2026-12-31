"""sandbox-check 20261226 guards: sandbox shape judgement fail-closed."""
import json

import pytest


def test_network_declaration_and_approval_only_true():
    from src.gateway.skill_sandbox import effective_network
    assert effective_network({}, {"network": "false"},
                             {"network": "false"}) is False
    assert effective_network({}, {"network": 1}, {"network": 1}) is False
    assert effective_network({}, {"network": True},
                             {"network": True}) is True
    assert effective_network(None, None, None) is False
    assert effective_network({}, {"network": True}, None) is False


def test_skill_enabled_false_string_refused(monkeypatch):
    from src.gateway import skill_sandbox
    from src.gateway.skill_runtime import SkillRunRefused
    from src.gateway.skill_sandbox import run_entrypoint_sandboxed

    def _boom():
        raise AssertionError("disabled skill must refuse before config")
    monkeypatch.setattr(skill_sandbox, "_plugins_sandbox_config", _boom)
    with pytest.raises(SkillRunRefused):
        run_entrypoint_sandboxed(
            record={"id": "s1", "enabled": "false"},
            package={"runtime": {"entrypoints": [
                {"id": "main", "interpreter": "python"}]}},
            entrypoint_id="main", params={}, requester="boss")


def test_external_allow_network_false_string_and_secret_shape(
        tmp_path, monkeypatch):
    from src.gateway import external_plugin_sandbox
    from src.gateway.external_plugin_sandbox import run_external_entrypoint
    monkeypatch.setattr(external_plugin_sandbox, "_sha256_file",
                        lambda path: "0" * 64)
    (tmp_path / "main.py").write_text(
        "import json, os\n"
        "print(json.dumps({'net': os.environ.get('JARVIS_ALLOW_NETWORK')}))\n")
    out = run_external_entrypoint(
        plugin_id="p1", package_dir=str(tmp_path), script_rel="main.py",
        params={}, allow_network="false", timeout_seconds="x")
    assert out["network_allowed"] is False
    assert out["result"] == {"net": "0"}
    with pytest.raises(ValueError):
        run_external_entrypoint(
            plugin_id="p1", package_dir=str(tmp_path), script_rel="main.py",
            params={}, secret_env={"JARVIS_VAULT_X": None})
    with pytest.raises(ValueError):
        run_external_entrypoint(
            plugin_id="p1", package_dir=str(tmp_path), script_rel="main.py",
            params={}, secret_env=[("JARVIS_VAULT_X", "v")])


def test_backend_limits_and_result_shape():
    from src.plugins.sandbox.backends.base import (
        ExecutionResult, ExecutionStatus, SandboxBackendResourceLimits)
    limits = SandboxBackendResourceLimits.from_dict({
        "network_access": "false", "file_system_access": 1,
        "read_only_rootfs": "false", "memory_limit": -5,
        "cpu_limit": "x", "execution_time_limit": float("inf"),
        "max_pids": True, "allowed_syscalls": "read"})
    assert limits.network_access is False
    assert limits.file_system_access is False
    assert limits.read_only_rootfs is True  # only real False is writable
    assert limits.memory_limit is None
    assert limits.cpu_limit is None
    assert limits.execution_time_limit is None
    assert limits.max_pids is None
    assert limits.allowed_syscalls == ["read"]
    assert SandboxBackendResourceLimits.from_dict([1]).network_access is False
    assert SandboxBackendResourceLimits(network_access=True).network_access is True
    assert SandboxBackendResourceLimits(read_only_rootfs=False).read_only_rootfs is False

    result = ExecutionResult.from_dict({
        "execution_id": "e1", "success": "false", "stdout": [1],
        "exit_code": "x", "execution_time": float("nan")})
    assert result.success is False
    assert result.status is ExecutionStatus.FAILED
    assert result.stdout == ""
    assert result.exit_code is None
    assert result.execution_time is None
    bogus = ExecutionResult("e2", True, status="bogus")
    assert bogus.success is False
    assert bogus.status is ExecutionStatus.FAILED
    assert ExecutionResult.from_dict([1]).success is False


def test_validate_backend_execute_shape_rejected():
    from src.plugins.sandbox.backends.base import (
        ExecutionStatus, validate_backend_execute)
    for env, vols, cmd in (
            ([("A", "b")], None, ["echo"]),
            ({"A": ["b"]}, None, ["echo"]),
            (None, ["/a:/b"], ["echo"]),
            (None, {"/a": 123}, ["echo"]),
            (None, None, "echo hi"),
            (None, None, []),
            (None, None, ["echo", 123]),
    ):
        rejection, _, _ = validate_backend_execute(
            "e1", "subprocess", env, vols, "space-1", command=cmd)
        assert rejection is not None
        assert rejection.status is ExecutionStatus.REJECTED
        assert rejection.success is False


def test_models_and_store_bad_rows():
    from src.plugins.sandbox.models import (
        ResourceLimits, SandboxExecutionContext, SandboxResult,
        SandboxStatus)
    limits = ResourceLimits.from_dict({
        "network_access": "false", "memory_limit": "x",
        "cpu_quota": -1, "pids_limit": True})
    assert limits.network_access is False
    assert limits.memory_limit is None
    assert limits.cpu_quota is None
    assert limits.pids_limit is None
    assert ResourceLimits.from_dict([1]).network_access is False

    result = SandboxResult.from_dict({
        "sandbox_id": "s", "status": "bogus", "stdout": [1],
        "exit_code": "x", "duration_ms": -5, "metadata": [1]})
    assert result.status is SandboxStatus.FAILED
    assert result.stdout == ""
    assert result.exit_code is None
    assert result.duration_ms == 0
    assert result.metadata == {}

    ctx = SandboxExecutionContext.from_dict({
        "plugin_id": ["x"], "sandbox_id": "s", "limits": [1],
        "created_at": "bogus", "metadata": [1], "status": [1]})
    assert ctx.plugin_id == ""
    assert ctx.metadata == {}
    assert ctx.status is None


def test_store_skips_bad_rows_and_stats(tmp_path):
    from src.plugins.sandbox.models import SandboxResult, SandboxStatus
    from src.plugins.sandbox.store import PluginSandboxStore
    path = tmp_path / "s.json"
    path.write_text(json.dumps({
        "contexts": {
            "good": {"execution_id": "good", "plugin_id": "p",
                     "sandbox_id": "s"},
            "bad": [1],
        },
        "results": {
            "r1": {"execution_id": "r1", "sandbox_id": "s",
                   "status": "completed"},
            "bad": "x",
        },
    }))
    store = PluginSandboxStore(str(path))
    assert list(store._contexts) == ["good"]
    assert list(store._results) == ["r1"]
    stats = store.get_stats()
    assert stats["total_executions"] == 1
    assert stats["successful"] == 1
    assert stats["failed"] == 0
    assert store.get_context([1]) is None
    assert store.list_contexts([1]) == list(store._contexts.values())
    assert store.list_contexts({123: 1}) == []
    store.store_result(SandboxResult("s", SandboxStatus.FAILED))
    assert store.get_stats()["failed"] == 1


def test_assurance_tier_shape_fail_closed():
    from src.plugins.sandbox.assurance import (
        SandboxIsolationUnavailable, assure_sandbox_isolation)

    class _Manager:
        _backends = {}

    mgr = _Manager()
    for tier in (" CRITICAL ", "critical", "SEVERE", 123, None):
        # None defaults LOW in the old API only when omitted; an explicit
        # garbage tier must not degrade-continue when armed. None is the
        # documented default shape, so it is excluded below.
        if tier is None:
            continue
        with pytest.raises(SandboxIsolationUnavailable):
            assure_sandbox_isolation(mgr, risk_tier=tier, enforce=True)
    with pytest.raises(SandboxIsolationUnavailable):
        assure_sandbox_isolation(mgr, risk_tier="HIGH", enforce="false")
    with pytest.raises(SandboxIsolationUnavailable):
        assure_sandbox_isolation(
            mgr, risk_tier="HIGH", enforce=True,
            requires_untrusted_code="false")
    # Explicit trusted code (real False) still skips; LOW still degrades.
    assert assure_sandbox_isolation(
        mgr, risk_tier="CRITICAL", enforce=True,
        requires_untrusted_code=False) is mgr
    assert assure_sandbox_isolation(
        mgr, risk_tier=" low ", enforce=True) is mgr


def test_manager_backend_shape():
    from src.plugins.sandbox.backends.base import SandboxBackendType
    from src.plugins.sandbox.backends.manager import SandboxBackendManager
    mgr = SandboxBackendManager(
        preferred_backends="subprocess", enable_docker=False)
    assert mgr._preferred_order == [SandboxBackendType.SUBPROCESS]
    assert mgr.select_backend("subprocess").backend_type is (
        SandboxBackendType.SUBPROCESS)
    with pytest.raises(RuntimeError):
        mgr.select_backend("bogus", required=True)
    mgr2 = SandboxBackendManager(
        preferred_backends=["gvisor", 123, None], enable_docker="false")
    assert SandboxBackendType.DOCKER not in mgr2._backends
    assert mgr2._preferred_order[0] is SandboxBackendType.GVISOR


def test_selfmod_sandbox_shape():
    from src.selfmod.errors import SandboxError
    from src.selfmod.models import SelfModResourceLimits
    from src.selfmod.sandbox import command_from, run_isolated
    assert command_from(["true"]) == ["true"]
    for bad in ([123], [None], {"a": 1}, [], [""], 123, None):
        with pytest.raises(SandboxError):
            command_from(bad)
    with pytest.raises(SandboxError):
        run_isolated("true", cwd="/tmp",
                     limits=SelfModResourceLimits(timeout_seconds=2))
    for limits in (
            SelfModResourceLimits(timeout_seconds="5"),
            SelfModResourceLimits(timeout_seconds=float("nan")),
            SelfModResourceLimits(timeout_seconds=float("inf")),
            SelfModResourceLimits(timeout_seconds=2, memory_mb="x"),
            SelfModResourceLimits(timeout_seconds=2, cpu_seconds="y"),
            SelfModResourceLimits(timeout_seconds=2, poll_interval_seconds="z"),
            SelfModResourceLimits(timeout_seconds=2, memory_mb=-1),
    ):
        with pytest.raises(SandboxError):
            run_isolated(["true"], cwd="/tmp", limits=limits)


def test_plugins_sandbox_config_timeout_bounded():
    from src.gateway.main import _normalize_plugins_config
    for raw in (float("inf"), float("nan"), True, "x", -5, 0):
        cfg = _normalize_plugins_config({}, {"timeout_seconds": raw})
        assert cfg["sandbox"]["timeout_seconds"] == 30
    cfg = _normalize_plugins_config({}, {"timeout_seconds": 10 ** 18})
    assert cfg["sandbox"]["timeout_seconds"] <= 3600
    cfg = _normalize_plugins_config({}, {"timeout_seconds": 45})
    assert cfg["sandbox"]["timeout_seconds"] == 45
