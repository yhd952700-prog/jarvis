"""billing-check-b guard: economy billing adapter judgement."""
import pytest

from src.dual_engine import economy_billing as e

SECRET = {"api_key": "SECRET123"}


def test_envelope_garbage_reads_global():
    assert e.envelope_space_id(SECRET) == "global_legacy"
    assert e.envelope_space_id("x" * 100000) == "global_legacy"
    assert e.envelope_space_id("s1") == "s1"
    assert e.envelope_space_id(None) == "global_legacy"


def test_build_judged():
    with pytest.raises(e.EconomyBillingContractError) as ei:
        e.build_request(["price"], "s1")
    assert "SECRET" not in str(ei.value)
    with pytest.raises(e.EconomyBillingContractError) as ei:
        e.build_request("evilSECRET", "s1")
    assert "evilSECRET" not in str(ei.value)
    with pytest.raises(e.EconomyBillingContractError):
        e.build_request("price", "s1", "ab")
    req = e.build_request("price", "s1", {"a": 1, **SECRET})
    assert req == {"method": "price", "space_id": "s1",
                   "params": {"a": 1}}
    with pytest.raises(Exception):
        e.build_request("price", SECRET)


def test_unwrap_judged():
    with pytest.raises(e.EconomyBillingContractError):
        e.unwrap_response("x")
    with pytest.raises(e.EconomyBillingContractError) as ei:
        e.unwrap_response({"ok": False, "error": {
            "name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(ei.value)
    with pytest.raises(e.EconomyBillingRefusalError) as ei:
        e.unwrap_response({"ok": False, "error": {
            "name": "EconomyBillingCoreError", "reason": "bad",
            "message": "m", "params": SECRET}})
    assert ei.value.reason == "bad"
    assert "SECRET123" not in str(ei.value.params)
    assert e.unwrap_response({"ok": True, "result": 3}) == 3


def test_transport_exception_type_only():
    def boom(req):
        raise RuntimeError("SECRET123 down")
    with pytest.raises(Exception) as ei:
        e.EconomyBillingClient(boom).call("price", "s1")
    assert "SECRET123" not in str(ei.value)


def test_sidecar_garbage_zero_touch_and_malformed():
    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append(a)
            return "garbage"

    t = e.sidecar_transport(SC())
    with pytest.raises(Exception):
        t({"space_id": SECRET, "method": "price", "params": SECRET})
    assert touched == []
    with pytest.raises(Exception) as ei:
        t({"space_id": "s1", "method": "price", "params": {}})
    assert "malformed" in str(ei.value)


def test_sidecar_refusal_typed_and_secret_exc():
    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError("EconomyBillingCoreError[bad]: nope")

    out = e.sidecar_transport(Refuse())(
        {"space_id": "s1", "method": "price", "params": {}})
    assert out["error"]["reason"] == "bad"

    class Boom:
        def call(self, *a, **k):
            raise RuntimeError("SECRET123 down")

    with pytest.raises(Exception) as ei:
        e.sidecar_transport(Boom())(
            {"space_id": "s1", "method": "price", "params": {}})
    assert "SECRET123" not in str(ei.value)
