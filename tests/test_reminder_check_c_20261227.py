"""reminder-check-c: reminders CLI dual-engine adapter judgement."""
import pytest

from src.dual_engine import reminders_cli as m

SECRET = "SECRET123"
BAD = {"api_key": SECRET}


def test_envelope_and_build_judged():
    assert m.envelope_space_id(BAD) == "global_legacy"
    assert len(m.envelope_space_id("x" * 100000)) < 200
    with pytest.raises(m.RemindersCliContractError) as e:
        m.build_request(["list"], "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.RemindersCliContractError) as e:
        m.build_request(str(BAD), "global_legacy", {})
    assert SECRET not in str(e.value)
    with pytest.raises(m.RemindersCliContractError):
        m.build_request("list", "global_legacy", "abc")
    req = m.build_request("list", "global_legacy", dict(BAD))
    assert SECRET not in repr(req)
    with pytest.raises(Exception) as e:
        m.build_request("list", BAD, {})
    assert SECRET not in str(e.value)


def test_unwrap_judged():
    with pytest.raises(m.RemindersCliContractError):
        m.unwrap_response("junk")
    with pytest.raises(m.RemindersCliContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": BAD, "message": BAD, "reason": "r",
            "params": BAD}})
    assert SECRET not in str(e.value)
    with pytest.raises(m.RemindersCliRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "RemindersCliCoreError", "message": "no",
            "reason": "bad_limit", "params": dict(BAD)}})
    assert e.value.reason == "bad_limit"
    assert SECRET not in repr(e.value.params)


def test_client_and_sidecar_fail_closed():
    def boom(req):
        raise RuntimeError(SECRET + " down")
    with pytest.raises(Exception) as e:
        m.RemindersCliClient(boom).call("list", "global_legacy", {})
    assert SECRET not in str(e.value)

    seen = []

    class SC:
        def call(self, *a, **k):
            seen.append(a)
            return {"outcome": 1}
    with pytest.raises(Exception) as e:
        m.sidecar_transport(SC())(
            {"space_id": BAD, "method": ["x"], "params": "abc"})
    assert SECRET not in str(e.value)
    assert seen == []

    class SC2:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(Exception):
        m.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": "list",
             "params": {}})

    class SC3:
        def call(self, *a, **k):
            raise RuntimeError(SECRET)
    with pytest.raises(Exception) as e:
        m.sidecar_transport(SC3())(
            {"space_id": "global_legacy", "method": "list",
             "params": {}})
    assert SECRET not in str(e.value)


def test_judge_params_judged():
    with pytest.raises(m.RemindersCliContractError):
        m.judge("list", "global_legacy", "abc")
