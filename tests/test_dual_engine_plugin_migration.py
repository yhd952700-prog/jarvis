"""Dual-engine plugin migration core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.plugin_migration import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.plugin_migration as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def _analysis(**over):
    base = {
        "meta": {"requires_internet": False},
        "network_calls": [],
        "credential_gated": False,
        "third_party_imports": [],
        "optional_imports": [],
        "subprocess": False,
        "fixed_write_calls": [],
        "write_calls": [],
        "open_write": False,
        "stateful_detail": {},
    }
    base.update(over)
    return base


def test_classify_judges_through_ts_core(ts_core):
    from src.gateway.plugin_migration import classify

    assert classify(_analysis()) == {
        "status": "migratable",
        "needs_network": False,
        "reason": "可机械转换为一次性脚本入口。",
    }
    blocked = classify(_analysis(
        meta={"requires_internet": True}, credential_gated=True,
        third_party_imports=["alpha"]))
    assert blocked["status"] == "blocked_network"
    assert blocked["needs_network"] is True
    deps = classify(_analysis(
        network_calls=["requests.get"], third_party_imports=["beta", "alpha"]))
    assert deps["status"] == "blocked_third_party_deps"
    assert "beta, alpha" in deps["reason"]
    stateful = classify(_analysis(
        stateful_detail={"_seen": "data", "_cache": "cache"}))
    assert stateful["status"] == "blocked_stateful"
    assert "_seen" in stateful["reason"]
    soft = classify(_analysis(
        optional_imports=["qrcode"], open_write=True,
        stateful_detail={"_memo": "derived"}))
    assert soft["status"] == "migratable"
    assert "可选依赖 qrcode" in soft["reason"]
    assert "_memo(derived)" in soft["reason"]


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.plugin_migration as contract
    from src.dual_engine.plugin_migration import PluginMigrationClient
    from src.gateway.plugin_migration import classify, inventory

    def down(request):
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(
        contract, "default_client", lambda: PluginMigrationClient(down))
    with pytest.raises(Exception, match="sidecar down|unavailable"):
        classify(_analysis())
    with pytest.raises(Exception, match="sidecar down|unavailable"):
        inventory("plugins")
