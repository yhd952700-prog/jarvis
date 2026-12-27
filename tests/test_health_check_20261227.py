"""health-check: dual health contracts residual shapes fail-closed."""
import pytest

from src.dual_engine import health_judgement as h
from src.dual_engine import life_health_remind_judgement as r

SECRET = {"api_key": "SECRET123"}
MODULES = [
    (h, h.HealthJudgementClient, h.HealthJudgementContractError,
     h.HealthJudgementRefusalError, "judge", "HealthJudgementCoreError"),
    (r, r.HealthRemindClient, r.HealthRemindContractError,
     r.HealthRemindRefusalError, "health_remind", "HealthRemindCoreError"),
]


@pytest.mark.parametrize("m,client,err,refusal,method,core", MODULES)
def test_envelope_container_and_huge_read_global(
        m, client, err, refusal, method, core):
    assert m.envelope_space_id(SECRET) == "global_legacy"
    assert m.envelope_space_id("x" * 100000) == "global_legacy"
    assert m.envelope_space_id(" space-1 ") == "space-1"
    assert m.envelope_space_id(None) == "global_legacy"


@pytest.mark.parametrize("m,client,err,refusal,method,core", MODULES)
def test_build_judged_method_params(
        m, client, err, refusal, method, core):
    with pytest.raises(err):
        m.build_request([method], "global_legacy")
    with pytest.raises(err):
        m.build_request(method, "global_legacy", "abc")
    req = m.build_request(method, "global_legacy",
                          {"phase": "head", **SECRET})
    assert req["params"] == {"phase": "head"}
    with pytest.raises(Exception) as exc:
        m.build_request(method, SECRET)
    assert "SECRET123" not in str(exc.value)


@pytest.mark.parametrize("m,client,err,refusal,method,core", MODULES)
def test_unwrap_nonmapping_and_container_error_neutral(
        m, client, err, refusal, method, core):
    with pytest.raises(err) as exc:
        m.unwrap_response("garbage")
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(err) as exc:
        m.unwrap_response({"ok": False,
                           "error": {"name": SECRET, "message": SECRET}})
    assert "SECRET123" not in str(exc.value)
    # genuine refusal still typed, secret params dropped
    with pytest.raises(refusal) as exc:
        m.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_space",
            "message": "refused", "params": dict(SECRET)}})
    assert exc.value.reason == "bad_space"
    assert "SECRET123" not in str(getattr(exc.value, "params", {}))


@pytest.mark.parametrize("m,client,err,refusal,method,core", MODULES)
def test_transport_and_sidecar_fail_closed(
        m, client, err, refusal, method, core):
    def bad(req):
        raise RuntimeError("SECRET123")
    with pytest.raises(Exception) as exc:
        client(bad).call(method, "global_legacy", {})
    assert "SECRET123" not in str(exc.value)
    with pytest.raises(Exception) as exc:
        client("not-callable").call(method, "global_legacy", {})
    assert "SECRET123" not in str(exc.value)

    class Garbage:
        def call(self, *a, **k):
            return "garbage"
    with pytest.raises(Exception):
        m.sidecar_transport(Garbage())(
            {"space_id": "global_legacy", "method": method,
             "params": {}})

    seen = {}

    class Capture:
        def call(self, op, payload, space_id=None):
            seen.update(payload)
            seen["sid"] = space_id
            return {"outcome": 1}
    out = m.sidecar_transport(Capture())(
        {"space_id": "global_legacy", "method": method,
         "params": dict(SECRET)})
    assert out == {"ok": True, "result": 1}
    assert "SECRET123" not in str(seen)
    # container envelope never reaches sidecar
    seen.clear()
    with pytest.raises(Exception):
        m.sidecar_transport(Capture())(
            {"space_id": SECRET, "method": SECRET, "params": SECRET})
    assert seen == {}


def test_remind_judge_bare_params_rejected():
    with pytest.raises(r.HealthRemindContractError):
        r.judge("health_remind", "global_legacy", "abc")
