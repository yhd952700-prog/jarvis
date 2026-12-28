"""connect-check 20261227 guards: connectivity-status adapter
envelope/build/unwrap/client/sidecar + verdict backfill in
src/ai/connectivity fail closed on tampered shapes."""
from __future__ import annotations

import pytest

SECRET = "SECRETVALUE"


def test_envelope_and_build_judged():
    from src.dual_engine import connectivity_status as cs
    from src.dual_engine.computer import MissingSpaceError

    assert cs.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert cs.envelope_space_id("x" * 100000) == "global_legacy"
    assert cs.envelope_space_id(" global_legacy ") == "global_legacy"
    with pytest.raises(cs.ConnectivityStatusContractError) as exc:
        cs.build_request(["probe"], "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(cs.ConnectivityStatusContractError) as exc:
        cs.build_request("evil" + SECRET, "global_legacy", {})
    assert SECRET not in str(exc.value)
    with pytest.raises(cs.ConnectivityStatusContractError):
        cs.build_request("probe", "global_legacy", "abc")
    req = cs.build_request(
        "probe", "global_legacy", {"api_key": SECRET, "force": True})
    assert req["params"] == {"force": True}
    with pytest.raises(MissingSpaceError):
        cs.build_request("probe", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        cs.build_request("probe", {"api_key": SECRET}, {})


def test_unwrap_and_transport_judged():
    from src.dual_engine import connectivity_status as cs
    from src.dual_engine.computer import SidecarUnavailableError

    with pytest.raises(cs.ConnectivityStatusContractError):
        cs.unwrap_response("nope")
    with pytest.raises(cs.ConnectivityStatusContractError) as exc:
        cs.unwrap_response({"ok": False, "error": {
            "name": {"api_key": SECRET}, "message": {"t": SECRET}}})
    assert SECRET not in str(exc.value)
    with pytest.raises(cs.ConnectivityStatusRefusalError) as exc:
        cs.unwrap_response({"ok": False, "error": {
            "name": "ConnectivityStatusCoreError",
            "reason": "space_mismatch", "message": "mismatch",
            "params": {"api_key": SECRET}}})
    assert exc.value.reason == "space_mismatch"
    assert SECRET not in repr(getattr(exc.value, "params", {}))

    def bad_transport(request):
        raise RuntimeError(SECRET)

    with pytest.raises(SidecarUnavailableError) as exc:
        cs.ConnectivityStatusClient(bad_transport).call(
            "probe", "global_legacy", {})
    assert SECRET not in str(exc.value)


def test_sidecar_envelope_judged():
    from src.dual_engine import connectivity_status as cs
    from src.dual_engine.computer import SidecarUnavailableError

    seen = []

    class FakeSidecar:
        def call(self, method, payload, space_id=None):
            seen.append(payload)
            return {"outcome": {"use_cache": True}}

    transport = cs.sidecar_transport(FakeSidecar())
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": {"api_key": SECRET}, "method": "cache",
                   "params": {"api_key": SECRET}})
    assert seen == []
    out = transport({"space_id": "global_legacy", "method": "cache",
                     "params": {"api_key": SECRET, "force": False}})
    assert out == {"ok": True, "result": {"use_cache": True}}
    assert seen[0]["payload"] == {"force": False}

    class BadOutcome:
        def call(self, method, payload, space_id=None):
            return "nope"

    with pytest.raises(SidecarUnavailableError):
        cs.sidecar_transport(BadOutcome())(
            {"space_id": "global_legacy", "method": "cache", "params": {}})

    class SecretExc:
        def call(self, method, payload, space_id=None):
            raise RuntimeError(SECRET)

    with pytest.raises(SidecarUnavailableError) as exc:
        cs.sidecar_transport(SecretExc())(
            {"space_id": "global_legacy", "method": "cache", "params": {}})
    assert SECRET not in str(exc.value)


def _with_verdict(monkeypatch, verdict):
    import src.dual_engine.connectivity_status as cs

    class FakeClient:
        def call(self, method, space_id, params=None):
            return verdict

    fake = FakeClient()
    monkeypatch.setattr(cs, "default_client", lambda: fake)


def test_probe_verdict_backfill_judged(monkeypatch):
    from src.ai import connectivity as conn
    from src.dual_engine.computer import ComputerContractError

    _with_verdict(monkeypatch, {
        "online": "false", "method": "injected",
        "detail_kind": "reachable", "latency_ms": 1, "error": None})
    with pytest.raises(ComputerContractError):
        conn.probe_connectivity(probe=lambda: False)

    _with_verdict(monkeypatch, {
        "online": True, "method": {"api_key": SECRET},
        "detail_kind": "reachable",
        "latency_ms": {"api_key": SECRET}, "error": None,
        "extra": SECRET})
    with pytest.raises(ComputerContractError) as exc:
        conn.probe_connectivity(probe=lambda: True)
    assert SECRET not in str(exc.value)

    _with_verdict(monkeypatch, "nope")
    with pytest.raises(ComputerContractError):
        conn.probe_connectivity(probe=lambda: True)

    _with_verdict(monkeypatch, {"error": {"api_key": SECRET}})
    with pytest.raises(ComputerContractError) as exc:
        conn.probe_connectivity(probe=lambda: True)
    assert SECRET not in str(exc.value)

    # online verdict inconsistent with the probe fact: fail closed
    _with_verdict(monkeypatch, {
        "online": True, "method": "injected",
        "detail_kind": "reachable", "latency_ms": 1, "error": None})
    with pytest.raises(ComputerContractError):
        conn.probe_connectivity(probe=lambda: False)

    # true TS shape still passes
    _with_verdict(monkeypatch, {
        "online": True, "method": "injected",
        "detail_kind": "reachable", "latency_ms": 3, "error": None})
    out = conn.probe_connectivity(probe=lambda: True)
    assert out["online"] is True and out["latency_ms"] == 3


def test_cache_and_target_verdict_judged(monkeypatch):
    from src.ai import connectivity as conn
    from src.dual_engine.computer import ComputerContractError

    _with_verdict(monkeypatch, {"use_cache": "false"})
    monitor = conn.ConnectivityMonitor(probe=lambda: False)
    monitor._last = {"online": True}
    with pytest.raises(ComputerContractError):
        monitor.status()

    _with_verdict(monkeypatch, {
        "host_from": "default", "port": SECRET, "error": None})
    with pytest.raises(ComputerContractError) as exc:
        conn._default_probe(timeout=0.01)
    assert SECRET not in str(exc.value)

    _with_verdict(monkeypatch, {
        "host_from": "evil", "port": "443", "error": None})
    with pytest.raises(ComputerContractError):
        conn._default_probe(timeout=0.01)

    _with_verdict(monkeypatch, {
        "host_from": "default", "port": None, "error": {"x": SECRET}})
    with pytest.raises(ComputerContractError) as exc:
        conn._default_probe(timeout=0.01)
    assert SECRET not in str(exc.value)
