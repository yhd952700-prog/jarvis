"""dependency-check guards: skill dependency adapter +
common dependency_probe verdict shapes fail closed."""
import pytest

from src.common import dependency_probe as dp
from src.dual_engine import dependency_probe_judgement as dep_judge
from src.dual_engine import skill_dependency as sd
from src.dual_engine.computer import (
    MissingSpaceError,
    SidecarUnavailableError,
)


def test_envelope_and_build_judged():
    assert sd.envelope_space_id({"api_key": "SECRET"}) == "global_legacy"
    assert sd.envelope_space_id("x" * 100000) == "global_legacy"
    assert sd.envelope_space_id(" space-1 ") == "space-1"
    with pytest.raises(sd.SkillDependencyContractError):
        sd.build_request(["normalize"], "global_legacy", {})
    with pytest.raises(sd.SkillDependencyContractError) as e:
        sd.build_request("SECRET_METHOD", "global_legacy", {})
    assert "SECRET_METHOD" not in str(e.value)
    with pytest.raises(sd.SkillDependencyContractError):
        sd.build_request("normalize", "global_legacy", "abc")
    req = sd.build_request(
        "normalize", "global_legacy",
        {"api_key": "SECRET", "phase": "x"})
    assert req["params"] == {"phase": "x"}
    with pytest.raises(MissingSpaceError):
        sd.build_request("normalize", "x" * 100000, {})
    with pytest.raises(MissingSpaceError):
        sd.build_request("normalize", {"api_key": "SECRET"}, {})


def test_unwrap_judged():
    with pytest.raises(sd.SkillDependencyContractError):
        sd.unwrap_response(["x"])
    with pytest.raises(sd.SkillDependencyContractError) as e:
        sd.unwrap_response({"ok": False, "error": {
            "name": {"api_key": "SECRET"},
            "message": {"k": "SECRET"}}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(sd.SkillDependencyRefusalError) as e:
        sd.unwrap_response({"ok": False, "error": {
            "name": "SkillDependencyCoreError",
            "reason": "bad_decl", "message": "no",
            "params": {"api_key": "SECRET", "phase": "x"}}})
    assert e.value.reason == "bad_decl"
    assert "SECRET" not in str(e.value.params)
    assert sd.unwrap_response(
        {"ok": True, "result": {"a": 1}}) == {"a": 1}


def test_client_and_sidecar_judged():
    def boom(request):
        raise RuntimeError("SECRET")
    with pytest.raises(SidecarUnavailableError) as e:
        sd.SkillDependencyClient(boom).call(
            "normalize", "global_legacy", {})
    assert "SECRET" not in str(e.value)
    touched = []

    class Sidecar:
        def call(self, *a, **k):
            touched.append(a)
            return ["x"]

    transport = sd.sidecar_transport(Sidecar())
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": {"api_key": "SECRET"},
                   "method": "normalize",
                   "params": {"api_key": "SECRET"}})
    assert touched == []
    with pytest.raises(SidecarUnavailableError):
        transport({"space_id": "global_legacy",
                   "method": "normalize", "params": {}})

    class BoomSidecar:
        def call(self, *a, **k):
            raise RuntimeError("SECRET")

    with pytest.raises(SidecarUnavailableError) as e:
        sd.sidecar_transport(BoomSidecar())(
            {"space_id": "global_legacy",
             "method": "normalize", "params": {}})
    assert "SECRET" not in str(e.value)
    with pytest.raises(sd.SkillDependencyContractError):
        sd.judge("normalize", "global_legacy", "abc")


def test_dependency_probe_verdict_judged(monkeypatch):
    for verdict in (
        "nope",
        {"action": {"k": "SECRET"}},
        {"action": "raise", "source": {"k": "SECRET"}},
    ):
        monkeypatch.setattr(
            dep_judge, "judge", lambda *a, **k: verdict)
        with pytest.raises(TypeError) as e:
            dp.missing_dependencies()
        assert "SECRET" not in str(e.value)
