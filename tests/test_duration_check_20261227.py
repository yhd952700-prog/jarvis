"""duration-check 2026-12-27: dual-engine duration contract
envelope/build/unwrap/transport shapes + verdict tamper.

Probe-proven: container space str() repr (secret) into IPC,
unhashable method crash, bare-string params crash, secret
params ride, non-mapping response crash, container error
repr echo, transport/sidecar exception text echo, non-mapping
sidecar outcome crash, tampered verdict inf/nan/out-of-range
accepted as a real duration.
"""
from __future__ import annotations

import pytest

import src.dual_engine.duration_value_judgement as d
from src.common.duration_value import bounded_duration, duration_or_default

S = "SECRETXYZ"


def test_envelope_space_judged():
    assert d.envelope_space_id({"k": S}) == "global_legacy"
    assert d.envelope_space_id("x" * 100000) == "global_legacy"
    assert d.envelope_space_id(" space-1 ") == "space-1"
    assert d.envelope_space_id(None) == "global_legacy"


def test_build_request_judged():
    with pytest.raises(d.DurationValueContractError) as e:
        d.build_request(["bounded"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(d.DurationValueContractError):
        d.build_request("bounded", "global_legacy", "abc")
    req = d.build_request(
        "bounded", "global_legacy", {"api_key": S, "value": 1})
    assert S not in repr(req)
    assert req["params"] == {"value": 1}


def test_unwrap_judged():
    with pytest.raises(d.DurationValueContractError):
        d.unwrap_response("x")
    with pytest.raises(d.DurationValueContractError) as e:
        d.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(d.DurationValueRefusalError) as e:
        d.unwrap_response({"ok": False, "error": {
            "name": "DurationValueCoreError", "reason": "bad",
            "message": "m", "params": {"api_key": S}}})
    assert S not in repr(e.value.params)


def test_transport_fail_closed_no_echo():
    def boom(req):
        raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        d.DurationValueClient(boom).call(
            "bounded", "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(Exception):
        d.DurationValueClient(None).call(
            "bounded", "global_legacy", {})


def test_sidecar_transport_judged():
    class Bad:
        def call(self, *a, **k):
            return "notmap"
    with pytest.raises(Exception) as e:
        d.sidecar_transport(Bad())({
            "space_id": "global_legacy", "method": "bounded",
            "params": {}})
    assert "malformed" in str(e.value)

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError(S)
    with pytest.raises(Exception) as e:
        d.sidecar_transport(Boom())({
            "space_id": "global_legacy", "method": "bounded",
            "params": {}})
    assert S not in str(e.value)

    seen = {}

    class Ok:
        def call(self, op, payload, space_id=None):
            seen.update(payload)
            return {"outcome": {"duration": "5"}}
    with pytest.raises(Exception):
        d.sidecar_transport(Ok())({
            "space_id": {"k": S}, "method": {"k": S},
            "params": {"api_key": S}})
    assert seen == {}
    out = d.sidecar_transport(Ok())({
        "space_id": "global_legacy", "method": {"k": S},
        "params": {"api_key": S, "value": 1}})
    assert S not in repr(seen)
    assert out == {"ok": True, "result": {"duration": "5"}}


def test_verdict_tamper_fail_closed(monkeypatch):
    for val in ("inf", "nan", "1e999", "-5", "999999999999",
                {"k": S}, None):
        monkeypatch.setattr(
            d, "judge",
            lambda m, s, p, v=val: {"duration": v})
        assert bounded_duration(5) is None, val
        assert duration_or_default(5, 30.0) == 30.0, val
    monkeypatch.setattr(
        d, "judge", lambda m, s, p: {"duration": "5"})
    assert bounded_duration(5) == 5.0
    monkeypatch.setattr(d, "judge", lambda m, s, p: "garbage")
    assert bounded_duration(5) is None
