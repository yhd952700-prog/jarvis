"""Remote value judgement TS sole authority (dual344 A)."""
from __future__ import annotations

import src.dual_engine.remote_value_judgement as contract
from src.common import remote_value as rv

NAN = float("nan")
INF = float("inf")


def _resident(monkeypatch):
    client = contract.resident_test_client()
    monkeypatch.setattr(contract, "default_client", lambda: client)


def test_remote_verdicts(monkeypatch):
    _resident(monkeypatch)
    assert rv.listen_port_or_none(1) == 1
    assert rv.listen_port_or_none(65535) == 65535
    assert rv.listen_port_or_none("8080") == 8080
    assert rv.listen_port_or_none(" 080 ") == 80
    assert rv.probe_timeout(0.05) == 0.1
    assert rv.probe_timeout(5) == 5.0
    assert rv.probe_timeout(100) == 30.0


def test_bad_remote_refused_or_default(monkeypatch):
    _resident(monkeypatch)
    for bad in (True, 80.0, 0, 65536, -1, 10 ** 20,
                NAN, INF, None, [80], "", "+8080",
                "8_080", "99999", "abc"):
        assert rv.listen_port_or_none(bad) is None
    for bad in (True, "5", 0, -1, 10 ** 400,
                NAN, INF, None, [5]):
        assert rv.probe_timeout(bad) == 5.0
        assert rv.probe_timeout(bad, 2.0) == 2.0


def test_core_unavailable_fail_closed(monkeypatch):
    def boom():
        raise RuntimeError("sidecar down")

    monkeypatch.setattr(contract, "default_client", boom)
    assert rv.listen_port_or_none(8080) is None
    assert rv.probe_timeout(5) == 5.0
