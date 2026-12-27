"""verdict-check: verification verdict adapter shapes fail closed."""
from __future__ import annotations

import pytest

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    from src.dual_engine import verification_verdict as v

    assert v.envelope_space_id({"api_key": S}) == "global_legacy"
    assert v.envelope_space_id("x" * 100000) == "global_legacy"
    assert v.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(v.VerificationVerdictContractError) as e:
        v.build_request(["precheck"], "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(v.VerificationVerdictContractError) as e:
        v.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(v.VerificationVerdictContractError):
        v.build_request("precheck", "global_legacy", "abc")
    req = v.build_request("precheck", "global_legacy",
                          {"api_key": S, "is_dict": True})
    assert req["params"] == {"is_dict": True}
    with pytest.raises(Exception) as e:
        v.build_request("precheck", "x" * 100000, {})
    assert "x" * 100 not in str(e.value)


def test_unwrap_judged():
    from src.dual_engine import verification_verdict as v

    with pytest.raises(v.VerificationVerdictContractError):
        v.unwrap_response("nope")
    with pytest.raises(v.VerificationVerdictContractError) as e:
        v.unwrap_response({"ok": False, "error": {
            "name": {"k": S}, "message": {"k": S}}})
    assert S not in str(e.value)
    with pytest.raises(v.VerificationVerdictContractError) as e:
        v.unwrap_response({"ok": False, "error": S})
    assert S not in str(e.value)
    # True TS refusal stays typed with reason.
    with pytest.raises(v.VerificationVerdictRefusalError) as e:
        v.unwrap_response({"ok": False, "error": {
            "name": "VerificationVerdictCoreError",
            "reason": "space_mismatch", "message": "mismatch"}})
    assert e.value.reason == "space_mismatch"
    assert v.unwrap_response({"ok": True, "result": 3}) == 3


def test_client_and_sidecar_fail_closed():
    from src.dual_engine import verification_verdict as v

    def boom(request):
        raise RuntimeError(S)

    with pytest.raises(Exception) as e:
        v.VerificationVerdictClient(boom).call(
            "precheck", "global_legacy", {})
    assert S not in str(e.value)

    touched = []

    class SC:
        def call(self, *a, **k):
            touched.append((a, k))
            return {"outcome": 1}

    with pytest.raises(Exception):
        v.sidecar_transport(SC())({
            "space_id": {"api_key": S}, "method": "precheck",
            "params": {"api_key": S}})
    assert touched == []

    class Junk:
        def call(self, *a, **k):
            return "junk"

    with pytest.raises(Exception) as e:
        v.sidecar_transport(Junk())({
            "space_id": "global_legacy", "method": "precheck",
            "params": {}})
    assert S not in str(e.value)

    class Down:
        def call(self, *a, **k):
            raise RuntimeError(S)

    with pytest.raises(Exception) as e:
        v.sidecar_transport(Down())({
            "space_id": "global_legacy", "method": "precheck",
            "params": {}})
    assert S not in str(e.value)

    # Typed TS refusal still maps to envelope.
    class Refuse:
        def call(self, *a, **k):
            raise RuntimeError(
                "VerificationVerdictCoreError[space_mismatch]: nope")

    out = v.sidecar_transport(Refuse())({
        "space_id": "global_legacy", "method": "precheck", "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "space_mismatch"
