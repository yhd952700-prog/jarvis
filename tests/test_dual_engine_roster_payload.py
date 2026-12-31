"""Dual-engine roster payload core: TS sole authority, fail closed."""
from __future__ import annotations

import os
import shutil

import pytest


def _oneshot():
    from src.dual_engine.roster_payload import oneshot_client

    if not shutil.which("node") and not os.environ.get("JARVIS_NODE_BIN"):
        pytest.skip("node not on PATH")
    return oneshot_client()


@pytest.fixture
def ts_core(monkeypatch):
    import src.dual_engine.roster_payload as contract

    client = _oneshot()
    monkeypatch.setattr(contract, "default_client", lambda: client)
    return client


def test_roster_through_ts_core(ts_core, monkeypatch):
    from src.ai import roster_payload as roster

    monkeypatch.setattr(roster, "_cache", None)
    registry = roster.load_registry()
    assert registry["available"] is True
    assert registry["kernels"]
    assert all(k["domain"] for k in registry["kernels"])
    assert all(layer["band"] for layer in registry["layers"])

    providers = roster.provider_status()
    assert providers["registered_count"] == len(providers["items"])
    assert providers["configured_count"] == sum(
        1 for item in providers["items"] if item["configured"])

    payload = roster.build_roster_payload()
    assert payload["totals"]["kernels"] == len(payload["kernels"])
    assert payload["totals"]["registry_entries"] == (
        payload["totals"]["kernels"] + payload["totals"]["layers"])


def test_space_claim_mismatch_refused(ts_core):
    from src.dual_engine.roster_payload import RosterPayloadRefusalError

    with pytest.raises(RosterPayloadRefusalError):
        ts_core.call("totals", "global_legacy",
                     {"space_id": "other-space", "kernels": 1,
                      "layers": 1, "employees": 0,
                      "available_truthy": True})


def test_core_unavailable_fails_closed(monkeypatch):
    import src.dual_engine.roster_payload as contract
    from src.ai import roster_payload as roster

    class Down:
        def call(self, *a, **k):
            raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", lambda: Down())
    monkeypatch.setattr(roster, "_cache", None)
    with pytest.raises(RuntimeError):
        roster.load_registry()
