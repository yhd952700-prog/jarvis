"""simulation-check 20261227 guards: chaos drill adapter + verdict refill."""
import pytest

from src.dual_engine import chaos_drill_judgement as m
from src.reliability import chaos_drill as cd

S = "SECRETXYZ"


def test_envelope_and_build_judged():
    with pytest.raises(m.ChaosDrillContractError):
        m.envelope_space_id({"api_key": S})
    with pytest.raises(m.ChaosDrillContractError):
        m.envelope_space_id("x" * 100000)
    assert m.envelope_space_id(None) == "global_legacy"
    assert m.envelope_space_id(" sp1 ") == "sp1"
    with pytest.raises(m.ChaosDrillContractError):
        m.build_request(["disk"], "global_legacy", {})
    with pytest.raises(m.ChaosDrillContractError) as e:
        m.build_request(S, "global_legacy", {})
    assert S not in str(e.value)
    with pytest.raises(m.ChaosDrillContractError):
        m.build_request("disk", "global_legacy", "abc")
    req = m.build_request("disk", "global_legacy",
                          {"api_key": S, "classified": True})
    assert req["params"] == {"classified": True}
    with pytest.raises(Exception):
        m.build_request("disk", {"api_key": S}, {})


def test_unwrap_judged():
    with pytest.raises(m.ChaosDrillContractError):
        m.unwrap_response("garbage")
    with pytest.raises(m.ChaosDrillContractError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": {"api_key": S}, "message": {"t": S}}})
    assert S not in str(e.value)
    with pytest.raises(m.ChaosDrillRefusalError) as e:
        m.unwrap_response({"ok": False, "error": {
            "name": "ChaosDrillCoreError", "reason": "space_mismatch",
            "message": "m", "params": {"api_key": S}}})
    assert e.value.params == {}
    with pytest.raises(m.ChaosDrillContractError):
        m.unwrap_response({"ok": False, "error": {
            "name": "ChaosDrillCoreError", "reason": "evil_reason",
            "message": "m"}})


def test_client_and_sidecar_no_echo_no_garbage_touch():
    seen = []

    def tr(req):
        seen.append(req)
        raise RuntimeError("boom " + S)

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.ChaosDrillClient(tr).call(
            "disk", "global_legacy", {"api_key": S})
    assert S not in str(e.value)
    assert seen[0]["params"] == {}
    with pytest.raises(m.ChaosDrillContractError):
        m.ChaosDrillClient(lambda r: "garbage").call(
            "disk", "global_legacy", {})
    calls = []

    class SC:
        def call(self, *a, **k):
            calls.append(a)
            return {"outcome": {"ok": True}}

    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(SC())(
            {"space_id": {"api_key": S}, "method": "disk",
             "params": "abc"})
    assert calls == []

    class SC2:
        def call(self, *a, **k):
            raise RuntimeError("down " + S)

    with pytest.raises(m.SidecarUnavailableError) as e:
        m.sidecar_transport(SC2())(
            {"space_id": "global_legacy", "method": "disk",
             "params": {}})
    assert S not in str(e.value)

    class SC3:
        def call(self, *a, **k):
            return "garbage"

    with pytest.raises(m.SidecarUnavailableError):
        m.sidecar_transport(SC3())(
            {"space_id": "global_legacy", "method": "disk",
             "params": {}})


def test_caller_verdict_refill_judged(monkeypatch):
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "ok": True, "failure": None,
        "error_kind": None})
    # fake ok while fact says not ready: fail closed, never pass
    with pytest.raises(m.ChaosDrillContractError):
        cd._check("spawn_ready", {"ready_present": False},
                  {"not_ready": "NR"})
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "ok": False,
        "failure": "unknown_xyz", "error_kind": None})
    with pytest.raises(m.ChaosDrillContractError):
        cd._check("spawn_ready", {"ready_present": False},
                  {"not_ready": "NR"})
    monkeypatch.setattr(cd, "_judge",
                        lambda method, params: "garbage")
    with pytest.raises(m.ChaosDrillContractError):
        cd._check("spawn_ready", {"ready_present": True},
                  {"not_ready": "NR"})
    # true shape agreeing with facts still works both ways
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "ok": True, "failure": None,
        "error_kind": None})
    cd._check("spawn_ready", {"ready_present": True},
              {"not_ready": "NR"})
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "ok": False,
        "failure": "not_ready", "error_kind": None})
    with pytest.raises(RuntimeError):
        cd._check("spawn_ready", {"ready_present": False},
                  {"not_ready": "NR"})


def test_scenario_and_report_verdict_judged(monkeypatch, tmp_path):
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "status": "passed",
        "detail_source": "evidence", "error_keep": 99999,
        "duration_ms": -5})
    with pytest.raises(m.ChaosDrillContractError):
        cd._scenario("x", "L", lambda p: {"detail": "d"}, tmp_path)
    monkeypatch.setattr(cd, "_judge", lambda method, params: {
        "error": None, "code": None, "status": "passed",
        "detail_source": "evil", "error_keep": 0, "duration_ms": 0})
    with pytest.raises(m.ChaosDrillContractError):
        cd._scenario("x", "L", lambda p: {}, tmp_path)
    # report: fake counts/tier disagreeing with statuses
    from src.common.simulation_value import chaos_verdict_or_none
    assert chaos_verdict_or_none(
        {"error": None, "code": None,
         "counts": {"total": 4, "passed": 4, "failed": 0},
         "tier": "ready"}, "report",
        {"statuses": ["passed", "failed"]}) is None
    assert chaos_verdict_or_none(
        {"error": None, "code": None,
         "counts": {"total": 2, "passed": 1, "failed": 1},
         "tier": "degraded"}, "report",
        {"statuses": ["passed", "failed"]}) is not None
