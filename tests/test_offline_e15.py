"""FULLMARKS Step2 E15: offline degraded mode + local small-model harness.

Covers, over HTTP where the contract lives and at unit level where the
decision lives:

* probe: injected online/offline probes report honestly;
* monitor: caches within max_age, re-probes when stale, recovers;
* GET /v1/offline/status: degraded mode lists local capabilities as
  available and cloud capabilities as explicitly unavailable (never
  claims online); online mode flips them back;
* POST /v1/offline/probe forces a fresh probe;
* local-model harness: stub is a labelled test double only — with no
  real backend, generate() raises instead of silently substituting it;
* POST /v1/offline/local-models/generate with backend="stub" works and
  is labelled; without a backend and no real backend it 503s honestly.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from src.ai.connectivity import ConnectivityMonitor, probe_connectivity
from src.ai.local_model import LocalModelError, LocalModelHarness
from src.gateway import offline as offline_module
from src.gateway.main import get_app
from src.security.jwt_handler import create_access_token


@pytest.fixture
def client():
    app = get_app()
    return TestClient(app, raise_server_exceptions=False)


def _auth() -> dict:
    token, _payload = create_access_token(
        "human-e15-tester",
        roles=["admin"],
        ttl=600,
        metadata={"kind": "human", "scope": "L0"},
    )
    return {"Authorization": f"Bearer {token}"}


class _FakeMonitor:
    """Stand-in for ConnectivityMonitor with a fixed probe result."""

    def __init__(self, online: bool):
        self.online = online
        self.forced = 0

    def status(self, *, force: bool = False):
        if force:
            self.forced += 1
        return {
            "online": self.online,
            "method": "injected",
            "detail": "reachable" if self.online else "unreachable",
            "latency_ms": 1,
            "checked_at": "2026-12-10T00:00:00Z",
        }


@pytest.fixture
def offline_monitor(monkeypatch):
    """Swap the gateway monitor for a fake one; yields a setter."""
    holder: dict = {}

    def _set(online: bool):
        fake = _FakeMonitor(online)
        monkeypatch.setattr(offline_module, "_monitor", fake)
        holder["fake"] = fake
        return fake

    return _set


# -- connectivity unit tests -------------------------------------------

def test_probe_reports_online_when_reachable():
    result = probe_connectivity(probe=lambda: True)
    assert result["online"] is True
    assert result["method"] == "injected"


def test_probe_reports_offline_when_unreachable():
    result = probe_connectivity(probe=lambda: False)
    assert result["online"] is False


def test_probe_failure_is_offline_not_error():
    def _boom():
        raise RuntimeError("dns exploded")

    result = probe_connectivity(probe=_boom)
    assert result["online"] is False
    assert "dns exploded" in result["detail"]


def test_monitor_caches_within_max_age_and_recovers_when_stale():
    calls = {"n": 0}

    def _flipping():
        calls["n"] += 1
        return calls["n"] > 1  # first probe offline, later probes online

    monitor = ConnectivityMonitor(probe=_flipping, max_age_seconds=3600)
    first = monitor.status()
    assert first["online"] is False
    second = monitor.status()  # cached: no re-probe
    assert second["online"] is False
    assert calls["n"] == 1
    third = monitor.status(force=True)  # forced: re-probe -> online
    assert third["online"] is True
    assert calls["n"] == 2


def test_monitor_reprobes_after_expiry():
    calls = {"n": 0}

    def _flipping():
        calls["n"] += 1
        return calls["n"] > 1

    monitor = ConnectivityMonitor(probe=_flipping, max_age_seconds=0)
    assert monitor.status()["online"] is False
    assert monitor.status()["online"] is True  # max_age 0: always fresh


# -- HTTP: degraded mode -------------------------------------------------

def test_status_degraded_marks_cloud_unavailable(client, offline_monitor):
    offline_monitor(False)
    resp = client.get("/v1/offline/status", headers=_auth())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "degraded"
    assert body["online"] is False
    local = {c["name"]: c for c in body["local_capabilities"]}
    assert local["local_files"]["available"] is True
    assert local["local_scheduler"]["available"] is True
    cloud = {c["name"]: c for c in body["cloud_capabilities"]}
    assert set(cloud) == {"cloud_models", "web_search", "cloud_sync"}
    for cap in cloud.values():
        assert cap["available"] is False
        assert "offline" in cap["reason"]


def test_status_recovers_when_probe_goes_online(client, offline_monitor):
    offline_monitor(True)
    resp = client.get("/v1/offline/status", headers=_auth())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["mode"] == "online"
    assert body["online"] is True
    assert all(c["available"] for c in body["cloud_capabilities"])


def test_probe_endpoint_forces_reprobe(client, offline_monitor):
    fake = offline_monitor(False)
    resp = client.post("/v1/offline/probe", headers=_auth())
    assert resp.status_code == 200, resp.text
    assert resp.json()["mode"] == "degraded"
    assert fake.forced == 1


# -- HTTP + unit: local model harness ------------------------------------

def test_local_models_status_lists_backends_honestly(client):
    resp = client.get("/v1/offline/local-models", headers=_auth())
    assert resp.status_code == 200, resp.text
    body = resp.json()
    by_backend = {b["backend"]: b for b in body["backends"]}
    assert set(by_backend) >= {"stub", "llama_cpp", "ollama"}
    assert by_backend["stub"]["available"] is True
    for name, entry in by_backend.items():
        assert "detail" in entry and entry["detail"]


def test_harness_never_silently_substitutes_stub(monkeypatch):
    harness = LocalModelHarness()
    monkeypatch.setattr(
        LocalModelHarness,
        "available_backends",
        lambda self: [
            {"backend": "stub", "available": True, "model": "stub-echo",
             "detail": "test double"},
            {"backend": "llama_cpp", "available": False, "model": None,
             "detail": "not installed"},
            {"backend": "ollama", "available": False, "model": None,
             "detail": "not running"},
        ],
    )
    assert harness.has_real_backend() is False
    with pytest.raises(LocalModelError) as excinfo:
        harness.generate("hello")
    assert excinfo.value.code == "no_local_model"
    stub = harness.generate("hello", backend="stub")
    assert stub["stub"] is True
    assert stub["backend"] == "stub"
    assert "hello" in stub["text"]


def test_local_generate_stub_labelled(client):
    resp = client.post(
        "/v1/offline/local-models/generate",
        json={"prompt": "你好", "backend": "stub"},
        headers=_auth(),
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["stub"] is True
    assert body["backend"] == "stub"
    assert "你好" in body["text"]


def test_local_generate_without_backend_503_when_none_available(
    client, monkeypatch
):
    class _NoBackend:
        def generate(self, *args, **kwargs):
            raise LocalModelError(
                "no local model backend is available", code="no_local_model"
            )

        def status(self):
            return {"loaded_backend": None, "loaded_model": None,
                    "backends": [], "has_real_backend": False}

    monkeypatch.setattr(
        offline_module, "get_local_model_harness", lambda: _NoBackend()
    )
    resp = client.post(
        "/v1/offline/local-models/generate",
        json={"prompt": "你好"},
        headers=_auth(),
    )
    assert resp.status_code == 503, resp.text
    # 网关异常处理器把 dict detail 展平成顶层 code/message/detail
    #（与 desktop_control 的 {"code","message"} 口径一致）。
    assert resp.json()["code"] == "no_local_model"
