"""Dual-engine delegation registry core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.delegation_registry import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.delegation_registry as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_register_through_ts_core_derives_space(ts_core):
    from src.ai.delegation_registry import DelegationRegistry

    reg = DelegationRegistry()
    rec = reg.register(
        parent_agent_id="lead", child_agent_id="bot-a",
        parent_space_id="space-1",
    )
    assert rec.space_id == "space-1"
    assert rec.depth == 1
    rec2 = reg.register(
        parent_agent_id="lead", child_agent_id="bot-b",
        child_space_id="space-2",
    )
    assert rec2.space_id == "space-2"
    rec3 = reg.register(parent_agent_id="lead", child_agent_id="bot-c")
    assert rec3.space_id == ""


def test_rejections_keep_old_messages(ts_core):
    from src.ai.delegation_registry import (
        DelegationRegistry,
        DelegationRejected,
    )

    reg = DelegationRegistry(max_depth=2)
    with pytest.raises(DelegationRejected, match="缺 parent/child"):
        reg.register(parent_agent_id=" ", child_agent_id="bot-a")
    with pytest.raises(DelegationRejected, match="跨 Space.*父 agent 属 Space s1"):
        reg.register(
            parent_agent_id="lead", child_agent_id="bot-a",
            parent_space_id="s1", child_space_id="s2",
        )
    with pytest.raises(DelegationRejected, match="环"):
        reg.register(
            parent_agent_id="lead", child_agent_id="lead", space_id="s1")
    with pytest.raises(DelegationRejected, match="深度超帽.*链长 3 > 上限 2"):
        reg.register(
            parent_agent_id="b", child_agent_id="c", chain=("a", "b"))
    reg.set_spawn_paused(True)
    with pytest.raises(DelegationRejected, match="暂停"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-a")
    assert reg.list_active() == []


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.delegation_registry as contract
    from src.ai.delegation_registry import (
        DelegationRegistry,
        DelegationRejected,
    )
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    reg = DelegationRegistry()
    with pytest.raises(DelegationRejected, match="fail-closed"):
        reg.register(parent_agent_id="lead", child_agent_id="bot-a")
    assert reg.list_active() == []


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.delegation_registry import (
        GLOBAL_SPACE,
        DelegationRegistryRefusalError,
    )

    with pytest.raises(DelegationRegistryRefusalError) as caught:
        ts_core.call("register", GLOBAL_SPACE, {
            "delegation_registry_space_id": "other-space",
        })
    assert caught.value.reason == "space_mismatch"
