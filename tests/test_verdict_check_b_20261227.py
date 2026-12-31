"""verdict-check-b: shadow/invisible/consistency residual."""
import pytest

from src.dual_engine.verification_verdict import (
    VerificationVerdictContractError,
    VerificationVerdictRefusalError,
    build_request,
    envelope_space_id,
    sidecar_transport,
    unwrap_response,
)

SPLIT = "sk-|" + "A" * 30


def test_shadow_space_method_one_identity():
    assert build_request("ｖerdict", "ｇlobal_legacy", {}) == {
        "method": "verdict", "space_id": "global_legacy", "params": {}}
    assert envelope_space_id("ｇlobal_legacy") == "global_legacy"
    for bad in ("glоbal_legacy", "global\u3164legacy", "space\ufffe",
                "!!!", "__unassigned__", "role:admin"):
        assert envelope_space_id(bad) == "global_legacy", bad
        with pytest.raises(Exception):
            build_request("verdict", bad, {})
    assert build_request("verdict", "café-space", {})["space_id"] == "café-space"


def test_params_split_secret_and_neg_zero():
    req = build_request("verdict", "global_legacy", {
        "note": SPLIT, "nested": {"b": SPLIT}, "lst": [SPLIT, "ok"],
        "score": -0.0, "label": "x\u3164y", "keep": "café"})
    text = repr(req)
    assert "A" * 30 not in text
    assert req["params"]["score"] == 0.0
    assert str(req["params"]["score"]) == "0.0"
    assert "label" not in req["params"]
    assert req["params"]["keep"] == "café"


def test_shadow_envelope_fields_read_true_conflict_refused():
    assert unwrap_response({"ｏk": True, "result": 1}) == 1
    with pytest.raises(VerificationVerdictContractError):
        unwrap_response({"ok": True, "ｏk": False, "result": 1})
    with pytest.raises(VerificationVerdictContractError):
        unwrap_response({"ok": True, "error": {"message": "bad"},
                         "result": 1})
    with pytest.raises(VerificationVerdictRefusalError) as exc:
        unwrap_response({"ok": False, "error": {
            "ｎame": "VerificationVerdictCoreError",
            "ｒeason": "bad_reason", "ｍessage": "refused"}})
    assert exc.value.reason == "bad_reason"


def test_error_text_split_secret_never_echoes():
    with pytest.raises(VerificationVerdictContractError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": "E", "message": SPLIT}})
    assert "A" * 30 not in str(exc.value)
    with pytest.raises(VerificationVerdictContractError):
        unwrap_response({"ok": False, "error": {
            "name": "VerificationVerdictCoreError",
            "reason": SPLIT, "message": "m"}})


def test_sidecar_shadow_outcome_and_exception():
    class Fake:
        def call(self, *a, **k):
            return {"ｏutcome": {"verdict": "verified"}}

    out = sidecar_transport(Fake())(
        {"method": "verdict", "space_id": "global_legacy", "params": {}})
    assert out == {"ok": True, "result": {"verdict": "verified"}}

    class Boom:
        def call(self, *a, **k):
            raise Exception(
                "ＶerificationVerdictCoreError[bad_reason]: refused")

    out = sidecar_transport(Boom())(
        {"method": "verdict", "space_id": "global_legacy", "params": {}})
    assert out["ok"] is False
    assert out["error"]["reason"] == "bad_reason"
