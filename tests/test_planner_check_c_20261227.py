"""planner-check-c: dual planner/plan-steps contract shapes."""
import pytest

from src.dual_engine import plan_steps as ps
from src.dual_engine import planner_contract as pc

MODULES = [
    (pc, pc.PlannerContractClient, pc.PlannerContractContractError,
     "PlannerContractCoreError"),
    (ps, ps.PlanStepsClient, ps.PlanStepsContractError,
     "PlanStepsCoreError"),
]
SECRET = "SECRET123"


@pytest.mark.parametrize("mod,client,err,core", MODULES)
def test_envelope_and_build_judged(mod, client, err, core):
    assert mod.envelope_space_id({"api_key": SECRET}) == "global_legacy"
    assert mod.envelope_space_id("x" * 5000) == "global_legacy"
    assert mod.envelope_space_id(" space-1 ") == "space-1"
    assert mod.envelope_space_id(None) == "global_legacy"
    for method, params in [(["validate"], {}), ("validate", "abc"),
                           ("evil" + SECRET, {})]:
        with pytest.raises(err) as caught:
            mod.build_request(method, "s1", params)
        assert SECRET not in str(caught.value)
    built = mod.build_request(
        "validate", "s1", {"api_key": SECRET, "x": 1})
    assert built["params"] == {"x": 1}
    assert SECRET not in repr(built)


@pytest.mark.parametrize("mod,client,err,core", MODULES)
def test_unwrap_judged(mod, client, err, core):
    for resp in ["junk", {"ok": False, "error": "junk"},
                 {"ok": False, "error": {
                     "name": [SECRET], "message": {"k": SECRET},
                     "reason": ["x"], "params": {"api_key": SECRET}}}]:
        with pytest.raises(err) as caught:
            mod.unwrap_response(resp)
        assert SECRET not in str(caught.value)
        assert SECRET not in repr(getattr(caught.value, "params", {}))
    # Legit refusal still typed with judged reason/params.
    with pytest.raises(err) as caught:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_step", "message": "nope",
            "params": {"api_key": SECRET, "n": 2}}})
    assert caught.value.reason == "bad_step"
    assert SECRET not in repr(getattr(caught.value, "params", {}))
    assert mod.unwrap_response({"ok": True, "result": 7}) == 7


@pytest.mark.parametrize("mod,client,err,core", MODULES)
def test_transport_and_sidecar_judged(mod, client, err, core):
    def boom(request):
        raise RuntimeError("boom " + SECRET)
    with pytest.raises(Exception) as caught:
        client(boom).call("validate", "s1", {})
    assert SECRET not in str(caught.value)
    with pytest.raises(Exception) as caught:
        client(None).call("validate", "s1", {})
    assert SECRET not in str(caught.value)

    class JunkOutcome:
        def call(self, *a, **k):
            return "junk"
    with pytest.raises(Exception) as caught:
        mod.sidecar_transport(JunkOutcome())(
            {"space_id": "s1", "method": "validate", "params": {}})
    assert SECRET not in str(caught.value)

    seen = {}

    class Capture:
        def call(self, method, payload, space_id=None):
            seen.update(payload)
            return {"outcome": {"ok": 1}}
    with pytest.raises(Exception):
        mod.sidecar_transport(Capture())(
            {"space_id": {"api_key": SECRET},
             "method": ["validate"], "params": {"api_key": SECRET}})
    assert SECRET not in repr(seen)

    class BoomSidecar:
        def call(self, *a, **k):
            raise RuntimeError("boom " + SECRET)
    with pytest.raises(Exception) as caught:
        mod.sidecar_transport(BoomSidecar())(
            {"space_id": "s1", "method": "validate", "params": {}})
    assert SECRET not in str(caught.value)


def test_plan_steps_judge_params_judged(monkeypatch):
    seen = {}

    class FakeClient:
        def call(self, method, space_id, params=None):
            seen.update(method=method, space_id=space_id, params=params)
            return {"ok": 1}
    monkeypatch.setattr(ps, "default_client", lambda: FakeClient())
    assert ps.judge("validate", {"api_key": SECRET},
                    {"api_key": SECRET, "x": 1}) == {"ok": 1}
    assert seen["space_id"] == "global_legacy"
    assert SECRET not in repr(seen)
    with pytest.raises(ps.PlanStepsContractError):
        ps.judge("validate", "s1", "abc")
