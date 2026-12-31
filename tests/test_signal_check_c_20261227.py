"""signal-check-c: coalesce contract residual shapes fail-closed."""
import pytest

from src.dual_engine.signal_coalesce_judgement import (
    SignalCoalesceClient, SignalCoalesceContractError,
    SignalCoalesceRefusalError, build_request, envelope_space_id,
    judge, sidecar_transport, unwrap_response,
)

SECRET = {"api_key": "SECRET123"}


def test_envelope_container_and_huge_read_global():
    assert envelope_space_id(SECRET) == "global_legacy"
    assert envelope_space_id("x" * 100000) == "global_legacy"
    assert envelope_space_id(" space-1 ") == "space-1"
    assert envelope_space_id(None) == "global_legacy"


def test_build_judged_method_params_space():
    with pytest.raises(SignalCoalesceContractError):
        build_request(["kind"], "global_legacy")
    with pytest.raises(SignalCoalesceContractError):
        build_request("kind", "global_legacy", "abc")
    req = build_request("kind", "global_legacy",
                        {"phase": "head", **SECRET})
    assert req["params"] == {"phase": "head"}
    with pytest.raises(Exception) as exc:
        build_request("kind", SECRET)
    assert "SECRET123" not in str(exc.value)


def test_unwrap_nonmapping_and_container_error_neutral():
    with pytest.raises(SignalCoalesceContractError) as exc:
        unwrap_response("garbage")
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(SignalCoalesceContractError) as exc:
        unwrap_response({"ok": False,
                         "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(SignalCoalesceRefusalError) as exc:
        unwrap_response({"ok": False, "error": {
            "name": "SignalCoalesceCoreError", "reason": "bad",
            "message": "refused", "params": SECRET}})
    assert exc.value.params == {}
    assert unwrap_response({"ok": True, "result": {"outcome": "x"}}) == {
        "outcome": "x"}


def test_transport_exception_and_noncallable_no_echo():
    def boom(request):
        raise RuntimeError("boom SECRET123")
    with pytest.raises(Exception) as exc:
        SignalCoalesceClient(boom).call("kind", "global_legacy")
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(Exception):
        SignalCoalesceClient("nope").call("kind", "global_legacy")


def test_sidecar_malformed_outcome_and_container_request():
    class Garbage:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception) as exc:
        sidecar_transport(Garbage())(
            {"space_id": "global_legacy", "method": "kind",
             "params": {}})
    assert "malformed" in str(exc.value)

    seen = {}

    class Down:
        def call(self, method, payload, space_id=None):
            seen.update(payload)
            raise RuntimeError("down SECRET123")
    with pytest.raises(Exception) as exc:
        sidecar_transport(Down())(
            {"space_id": SECRET, "method": ["kind"], "params": "abc"})
    assert "SECRET123" not in str(exc.value)
    assert seen == {}  # garbage envelope never reaches sidecar


def test_judge_bare_params_fail_closed():
    with pytest.raises(SignalCoalesceContractError):
        judge("kind", "global_legacy", "abc")
