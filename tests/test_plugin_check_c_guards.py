"""Plugin residual shape guards (plugin-check-c 20261227).

Sandbox store/models + version registry error surface: secret-named
metadata never persists, garbage store path never crashes or reads
as cwd, container identities never echo in errors.
"""
import pytest

from src.plugins.sandbox.models import (
    SandboxExecutionContext, SandboxResult, SandboxStatus)
from src.plugins.sandbox.store import PluginSandboxStore
from src.plugins.version_registry import VersionRegistry


def test_metadata_secret_keys_never_persist():
    ctx = SandboxExecutionContext(
        "p", "s",
        metadata={"api_key": "S3CR3T", "nested": {"token": "S3CR3T"},
                  "note": "ok", "count": 3})
    assert ctx.to_dict()["metadata"] == {
        "nested": {}, "note": "ok", "count": 3}
    res = SandboxResult("s", SandboxStatus.COMPLETED,
                        metadata={"secret": "S3CR3T", "ok": True})
    assert res.to_dict()["metadata"] == {"ok": True}
    bad = SandboxExecutionContext.from_dict(
        {"plugin_id": "p", "sandbox_id": "s",
         "metadata": {"password": "S3CR3T"}})
    assert bad.metadata == {}


def test_identity_text_bounded():
    ctx = SandboxExecutionContext("p" * 5000, "s" * 5000,
                                  execution_id="e" * 5000)
    assert len(ctx.plugin_id) <= 200
    assert len(ctx.sandbox_id) <= 200
    assert len(ctx.execution_id) <= 200


def test_store_path_garbage_rejected_not_cwd(tmp_path):
    for bad in ({"secret": "S3CR3T"}, 123, None, "", "   ", ["x"]):
        with pytest.raises(ValueError) as exc:
            PluginSandboxStore(bad)
        assert "S3CR3T" not in str(exc.value)
    store = PluginSandboxStore(str(tmp_path / "exec.json"))
    assert store.get_stats()["total_executions"] == 0


def test_rollback_error_never_echoes_container():
    registry = VersionRegistry()
    for args in (({"secret": "S3CR3T"}, "1.0"),
                 ("x", {"secret": "S3CR3T"}),
                 ("x" * 5000, "9.9")):
        with pytest.raises(ValueError) as exc:
            registry.rollback(*args)
        assert "S3CR3T" not in str(exc.value)
        assert len(str(exc.value)) <= 200
