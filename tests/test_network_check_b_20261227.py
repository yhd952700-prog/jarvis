"""network-check-b: remote value dual adapter + verdict backfill.

Probe-proven: container space repr (secret included) rode the
IPC envelope and reached the sidecar, unhashable method and
bare-string params crashed, unknown method / transport and
sidecar exceptions echoed raw text, secret-named params rode
into IPC, non-mapping response/outcome crashed unwrap, and
the caller trusted tampered verdicts (port 99999/0/-5,
timeout nan/inf/9999, ``abc`` crashed int()/float()).
Evil str/int subclasses crashed the fact probe throwing
their secret. Garbage must fail closed neutrally.
"""
from __future__ import annotations

import pytest

import src.dual_engine.remote_value_judgement as contract
from src.common import remote_value as rv

SECRET = {"api_key": "FAKESECRET123"}


def test_envelope_and_build_judged():
    assert contract.envelope_space_id(SECRET) == "global_legacy"
    assert contract.envelope_space_id("x" * 100000) == "global_legacy"
    assert contract.envelope_space_id("space-1") == "space-1"
    with pytest.raises(contract.RemoteValueContractError) as exc:
        contract.build_request(["listen_port"], "global_legacy", {})
    assert "FAKESECRET123" not in str(exc.value)
    with pytest.raises(contract.RemoteValueContractError) as exc:
        contract.build_request("evil" + str(SECRET),
                               "global_legacy", {})
    assert "FAKESECRET123" not in str(exc.value)
    with pytest.raises(contract.RemoteValueContractError):
        contract.build_request("listen_port", "global_legacy", "abc")
    built = contract.build_request(
        "listen_port", "global_legacy", dict(SECRET))
    assert built["params"] == {}
    with pytest.raises(Exception) as exc:
        contract.build_request("listen_port", SECRET, {})
    assert "FAKESECRET123" not in str(exc.value)


def test_unwrap_and_client_judged():
    with pytest.raises(contract.RemoteValueContractError):
        contract.unwrap_response("nope")
    with pytest.raises(contract.RemoteValueContractError) as exc:
        contract.unwrap_response(
            {"ok": False,
             "error": {"name": SECRET, "message": SECRET}})
    assert "FAKESECRET123" not in str(exc.value)
    with pytest.raises(contract.RemoteValueRefusalError) as exc:
        contract.unwrap_response(
            {"ok": False,
             "error": {"name": "RemoteValueCoreError",
                       "reason": "invalid_facts", "message": "m",
                       "params": dict(SECRET)}})
    assert exc.value.params == {}
    assert "FAKESECRET123" not in str(exc.value)

    def boom(request):
        raise RuntimeError("boom " + str(SECRET))

    with pytest.raises(Exception) as exc:
        contract.RemoteValueClient(boom).call(
            "listen_port", "global_legacy", {})
    assert "FAKESECRET123" not in str(exc.value)


def test_sidecar_garbage_zero_touch_and_no_echo():
    calls = []

    class Fake:
        def call(self, *args, **kwargs):
            calls.append((args, kwargs))
            return {"outcome": {"ok": True, "value": "80"}}

    transport = contract.sidecar_transport(Fake())
    with pytest.raises(Exception):
        transport({"method": "listen_port", "space_id": SECRET,
                   "params": dict(SECRET)})
    assert calls == []

    class Boom:
        def call(self, *args, **kwargs):
            raise RuntimeError("down " + str(SECRET))

    with pytest.raises(Exception) as exc:
        contract.sidecar_transport(Boom())(
            {"method": "listen_port", "space_id": "global_legacy",
             "params": {}})
    assert "FAKESECRET123" not in str(exc.value)

    class NonMap:
        def call(self, *args, **kwargs):
            return "nope"

    with pytest.raises(Exception):
        contract.sidecar_transport(NonMap())(
            {"method": "listen_port", "space_id": "global_legacy",
             "params": {}})


def test_verdict_backfill_judged(monkeypatch):
    for verdict in ({"ok": True, "value": "99999"},
                    {"ok": True, "value": "abc"},
                    {"ok": True, "value": "0"},
                    {"ok": True, "value": "-5"},
                    {"ok": True, "value": "80",
                     "api_key": "FAKESECRET123"},
                    {"ok": "false", "value": "80"},
                    "nope"):
        monkeypatch.setattr(
            contract, "judge",
            lambda m, s, p, v=verdict: v)
        assert rv.listen_port_or_none(80) is None
    for verdict in ({"ok": True, "value": "nan"},
                    {"ok": True, "value": "inf"},
                    {"ok": True, "value": "9999"},
                    {"ok": True, "value": "-5"},
                    {"ok": True, "value": "abc"}):
        monkeypatch.setattr(
            contract, "judge",
            lambda m, s, p, v=verdict: v)
        assert rv.probe_timeout(5) == 5.0
    monkeypatch.setattr(
        contract, "judge",
        lambda m, s, p: {"ok": True, "value": "8080"})
    assert rv.listen_port_or_none(8080) == 8080
    monkeypatch.setattr(
        contract, "judge",
        lambda m, s, p: {"ok": False, "value": None})
    assert rv.listen_port_or_none(8080) is None
    assert rv.probe_timeout(5) == 5.0


def test_fact_evil_subclasses_neutral():
    class EvilStr(str):
        def strip(self):
            raise RuntimeError("evil " + str(SECRET))

    class EvilInt(int):
        def __str__(self):
            raise RuntimeError("evil " + str(SECRET))

    assert rv._fact(EvilStr("8080"))["kind"] == "invalid"
    assert rv._fact(EvilInt(80))["kind"] == "invalid"
    assert rv._fact(80)["kind"] == "int"
    assert rv._fact("8080")["kind"] == "str"
