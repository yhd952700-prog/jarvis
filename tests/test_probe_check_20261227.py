"""probe-check guards: dependency/pid probe adapters fail closed."""
import pytest
from src.dual_engine import dependency_probe_judgement as dep
from src.dual_engine import pid_probe_judgement as pid
from src.dual_engine.computer import MissingSpaceError, SidecarUnavailableError

CASES = [
    (dep, "dependency_probe", dep.DependencyProbeContractError,
     dep.DependencyProbeRefusalError, "DependencyProbeCoreError"),
    (pid, "pid_probe", pid.PidProbeContractError,
     pid.PidProbeRefusalError, "PidProbeCoreError"),
]

@pytest.mark.parametrize("mod,method,err,refusal,core", CASES)
def test_envelope_and_build_judged(mod, method, err, refusal, core):
    assert mod.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert mod.envelope_space_id("x" * 100000) == "global_legacy"
    assert mod.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(err) as e:
        mod.build_request(["x"], "global_legacy", {})
    assert "SECRET" not in str(e.value)
    with pytest.raises(err) as e:
        mod.build_request("SECRET_METHOD", "global_legacy", {})
    assert "SECRET_METHOD" not in str(e.value)
    with pytest.raises(err):
        mod.build_request(method, "global_legacy", "abc")
    req = mod.build_request(method, "global_legacy",
                            {"api_key": "SECRET", "phase": "probe"})
    assert req["params"] == {"phase": "probe"}
    with pytest.raises(MissingSpaceError):
        mod.build_request(method, "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        mod.build_request(method, {"api_key": "SECRET"}, {})

@pytest.mark.parametrize("mod,method,err,refusal,core", CASES)
def test_unwrap_judged(mod, method, err, refusal, core):
    with pytest.raises(err):
        mod.unwrap_response(["x"])
    with pytest.raises(err) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": {"api_key": "SECRET"}, "message": {"k": "SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(refusal) as e:
        mod.unwrap_response({"ok": False, "error": {
            "name": core, "reason": "bad_phase", "message": "no",
            "params": {"api_key": "SECRET", "phase": "x"}}})
    assert e.value.reason == "bad_phase"
    assert "SECRET" not in str(e.value.params)
    assert mod.unwrap_response({"ok": True, "result": {"a": 1}}) == {"a": 1}

@pytest.mark.parametrize("mod,method,err,refusal,core", CASES)
def test_client_and_sidecar_judged(mod, method, err, refusal, core):
    client_cls = (dep.DependencyProbeClient if mod is dep
                  else pid.PidProbeClient)
    def boom(request):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        client_cls(boom).call(method, "global_legacy", {})
    assert "SECRET" not in str(e.value)
    touched = []
    class Sidecar:
        def call(self, *a, **k):
            touched.append(a)
            return ["x"]
    transport = mod.sidecar_transport(Sidecar())
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": {"api_key": "SECRET"},
                   "method": method, "params": {"api_key": "SECRET"}})
    assert touched == []
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": "global_legacy", "method": method,
                   "params": {}})
