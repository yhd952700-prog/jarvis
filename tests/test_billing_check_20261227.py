"""billing-check 2026-12-27: cost metering adapter + entry shapes.

Probe-proven: container space stringified (secret included)
into the IPC envelope, huge space rode, unhashable method
crashed, unknown method echoed, bare-string params crashed,
secret params rode, non-mapping response/error crashed or
echoed container repr, refusal params kept secret keys,
transport/sidecar exceptions echoed raw, garbage envelope
reached sidecar param handling, non-mapping outcome
crashed, judge() bare-dict()ed params, container model
crashed record_mock_usage concatenation.
"""
import pytest

from src.dual_engine import cost_metering_judgement as m

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    assert m.envelope_space_id({"api_key": S}) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id("space-1") == "space-1"
    for bad in (["savings"], "evil-" + S, None, 3):
        with pytest.raises(m.CostMeteringContractError) as e:
            m.build_request(bad, "global_legacy", {})
        assert S not in str(e.value)
    with pytest.raises(m.CostMeteringContractError):
        m.build_request("savings", "global_legacy", "abc")
    req = m.build_request("savings", "global_legacy",
                          {"api_key": S, "env_raw": "1"})
    assert req["params"] == {"env_raw": "1"}
    with pytest.raises(Exception) as e:
        m.build_request("savings", {"api_key": S}, {})
    assert S not in str(e.value)


def test_unwrap_judged():
    with pytest.raises(m.CostMeteringContractError):
        m.unwrap_response(["x"])
    with pytest.raises(m.CostMeteringContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(m.CostMeteringRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "CostMeteringCoreError", "reason": "bad",
            "message": "no", "params": {"api_key": S}}})
    assert e.value.reason == "bad"
    assert S not in repr(e.value.params)
    assert m.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_and_sidecar_fail_closed():
    def boom(req):
        raise RuntimeError("boom " + S)
    with pytest.raises(Exception) as e:
        m.CostMeteringClient(boom).call("savings", "global_legacy", {})
    assert S not in str(e.value)

    calls = []

    class Fake:
        def call(self, *a, **k):
            calls.append((a, k))
            return {"outcome": {"ok": 1}}
    with pytest.raises(Exception):
        m.sidecar_transport(Fake())(
            {"space_id": {"api_key": S}, "method": ["x"],
             "params": "abc"})
    assert calls == []

    class BadOutcome:
        def call(self, *a, **k):
            return ["x"]
    with pytest.raises(Exception):
        m.sidecar_transport(BadOutcome())(
            {"space_id": "global_legacy", "method": "savings",
             "params": {}})

    class BoomSidecar:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)
    with pytest.raises(Exception) as e:
        m.sidecar_transport(BoomSidecar())(
            {"space_id": "global_legacy", "method": "savings",
             "params": {}})
    assert S not in str(e.value)
    ok = m.sidecar_transport(Fake())(
        {"space_id": "global_legacy", "method": "savings",
         "params": {"env_raw": "1", "api_key": S}})
    assert ok == {"ok": True, "result": {"ok": 1}}
    assert S not in repr(calls)


def test_judge_params_judged(monkeypatch):
    seen = {}

    class FakeClient:
        def call(self, method, space, params):
            seen.update(method=method, space=space, params=params)
            return {"enabled": True}
    monkeypatch.setattr(m, "default_client", lambda: FakeClient())
    with pytest.raises(m.CostMeteringContractError):
        m.judge("savings", "abc")
    assert m.judge("savings", {"api_key": S, "env_raw": "1"}) == {
        "enabled": True}
    assert seen["params"] == {"env_raw": "1"}


def test_record_identity_judged(monkeypatch):
    from src.cost import metering
    monkeypatch.setattr(
        metering, "_judge",
        lambda method, params: {"failure": None,
                                "prefix_action": "prefix",
                                "tokens_in": "1", "tokens_out": "2"})
    monkeypatch.setenv("JARVIS_MOCK_METERING", "1")
    for kwargs in ({"bot_id": {"api_key": S}, "model": "x"},
                   {"bot_id": "b1", "model": {"api_key": S}},
                   {"bot_id": "b1", "model": "x" * 100000}):
        with pytest.raises(ValueError) as e:
            metering.record_mock_usage(tokens_in=1, tokens_out=2,
                                       **kwargs)
        assert S not in str(e.value)
