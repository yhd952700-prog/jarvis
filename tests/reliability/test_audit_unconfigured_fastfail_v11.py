"""J v11: audit unconfigured must fail fast, not ~2.6s per write.

Root cause (measured 2026-12-31): with AUDIT_DB_PATH unset, every
capability-audit emit retried store construction and re-reported the
degraded entry; add_degraded ran the full secret-shaped judgement
gauntlet on the long error text before its dedupe check, so each
tool register paid ~2.6-3.8s. Fix: negative-cache the deterministic
unconfigured error (cleared once AUDIT_DB_PATH is set) and dedupe
before bounded_text. First failure stays fail-loud.
"""
from __future__ import annotations

import time

import pytest

import src.kernels.audit as audit_module
from src.ai.audit import emit
from src.observability import boot_report


@pytest.fixture()
def unconfigured_audit(monkeypatch, _isolate_audit_store_per_test):
    monkeypatch.delenv("AUDIT_DB_PATH", raising=False)
    # ci732626: AuditStore also falls back to
    # <JARVIS_DATA_DIR>/audit_store.db, and conftest points
    # JARVIS_DATA_DIR at a per-test tmp dir -- deleting only
    # AUDIT_DB_PATH no longer makes the store unconfigured,
    # so emit() succeeded and all three cases read True.
    # Clear both data-root spellings to restore the intended
    # fail-closed unconfigured condition (assertions unchanged).
    monkeypatch.delenv("JARVIS_DATA_DIR", raising=False)
    monkeypatch.delenv("LIUHAO_DATA_DIR", raising=False)
    monkeypatch.delenv("JARVIS_WORKSPACE_ROOT", raising=False)
    saved_store = audit_module._audit_store
    saved_err = audit_module._audit_unconfigured_error
    audit_module._audit_store = None
    audit_module._audit_unconfigured_error = None
    boot_report.reset_degraded()
    yield
    audit_module._audit_store = saved_store
    audit_module._audit_unconfigured_error = saved_err
    boot_report.reset_degraded()


def test_unconfigured_emit_fails_loud_once_then_fast(unconfigured_audit):
    assert emit("p9.tool.register", module="src.ai.tool_registry") is False
    # Degraded entry recorded exactly once (fail-loud preserved).
    degraded = [d for d in boot_report.degraded_components()
                if d["subsystem"] == "audit"]
    assert len(degraded) == 1
    t0 = time.time()
    for _ in range(5):
        assert emit("p9.tool.register",
                    module="src.ai.tool_registry") is False
    elapsed = time.time() - t0
    assert elapsed < 1.0, f"5 unconfigured emits took {elapsed:.2f}s"
    degraded = [d for d in boot_report.degraded_components()
                if d["subsystem"] == "audit"]
    assert len(degraded) == 1


def test_tool_register_fast_when_audit_unconfigured(unconfigured_audit):
    from src.ai.tool_registry import Tool, ToolRegistry

    assert emit("warm.up", module="m") is False  # first failure pays once
    registry = ToolRegistry()
    t0 = time.time()
    for i in range(3):
        registry.register(Tool(
            tool_id=f"t{i}", name=f"t{i}", version="1", description="t",
            capability=f"c{i}", schema={"type": "object", "properties": {}},
            fn=lambda: 1, permission="workspace.read"))
    elapsed = time.time() - t0
    assert elapsed < 1.5, f"3 registers took {elapsed:.2f}s"


def test_configuring_audit_recovers(unconfigured_audit, monkeypatch,
                                     tmp_path):
    assert emit("warm.up", module="m") is False
    monkeypatch.setenv("AUDIT_DB_PATH", str(tmp_path / "audit.db"))
    assert emit("warm.up", module="m") is True
