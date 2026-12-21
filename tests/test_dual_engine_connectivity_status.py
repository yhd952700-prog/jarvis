"""Dual-engine connectivity status core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.connectivity_status import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.connectivity_status as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_probe_through_ts_core(ts_core):
    from src.ai.connectivity import probe_connectivity

    online = probe_connectivity(probe=lambda: True)
    assert online["online"] is True
    assert online["method"] == "injected"
    assert online["detail"] == "reachable"
    assert isinstance(online["latency_ms"], int)
    assert online["checked_at"]

    offline = probe_connectivity(probe=lambda: 0)
    assert offline["online"] is False
    assert offline["detail"] == "unreachable"

    def boom():
        raise OSError("no route")

    failed = probe_connectivity(probe=boom)
    assert failed["online"] is False
    assert failed["detail"] == "probe failed: no route"


def test_monitor_cache_through_ts_core(ts_core):
    from src.ai.connectivity import ConnectivityMonitor

    calls = {"n": 0}

    def flipping():
        calls["n"] += 1
        return calls["n"] > 1

    monitor = ConnectivityMonitor(probe=flipping, max_age_seconds=3600)
    assert monitor.status()["online"] is False
    assert monitor.status()["online"] is False  # cached
    assert calls["n"] == 1
    assert monitor.status(force=True)["online"] is True
    assert calls["n"] == 2

    stale = ConnectivityMonitor(probe=flipping, max_age_seconds=0)
    stale.status()
    stale.status()
    assert calls["n"] == 4  # max_age 0: always stale


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.connectivity_status import (
        ConnectivityStatusRefusalError,
    )

    with pytest.raises(ConnectivityStatusRefusalError):
        ts_core.call("cache", "global_legacy",
                     {"space_id": "other-space", "force": False,
                      "has_last": False,
                      "age": {"kind": "finite", "value": 0},
                      "max_age": {"kind": "finite", "value": 30}})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.connectivity_status as contract
    from src.ai.connectivity import ConnectivityMonitor, probe_connectivity

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    with pytest.raises(RuntimeError):
        probe_connectivity(probe=lambda: True)
    with pytest.raises(RuntimeError):
        ConnectivityMonitor(probe=lambda: True).status()
    # Default TCP probe path: core failure must not be masked as
    # an offline verdict.
    with pytest.raises(RuntimeError):
        probe_connectivity()
