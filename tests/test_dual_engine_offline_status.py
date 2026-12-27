"""Offline capability status judgement: TS sole authority (dual121 A).

The status judgement of src/gateway/offline.py lives in
sidecar/src/offline-status.ts; Python only extracts typed facts
(online truthiness, backend id and available truthiness) and
refills probe/detail/tier locally. Core unavailable fails closed.
"""
from __future__ import annotations

import pytest

from src.dual_engine import offline_status as contract
from src.gateway import offline as offline_module


class _Harness:
    def __init__(self, backends, tier="local"):
        self._backends = backends
        self._tier = tier

    def available_backends(self):
        return self._backends

    def status(self):
        return {"tier": self._tier}


def _payload(monkeypatch, probe, backends):
    monkeypatch.setattr(
        offline_module, "get_local_model_harness",
        lambda: _Harness(backends))
    return offline_module._status_payload(probe)


def test_contract_methods_and_envelope():
    assert "status" in contract.METHODS
    assert contract.envelope_space_id("") == "global_legacy"
    assert contract.envelope_space_id(" sp ") == "sp"


def test_degraded_status_through_ts_core(monkeypatch):
    body = _payload(
        monkeypatch,
        {"online": False, "detail": "unreachable",
         "checked_at": "2026-12-10T00:00:00Z"},
        [{"backend": "stub", "available": True, "detail": "double"},
         {"backend": "llama_cpp", "available": False,
          "detail": "not installed"},
         {"backend": "ollama", "available": True,
          "detail": "running"}],
    )
    assert body["mode"] == "degraded"
    assert body["online"] is False
    assert body["checked_at"] == "2026-12-10T00:00:00Z"
    local = {c["name"]: c for c in body["local_capabilities"]}
    assert local["local_model"]["available"] is True
    assert local["local_model"]["detail"] == "running"
    assert local["local_files"]["available"] is True
    assert local["local_scheduler"]["available"] is True
    cloud = {c["name"]: c for c in body["cloud_capabilities"]}
    assert set(cloud) == {"cloud_models", "web_search", "cloud_sync"}
    for cap in cloud.values():
        assert cap["available"] is False
        assert "unreachable" in cap["reason"]


def test_online_and_no_real_backend(monkeypatch):
    body = _payload(
        monkeypatch, {"online": True},
        [{"backend": "stub", "available": True, "detail": "double"}],
    )
    assert body["mode"] == "online"
    assert all(c["available"] for c in body["cloud_capabilities"])
    local = {c["name"]: c for c in body["local_capabilities"]}
    assert local["local_model"]["available"] is False
    assert local["local_model"]["detail"] == "no local model backend"


def test_core_unavailable_fails_closed(monkeypatch):
    def boom():
        raise contract.SidecarUnavailableError("down")

    monkeypatch.setattr(contract, "default_client", boom)
    with pytest.raises(contract.SidecarUnavailableError):
        _payload(monkeypatch, {"online": True}, [])
