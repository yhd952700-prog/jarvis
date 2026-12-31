"""Dual-engine working memory core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.working_memory import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.working_memory as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_working_memory_through_ts_core(ts_core):
    from src.ai.memory.working_memory import MemoryPriority, WorkingMemory

    wm = WorkingMemory(capacity=3)
    low = wm.add("low", priority=MemoryPriority.LOW)
    wm.add("med", priority=MemoryPriority.MEDIUM)
    high = wm.add("high", priority=MemoryPriority.HIGH)
    assert low.activation == 0.4
    wm.add("new high", priority=MemoryPriority.HIGH)
    assert wm.item_count == 3
    assert wm.get(low.id) is None
    assert wm.get(high.id) is not None
    active = wm.active_items()
    assert active[0].priority == MemoryPriority.HIGH
    stats = wm.stats()
    assert stats["item_count"] == 3
    assert stats["is_full"] is True
    assert stats["utilization"] == 1.0


def test_core_unavailable_fails_closed_adds_nothing(monkeypatch):
    import src.dual_engine.working_memory as contract
    from src.ai.memory.working_memory import WorkingMemory
    from src.dual_engine.computer import SidecarUnavailableError

    class _Down:
        def call(self, *a, **k):
            raise SidecarUnavailableError("down")

    wm = WorkingMemory(capacity=5)
    monkeypatch.setattr(contract, "default_client", lambda: _Down())
    with pytest.raises(SidecarUnavailableError):
        wm.add("never stored")
    with pytest.raises(SidecarUnavailableError):
        wm.stats()
    with pytest.raises(SidecarUnavailableError):
        wm.active_items()
    assert wm.item_count == 0


def test_payload_cross_space_claim_refused(ts_core):
    from src.dual_engine.working_memory import WorkingMemoryRefusalError

    with pytest.raises(WorkingMemoryRefusalError):
        ts_core.call("is_full", "global_legacy", {
            "working_memory_space_id": "other-space",
            "count": 1,
            "capacity": {"value": 3, "integer": True},
        })
